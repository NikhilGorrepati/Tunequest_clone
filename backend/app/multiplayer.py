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
        """Unlock the next track/stage after a wrong guess (Information Penalty)"""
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
    
    def __init__(self, code: str, host_id: str, songs: List[dict], game_mode: str = "competitive"):
        self.code = code
        self.host_id = host_id
        self.songs = songs
        self.current_song_index = 0
        self.song_start_time = None
        self.players: Dict[str, Player] = {}
        self.status = "waiting"
        self.game_mode = game_mode  # "competitive" or "cooperative"
        self.round_scores = {}
        
        # Cooperative mode specific attributes
        if self.game_mode == "cooperative":
            self.shared_guesses_count = 0  # Shared guess counter
            self.shared_information_level = 1  # Shared progression level
            self.shared_unlocked_tracks = ["drums"]  # Shared unlocked tracks
            self.shared_guess_history = []  # All guesses by all players
            self.team_score = 0  # Single team score
            self.shared_volumes = {  # Global mixer state
                "vocals": 1.0,
                "drums": 1.0,
                "bass": 1.0,
                "other": 1.0
            }
    
    @property
    def current_song(self) -> dict:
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
        sorted_players = sorted(
            self.players.values(),
            key=lambda p: (-p.score, p.time_taken, p.guesses_count)
        )
        return [p.to_dict() for p in sorted_players]
    
    def calculate_score(self, guesses_count: int, time_taken: float, information_level: int) -> int:
        base_points = 10000
        time_taken = time_taken or 0
        time_penalty = int(time_taken * 10)
        guess_penalty = (guesses_count - 1) * 500
        
        info_multipliers = {1: 1.0, 2: 0.8, 3: 0.6, 4: 0.4, 5: 0.3}
        info_multiplier = info_multipliers.get(information_level, 0.3)
        
        score = (base_points - time_penalty - guess_penalty) * info_multiplier
        return max(100, int(score))
    
    def validate_guess(self, guess: str) -> bool:
        guess_normalized = guess.lower().strip().replace(" ", "").replace("'", "")
        song_normalized = self.song_title.replace(" ", "").replace("'", "")
        
        if guess_normalized == song_normalized:
            return True
        if song_normalized in guess_normalized or guess_normalized in song_normalized:
            return True
        return False
    
    def is_song_complete(self) -> bool:
        """Check if current song is complete"""
        # 1. Check if time limit exceeded
        if self.song_start_time:
            elapsed = (datetime.utcnow() - self.song_start_time).total_seconds()
            if elapsed >= self.SONG_TIME_LIMIT:
                print(f"DEBUG: Room {self.code} timed out ({elapsed:.1f}s)")
                return True
        
        # 2. Check if active players are empty (safety check)
        if not self.players:
            return True

        # 3. Cooperative mode: team wins if ANY player solves it
        if self.game_mode == "cooperative":
            for player in self.players.values():
                if player.solved:
                    return True
            # Check if shared guesses are exhausted
            if self.shared_guesses_count >= Player.MAX_GUESSES:
                return True
            return False
        
        # 4. Competitive mode: check if ALL players are either solved or out of guesses
        for player in self.players.values():
            if not player.solved and not player.is_out_of_guesses():
                return False
        
        print(f"DEBUG: All players in room {self.code} are done!")
        return True
    
    def advance_to_next_song(self) -> bool:
        """Move to next song, returns False if no more songs"""
        print(f"DEBUG: Advancing room {self.code} from song {self.current_song_index}")
        
        # Save current song scores
        if self.game_mode == "cooperative":
            # For cooperative, save team score
            if "team" not in self.round_scores:
                self.round_scores["team"] = []
            # Calculate team score based on shared state
            if any(p.solved for p in self.players.values()):
                # Team succeeded
                elapsed = (datetime.utcnow() - self.song_start_time).total_seconds()
                team_song_score = self.calculate_score(
                    self.shared_guesses_count,
                    elapsed,
                    self.shared_information_level
                )
                self.round_scores["team"].append(team_song_score)
                self.team_score += team_song_score
            else:
                # Team failed
                self.round_scores["team"].append(0)
        else:
            # Competitive mode
            for player_id, player in self.players.items():
                if player_id not in self.round_scores:
                    self.round_scores[player_id] = []
                self.round_scores[player_id].append(player.song_score)
        
        # Check if more songs remain
        if self.current_song_index >= self.SONGS_PER_ROUND - 1:
            self.status = "finished"
            return False
        
        # Move to next song and RESET TIMER IMMEDIATELY
        self.current_song_index += 1
        self.song_start_time = datetime.utcnow()
        print(f"DEBUG: Timer reset for room {self.code}. New start time: {self.song_start_time}")
        
        # Reset player states for new song
        if self.game_mode == "cooperative":
            # Reset shared state
            self.shared_guesses_count = 0
            self.shared_information_level = 1
            self.shared_unlocked_tracks = ["drums"]
            self.shared_guess_history = []
            # Reset all players
            for player in self.players.values():
                player.song_score = 0
                player.guesses_count = 0
                player.solved = False
                player.time_taken = 0.0
                player.information_level = 1
                player.unlocked_tracks = ["drums"]
                player.guess_history = []
        else:
            # Competitive mode
            for player in self.players.values():
                player.song_score = 0
                player.guesses_count = 0
                player.solved = False
                player.time_taken = 0.0
                player.information_level = 1
                player.unlocked_tracks = ["drums"]
                player.guess_history = []
        
        return True
    
    def get_final_leaderboard(self) -> List[dict]:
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
        # Calculate elapsed time if game is playing
        time_elapsed = 0
        if self.status == "playing" and self.song_start_time:
            time_elapsed = (datetime.utcnow() - self.song_start_time).total_seconds()
        
        base_dict = {
            "code": self.code,
            "host_id": self.host_id,
            "song_id": self.song_id,
            "status": self.status,
            "player_count": len(self.players),
            "players": [p.to_dict() for p in self.players.values()],
            "current_song_index": self.current_song_index,
            "total_songs": self.SONGS_PER_ROUND,
            "round_scores": self.round_scores,
            "time_elapsed": time_elapsed,
            "game_mode": self.game_mode
        }
        
        # Add cooperative-specific state
        if self.game_mode == "cooperative":
            base_dict.update({
                "shared_guesses_count": self.shared_guesses_count,
                "shared_information_level": self.shared_information_level,
                "shared_unlocked_tracks": self.shared_unlocked_tracks,
                "shared_guess_history": self.shared_guess_history,
                "team_score": self.team_score,
                "shared_volumes": self.shared_volumes
            })
            
        return base_dict


class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.rooms: Dict[str, GameRoom] = {}
        self.player_to_room: Dict[str, str] = {}
        
    def generate_room_code(self) -> str:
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
            
        if player_id in self.player_to_room:
            room_code = self.player_to_room[player_id]
            if room_code in self.rooms:
                room = self.rooms[room_code]
                room.remove_player(player_id)
                
                if len(room.players) == 0:
                    del self.rooms[room_code]
                else:
                    if room.host_id == player_id:
                        room.host_id = next(iter(room.players.keys()))
                        
            del self.player_to_room[player_id]
    
    async def send_personal_message(self, message: dict, player_id: str):
        if player_id in self.active_connections:
            await self.active_connections[player_id].send_json(message)
    
    async def broadcast_to_room(self, message: dict, room_code: str):
        if room_code in self.rooms:
            room = self.rooms[room_code]
            for player_id in room.players.keys():
                if player_id in self.active_connections:
                    try:
                        await self.active_connections[player_id].send_json(message)
                    except Exception as e:
                        print(f"Error broadcasting to {player_id}: {e}")
    
    async def create_room(self, player_id: str, username: str, songs: List[dict], game_mode: str = "competitive") -> str:
        room_code = self.generate_room_code()
        room = GameRoom(room_code, player_id, songs, game_mode)
        
        websocket = self.active_connections[player_id]
        player = Player(websocket, player_id, username)
        room.add_player(player)
        
        self.rooms[room_code] = room
        self.player_to_room[player_id] = room_code
        
        return room_code
    
    async def join_room(self, player_id: str, username: str, room_code: str) -> bool:
        if room_code not in self.rooms:
            return False
        
        room = self.rooms[room_code]
        
        if room.status != "waiting":
            return False
        
        # --- FIX: GHOST PLAYER CLEANUP ---
        # Remove any existing player with the same username (e.g. from a page refresh)
        players_to_remove = [pid for pid, p in room.players.items() if p.username == username]
        for pid in players_to_remove:
            print(f"DEBUG: Removing ghost player {username} ({pid}) from room {room_code}")
            # Call disconnect to clean up room and active_connections maps
            self.disconnect(pid)
        # ----------------------------------

        # Check if websocket connection exists
        if player_id not in self.active_connections:
            print(f"Error: Player {player_id} joining room but no websocket connection found")
            return False

        websocket = self.active_connections[player_id]
        player = Player(websocket, player_id, username)
        room.add_player(player)
        
        self.player_to_room[player_id] = room_code
        
        return True
    
    async def start_game(self, player_id: str) -> bool:
        if player_id not in self.player_to_room:
            return False
        
        room_code = self.player_to_room[player_id]
        room = self.rooms[room_code]
        
        if room.host_id != player_id:
            return False
        
        if len(room.players) < 2:
            return False
        
        room.status = "playing"
        room.song_start_time = datetime.utcnow()
        
        return True
    
    async def submit_guess(self, player_id: str, guess: str, time_taken: float):
        if player_id not in self.player_to_room:
            return None
        
        room_code = self.player_to_room[player_id]
        room = self.rooms[room_code]
        player = room.players[player_id]
        
        if player.solved or room.status == "finished":
            return None
        
        # Cooperative mode logic
        if room.game_mode == "cooperative":
            # Check if team has guesses left
            if room.shared_guesses_count >= Player.MAX_GUESSES:
                song_complete = room.is_song_complete()
                return (False, player.to_dict(), room.to_dict(), "no_guesses_left", song_complete)
            
            # Validate guess
            is_correct = room.validate_guess(guess)
            
            # Add to shared history with player's name
            room.shared_guess_history.append({
                "player_id": player_id,
                "username": player.username,
                "guess": guess,
                "correct": is_correct,
                "time": time_taken
            })
            
            # Increment shared guess counter
            room.shared_guesses_count += 1
            
            if is_correct:
                # Team wins! Mark this player as the one who solved it
                player.solved = True
                player.time_taken = time_taken
                
                # Calculate team score
                team_song_score = room.calculate_score(
                    room.shared_guesses_count,
                    time_taken,
                    room.shared_information_level
                )
                
                # Update all players with the team score
                for p in room.players.values():
                    p.solved = True
                    p.song_score = team_song_score
                    p.score += team_song_score
                
                song_complete = room.is_song_complete()
                return (True, player.to_dict(), room.to_dict(), "correct", song_complete)
            else:
                # Wrong guess - unlock next level for everyone
                if room.shared_guesses_count >= Player.MAX_GUESSES:
                    # Team failed
                    song_complete = room.is_song_complete()
                    return (False, player.to_dict(), room.to_dict(), "game_over", song_complete)
                else:
                    # Unlock next progression level for the team
                    if room.shared_information_level < 5:
                        room.shared_information_level += 1
                    
                    # Update shared unlocked tracks
                    track_progression = [
                        ["drums"],                           # Level 1
                        ["drums", "bass"],                   # Level 2
                        ["drums", "bass", "other"],          # Level 3
                        ["drums", "bass", "other", "vocals"], # Level 4
                        ["drums", "bass", "other", "vocals"]  # Level 5
                    ]
                    room.shared_unlocked_tracks = track_progression[min(room.shared_information_level - 1, 4)]
                    
                    # Update all players' information levels
                    for p in room.players.values():
                        p.information_level = room.shared_information_level
                        p.unlocked_tracks = room.shared_unlocked_tracks
                    
                    song_complete = room.is_song_complete()
                    return (False, player.to_dict(), room.to_dict(), "wrong", song_complete)
        
        # Competitive mode logic (original)
        if not player.can_guess():
            song_complete = room.is_song_complete()
            return (False, player.to_dict(), room.to_dict(), "no_guesses_left", song_complete)
        
        is_correct = room.validate_guess(guess)
        
        player.guess_history.append({
            "guess": guess,
            "correct": is_correct,
            "time": time_taken
        })
        
        player.guesses_count += 1
        
        if is_correct:
            player.solved = True
            player.time_taken = time_taken
            player.song_score = room.calculate_score(
                player.guesses_count,
                time_taken,
                player.information_level
            )
            player.score += player.song_score
            
            print(f"Player {player.username} scored {player.song_score} points this song, total: {player.score}")
            
            song_complete = room.is_song_complete()
            return (True, player.to_dict(), room.to_dict(), "correct", song_complete)
        else:
            if player.is_out_of_guesses():
                player.song_score = 0
                player.time_taken = time_taken
                song_complete = room.is_song_complete()
                return (False, player.to_dict(), room.to_dict(), "game_over", song_complete)
            else:
                player.unlock_next_track()
                song_complete = room.is_song_complete()
                return (False, player.to_dict(), room.to_dict(), "wrong", song_complete)
    
    async def mute_track(self, player_id: str, track: str, volume: float):
        if player_id not in self.player_to_room:
            return
        room_code = self.player_to_room[player_id]
        room = self.rooms[room_code]
        
        # In cooperative mode, update shared volumes
        if room.game_mode == "cooperative":
            room.shared_volumes[track] = volume
        
        # Broadcast to all players in the room
        await self.broadcast_to_room({
            "type": "TRACK_MUTED",
            "payload": {
                "player_id": player_id,
                "track": track,
                "volume": volume,
                "game_mode": room.game_mode
            }
        }, room_code)
    
    def get_room(self, room_code: str) -> GameRoom:
        return self.rooms.get(room_code)
    
    def get_player_room(self, player_id: str) -> GameRoom:
        if player_id in self.player_to_room:
            room_code = self.player_to_room[player_id]
            return self.rooms.get(room_code)
        return None

manager = ConnectionManager()