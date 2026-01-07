from fastapi import FastAPI, HTTPException, Depends, status, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from app.db import init_db
from app.models import Song, User, GameStats, UserRegister, DailySchedule
from app.auth import get_password_hash, verify_password, create_access_token, get_current_user, get_current_user_optional
from app.multiplayer import manager
from datetime import datetime, timedelta, date as date_type
from typing import List, Optional, Literal
from pydantic import BaseModel
import json
import asyncio
import re
import random




load_dotenv()

# --- Request Models ---
class GameStatsRequest(BaseModel):
    song_id: str
    guesses: List[str]
    solved: bool
    time_taken: float
    score: int
    challenge_date: Optional[str] = None  # YYYY-MM-DD
    mode: Optional[str] = "daily"         # "daily" | "archive"

class GameHistoryItem(BaseModel):
    date: Optional[str] = None
    song: str
    artist: Optional[str] = None
    score: int
    solved: bool
    guesses: int
    challenge_date: Optional[str] = None
    mode: Optional[Literal["daily", "archive"]] = None
    song_id: Optional[str] = None


# --- Background Task for Multiplayer ---
async def check_game_timeouts():
    """Background task that checks for song timeouts every second"""
    print("🕐 Starting game timeout checker...")
    while True:
        try:
            await asyncio.sleep(1)  # Check every second
            
            # Use list() to avoid runtime error if dict changes size during iteration
            for room_code, room in list(manager.rooms.items()):
                if room.status == "playing" and room.song_start_time:
                    
                    if room.is_song_complete():
                        # Calculate elapsed BEFORE advancing (for logging)
                        elapsed = (datetime.utcnow() - room.song_start_time).total_seconds()
                        print(f"🎵 Song complete for room {room_code} (elapsed: {elapsed:.1f}s)")
                        
                        # Advance to next song (This resets the timer in the room)
                        has_more_songs = room.advance_to_next_song()
                        
                        if not has_more_songs:
                            print(f"🏁 Round finished for room {room_code}")
                            final_players = [p.to_dict() for p in room.players.values()]
                            final_players.sort(key=lambda x: x["score"], reverse=True)
                            
                            # Wrap in payload object to match frontend expectations
                            await manager.broadcast_to_room(
                                {
                                    "type": "ROUND_FINISHED", 
                                    "payload": {
                                        "leaderboard": final_players,
                                        "round_scores": room.round_scores
                                    }
                                },
                                room_code
                            )
                            room.status = "finished"
                        else:
                            # Get new song details
                            next_song = room.current_song
                            print(f"➡️ Moving to song {room.current_song_index + 1} in room {room_code}")

                            try:
                                song_obj = await Song.get(next_song["song_id"])
                                stems = {}
                                song_info = {}
                                if song_obj and song_obj.stems:
                                    stems = {
                                        "vocals": song_obj.stems.vocals,
                                        "drums": song_obj.stems.drums,
                                        "bass": song_obj.stems.bass,
                                        "other": song_obj.stems.other,
                                    }
                                    song_info = {
                                        "title": song_obj.title,
                                        "artist": song_obj.artist
                                    }

                                # Broadcast payload nested correctly
                                await manager.broadcast_to_room(
                                    {
                                        "type": "NEXT_SONG",
                                        "payload": {
                                            "song_index": room.current_song_index,
                                            "total_songs": len(room.songs),
                                            "stems": stems,
                                            "song_info": song_info,
                                            "room": room.to_dict(),
                                            "song_id": next_song["song_id"]
                                        }
                                    },
                                    room_code,
                                )
                            except Exception as e:
                                print(f"❌ Error fetching next song: {e}")
        except Exception as e:
            print(f"❌ Error in timeout checker: {e}")
            import traceback
            traceback.print_exc()

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    timeout_task = asyncio.create_task(check_game_timeouts())
    yield
    timeout_task.cancel()
    try:
        await timeout_task
    except asyncio.CancelledError:
        pass

app = FastAPI(lifespan=lifespan)

# CORS
origins = ["http://localhost:5173", "https://tunequeststorage.z1.web.core.windows.net"]
app.add_middleware(
    CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

# --- AUTH ROUTES ---

@app.post("/auth/register")
async def register(reg_data: UserRegister):
    if await User.find_one(User.username == reg_data.username):
        raise HTTPException(status_code=400, detail="Username already taken")
    if await User.find_one(User.email == reg_data.email):
        raise HTTPException(status_code=400, detail="Email already registered")

    new_user = User(
        username=reg_data.username,
        email=reg_data.email,
        hashed_password=get_password_hash(reg_data.password)
    )
    await new_user.insert()
    return {"message": "User created successfully"}

@app.post("/auth/login")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = await User.find_one(User.username == form_data.username)
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=30)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/users/me")
async def read_users_me(current_user: User = Depends(get_current_user)):
    return current_user

# --- GAME ROUTES ---

@app.get("/daily-song")
async def get_daily_song(current_user: User = Depends(get_current_user_optional)):
    today = datetime.utcnow().date()
    today_str = date_to_key(today)

    # Stable daily song (persisted in DailySchedule)
    daily_song = await get_or_create_daily_song(today_str)

    # Existing behavior: if signed-in user already played today, return summary instead of song
    if current_user:
        today_start = datetime.combine(today, datetime.min.time())
        today_end = datetime.combine(today, datetime.max.time())

        existing_play = await GameStats.find_one(
            GameStats.user_id.id == current_user.id,
            GameStats.song_id.id == daily_song.id,
            GameStats.date_played >= today_start,
            GameStats.date_played <= today_end
        )


        if existing_play:
            return {
                "already_played": True,
                "song_title": daily_song.title,
                "song_artist": daily_song.artist,
                "solved": existing_play.solved,
                "score": existing_play.score,
                "guesses": len(existing_play.guesses)
            }

    return daily_song

@app.get("/daily-song/{date_str}")
async def get_daily_song_by_date(
    date_str: str,
    current_user: User = Depends(get_current_user_optional),
):
    # Validate date format and value
    requested_date = parse_yyyy_mm_dd(date_str)
    today = datetime.utcnow().date()

    # Optional safety: block future dates
    if requested_date > today:
        raise HTTPException(status_code=400, detail="Cannot request a future daily challenge")

    # Always return the full Song for archive replay
    song = await get_or_create_daily_song(date_str)
    return song



@app.get("/archive/dates")
async def get_archive_dates(
    limit: int = Query(60, ge=1, le=365),
    include_today: bool = False,
):
    """
    Returns a list of past challenge dates for the Archive page.
    By default returns the last `limit` days excluding today (UTC).
    Also ensures DailySchedule entries exist for those dates.
    """
    today = datetime.utcnow().date()
    dates: list[str] = []

    # Build a descending list: yesterday, day before, ...
    start_offset = 0 if include_today else 1

    for i in range(start_offset, start_offset + limit):
        d = today - timedelta(days=i)
        d_str = date_to_key(d)
        dates.append(d_str)

    # Ensure schedules exist (fast: creates if missing)
    # Note: this will fetch songs list if schedule missing; OK for limit <= 60/90.
    for d_str in dates:
        try:
            await get_or_create_daily_song(d_str)
        except HTTPException:
            # If there are no songs in DB, or other expected errors, stop early
            break

    return [{"date": d} for d in dates]

@app.get("/songs/titles")
async def get_song_titles():
    songs = await Song.find_all().to_list()
    return [{"title": s.title, "artist": s.artist, "id": str(s.id)} for s in songs]

@app.post("/game/submit")
async def submit_game_stats(stats: GameStatsRequest, current_user: User = Depends(get_current_user)):
    song = await Song.get(stats.song_id)
    if not song:
        raise HTTPException(status_code=404, detail="Song not found")

    # Validate mode (avoid junk values)
    mode = (stats.mode or "daily").lower()
    if mode not in ("daily", "archive"):
        raise HTTPException(status_code=400, detail="Invalid mode. Must be 'daily' or 'archive'.")

    # Validate challenge_date format if provided
    challenge_date = stats.challenge_date
    if challenge_date is not None:
        _ = parse_yyyy_mm_dd(challenge_date)  # uses helper from Phase 1/2; raises 400 if invalid

    if challenge_date:
        existing = await GameStats.find_one(
            GameStats.user_id.id == current_user.id,
            GameStats.challenge_date == challenge_date,
            GameStats.mode == mode
        )
        if existing:
            # Either overwrite or reject. Overwrite is usually nicer:
            existing.song_id = song
            existing.guesses = stats.guesses
            existing.solved = stats.solved
            existing.time_taken = stats.time_taken
            existing.score = stats.score
            existing.date_played = datetime.utcnow()
            existing.song_id_str = str(song.id)
            await existing.save()
            return {"message": "Stats updated!", "score": existing.score}


    new_stat = GameStats(
        user_id=current_user,
        song_id=song,
        guesses=stats.guesses,
        solved=stats.solved,
        time_taken=stats.time_taken,
        score=stats.score,
        date_played=datetime.utcnow(),
        challenge_date=challenge_date,
        mode=mode,
        song_id_str = str(song.id),


    )

    await new_stat.insert()
    return {"message": "Stats saved!", "score": new_stat.score}

@app.get("/game/history", response_model=List[GameHistoryItem])

async def get_user_history(current_user: User = Depends(get_current_user)):
    history = await GameStats.find(
        GameStats.user_id.id == current_user.id
    ).to_list()

    history.sort(key=lambda x: x.date_played or datetime.min, reverse=True)

    results = []
    for game in history:
        sid = getattr(game, "song_id_str", None)

        song_title = "Unknown Song"
        song_artist = None

        if sid:
            try:
                fetched_song = await Song.get(sid)
                if fetched_song:
                    song_title = fetched_song.title
                    song_artist = fetched_song.artist
            except Exception:
                pass

        results.append({
            "date": game.date_played.isoformat() if game.date_played else None,
            "song": song_title,
            "artist": song_artist,
            "score": game.score,
            "solved": game.solved,
            "guesses": len(game.guesses),
            "challenge_date": getattr(game, "challenge_date", None),
            "mode": getattr(game, "mode", None),
            "song_id": sid,
        })

    return results


# --- MULTIPLAYER WEBSOCKET ROUTES ---

@app.websocket("/ws/multiplayer/{player_id}")
async def multiplayer_websocket(websocket: WebSocket, player_id: str):
    await manager.connect(websocket, player_id)
    
    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            msg_type = message.get("type")
            payload = message.get("payload", {})
            
            if msg_type == "CREATE_ROOM":
                username = payload.get("username")
                game_mode = payload.get("game_mode", "competitive")  # Default to competitive
                try:
                    from app.models import Song
                    import random
                    all_songs = await Song.find_all().to_list()
                    if len(all_songs) < 5:
                        raise Exception("Not enough songs in database")
                    selected_songs = random.sample(all_songs, 5)
                    songs = [
                        {
                            "song_id": str(song.id),
                            "title": song.normalized_title or song.title.lower(),
                            "artist": song.artist.lower()
                        }
                        for song in selected_songs
                    ]
                except Exception as e:
                    print(f"Error fetching songs: {e}")
                    songs = []
                
                if not songs:
                    await manager.send_personal_message({"type": "ERROR", "payload": {"message": "Failed to create room"}}, player_id)
                    continue
                
                room_code = await manager.create_room(player_id, username, songs, game_mode)
                room = manager.get_room(room_code)
                await manager.send_personal_message({"type": "ROOM_CREATED", "payload": room.to_dict()}, player_id)
                
            elif msg_type == "JOIN_ROOM":
                username = payload.get("username")
                room_code = payload.get("room_code")
                
                success = await manager.join_room(player_id, username, room_code)
                
                if success:
                    room = manager.get_room(room_code)
                    if room:
                        await manager.broadcast_to_room({
                            "type": "PLAYER_JOINED",
                            "payload": {
                                "player_id": player_id,
                                "username": username,
                                "room": room.to_dict()
                            }
                        }, room_code)
                    else:
                        await manager.send_personal_message({"type": "ERROR", "payload": {"message": "Room no longer exists"}}, player_id)
                else:
                    await manager.send_personal_message({"type": "ERROR", "payload": {"message": "Failed to join room"}}, player_id)
                    
            elif msg_type == "LEAVE_ROOM":
                room = manager.get_player_room(player_id)
                if room:
                    username = room.players[player_id].username
                    room_code = room.code
                    manager.disconnect(player_id)
                    await manager.broadcast_to_room({
                        "type": "PLAYER_LEFT",
                        "payload": {
                            "player_id": player_id,
                            "username": username,
                            "room": room.to_dict() if room_code in manager.rooms else None
                        }
                    }, room_code)
                    
            elif msg_type == "START_GAME":
                success = await manager.start_game(player_id)
                if success:
                    room = manager.get_player_room(player_id)
                    try:
                        from app.models import Song
                        from beanie import PydanticObjectId
                        song = await Song.get(PydanticObjectId(room.song_id))
                        stems = {
                            "vocals": song.stems.vocals,
                            "drums": song.stems.drums,
                            "bass": song.stems.bass,
                            "other": song.stems.other
                        }
                        song_info = {"title": song.title, "artist": song.artist}
                    except Exception as e:
                        print(f"Error fetching stems: {e}")
                        stems = {}
                        song_info = {}
                    
                    await manager.broadcast_to_room({
                        "type": "GAME_STARTED",
                        "payload": {
                            "song_id": room.song_id,
                            "start_time": room.song_start_time.isoformat() if room.song_start_time else None,
                            "stems": stems,
                            "song_info": song_info
                        }
                    }, room.code)
                else:
                    await manager.send_personal_message({"type": "ERROR", "payload": {"message": "Cannot start game"}}, player_id)
            
            elif msg_type == "CHANGE_GAME_MODE":
                room = manager.get_player_room(player_id)
                if room and room.host_id == player_id and room.status == "waiting":
                    new_mode = payload.get("game_mode")
                    if new_mode in ["competitive", "cooperative"]:
                        room.game_mode = new_mode
                        await manager.broadcast_to_room({
                            "type": "ROOM_UPDATE",
                            "payload": room.to_dict()
                        }, room.code)
                    
            elif msg_type == "GUESS_SUBMIT":
                guess = payload.get("guess")
                time_taken = payload.get("time_taken")
                room = manager.get_player_room(player_id)
                if room and guess:
                    result = await manager.submit_guess(player_id, guess, time_taken)
                    if result:
                        is_correct, player_data, room_data, result_type, song_complete = result
                        await manager.broadcast_to_room({
                            "type": "PLAYER_PROGRESS",
                            "payload": {
                                "player_id": player_id,
                                "username": player_data["username"],
                                "guess": guess,
                                "is_correct": is_correct,
                                "information_level": player_data["information_level"],
                                "unlocked_tracks": player_data["unlocked_tracks"],
                                "guesses_count": player_data["guesses_count"],
                                "score": player_data["score"],
                                "time_taken": player_data["time_taken"],
                                "solved": player_data["solved"],
                                "song_score": player_data["song_score"],
                                "room": room_data  # Include full room state for cooperative mode
                            }
                        }, room.code)
                        
                        # Background task handles song_complete to avoid race conditions
                        
            elif msg_type == "MUTE_TRACK":
                track = payload.get("track")
                volume = payload.get("volume")
                await manager.mute_track(player_id, track, volume)
                
            elif msg_type == "UPDATE_STATE":
                room = manager.get_player_room(player_id)
                if room:
                    await manager.broadcast_to_room({"type": "UPDATE_STATE", "payload": room.to_dict()}, room.code)
                    
    except WebSocketDisconnect:
        manager.disconnect(player_id)
        room = manager.get_player_room(player_id)
        if room:
            await manager.broadcast_to_room({
                "type": "PLAYER_DISCONNECTED",
                "payload": {"player_id": player_id, "room": room.to_dict()}
            }, room.code)


DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

def parse_yyyy_mm_dd(date_str: str) -> date_type:
    """
    Parse a YYYY-MM-DD string into a date object.
    Raises HTTPException(400) on invalid format.
    """
    if not DATE_RE.match(date_str):
        raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD.")
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date value.")

def date_to_key(d: date_type) -> str:
    """Format a date as YYYY-MM-DD."""
    return d.strftime("%Y-%m-%d")

def seeded_pick_song(songs: list[Song], d: date_type) -> Song:
    """
    Deterministically pick a song from a list based on a date.
    This keeps behavior similar to your current seed logic, but works for any date.
    """
    seed = int(d.strftime("%Y%m%d"))
    rng = random.Random(seed)
    return rng.choice(songs)

async def get_or_create_daily_song(date_str: str) -> Song:
    """
    Return the Song for a given YYYY-MM-DD date. Uses DailySchedule for stability.
    If schedule doesn't exist, creates it deterministically and persists it.
    """
    d = parse_yyyy_mm_dd(date_str)

    # 1) Try to find an existing schedule
    schedule = await DailySchedule.find_one(DailySchedule.date == date_str)
    if schedule:
        song = await schedule.song_id.fetch()
        if song:
            return song
        # If linked song is missing (deleted), fall through and regenerate.

    # 2) Create schedule if missing or broken
    songs = await Song.find_all().to_list()
    if not songs:
        raise HTTPException(status_code=404, detail="No songs in database")

    chosen = seeded_pick_song(songs, d)

    if schedule:
        # repair existing schedule doc
        schedule.song_id = chosen
        await schedule.save()
    else:
        schedule = DailySchedule(date=date_str, song_id=chosen, mode="standard")
        await schedule.insert()

    return chosen