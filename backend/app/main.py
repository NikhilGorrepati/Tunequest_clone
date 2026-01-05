from fastapi import FastAPI, HTTPException, Depends, status, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from app.db import init_db
from app.models import Song, User, GameStats, UserRegister
from app.auth import get_password_hash, verify_password, create_access_token, get_current_user
from app.multiplayer import manager
from datetime import datetime, timedelta
from typing import List
from pydantic import BaseModel
import json
import asyncio

load_dotenv()

# --- Request Models ---
class GameStatsRequest(BaseModel):
    song_id: str
    guesses: List[str]
    solved: bool
    time_taken: float
    score: int

# --- Background Task for Multiplayer ---
async def check_game_timeouts():
    """Background task that checks for song timeouts every second"""
    while True:
        await asyncio.sleep(1)  # Check every second
        
        # Check all active rooms
        for room_code, room in list(manager.rooms.items()):
            if room.status == "playing" and room.is_song_complete():
                # Song is complete (timeout or all players done)
                print(f"Song timeout reached for room {room_code}, advancing to next song")
                
                # Advance to next song
                song_complete, is_round_complete = room.advance_to_next_song()
                
                if is_round_complete:
                    # Round is complete, send final results
                    final_players = [p.to_dict() for p in room.players.values()]
                    final_players.sort(key=lambda x: x["score"], reverse=True)
                    
                    await manager.broadcast(
                        {"type": "ROUND_FINISHED", "players": final_players, "room": room.to_dict()},
                        room_code
                    )
                    room.status = "finished"
                else:
                    # Get next song and its stems
                    next_song = room.get_current_song()
                    song_obj = await Song.get(next_song["song_id"])
                    
                    if song_obj:
                        # Broadcast next song event
                        await manager.broadcast(
                            {
                                "type": "NEXT_SONG",
                                "song_index": room.current_song_index,
                                "total_songs": len(room.songs),
                                "stems": {
                                    "vocals": song_obj.stem_urls.vocals,
                                    "drums": song_obj.stem_urls.drums,
                                    "bass": song_obj.stem_urls.bass,
                                    "other": song_obj.stem_urls.other,
                                },
                                "room": room.to_dict(),
                            },
                            room_code
                        )

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    # Start background task for checking timeouts
    timeout_task = asyncio.create_task(check_game_timeouts())
    yield
    # Cancel task on shutdown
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
async def register(reg_data: UserRegister): # Use the new Register model
    if await User.find_one(User.username == reg_data.username):
        raise HTTPException(status_code=400, detail="Username already taken")
    if await User.find_one(User.email == reg_data.email):
        raise HTTPException(status_code=400, detail="Email already registered")

    new_user = User(
        username=reg_data.username,
        email=reg_data.email,
        hashed_password=get_password_hash(reg_data.password) # Clear transformation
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
async def get_daily_song():
    """Get the daily challenge song - same song for all users on the same day"""
    import random
    
    songs = await Song.find_all().to_list()
    if not songs:
        return {"error": "No songs in database"}
    
    # Use today's date as seed so everyone gets the same song today
    today = datetime.utcnow().date()
    seed = int(today.strftime("%Y%m%d"))  # e.g., 20260105
    
    random.seed(seed)
    daily_song = random.choice(songs)
    
    return daily_song

@app.get("/songs/titles")
async def get_song_titles():
    songs = await Song.find_all().to_list()
    return [{"title": s.title, "artist": s.artist, "id": str(s.id)} for s in songs]

@app.post("/game/submit")
async def submit_game_stats(stats: GameStatsRequest, current_user: User = Depends(get_current_user)):
    # 1. Fetch the actual Song object using the ID
    song = await Song.get(stats.song_id)
    if not song:
        raise HTTPException(status_code=404, detail="Song not found")

    # 2. Create the GameStats document
    new_stat = GameStats(
        user_id=current_user,
        song_id=song,
        guesses=stats.guesses,
        solved=stats.solved,
        time_taken=stats.time_taken,
        score=stats.score,
        date_played=datetime.utcnow()
    )
    
    await new_stat.insert()
    return {"message": "Stats saved!", "score": new_stat.score}

@app.get("/game/history")
async def get_user_history(current_user: User = Depends(get_current_user)):
    # 1. Fetch raw GameStats WITHOUT fetch_links=True (fixes the crash)
    history = await GameStats.find(GameStats.user_id.id == current_user.id).to_list()
    
    # 2. Sort in Python (fixes Azure sorting issue)
    history.sort(key=lambda x: x.date_played, reverse=True)
    
    results = []
    for game in history:
        song_title = "Unknown Song"
        
        # 3. Manual Fetch using Beanie's .fetch() method on the Link object
        if game.song_id:
            try:
                # This fetches the song data on demand
                fetched_song = await game.song_id.fetch()
                if fetched_song:
                    song_title = fetched_song.title
            except Exception:
                pass # Keep "Unknown Song" if fetch fails
            
        results.append({
            "date": game.date_played,
            "song": song_title,
            "score": game.score,
            "solved": game.solved,
            "guesses": len(game.guesses)
        })
        
    return results


# --- MULTIPLAYER WEBSOCKET ROUTES ---

@app.websocket("/ws/multiplayer/{player_id}")
async def multiplayer_websocket(websocket: WebSocket, player_id: str):
    """WebSocket endpoint for competitive multiplayer"""
    await manager.connect(websocket, player_id)
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message = json.loads(data)
            
            msg_type = message.get("type")
            payload = message.get("payload", {})
            
            if msg_type == "CREATE_ROOM":
                # Create a new game room with 5 random songs
                username = payload.get("username")
                
                # Fetch 5 random songs for the round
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
                    await manager.send_personal_message({
                        "type": "ERROR",
                        "payload": {"message": "Failed to create room"}
                    }, player_id)
                    continue
                
                room_code = await manager.create_room(player_id, username, songs)
                room = manager.get_room(room_code)
                
                await manager.send_personal_message({
                    "type": "ROOM_CREATED",
                    "payload": room.to_dict()
                }, player_id)
                
            elif msg_type == "JOIN_ROOM":
                # Join an existing room
                username = payload.get("username")
                room_code = payload.get("room_code")
                
                success = await manager.join_room(player_id, username, room_code)
                
                if success:
                    room = manager.get_room(room_code)
                    
                    # Notify all players in room
                    await manager.broadcast_to_room({
                        "type": "PLAYER_JOINED",
                        "payload": {
                            "player_id": player_id,
                            "username": username,
                            "room": room.to_dict()
                        }
                    }, room_code)
                else:
                    await manager.send_personal_message({
                        "type": "ERROR",
                        "payload": {"message": "Failed to join room"}
                    }, player_id)
                    
            elif msg_type == "LEAVE_ROOM":
                # Leave current room
                room = manager.get_player_room(player_id)
                if room:
                    username = room.players[player_id].username
                    room_code = room.code
                    
                    manager.disconnect(player_id)
                    
                    # Notify remaining players
                    await manager.broadcast_to_room({
                        "type": "PLAYER_LEFT",
                        "payload": {
                            "player_id": player_id,
                            "username": username,
                            "room": room.to_dict() if room_code in manager.rooms else None
                        }
                    }, room_code)
                    
            elif msg_type == "START_GAME":
                # Host starts the game
                success = await manager.start_game(player_id)
                
                if success:
                    room = manager.get_player_room(player_id)
                    
                    # Fetch song stems for audio playback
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
                        song_info = {
                            "title": song.title,
                            "artist": song.artist
                        }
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
                    await manager.send_personal_message({
                        "type": "ERROR",
                        "payload": {"message": "Cannot start game"}
                    }, player_id)
                    
            elif msg_type == "GUESS_SUBMIT":
                # Player submits a guess (COMPETITIVE MODE with server validation)
                guess = payload.get("guess")
                time_taken = payload.get("time_taken")
                
                room = manager.get_player_room(player_id)
                if room and guess:
                    result = await manager.submit_guess(player_id, guess, time_taken)
                    
                    if result:
                        is_correct, player_data, room_data, result_type, song_complete = result
                        
                        # Broadcast progress update (ghost tracking)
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
                                "solved": player_data["solved"]
                            }
                        }, room.code)
                        
                        # Check if song is complete
                        if song_complete:
                            # Check if there are more songs
                            has_more = room.advance_to_next_song()
                            
                            if has_more:
                                # Move to next song
                                await manager.broadcast_to_room({
                                    "type": "SONG_COMPLETE",
                                    "payload": {
                                        "current_song_index": room_data["current_song_index"],
                                        "total_songs": room_data["total_songs"],
                                        "next_song_index": room.current_song_index,
                                        "round_scores": room_data["round_scores"]
                                    }
                                }, room.code)
                                
                                # Fetch stems for new song
                                try:
                                    from app.models import Song
                                    from beanie import PydanticObjectId
                                    
                                    song = await Song.get(PydanticObjectId(room.song_id))
                                    stems = song.stems.model_dump() if song.stems else {}
                                    
                                    await manager.broadcast_to_room({
                                        "type": "NEXT_SONG",
                                        "payload": {
                                            "song_id": room.song_id,
                                            "song_index": room.current_song_index,
                                            "total_songs": room.SONGS_PER_ROUND,
                                            "stems": stems,
                                            "room": room.to_dict()
                                        }
                                    }, room.code)
                                except Exception as e:
                                    print(f"Error fetching next song stems: {e}")
                            else:
                                # All songs complete - show final results
                                await manager.broadcast_to_room({
                                    "type": "ROUND_FINISHED",
                                    "payload": {
                                        "leaderboard": room.get_final_leaderboard(),
                                        "round_scores": room.round_scores
                                    }
                                }, room.code)
                        
            elif msg_type == "MUTE_TRACK":
                # Player mutes/unmutes a track
                track = payload.get("track")
                volume = payload.get("volume")
                
                await manager.mute_track(player_id, track, volume)
                
            elif msg_type == "UPDATE_STATE":
                # Broadcast general state update
                room = manager.get_player_room(player_id)
                if room:
                    await manager.broadcast_to_room({
                        "type": "UPDATE_STATE",
                        "payload": room.to_dict()
                    }, room.code)
                    
    except WebSocketDisconnect:
        manager.disconnect(player_id)
        
        # Notify room if player was in one
        room = manager.get_player_room(player_id)
        if room:
            await manager.broadcast_to_room({
                "type": "PLAYER_DISCONNECTED",
                "payload": {
                    "player_id": player_id,
                    "room": room.to_dict()
                }
            }, room.code)