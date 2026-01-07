<script setup>
import { ref, onMounted, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import StemPlayer from '../components/StemPlayer.vue'
import GameControls from '../components/GameControls.vue'
import { useAuthStore } from '../stores/auth'



const route = useRoute()

const archiveDate = computed(() => {
  const d = route.params.date
  return typeof d === 'string' && d.length ? d : null
})

// --- State ---
const auth = useAuthStore()
const dailySong = ref(null)
const error = ref(null)
const isLoading = ref(true)
const alreadyPlayed = ref(false)
const playedStats = ref(null)

// Timer State
const startTime = ref(null)
const guessHistoryCount = ref(0)

// Helper for formatted date in header
const currentDate = computed(() => {
  return new Date().toLocaleDateString('en-US', {
    month: 'long',
    day: 'numeric',
    year: 'numeric',
  })
})


// --- Methods ---




const handleStartTimer = () => {
  if (!startTime.value) {
    startTime.value = Date.now()
  }
}

const resetGameState = () => {
  dailySong.value = null
  error.value = null
  alreadyPlayed.value = false
  playedStats.value = null
  startTime.value = null
  guessHistoryCount.value = 0
}

const fetchSong = async () => {
  try {
    isLoading.value = true
    resetGameState()

    const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000'
    const headers = {}
    if (auth.token) {
      headers['Authorization'] = `Bearer ${auth.token}`
    }


    const endpoint = archiveDate.value
      ? `${apiUrl}/daily-song/${archiveDate.value}`
      : `${apiUrl}/daily-song`

    console.log('Fetching:', endpoint)

    const response = await fetch(endpoint, { headers })
    if (!response.ok) throw new Error('Failed to fetch song')

    const data = await response.json()

    if (!archiveDate.value && data.already_played) {
      alreadyPlayed.value = true
      playedStats.value = data
    } else {
      dailySong.value = data
    }
  } catch (err) {
    console.error(err)
    error.value = 'Could not load the song'
  } finally {
    isLoading.value = false
  }
}


const onGameOver = (isWin) => {
  console.log(`🎯 Game Over! User ${isWin ? 'Won' : 'Lost'}`)
}

const todayKey = computed(() => {
  const d = new Date()
  const yyyy = d.getFullYear()
  const mm = String(d.getMonth() + 1).padStart(2, '0')
  const dd = String(d.getDate()).padStart(2, '0')
  return `${yyyy}-${mm}-${dd}`
})



watch(
  () => route.params.date,
  () => {
    fetchSong()
  },
)

onMounted(() => {
  fetchSong()
})
</script>

<template>
  <main class="game-page">
    <!-- Loading State -->
    <div v-if="isLoading" class="state-container">
      <div class="spinner"></div>
      <p>Locating Daily Challenge...</p>
    </div>

    <!-- Error State -->
    <div v-else-if="error" class="state-container error-border">
      <div class="error-text">{{ error }}</div>
      <button @click="fetchSong" class="btn btn-ghost mt-4">Retry Connection</button>
    </div>

    <!-- Already Played Today State -->
    <div v-else-if="alreadyPlayed" class="content-wrapper">
      <div class="already-played-card">
        <h2 class="already-played-title">You've Already Played Today!</h2>
        <p class="already-played-subtitle">Come back tomorrow for a new challenge</p>

        <div class="stats-summary">
          <div class="stat-item">
            <div class="stat-label">Song</div>
            <div class="stat-value">
              {{ playedStats.song_title }} - {{ playedStats.song_artist }}
            </div>
          </div>
          <div class="stat-item">
            <div class="stat-label">Result</div>
            <div class="stat-value">{{ playedStats.solved ? 'Solved' : 'Unsolved' }}</div>
          </div>
          <div class="stat-item">
            <div class="stat-label">Score</div>
            <div class="stat-value">{{ playedStats.score }}</div>
          </div>
          <div class="stat-item">
            <div class="stat-label">Guesses</div>
            <div class="stat-value">{{ playedStats.guesses }}/6</div>
          </div>
        </div>

        <p class="footer-text">New song available every day at midnight</p>
      </div>
    </div>

    <!-- Main Game UI -->
    <div v-else-if="dailySong" class="content-wrapper">
      <!-- Header Section -->
      <header class="game-header">
        <div class="challenge-badge">
          <span v-if="archiveDate">Archive • {{ archiveDate }}</span>
          <span v-else>Daily Challenge • {{ currentDate }}</span>
        </div>

        <h1 class="main-title">Guess the Song in 6 Tries</h1>
        <p class="subtitle">Listen to the audio stems and make your guess</p>
      </header>

      <!-- Audio Player Section -->
      <section class="player-section">
        <StemPlayer
          :song="dailySong"
          :currentGuessCount="guessHistoryCount"
          @started="handleStartTimer"
        />
      </section>

      <!-- Attempts and Search Section -->
      <section class="controls-section">
        <GameControls
          :correctSongId="dailySong._id || dailySong.id"
          :correctTitle="dailySong.title"
          :correctArtist="dailySong.artist"
          :lyrics="dailySong.lyrics_segment"
          :startTime="startTime"
          :challengeDate="archiveDate || todayKey"
          :mode="archiveDate ? 'archive' : 'daily'"
          @guess-made="(count) => (guessHistoryCount = count)"
          @game-over="onGameOver"
        />
      </section>

      <footer class="game-footer">
        <p>New song available every day at midnight</p>
      </footer>
    </div>
  </main>
</template>

<style scoped>
.game-page {
  width: 100%;
  min-height: calc(100vh - 80px); /* Adjust for header height */
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 40px 20px;
}

.content-wrapper {
  width: 100%;
  max-width: 680px; /* Thinner vertical layout like the image */
  display: flex;
  flex-direction: column;
  gap: 30px;
}

/* Header Styling */
.game-header {
  text-align: center;
  margin-bottom: 10px;
}

.challenge-badge {
  display: inline-block;
  background: rgba(124, 108, 255, 0.15);
  color: var(--accent);
  padding: 6px 16px;
  border-radius: 20px;
  font-size: 0.85rem;
  font-weight: 800;
  border: 1px solid rgba(56, 189, 248, 0.2);
  margin-bottom: 16px;
  letter-spacing: 0.5px;
}

.main-title {
  font-size: 2.8rem;
  font-weight: 950;
  margin: 0 0 10px 0;
  line-height: 1.1;
  letter-spacing: -1px;
}

.subtitle {
  color: var(--muted);
  font-size: 1.1rem;
  font-weight: 500;
}

/* Section Transitions */
.player-section,
.controls-section {
  width: 100%;
  animation: slideUp 0.6s cubic-bezier(0.16, 1, 0.3, 1);
}

.game-footer {
  text-align: center;
  padding: 20px 0;
  color: var(--muted);
  font-size: 0.85rem;
  opacity: 0.6;
}

/* Already Played State */
.already-played-card {
  text-align: center;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid var(--border);
  border-radius: var(--r-lg);
  padding: 60px 40px;
  animation: fadeIn 0.5s ease-out;
}

.icon-large {
  font-size: 5rem;
  margin-bottom: 20px;
}

.already-played-title {
  font-size: 2.2rem;
  font-weight: 950;
  margin: 0 0 10px 0;
  color: var(--accent);
}

.already-played-subtitle {
  font-size: 1.1rem;
  color: var(--muted);
  margin: 0 0 40px 0;
}

.stats-summary {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 20px;
  margin-bottom: 40px;
  max-width: 500px;
  margin-left: auto;
  margin-right: auto;
}

.stat-item {
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 20px;
}

.stat-label {
  font-size: 0.75rem;
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 1px;
  font-weight: 700;
  margin-bottom: 8px;
}

.stat-value {
  font-size: 1.3rem;
  font-weight: 800;
  color: var(--text);
}

.footer-text {
  color: var(--muted);
  font-size: 0.9rem;
  opacity: 0.7;
  margin: 0;
}

/* Loading/Error State Styling */
.state-container {
  text-align: center;
  align-self: center;
  padding: 40px;
  background: var(--surface);
  border-radius: var(--r-lg);
  border: 1px solid var(--border);
  backdrop-filter: blur(10px);
}

.error-border {
  border-color: var(--danger);
}

.error-text {
  color: var(--danger);
  font-weight: 700;
}

.spinner {
  border: 4px solid rgba(255, 255, 255, 0.1);
  width: 50px;
  height: 50px;
  border-radius: 50%;
  border-left-color: var(--accent);
  animation: spin 1s linear infinite;
  margin: 0 auto 15px;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@keyframes slideUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* Mobile Responsiveness */
@media (max-width: 768px) {
  .game-page {
    padding: 20px 15px;
  }

  .content-wrapper {
    max-width: 100%;
    gap: 20px;
  }

  .main-title {
    font-size: 2.2rem;
  }

  .subtitle {
    font-size: 1rem;
  }

  .already-played-card {
    padding: 40px 24px;
  }

  .already-played-title {
    font-size: 1.8rem;
  }

  .stats-summary {
    grid-template-columns: 1fr;
    gap: 16px;
  }
}

@media (max-width: 520px) {
  .main-title {
    font-size: 1.8rem;
  }

  .challenge-badge {
    font-size: 0.75rem;
    padding: 5px 12px;
  }

  .already-played-card {
    padding: 30px 20px;
  }

  .already-played-title {
    font-size: 1.5rem;
  }

  .stat-label {
    font-size: 0.75rem;
  }

  .stat-value {
    font-size: 0.95rem;
  }
}
</style>
