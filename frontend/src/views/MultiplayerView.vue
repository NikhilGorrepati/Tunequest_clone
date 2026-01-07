<template>
  <div class="multiplayer-view">
    <!-- Lobby Screen -->
    <div v-if="!currentRoom" class="lobby-container">
      <h1>🎮 Multiplayer</h1>
      <p class="subtitle">Choose your game mode and challenge your friends!</p>

      <div class="lobby-options">
        <!-- Create Room Section -->
        <div class="option-card">
          <h2>🎯 Create Room</h2>
          <p>Start a new game and invite friends</p>

          <div class="form-group">
            <label>Your Username:</label>
            <input
              v-model="username"
              type="text"
              placeholder="Enter username"
              maxlength="20"
              @keyup.enter="handleCreateRoom"
            />
          </div>

          <div class="form-group">
            <label>Game Mode:</label>
            <select v-model="gameMode" class="mode-selector">
              <option value="competitive">⚔️ Competitive - Race to guess first!</option>
              <option value="cooperative">🤝 Cooperative - Work together as "The Band"</option>
            </select>
          </div>

          <button
            class="btn btn-primary"
            @click="handleCreateRoom"
            :disabled="!username || connecting"
          >
            {{ connecting ? 'Creating...' : 'Create Room' }}
          </button>
        </div>

        <!-- Join Room Section -->
        <div class="option-card">
          <h2>🚪 Join Room</h2>
          <p>Enter a room code to join an existing game</p>

          <div class="form-group">
            <label>Your Username:</label>
            <input
              v-model="username"
              type="text"
              placeholder="Enter username"
              maxlength="20"
              @keyup.enter="handleJoinRoom"
            />
          </div>

          <div class="form-group">
            <label>Room Code:</label>
            <input
              v-model="roomCode"
              type="text"
              placeholder="Enter 4-letter code"
              maxlength="4"
              style="text-transform: uppercase"
              @input="roomCode = roomCode.toUpperCase()"
              @keyup.enter="handleJoinRoom"
            />
          </div>

          <button
            class="btn btn-secondary"
            @click="handleJoinRoom"
            :disabled="!username || !roomCode || roomCode.length !== 4 || connecting"
          >
            {{ connecting ? 'Joining...' : 'Join Room' }}
          </button>
        </div>
      </div>

      <!-- Error Display -->
      <div v-if="error" class="error-message">⚠️ {{ error }}</div>
    </div>

    <!-- Room Screen -->
    <MultiplayerRoom
      v-else
      :room="currentRoom"
      :player-id="playerId"
      :username="username"
      @leave="handleLeaveRoom"
    />
  </div>
</template>

<script>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import multiplayerService from '../services/multiplayerService'
import MultiplayerRoom from '../components/MultiplayerRoom.vue'
import { useAuthStore } from '../stores/auth'

export default {
  name: 'MultiplayerView',
  components: {
    MultiplayerRoom,
  },
  setup() {
    const router = useRouter()
    const authStore = useAuthStore()

    const username = ref(authStore.user?.username || '')
    const roomCode = ref('')
    const selectedSongId = ref('')
    const songs = ref([])
    const currentRoom = ref(null)
    const playerId = ref(null)
    const connecting = ref(false)
    const error = ref('')
    const gameMode = ref('competitive') // Default to competitive mode

    // Generate unique player ID
    const generatePlayerId = () => {
      return `player_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`
    }

    // Fetch available songs
    const fetchSongs = async () => {
      try {
        const response = await fetch('http://localhost:8000/songs/titles')
        if (response.ok) {
          const songTitles = await response.json()
          // Transform song titles response to include IDs
          songs.value = songTitles.map((song) => ({
            _id: song.id || song._id,
            title: song.title,
            artist: song.artist || 'Unknown Artist',
          }))
          if (songs.value.length > 0) {
            selectedSongId.value = songs.value[0]._id
          }
        }
      } catch (err) {
        console.error('Failed to fetch songs:', err)
      }
    }

    // Create a new room
    const handleCreateRoom = async () => {
      if (!username.value) return

      try {
        connecting.value = true
        error.value = ''
        playerId.value = generatePlayerId()

        // Connect to WebSocket
        await multiplayerService.connect(playerId.value)

        // Create room (backend will select 5 random songs)
        multiplayerService.createRoom(username.value, gameMode.value)
      } catch (err) {
        console.error('Failed to create room:', err)
        error.value = 'Failed to create room. Please try again.'
        connecting.value = false
      }
    }

    // Join an existing room
    const handleJoinRoom = async () => {
      if (!username.value || !roomCode.value || roomCode.value.length !== 4) return

      try {
        connecting.value = true
        error.value = ''
        playerId.value = generatePlayerId()

        // Connect to WebSocket
        await multiplayerService.connect(playerId.value)

        // Join room
        multiplayerService.joinRoom(roomCode.value, username.value)
      } catch (err) {
        console.error('Failed to join room:', err)
        error.value = 'Failed to join room. Please try again.'
        connecting.value = false
      }
    }

    // Leave room
    const handleLeaveRoom = () => {
      multiplayerService.leaveRoom()
      multiplayerService.disconnect()
      currentRoom.value = null
      playerId.value = null
      roomCode.value = ''
      connecting.value = false
    }

    // WebSocket event handlers
    const handleRoomCreated = (payload) => {
      console.log('Room created:', payload)
      currentRoom.value = payload
      connecting.value = false
    }

    const handlePlayerJoined = (payload) => {
      console.log('Player joined event received:', payload)
      console.log('Room data:', payload.room)
      console.log('Setting currentRoom to:', payload.room)
      currentRoom.value = payload.room
      connecting.value = false
      console.log('currentRoom is now:', currentRoom.value)
    }

    const handleError = (payload) => {
      console.error('Error:', payload)
      error.value = payload.message || 'An error occurred'
      connecting.value = false
    }

    const handleGameStarted = (payload) => {
      console.log('Game started in view:', payload)
      if (currentRoom.value) {
        currentRoom.value.status = 'playing'
      }
    }

    const handlePlayerLeft = (payload) => {
      console.log('Player left:', payload)
      if (payload.room && currentRoom.value) {
        currentRoom.value = payload.room
      }
    }

    const handleUpdateState = (payload) => {
      console.log('State update:', payload)
      if (currentRoom.value) {
        currentRoom.value = payload
      }
    }

    const handlePlayerProgress = (payload) => {
      console.log('Player progress in view:', payload)
      console.log('Score received:', payload.score, 'Song score:', payload.song_score)
      if (currentRoom.value) {
        // Update the specific player's data in the room
        const playerIndex = currentRoom.value.players.findIndex(
          (p) => p.player_id === payload.player_id,
        )
        if (playerIndex !== -1) {
          // Use array splice to ensure Vue reactivity
          const updatedPlayer = {
            ...currentRoom.value.players[playerIndex],
            guesses_count: payload.guesses_count,
            information_level: payload.information_level,
            unlocked_tracks: payload.unlocked_tracks,
            solved: payload.is_correct,
            score: payload.score,
            song_score: payload.song_score,
            time_taken: payload.time_taken,
          }
          console.log('Updating player with score:', updatedPlayer.score)
          currentRoom.value.players.splice(playerIndex, 1, updatedPlayer)
        }
        
        // Update room state (important for cooperative mode shared state)
        if (payload.room) {
          currentRoom.value = {
            ...currentRoom.value,
            ...payload.room,
            players: payload.room.players // Ensure players array is fully updated
          }
        }
      }
    }

    // Setup WebSocket listeners
    onMounted(() => {
      fetchSongs()

      // Register event listeners
      multiplayerService.on('ROOM_CREATED', handleRoomCreated)
      multiplayerService.on('PLAYER_JOINED', handlePlayerJoined)
      multiplayerService.on('GAME_STARTED', handleGameStarted)
      multiplayerService.on('PLAYER_PROGRESS', handlePlayerProgress)
      multiplayerService.on('PLAYER_PROGRESS', handlePlayerProgress)
      multiplayerService.on('PLAYER_LEFT', handlePlayerLeft)
      multiplayerService.on('UPDATE_STATE', handleUpdateState)
      multiplayerService.on('ERROR', handleError)
    })

    // Cleanup on unmount
    onUnmounted(() => {
      if (currentRoom.value) {
        multiplayerService.leaveRoom()
      }
      multiplayerService.disconnect()
    })

    return {
      username,
      roomCode,
      selectedSongId,
      songs,
      currentRoom,
      playerId,
      connecting,
      error,
      gameMode,
      handleCreateRoom,
      handleJoinRoom,
      handleLeaveRoom,
    }
  },
}
</script>

<style scoped>
.multiplayer-view {
  max-width: 1200px;
  margin: 0 auto;
  padding: 2rem;
}

.lobby-container {
  text-align: center;
}

.lobby-container h1 {
  font-size: 2.5rem;
  margin-bottom: 0.5rem;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  font-weight: 700;
}

.subtitle {
  font-size: 1.1rem;
  color: #666;
  margin-bottom: 3rem;
}

.lobby-options {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(350px, 1fr));
  gap: 2rem;
  margin-bottom: 2rem;
}

.option-card {
  background: white;
  border-radius: 12px;
  padding: 2rem;
  box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
  transition:
    transform 0.3s,
    box-shadow 0.3s;
}

.option-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 6px 12px rgba(0, 0, 0, 0.15);
}

.option-card h2 {
  font-size: 1.5rem;
  margin-bottom: 0.5rem;
  color: #1a1a2e;
}

.option-card p {
  color: #666;
  margin-bottom: 1.5rem;
}

.form-group {
  margin-bottom: 1.5rem;
  text-align: left;
}

.form-group label {
  display: block;
  font-weight: 600;
  margin-bottom: 0.5rem;
  color: #333;
}

.form-group input,
.form-group select {
  width: 100%;
  padding: 0.75rem;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  font-size: 1rem;
  transition: border-color 0.3s;
}

.form-group input:focus,
.form-group select:focus {
  outline: none;
  border-color: #6c63ff;
}

.mode-selector {
  background: white;
  cursor: pointer;
  font-weight: 500;
}

.btn {
  width: 100%;
  padding: 0.75rem 1.5rem;
  font-size: 1rem;
  font-weight: 600;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
}

.btn-primary {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.btn-primary:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
}

.btn-secondary {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  color: white;
}

.btn-secondary:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(245, 87, 108, 0.4);
}

.btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.error-message {
  background: #ffe0e0;
  color: #d32f2f;
  padding: 1rem;
  border-radius: 8px;
  margin-top: 1rem;
  border-left: 4px solid #d32f2f;
}

@media (max-width: 768px) {
  .lobby-options {
    grid-template-columns: 1fr;
  }

  .multiplayer-view {
    padding: 1rem;
  }

  .lobby-container h1 {
    font-size: 2rem;
  }
}
</style>
