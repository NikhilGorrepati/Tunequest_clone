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
    def __init__(self, websocket: WebSocket, player_id: str, username: str):
        self.websocket = websocket
        self.player_id = player_id
        self.username = username
        self.score = 0
        self.guesses_count = 0
        self.solved = False
        self.time_taken = 0.0
        self.information_level = 1  # Tracks which stems are unlocked (1-4)
        self.unlocked_tracks = ["drums"]  # Start with drums only
        self.guess_history = []  # List of guess attempts
        self.placement = None  # 1st, 2nd, 3rd place
        
    def unlock_next_track(self):
        """Unlock the next track after a wrong guess (Information Penalty)"""
        track_progression = ["drums", "bass", "other", "vocals"]
        if self.information_level < 4:
            self.information_level += 1
            self.unlocked_tracks = track_progression[:self.information_level]
        
    def to_dict(self):
        return {
            "player_id": self.player_id,
            "username": self.username,
            "score": self.score,
            "guesses_count": self.guesses_count,
            "solved": self.solved,
            "time_taken": self.time_taken,
            "information_level": self.information_level,
            "unlocked_tracks": self.unlocked_tracks,
            "placement": self.placement
        }


class GameRoom:
    def __init__(self, code: str, host_id: str, song_id: str, song_title: str = "", song_artist: str = ""):
        self.code = code
        self.host_id = host_id
        self.song_id = song_id
        self.song_title = song_title.lower().strip()  # For server-side validation
        self.song_artist = song_artist.lower().strip()
        self.players: Dict[str, Player] = {}
        self.status = "waiting"  # waiting, playing, final_stand, finished
        self.start_time = None
        self.first_solver = None  # First player to solve
        self.final_stand_start = None  # When final stand countdown started
        self.podium = []  # List of player_ids in order of finish
        self.game_mode = "competitive"
        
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
        - Information Penalty: Multiplier based on stems unlocked
          * Level 1 (Drums only): 1.0x
          * Level 2 (Drums + Bass): 0.8x
          * Level 3 (Drums + Bass + Other): 0.6x
          * Level 4 (All stems): 0.4x
        """
        base_points = 10000
        time_penalty = int(time_taken * 10)
        guess_penalty = (guesses_count - 1) * 500  # First guess is free
        
        # Information penalty multiplier
        info_multipliers = {1: 1.0, 2: 0.8, 3: 0.6, 4: 0.4}
        info_multiplier = info_multipliers.get(information_level, 0.4)
        
        score = (base_points - time_penalty - guess_penalty) * info_multiplier
        return max(100, int(score))  # Minimum 100 points
    
    def validate_guess(self, guess: str) -> bool:
        """Server-side answer validation (anti-cheat)"""
        guess_normalized = guess.lower().strip()
        
        # Check exact match
        if guess_normalized == self.song_title:
            return True
        
        # Check if guess contains the title
        if self.song_title in guess_normalized or guess_normalized in self.song_title:
            return True
            
        return False
    
    def trigger_final_stand(self):
        """Triggered when first player solves - gives others 10 seconds"""
        self.status = "final_stand"
        self.final_stand_start = datetime.utcnow()
    
    def calculate_podium(self):
        """Calculate final podium rankings (1st, 2nd, 3rd)"""
        solved_players = [p for p in self.players.values() if p.solved]
        solved_players.sort(key=lambda p: (-p.score, p.time_taken))
        
        for idx, player in enumerate(solved_players[:3]):
            player.placement = idx + 1
            if idx < len(self.podium):
                self.podium[idx] = player.player_id
            else:
                self.podium.append(player.player_id)
        
        self.status = "finished"
    
    def to_dict(self):
        return {
            "code": self.code,
            "host_id": self.host_id,
            "song_id": self.song_id,
            "status": self.status,
            "player_count": len(self.players),
            "players": [p.to_dict() for p in self.players.values()],
            "first_solver": self.first_solver,
            "podium": self.podium,
            "final_stand_active": self.status == "final_stand"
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
    
    async def create_room(self, player_id: str, username: str, song_id: str, song_title: str = "", song_artist: str = "") -> str:
        """Create a new game room with song details for validation"""
        room_code = self.generate_room_code()
        room = GameRoom(room_code, player_id, song_id, song_title, song_artist)
        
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
        room.start_time = datetime.utcnow()
        
        return True
    
    async def submit_guess(self, player_id: str, guess: str, time_taken: float):
        """
        Handle a player's guess with server-side validation (COMPETITIVE MODE)
        Returns: (is_correct, player_data, room_data)
        """
        if player_id not in self.player_to_room:
            return None
        
        room_code = self.player_to_room[player_id]
        room = self.rooms[room_code]
        player = room.players[player_id]
        
        # Don't allow guesses if already solved or game finished
        if player.solved or room.status == "finished":
            return None
        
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
            
            # Calculate score with information penalty
            player.score = room.calculate_score(
                player.guesses_count,
                time_taken,
                player.information_level
            )
            
            # Check if this is the first solver
            if room.first_solver is None:
                room.first_solver = player_id
                room.trigger_final_stand()
                return (True, player.to_dict(), room.to_dict(), "first_solver")
            else:
                # Add to podium if within top 3
                if len(room.podium) < 3:
                    room.podium.append(player_id)
                    player.placement = len(room.podium)
                
                # Check if all players solved or final stand expired
                all_solved = all(p.solved for p in room.players.values())
                if all_solved:
                    room.calculate_podium()
                    
                return (True, player.to_dict(), room.to_dict(), "solved")
        else:
            # Wrong guess - unlock next track (information penalty)
            player.unlock_next_track()
            return (False, player.to_dict(), room.to_dict(), "wrong")
    
    async def check_final_stand_timeout(self, room_code: str):
        """Check if 10-second final stand timer has expired"""
        if room_code not in self.rooms:
            return False
        
        room = self.rooms[room_code]
        if room.status != "final_stand" or not room.final_stand_start:
            return False
        
        elapsed = (datetime.utcnow() - room.final_stand_start).total_seconds()
        if elapsed >= 10:
            room.calculate_podium()
            return True
        
        return False
    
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
