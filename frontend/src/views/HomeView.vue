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
      <!-- 
        1. THE AUDIO PLAYER 
        Added @started listener: catches the first 'Play' click to begin the timer 
      -->
      <StemPlayer
        :song="dailySong"
        :currentGuessCount="guessHistoryCount"
        @started="handleStartTimer"
      />

      <!-- 
        2. THE GAME CONTROLS 
        Added :startTime prop: allows controls to calculate 'Time Taken' on submission 
      -->
      <GameControls
        :correctSongId="dailySong._id || dailySong.id"
        :correctTitle="dailySong.title"
        :startTime="startTime"
        @guess-made="(count) => (guessHistoryCount = count)"
        @game-over="onGameOver"
      />
    </div>
  </main>
</template>

<style scoped>
. cta-multiplayer {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0.75rem;
  background: linear-gradient(135deg, #41b883 0%, #647eff 100%);
  color: #0b1b2b;
  padding: 1rem 1.25rem;
  border-radius: 12px;
  margin-bottom: 1.5rem;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.1);
}

.cta-text {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  font-size: 0.95rem;
}

.cta-btn {
  background: #0b1b2b;
  color: #fff;
  padding: 0.65rem 1rem;
  border-radius: 10px;
  text-decoration: none;
  font-weight: 700;
  transition:
    transform 0.15s ease,
    box-shadow 0.15s ease,
    opacity 0.15s ease;
  box-shadow: 0 6px 14px rgba(0, 0, 0, 0.15);
  align-self: flex-start;
}

.cta-btn:hover {
  transform: translateY(-1px);
  box-shadow: 0 10px 18px rgba(0, 0, 0, 0.2);
  opacity: 0.95;
}

@media (min-width: 720px) {
  .cta-multiplayer {
    flex-direction: row;
    align-items: center;
    justify-content: space-between;
  }

  .cta-btn {
    align-self: center;
  }
}
/* (Your existing styles remain exactly the same) */
main {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  width: 100%;
  min-height: 80vh;
}

.game-container {
  display: flex;
  flex-direction: column;
  gap: 2rem;
  width: 100%;
  max-width: 600px;
  align-items: center;
}

.error-container {
  text-align: center;
}
.error {
  color: #ff6b6b;
  font-weight: bold;
  margin-bottom: 1rem;
  background: rgba(255, 107, 107, 0.1);
  padding: 1rem 2rem;
  border-radius: 8px;
  border: 1px solid rgba(255, 107, 107, 0.3);
}

.retry-btn {
  background: #333;
  color: white;
  border: 1px solid #555;
  padding: 0.5rem 1rem;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s;
}

.retry-btn:hover {
  background: #444;
  border-color: #777;
}

.loading {
  text-align: center;
  color: var(--color-text);
}
.spinner {
  border: 4px solid rgba(255, 255, 255, 0.1);
  width: 40px;
  height: 40px;
  border-radius: 50%;
  border-left-color: #41b883;
  animation: spin 1s ease infinite;
  margin: 0 auto 1rem auto;
}

@keyframes spin {
  0% {
    transform: rotate(0deg);
  }
  100% {
    transform: rotate(360deg);
  }
}
</style>
