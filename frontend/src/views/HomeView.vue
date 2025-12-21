<script setup>
import { ref, onMounted } from 'vue'
import StemPlayer from '../components/StemPlayer.vue'
import GameControls from '../components/GameControls.vue'

// State
const dailySong = ref(null)
const error = ref(null)
const isLoading = ref(true)

// Fetch the song from Backend
const fetchSong = async () => {
  try {
    isLoading.value = true
    // Use the environment variable for production, fallback to localhost for dev
    const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000'
    
    const response = await fetch(`${apiUrl}/daily-song`)
    
    if (!response.ok) throw new Error("Failed to connect to backend")
    
    dailySong.value = await response.json()
  } catch (err) {
    console.error(err)
    error.value = "Could not load the daily song. Ensure the backend is running."
  } finally {
    isLoading.value = false
  }
}

// Handle Game Over Event (emitted from GameControls)
const onGameOver = (isWin) => {
  // Optional: You could stop the audio here if you wanted
  // const player = document.querySelector('.stem-player') // Example logic
  console.log(`Game Over! User ${isWin ? 'Won' : 'Lost'}`)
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
      <!-- 1. The Audio Player (Top) -->
      <StemPlayer :song="dailySong" />
      
      <!-- 2. The Guessing Interface (Bottom) -->
      <GameControls 
        :correctSongId="dailySong._id || dailySong.id" 
        :correctTitle="dailySong.title"
        @game-over="onGameOver" 
      />
    </div>
  </main>
</template>

<style scoped>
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

/* Error Styling */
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

/* Loading Styling */
.loading {
  text-align: center;
  color: var(--color-text);
}

.spinner {
  border: 4px solid rgba(255, 255, 255, 0.1);
  width: 40px;
  height: 40px;
  border-radius: 50%;
  border-left-color: #41b883; /* Vue Green */
  animation: spin 1s ease infinite;
  margin: 0 auto 1rem auto;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}
</style>