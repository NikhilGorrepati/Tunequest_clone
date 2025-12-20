import asyncio
import os
from dotenv import load_dotenv
from app.db import init_db
from app.models import Song, Stems

# Load env to get connection string
load_dotenv()

async def seed():
    print("🌱 Initializing Database Connection...")
    await init_db()

    # The data you generated from the upload script
    song_data = {
        "title": "Unstoppable",
        "artist": "Sia",
        "stems": {
            "vocals": "https://tunequeststorage.blob.core.windows.net/stems/unstoppable/vocals.mp3",
            "drums": "https://tunequeststorage.blob.core.windows.net/stems/unstoppable/drums.mp3",
            "bass": "https://tunequeststorage.blob.core.windows.net/stems/unstoppable/bass.mp3",
            "other": "https://tunequeststorage.blob.core.windows.net/stems/unstoppable/other.mp3"
        },
        "lyrics_segment": "I'm unstoppable, I'm a Porsche with no brakes",
        "duration": 10
    }

    # Check if exists
    existing = await Song.find_one(Song.title == "Unstoppable")
    if existing:
        print("⚠️ Song already exists. Skipping.")
    else:
        # Create Stems Object
        stems_obj = Stems(**song_data["stems"])
        
        # Create Song Document
        new_song = Song(
            title=song_data["title"],
            artist=song_data["artist"],
            stems=stems_obj,
            lyrics_segment=song_data["lyrics_segment"],
            duration=song_data["duration"]
        )
        
        await new_song.insert()
        print("✅ Inserted 'Unstoppable' into Cosmos DB!")

if __name__ == "__main__":
    asyncio.run(seed())