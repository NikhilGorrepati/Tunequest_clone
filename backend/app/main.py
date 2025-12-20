from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from app.db import init_db
from app.models import Song, User
from app.auth import get_password_hash, verify_password, create_access_token, get_current_user
from datetime import timedelta

load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield

app = FastAPI(lifespan=lifespan)

# CORS (Keep your existing origins)
origins = ["http://localhost:5173", "https://tunequeststorage.z1.web.core.windows.net"]
app.add_middleware(
    CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

# --- AUTH ROUTES ---

@app.post("/auth/register")
async def register(user_data: User): # Expects JSON with username, email, password
    # 1. Check if user exists
    if await User.find_one(User.username == user_data.username):
        raise HTTPException(status_code=400, detail="Username already taken")
    if await User.find_one(User.email == user_data.email):
        raise HTTPException(status_code=400, detail="Email already registered")

    # 2. Hash Password & Save
    user_data.hashed_password = get_password_hash(user_data.hashed_password)
    await user_data.insert()
    return {"message": "User created successfully"}

@app.post("/auth/login")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    # 1. Find User
    user = await User.find_one(User.username == form_data.username)
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # 2. Generate Token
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