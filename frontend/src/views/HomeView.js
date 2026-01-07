import { ref, onMounted, computed } from 'vue'
import StemPlayer from '../components/StemPlayer.vue'
import GameControls from '../components/GameControls.vue'
import { useAuthStore } from '../stores/auth'

export default {
  components: {
    StemPlayer,
    GameControls
  },
  setup() {
    const auth = useAuthStore()
    const dailySong = ref(null)
    const error = ref(null)
    const isLoading = ref(true)
    const alreadyPlayed = ref(false)
    const playedStats = ref(null)
    const startTime = ref(null)
    const guessHistoryCount = ref(0)

    const currentDate = computed(() => {
      return new Date().toLocaleDateString('en-US', {
        month: 'long',
        day: 'numeric',
        year: 'numeric'
      })
    })

    const handleStartTimer = () => {
      if (!startTime.value) {
        startTime.value = Date.now()
      }
    }

    const fetchSong = async () => {
      try {
        isLoading.value = true
        const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000'
        
        const headers = {}
        if (auth.token) {
          headers['Authorization'] = `Bearer ${auth.token}`
        }
        
        const response = await fetch(`${apiUrl}/daily-song`, { headers })

        if (!response.ok) throw new Error('Failed to connect to backend')

        const data = await response.json()
        
        if (data.already_played) {
          alreadyPlayed.value = true
          playedStats.value = data
        } else {
          dailySong.value = data
        }
      } catch (err) {
        console.error(err)
        error.value = 'Could not load the daily song. Ensure the backend is running.'
      } finally {
        isLoading.value = false
      }
    }

    const onGameOver = (isWin) => {
      console.log(`Game Over! User ${isWin ? 'Won' : 'Lost'}`)
    }

    onMounted(() => {
      fetchSong()
    })

    return {
      auth,
      dailySong,
      error,
      isLoading,
      alreadyPlayed,
      playedStats,
      startTime,
      guessHistoryCount,
      currentDate,
      handleStartTimer,
      fetchSong,
      onGameOver
    }
  }
}
