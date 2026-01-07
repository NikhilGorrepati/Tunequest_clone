import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useAuthStore } from '../stores/auth'
import multiplayerService from '../services/multiplayerService'
import MultiplayerRoom from '../components/MultiplayerRoom.vue'

export default {
  components: {
    MultiplayerRoom
  },
  setup() {
    const auth = useAuthStore()
    const username = computed(() => auth.user?.username || '')
    const playerId = ref(`p_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`)
    const roomCode = ref('')
    const currentRoom = ref(null)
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

    // Handle the end of the game round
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
        multiplayerService.createRoom(username.value, 'competitive')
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
      multiplayerService.on('ROOM_UPDATE', handleRoomUpdate)
      multiplayerService.on('PLAYER_JOINED', handlePlayerJoined)
      multiplayerService.on('UPDATE_STATE', handleStateUpdate)
      multiplayerService.on('ERROR', handleError)
      multiplayerService.on('ROUND_FINISHED', handleRoundFinished)
    })

    onUnmounted(() => {
      multiplayerService.off('ROOM_CREATED', handleRoomUpdate)
      multiplayerService.off('ROOM_UPDATE', handleRoomUpdate)
      multiplayerService.off('PLAYER_JOINED', handlePlayerJoined)
      multiplayerService.off('UPDATE_STATE', handleStateUpdate)
      multiplayerService.off('ERROR', handleError)
      multiplayerService.off('ROUND_FINISHED', handleRoundFinished)
    })

    return {
      auth,
      username,
      playerId,
      roomCode,
      currentRoom,
      loading,
      error,
      handleCreateRoom,
      handleJoinRoom,
      handleLeaveRoom
    }
  }
}