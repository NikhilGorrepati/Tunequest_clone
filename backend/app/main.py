from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

origins = [
    "http://localhost:5173",                      # Local Vue dev server
    "https://tunequeststorage.z1.web.core.windows.net", # Your deployed Frontend
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DAILY_SONG = {
    "id": "unstoppable",
    "title": "Unstoppable",
    "artist": "Sia",
    "stems": {
        "vocals": "https://tunequeststorage.blob.core.windows.net/stems/unstoppable/vocals.mp3",
        "drums": "https://tunequeststorage.blob.core.windows.net/stems/unstoppable/drums.mp3",
        "bass": "https://tunequeststorage.blob.core.windows.net/stems/unstoppable/bass.mp3",
        "other": "https://tunequeststorage.blob.core.windows.net/stems/unstoppable/other.mp3"
    }
}

@app.get("/")
def read_root():
    return {"message": "TuneQuest API is healthy!"}

@app.get("/daily-song")
def get_daily_song():
    """Returns the song of the day"""
    return DAILY_SONG