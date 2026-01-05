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

load_dotenv()

# --- Request Models ---
class GameStatsRequest(BaseModel):
    song_id: str
    guesses: List[str]
    solved: bool
    time_taken: float
    score: int

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield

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
                # Create a new game room
                username = payload.get("username")
                song_id = payload.get("song_id")
                
                # Fetch song details for server-side validation
                try:
                    from app.models import Song
                    from beanie import PydanticObjectId
                    
                    song = await Song.get(PydanticObjectId(song_id))
                    song_title = song.normalized_title or song.title.lower()
                    song_artist = song.artist.lower()
                except Exception as e:
                    print(f"Error fetching song: {e}")
                    song_title = ""
                    song_artist = ""
                
                room_code = await manager.create_room(player_id, username, song_id, song_title, song_artist)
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
                            "start_time": room.start_time.isoformat(),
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
                        is_correct, player_data, room_data, result_type = result
                        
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
                                "guesses_count": player_data["guesses_count"]
                            }
                        }, room.code)
                        
                        if result_type == "first_solver":
                            # First person solved - trigger final stand
                            await manager.broadcast_to_room({
                                "type": "FINAL_STAND",
                                "payload": {
                                    "first_solver_id": player_id,
                                    "first_solver_username": player_data["username"],
                                    "countdown_seconds": 10,
                                    "room": room_data
                                }
                            }, room.code)
                        elif result_type == "solved":
                            # Someone else solved during final stand
                            await manager.broadcast_to_room({
                                "type": "PLAYER_SOLVED",
                                "payload": {
                                    "player_id": player_id,
                                    "player_data": player_data,
                                    "room": room_data
                                }
                            }, room.code)
                            
                            # Check if game is over
                            if room_data["status"] == "finished":
                                await manager.broadcast_to_room({
                                    "type": "GAME_FINISHED",
                                    "payload": {
                                        "podium": room_data["podium"],
                                        "final_standings": room.get_leaderboard()
                                    }
                                }, room.code)
                        elif result_type == "wrong":
                            # Wrong guess - broadcast unlocked tracks
                            await manager.broadcast_to_room({
                                "type": "TRACK_UNLOCKED",
                                "payload": {
                                    "player_id": player_id,
                                    "username": player_data["username"],
                                    "unlocked_tracks": player_data["unlocked_tracks"],
                                    "information_level": player_data["information_level"]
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