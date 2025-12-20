from typing import Optional, List
from datetime import datetime
from beanie import Document, Link, Indexed
from pydantic import BaseModel, Field, EmailStr, validator
import re

# --- Helper Models ---
class Stems(BaseModel):
    vocals: str
    drums: str
    bass: str
    other: str

# --- Database Collections ---

class User(Document):
    username: Indexed(str, unique=True) # type: ignore
    email: Indexed(str, unique=True)    # type: ignore
    hashed_password: str
    role: str = "user"  # "user" or "admin"
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "users"

    @validator("username")
    def validate_username(cls, v):
        if len(v) < 3:
            raise ValueError("Username must be at least 3 characters")
        if not re.match("^[a-zA-Z0-9_]+$", v):
            raise ValueError("Username must contain only letters, numbers, and underscores")
        return v

class Song(Document):
    title: Indexed(str) # type: ignore
    artist: Indexed(str) # type: ignore
    normalized_title: str  # For fuzzy matching (e.g., "billie jean")
    stems: Stems
    lyrics_segment: Optional[str] = None
    difficulty: int = Field(default=1, ge=1, le=5)
    duration: int = 10

    class Settings:
        name = "songs"
        
    @validator("normalized_title", always=True, pre=True)
    def set_normalized_title(cls, v, values):
        # Auto-generate normalized title if not provided, based on 'title'
        if v: return v
        if 'title' in values:
            return values['title'].lower().replace(" ", "").replace("'", "")
        return v

class DailySchedule(Document):
    date: Indexed(str, unique=True) # type: ignore # Format "YYYY-MM-DD"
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

    class Settings:
        name = "game_stats"