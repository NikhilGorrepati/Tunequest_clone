<template>
  <main class="page container lobby-centered">
    <!-- LOBBY STATE: No active room -->
    <section v-if="!currentRoom" class="mp-lobby">
      <header class="mp-hero">
        <h1 class="mp-title">Multiplayer</h1>
        <p class="mp-subtitle">
          Challenge friends in <b>Competitive</b> race or <b>Cooperative</b> band mode.
        </p>
      </header>

      <div class="grid grid-2 mt-8">
        <!-- Create Room Card -->
        <div class="card card-pad">
          <div class="mp-card-head">
            <h2 class="card-title">Create Room</h2>
            <p class="card-subtitle">Start a new 5-song set and invite others</p>
          </div>

          <div class="form-group mt-6">
            <label class="badge mb-2">Game Mode</label>
            <select v-model="gameMode" class="input mb-4 mp-select">
              <option value="competitive"> Competitive Race</option>
              <option value="cooperative">Cooperative Band</option>
            </select>

            <button 
              class="btn btn-primary w-full" 
              @click="handleCreateRoom" 
              :disabled="loading || !username"
            >
              <span v-if="loading" class="spinner mr-2"></span>
              {{ loading ? 'Creating...' : 'Create Room' }}
            </button>
          </div>
        </div>

        <!-- Join Room Card -->
        <div class="card card-pad">
          <div class="mp-card-head">
            <h2 class="card-title">Join Room</h2>
            <p class="card-subtitle">Enter a code to join your friends</p>
          </div>

          <div class="form-group mt-6">
            <label class="badge mb-2">Room Code</label>
            <input 
              v-model="roomCode" 
              class="input mb-4 text-center text-xl uppercase tracking-widest" 
              placeholder="ABCD" 
              maxlength="4"
              @keyup.enter="handleJoinRoom"
            />

            <button 
              class="btn btn-ghost w-full" 
              @click="handleJoinRoom" 
              :disabled="loading || roomCode.length < 4 || !username"
            >
              <span v-if="loading" class="spinner mr-2"></span>
              {{ loading ? 'Joining...' : 'Join Room' }}
            </button>
          </div>
        </div>
      </div>

      <!-- Error Alerts -->
      <Transition name="fade">
        <div v-if="error" class="alert mt-6 border-danger text-danger text-center">
          {{ error }}
        </div>
      </Transition>
    </section>

    <!-- ROOM STATE: User is in a room -->
    <MultiplayerRoom 
      v-else 
      :room="currentRoom" 
      :playerId="playerId" 
      :username="username"
      @leave="handleLeaveRoom" 
    />
  </main>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useAuthStore } from '../stores/auth'
import multiplayerService from '../services/multiplayerService'
import MultiplayerRoom from '../components/MultiplayerRoom.vue'

const auth = useAuthStore()
const username = computed(() => auth.user?.username || '')
const playerId = ref(`p_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`)
const roomCode = ref('')
const currentRoom = ref(null)
const gameMode = ref('competitive')
const loading = ref(false)
const error = ref('')

const handleRoomUpdate = (payload) => {
  currentRoom.value = payload
  loading.value = false
}

const handlePlayerJoined = (payload) => {
  currentRoom.value = payload.room
  loading.value = false
}

const handleStateUpdate = (payload) => {
  currentRoom.value = payload
}

//  NEW: Handle the end of the game round
const handleRoundFinished = (payload) => {
  if (currentRoom.value) {
    // We create a fresh object to ensure Vue detects the change
    currentRoom.value = {
      ...currentRoom.value,
      status: 'finished',
      results: payload.leaderboard // Save the final rankings for the UI
    }
  }
  loading.value = false
}

const handleError = (payload) => {
  error.value = payload.message || 'An unexpected error occurred'
  loading.value = false
}

const handleCreateRoom = async () => {
  if (!username.value) return
  error.value = ''
  loading.value = true
  try {
    await multiplayerService.connect(playerId.value)
    multiplayerService.createRoom(username.value, gameMode.value)
  } catch (err) {
    error.value = 'Failed to connect to game server'
    loading.value = false
  }
}

const handleJoinRoom = async () => {
  if (!roomCode.value || !username.value) return
  error.value = ''
  loading.value = true
  try {
    await multiplayerService.connect(playerId.value)
    multiplayerService.joinRoom(roomCode.value, username.value)
  } catch (err) {
    error.value = 'Room connection failed'
    loading.value = false
  }
}

const handleLeaveRoom = () => {
  multiplayerService.leaveRoom()
  multiplayerService.disconnect()
  currentRoom.value = null
  roomCode.value = ''
}

onMounted(() => {
  multiplayerService.on('ROOM_CREATED', handleRoomUpdate)
  multiplayerService.on('PLAYER_JOINED', handlePlayerJoined)
  multiplayerService.on('UPDATE_STATE', handleStateUpdate)
  multiplayerService.on('ERROR', handleError)
  // ✅ LISTEN for the round finish
  multiplayerService.on('ROUND_FINISHED', handleRoundFinished)
})

onUnmounted(() => {
  multiplayerService.off('ROOM_CREATED', handleRoomUpdate)
  multiplayerService.off('PLAYER_JOINED', handlePlayerJoined)
  multiplayerService.off('UPDATE_STATE', handleStateUpdate)
  multiplayerService.off('ERROR', handleError)
  // ✅ CLEAN UP the listener
  multiplayerService.off('ROUND_FINISHED', handleRoundFinished)
})
</script>


<style scoped>
/* Styles remain unchanged as they were already correct for the theme */
.mp-hero { text-align: center; margin-bottom: 2rem; }
.mp-title { font-size: 3rem; font-weight: 950; margin: 0; }
.mp-subtitle { color: var(--muted); font-size: 1.1rem; }
.mp-select {
  cursor: pointer;
  appearance: none;
  background-image: url("data:image/svg+xml;charset=UTF-8,%3csvg xmlns='http://www.w3.org/2000/svg' viewbox='0 0 24 24' fill='none' stroke='white' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3e%3cpolyline points='6 9 12 15 18 9'%3e%3c/polyline%3e%3c/svg%3e");
  background-repeat: no-repeat;
  background-position: right 1rem center;
  background-size: 1em;
}
.w-full { width: 100%; }
.mt-6 { margin-top: 1.5rem; }
.mt-8 { margin-top: 2rem; }
.mb-2 { margin-bottom: 0.5rem; }
.mb-4 { margin-bottom: 1rem; }
.mr-2 { margin-right: 0.5rem; }
.text-xl { font-size: 1.5rem; }
.fade-enter-active, .fade-leave-active { transition: opacity 0.3s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
@media (max-width: 768px) {
  .page.container { justify-content: flex-start; padding: 20px 16px; }
}
.page.container {
  min-height: calc(100vh - 80px);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px 20px;
}
.multiplayer-room { width: 100%; }
.lobby-centered {
  min-height: calc(100vh - 120px);
  display: flex;
  align-items: center;
  justify-content: center;
}
.mp-lobby { width: 100%; max-width: 1000px; }
.mp-hero { text-align: center; margin-bottom: 2rem; }
.mp-title { font-size: 3.5rem; font-weight: 950; margin: 0; }
.mp-subtitle { color: var(--muted); font-size: 1.2rem; }
.mp-select { cursor: pointer; }
.w-full { width: 100%; }
.mt-6 { margin-top: 1.5rem; }
.mt-8 { margin-top: 2rem; }
.text-xl { font-size: 1.5rem; }
.fade-enter-active, .fade-leave-active { transition: opacity 0.3s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
</style>