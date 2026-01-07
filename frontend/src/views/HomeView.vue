<script setup>
import { ref, onMounted, computed } from 'vue'
import StemPlayer from '../components/StemPlayer.vue'
import GameControls from '../components/GameControls.vue'

// --- State ---
const dailySong = ref(null)
const error = ref(null)
const isLoading = ref(true)

// Timer State
const startTime = ref(null)
const guessHistoryCount = ref(0)

// Helper for formatted date in header
const currentDate = computed(() => {
  return new Date().toLocaleDateString('en-US', {
    month: 'long',
    day: 'numeric',
    year: 'numeric'
  })
})

// --- Methods ---
const handleStartTimer = () => {
  if (!startTime.value) {
    startTime.value = Date.now()
  }
}

const fetchSong = async () => {
  try {
    isLoading.value = true
    const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000'
    const response = await fetch(`${apiUrl}/daily-song`)

    if (!response.ok) throw new Error('Failed to connect to backend')

    dailySong.value = await response.json()
  } catch (err) {
    console.error(err)
    error.value = 'Could not load the daily song. Ensure the backend is running.'
  } finally {
    isLoading.value = false
  }
}

const onGameOver = (isWin) => {
  console.log(`🎯 Game Over! User ${isWin ? 'Won' : 'Lost'}`)
}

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

    <!-- Main Game UI -->
    <div v-else-if="dailySong" class="content-wrapper">
      <!-- Header Section -->
      <header class="game-header">
        <div class="challenge-badge">
          Daily Challenge #42 • {{ currentDate }}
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
.player-section, .controls-section {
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

@keyframes spin { to { transform: rotate(360deg); } }

@keyframes slideUp {
  from { opacity: 0; transform: translateY(20px); }
  to { opacity: 1; transform: translateY(0); }
}

/* Mobile Responsiveness */
@media (max-width: 520px) {
  .main-title {
    font-size: 2rem;
  }
  .game-page {
    padding: 20px 15px;
  }
}
</style>