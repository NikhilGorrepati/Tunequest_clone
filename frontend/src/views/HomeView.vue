<script setup>
import { ref, onMounted } from 'vue'
import StemPlayer from '../components/StemPlayer.vue'
import GameControls from '../components/GameControls.vue'

// --- State ---
const dailySong = ref(null)
const error = ref(null)
const isLoading = ref(true)

// Timer State: Stores the timestamp (ms) when the user first clicks play
const startTime = ref(null)
const guessHistoryCount = ref(0)

// --- Methods ---

// Triggered by StemPlayer the first time a user clicks "Play"
const handleStartTimer = () => {
  if (!startTime.value) {
    startTime.value = Date.now()
    console.log('⏱️ Timer started at:', new Date(startTime.value).toLocaleTimeString())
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
  <main>
    <!-- Error State -->
    <div v-if="error" class="error-container">
      <div class="error">{{ error }}</div>
      <button @click="fetchSong" class="retry-btn">Retry Connection</button>
    </div>

    <!-- Loading State -->
    <div v-else-if="isLoading" class="loading">
      <div class="spinner"></div>
      <p>Loading Daily Challenge...</p>
    </div>

    <!-- Game State -->
    <div v-else-if="dailySong" class="game-container">
      <!-- ADD classes here: card card-pad -->
      <section class="card card-pad">
        <StemPlayer
          :song="dailySong"
          :currentGuessCount="guessHistoryCount"
          @started="handleStartTimer"
        />
      </section>

      <!-- ADD classes here: card card-pad -->
      <section class="card card-pad">
        <GameControls
          :correctSongId="dailySong._id || dailySong.id"
          :correctTitle="dailySong.title"
          :startTime="startTime"
          @guess-made="(count) => (guessHistoryCount = count)"
          @game-over="onGameOver"
        />
      </section>
    </div>
  </main>
</template>

<style scoped>
/* Existing class names kept, just upgraded to space theme */

main {
  width: 100%;
  min-height: 80vh;
  display: grid;
  place-items: center;
  padding: 18px 0 40px 0;
}

.game-container {
  width: 100%;
  max-width: 980px;
  display: grid;
  gap: 18px;
}

/* Turns into 2-column on desktop */
@media (min-width: 920px) {
  .game-container {
    grid-template-columns: 1.15fr 0.85fr;
    align-items: start;
  }
}

.error-container {
  width: min(720px, 92vw);
  text-align: center;
  border: 1px solid rgba(251, 113, 133, 0.35);
  background: rgba(255, 255, 255, 0.05);
  border-radius: var(--r-lg);
  box-shadow: var(--shadow-soft);
  padding: 18px;
}

.error {
  color: var(--danger);
  font-weight: 900;
  margin-bottom: 14px;
}

.retry-btn {
  padding: 10px 14px;
  border-radius: var(--r-md);
  border: 1px solid var(--border);
  background: rgba(255, 255, 255, 0.04);
  color: var(--text);
  cursor: pointer;
  font-weight: 800;
  transition: transform 0.06s ease, border-color 0.15s ease, filter 0.15s ease;
}

.retry-btn:hover {
  border-color: rgba(255, 255, 255, 0.22);
  filter: brightness(1.06);
}

.retry-btn:active {
  transform: translateY(1px);
}

.loading {
  width: min(520px, 92vw);
  text-align: center;
  border: 1px solid var(--border);
  background: rgba(255, 255, 255, 0.05);
  border-radius: var(--r-lg);
  box-shadow: var(--shadow-soft);
  padding: 22px;
}

.loading p {
  margin: 10px 0 0 0;
  color: var(--muted);
  font-weight: 700;
}

/* keep spinner name but theme it */
.spinner {
  border: 4px solid rgba(255, 255, 255, 0.12);
  width: 46px;
  height: 46px;
  border-radius: 50%;
  border-left-color: rgba(34, 211, 238, 0.9);
  animation: spin 0.9s linear infinite;
  margin: 0 auto;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
</style>
