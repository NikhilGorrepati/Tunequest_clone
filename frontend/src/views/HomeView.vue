<script setup>
import { ref, onMounted } from 'vue'
import StemPlayer from '../components/StemPlayer.vue'

const dailySong = ref(null)
const error = ref(null)

const fetchSong = async () => {
  try {
    // 1. Fetch from your backend
    // If you are running locally, use localhost.
    // If deploying, this needs to be your Azure URL.
    const response = await fetch('http://localhost:8000/daily-song')
    
    if (!response.ok) throw new Error("Failed to fetch song")
    
    dailySong.value = await response.json()
  } catch (err) {
    console.error(err)
    error.value = "Could not load the daily song. Is the backend running?"
  }
}

onMounted(() => {
  fetchSong()
})
</script>

<template>
  <main>
    <div v-if="error" class="error">{{ error }}</div>
    
    <div v-else-if="dailySong">
      <StemPlayer :song="dailySong" />
    </div>
    
    <div v-else class="loading">
      <div class="spinner"></div>
      <p>Connecting to TuneQuest Server...</p>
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
}

.error {
  color: #ff6b6b;
  font-weight: bold;
  margin-top: 2rem;
  background: rgba(255, 0, 0, 0.1);
  padding: 1rem;
  border-radius: 8px;
}

.loading {
  margin-top: 3rem;
  text-align: center;
  color: var(--color-text);
}

.spinner {
  border: 4px solid rgba(255, 255, 255, 0.1);
  width: 36px;
  height: 36px;
  border-radius: 50%;
  border-left-color: #41b883;
  animation: spin 1s ease infinite;
  margin: 0 auto 1rem auto;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}
</style>