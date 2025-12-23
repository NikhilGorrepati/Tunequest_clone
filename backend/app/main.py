from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from app.db import init_db
from app.models import Song, User, GameStats, UserRegister
from app.auth import get_password_hash, verify_password, create_access_token, get_current_user
from datetime import datetime, timedelta
from typing import List
from pydantic import BaseModel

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
    song = await Song.find_one()
    if not song:
        return {"error": "No songs in database"}
    return song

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