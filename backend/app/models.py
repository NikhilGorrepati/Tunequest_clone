from typing import Optional, List, Any
from datetime import datetime
from beanie import Document, Link, Indexed
from pydantic import BaseModel, Field, model_validator, EmailStr, field_validator
import re


class Stems(BaseModel):
    vocals: str
    drums: str
    bass: str
    other: str

# --- Request Models (Data coming FROM the frontend) ---

class UserRegister(BaseModel):
    """
    This model validates incoming registration data.
    It uses 'password' for the plain-text field to avoid the 'naming trap'.
    """
    username: str
    email: EmailStr
    password: str

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str):
        if len(v) < 3:
            raise ValueError("Username must be at least 3 characters")
        if not re.match("^[a-zA-Z0-9_]+$", v):
            raise ValueError("Username must contain only letters, numbers, and underscores")
        return v

# --- Database Collections (Data saved TO MongoDB) ---

class User(Document):
    username: Indexed(str, unique=True) # type: ignore
    email: Indexed(str, unique=True)    # type: ignore
    hashed_password: str
    role: str = "user"
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "users"

class Song(Document):
    title: Indexed(str) # type: ignore
    artist: Indexed(str) # type: ignore
    # Optional initially, auto-filled by generate_normalized_title
    normalized_title: Optional[str] = None 
    stems: Stems
    lyrics_segment: Optional[str] = None
    difficulty: int = Field(default=1, ge=1, le=5)
    duration: int = 10

    class Settings:
        name = "songs"
    
    @model_validator(mode='before')
    @classmethod
    def generate_normalized_title(cls, data: Any) -> Any:
        if isinstance(data, dict):
            # Normalizes title for typo-tolerant searching (e.g. "Billie Jean" -> "billiejean")
            if not data.get('normalized_title') and data.get('title'):
                data['normalized_title'] = data['title'].lower().replace(" ", "").replace("'", "")
        return data

class DailySchedule(Document):
    date: Indexed(str, unique=True) # type: ignore
    song_id: Link[Song]
    mode: str = "standard"

    class Settings:
        name = "daily_schedule"

class GameStats(Document):
    user_id: Link[User]
    song_id: Link[Song]
    date_played: datetime = Field(default_factory=datetime.utcnow)
    guesses: List[str] = []
    solved: bool = False
    time_taken: float
    score: int = 0
    challenge_date: Optional[str] = None
    mode: str = "daily"
    song_id_str: Optional[str] = None

    class Settings:
        name = "game_stats"