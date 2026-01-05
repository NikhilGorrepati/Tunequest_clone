"""
Competitive Multiplayer WebSocket Manager for TuneQuest
Handles real-time game rooms, player connections, and competitive scoring
"""

from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict, List, Set
import json
import uuid
from datetime import datetime
from beanie import PydanticObjectId


class Player:
    MAX_GUESSES = 6  # Maximum guesses before game over for this player
    
    def __init__(self, websocket: WebSocket, player_id: str, username: str):
        self.websocket = websocket
        self.player_id = player_id
        self.username = username
        self.score = 0  # Total cumulative score across all songs
        self.song_score = 0  # Score for current song only
        self.guesses_count = 0
        self.solved = False
        self.time_taken = 0.0
        self.information_level = 1  # Tracks progression stage (1-5)
        self.unlocked_tracks = ["drums"]  # Start with drums only
        self.guess_history = []  # List of guess attempts
        self.placement = None  # 1st, 2nd, 3rd place
    
    def can_guess(self) -> bool:
        """Check if player can still make guesses"""
        return not self.solved and self.guesses_count < self.MAX_GUESSES
    
    def is_out_of_guesses(self) -> bool:
        """Check if player has exhausted all guesses without solving"""
        return self.guesses_count >= self.MAX_GUESSES and not self.solved
        
    def unlock_next_track(self):
        """Unlock the next track/stage after a wrong guess (Information Penalty)
        Stage 1: 2s drums
        Stage 2: 4s drums + bass
        Stage 3: 6s drums + bass + other
        Stage 4: 8s drums + bass + other + vocals (50%)
        Stage 5: 10s all tracks (vocals 100%)
        """
        if self.information_level < 5:
            self.information_level += 1
        
        # Update unlocked tracks based on level
        track_progression = [
            ["drums"],                           # Level 1
            ["drums", "bass"],                   # Level 2
            ["drums", "bass", "other"],          # Level 3
            ["drums", "bass", "other", "vocals"], # Level 4 (vocals at 50%)
            ["drums", "bass", "other", "vocals"]  # Level 5 (vocals at 100%)
        ]
        self.unlocked_tracks = track_progression[min(self.information_level - 1, 4)]
        
    def to_dict(self):
        return {
            "player_id": self.player_id,
            "username": self.username,
            "score": self.score,
            "song_score": self.song_score,
            "guesses_count": self.guesses_count,
            "solved": self.solved,
            "time_taken": self.time_taken,
            "information_level": self.information_level,
            "unlocked_tracks": self.unlocked_tracks,
            "placement": self.placement,
            "max_guesses": self.MAX_GUESSES,
            "is_out_of_guesses": self.is_out_of_guesses()
        }


class GameRoom:
    SONGS_PER_ROUND = 5
    SONG_TIME_LIMIT = 180  # 3 minutes per song
    
    def __init__(self, code: str, host_id: str, songs: List[dict]):
        """
        songs: List of dicts with keys: song_id, title, artist
        """
        self.code = code
        self.host_id = host_id
        self.songs = songs  # List of 5 songs
        self.current_song_index = 0  # 0-4
        self.song_start_time = None  # When current song started
        self.players: Dict[str, Player] = {}
        self.status = "waiting"  # waiting, playing, finished
        self.game_mode = "competitive"
        self.round_scores = {}  # player_id -> [song1_score, song2_score, ...]
    
    @property
    def current_song(self) -> dict:
        """Get current song data"""
        return self.songs[self.current_song_index]
    
    @property
    def song_id(self) -> str:
        return self.current_song["song_id"]
    
    @property
    def song_title(self) -> str:
        return self.current_song["title"].lower().strip()
    
    @property
    def song_artist(self) -> str:
        return self.current_song.get("artist", "").lower().strip()
        
    def add_player(self, player: Player):
        self.players[player.player_id] = player
        
    def remove_player(self, player_id: str):
        if player_id in self.players:
            del self.players[player_id]
            
    def get_leaderboard(self) -> List[dict]:
        """Get sorted leaderboard by score (highest first)"""
        sorted_players = sorted(
            self.players.values(),
            key=lambda p: (-p.score, p.time_taken, p.guesses_count)
        )
        return [p.to_dict() for p in sorted_players]
    
    def calculate_score(self, guesses_count: int, time_taken: float, information_level: int) -> int:
        """
        Competitive Scoring with Information Penalty:
        Base Points = 10000
        - Time Penalty: -10 points per second
        - Guess Penalty: -500 points per wrong guess
        - Information Penalty: Multiplier based on progression stage
          * Level 1 (2s drums only): 1.0x
          * Level 2 (4s drums + bass): 0.8x
          * Level 3 (6s drums + bass + other): 0.6x
          * Level 4 (8s all + 50% vocals): 0.4x
          * Level 5 (10s all + 100% vocals): 0.3x
        """
        base_points = 10000
        time_taken = time_taken or 0  # Default to 0 if None
        time_penalty = int(time_taken * 10)
        guess_penalty = (guesses_count - 1) * 500  # First guess is free
        
        # Information penalty multiplier (expanded to 5 levels)
        info_multipliers = {1: 1.0, 2: 0.8, 3: 0.6, 4: 0.4, 5: 0.3}
        info_multiplier = info_multipliers.get(information_level, 0.3)
        
        score = (base_points - time_penalty - guess_penalty) * info_multiplier
        return max(100, int(score))  # Minimum 100 points
    
    def validate_guess(self, guess: str) -> bool:
        """Server-side answer validation (anti-cheat)"""
        guess_normalized = guess.lower().strip().replace(" ", "").replace("'", "")
        song_normalized = self.song_title.replace(" ", "").replace("'", "")
        
        # Check exact match (normalized)
        if guess_normalized == song_normalized:
            return True
        
        # Check if guess contains the title (normalized)
        if song_normalized in guess_normalized or guess_normalized in song_normalized:
            return True
            
        return False
    
    def is_song_complete(self) -> bool:
        """Check if current song is complete"""
        # Check if time limit exceeded
        if self.song_start_time:
            elapsed = (datetime.utcnow() - self.song_start_time).total_seconds()
            if elapsed >= self.SONG_TIME_LIMIT:
                return True
        
        # Check if all players are done (solved or out of guesses)
        for player in self.players.values():
            if not player.solved and not player.is_out_of_guesses():
                return False
        return True
    
    def advance_to_next_song(self) -> bool:
        """Move to next song, returns False if no more songs"""
        # Save current song scores (score already accumulated during gameplay)
        for player_id, player in self.players.items():
            if player_id not in self.round_scores:
                self.round_scores[player_id] = []
            self.round_scores[player_id].append(player.song_score)
        
        # Check if more songs remain
        if self.current_song_index >= self.SONGS_PER_ROUND - 1:
            self.status = "finished"
            return False
        
        # Move to next song
        self.current_song_index += 1
        self.song_start_time = datetime.utcnow()
        
        # Reset player states for new song
        for player in self.players.values():
            player.song_score = 0  # Reset song score, but keep total score
            player.guesses_count = 0
            player.solved = False
            player.time_taken = 0.0
            player.information_level = 1
            player.unlocked_tracks = ["drums"]
            player.guess_history = []
        
        return True
    
    def get_final_leaderboard(self) -> List[dict]:
        """Get final leaderboard with total scores across all songs"""
        leaderboard = []
        for player_id, player in self.players.items():
            total_score = sum(self.round_scores.get(player_id, []))
            leaderboard.append({
                "player_id": player_id,
                "username": player.username,
                "total_score": total_score,
                "song_scores": self.round_scores.get(player_id, [])
            })
        leaderboard.sort(key=lambda x: -x["total_score"])
        return leaderboard
    
    def to_dict(self):
        return {
            "code": self.code,
            "host_id": self.host_id,
            "song_id": self.song_id,
            "status": self.status,
            "player_count": len(self.players),
            "players": [p.to_dict() for p in self.players.values()],
            "current_song_index": self.current_song_index,
            "total_songs": self.SONGS_PER_ROUND,
            "round_scores": self.round_scores
        }


class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}  # player_id -> WebSocket
        self.rooms: Dict[str, GameRoom] = {}  # room_code -> GameRoom
        self.player_to_room: Dict[str, str] = {}  # player_id -> room_code
        
    def generate_room_code(self) -> str:
        """Generate a unique 4-character room code"""
        while True:
            code = ''.join([chr(65 + (ord(c) % 26)) for c in str(uuid.uuid4())[:4]])
            if code not in self.rooms:
                return code
    
    async def connect(self, websocket: WebSocket, player_id: str):
        await websocket.accept()
        self.active_connections[player_id] = websocket
        
    def disconnect(self, player_id: str):
        if player_id in self.active_connections:
            del self.active_connections[player_id]
            
        # Remove from room
        if player_id in self.player_to_room:
            room_code = self.player_to_room[player_id]
            if room_code in self.rooms:
                room = self.rooms[room_code]
                room.remove_player(player_id)
                
                # If room is empty, delete it
                if len(room.players) == 0:
                    del self.rooms[room_code]
                else:
                    # If host left, assign new host
                    if room.host_id == player_id:
                        room.host_id = next(iter(room.players.keys()))
                        
            del self.player_to_room[player_id]
    
    async def send_personal_message(self, message: dict, player_id: str):
        if player_id in self.active_connections:
            await self.active_connections[player_id].send_json(message)
    
    async def broadcast_to_room(self, message: dict, room_code: str):
        """Send message to all players in a room"""
        if room_code in self.rooms:
            room = self.rooms[room_code]
            for player_id in room.players.keys():
                if player_id in self.active_connections:
                    try:
                        await self.active_connections[player_id].send_json(message)
                    except Exception as e:
                        print(f"Error broadcasting to {player_id}: {e}")
    
    async def create_room(self, player_id: str, username: str, songs: List[dict]) -> str:
        """Create a new game room with 5 songs"""
        room_code = self.generate_room_code()
        room = GameRoom(room_code, player_id, songs)
        
        # Create player
        websocket = self.active_connections[player_id]
        player = Player(websocket, player_id, username)
        room.add_player(player)
        
        self.rooms[room_code] = room
        self.player_to_room[player_id] = room_code
        
        return room_code
    
    async def join_room(self, player_id: str, username: str, room_code: str) -> bool:
        """Join an existing room"""
        if room_code not in self.rooms:
            return False
        
        room = self.rooms[room_code]
        
        # Don't allow joining if game already started
        if room.status != "waiting":
            return False
        
        # Create player
        websocket = self.active_connections[player_id]
        player = Player(websocket, player_id, username)
        room.add_player(player)
        
        self.player_to_room[player_id] = room_code
        
        return True
    
    async def start_game(self, player_id: str) -> bool:
        """Start the game (host only)"""
        if player_id not in self.player_to_room:
            return False
        
        room_code = self.player_to_room[player_id]
        room = self.rooms[room_code]
        
        # Only host can start
        if room.host_id != player_id:
            return False
        
        # Need at least 2 players
        if len(room.players) < 2:
            return False
        
        room.status = "playing"
        room.song_start_time = datetime.utcnow()
        
        return True
    
    async def submit_guess(self, player_id: str, guess: str, time_taken: float):
        """
        Handle a player's guess with server-side validation (COMPETITIVE MODE)
        Returns: (is_correct, player_data, room_data, result_type, song_complete)
        """
        if player_id not in self.player_to_room:
            return None
        
        room_code = self.player_to_room[player_id]
        room = self.rooms[room_code]
        player = room.players[player_id]
        
        # Don't allow guesses if already solved, game finished, or out of guesses
        if player.solved or room.status == "finished":
            return None
        
        # Check if player can still guess (max 6 guesses)
        if not player.can_guess():
            song_complete = room.is_song_complete()
            return (False, player.to_dict(), room.to_dict(), "no_guesses_left", song_complete)
        
        # Server-side validation (anti-cheat)
        is_correct = room.validate_guess(guess)
        
        # Add to guess history
        player.guess_history.append({
            "guess": guess,
            "correct": is_correct,
            "time": time_taken
        })
        
        player.guesses_count += 1
        
        if is_correct:
            player.solved = True
            player.time_taken = time_taken
            
            # Calculate score with information penalty for this song
            player.song_score = room.calculate_score(
                player.guesses_count,
                time_taken,
                player.information_level
            )
            # Update cumulative score immediately so leaderboard shows correct total
            player.score += player.song_score
            
            print(f"Player {player.username} scored {player.song_score} points this song, total: {player.score}")
            
            # Check if song is complete after this correct guess
            song_complete = room.is_song_complete()
            return (True, player.to_dict(), room.to_dict(), "correct", song_complete)
        else:
            # Wrong guess - check if out of guesses
            if player.is_out_of_guesses():
                # Player failed - set song score to 0 (no points for this song)
                player.song_score = 0
                player.song_score = 0
                player.time_taken = time_taken
                song_complete = room.is_song_complete()
                return (False, player.to_dict(), room.to_dict(), "game_over", song_complete)
            else:
                # Unlock next track (information penalty)
                player.unlock_next_track()
                song_complete = room.is_song_complete()
                return (False, player.to_dict(), room.to_dict(), "wrong", song_complete)
    
    async def check_song_timeout(self, room_code: str) -> bool:
        """Check if current song has exceeded 3 minute time limit"""
        if room_code not in self.rooms:
            return False
        
        room = self.rooms[room_code]
        if room.status != "playing" or not room.song_start_time:
            return False
        
        return room.is_song_complete()
    
    async def mute_track(self, player_id: str, track: str, volume: float):
        """Broadcast track muting to all players in room"""
        if player_id not in self.player_to_room:
            return
        
        room_code = self.player_to_room[player_id]
        
        await self.broadcast_to_room({
            "type": "TRACK_MUTED",
            "payload": {
                "player_id": player_id,
                "track": track,
                "volume": volume
            }
        }, room_code)
    
    def get_room(self, room_code: str) -> GameRoom:
        return self.rooms.get(room_code)
    
    def get_player_room(self, player_id: str) -> GameRoom:
        if player_id in self.player_to_room:
            room_code = self.player_to_room[player_id]
            return self.rooms.get(room_code)
        return None


# Global connection manager instance
manager = ConnectionManager()
