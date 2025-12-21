<script setup>
import { ref, onMounted } from 'vue'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const history = ref([])
const isLoading = ref(true)

const formatDate = (dateString) => {
  return new Date(dateString).toLocaleDateString(undefined, {
    month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'
  })
}

onMounted(async () => {
  if (!auth.token) return

  try {
    const res = await fetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/game/history`, {
      headers: { 'Authorization': `Bearer ${auth.token}` }
    })
    if (res.ok) {
      history.value = await res.json()
    }
  } catch (e) {
    console.error("Failed to load history", e)
  } finally {
    isLoading.value = false
  }
})
</script>

<template>
  <div class="profile-container">
    <div class="header">
      <h1>{{ auth.user?.username }}'s Profile</h1>
      <div class="stats-summary" v-if="!isLoading">
        <div class="stat-box">
          <span class="val">{{ history.length }}</span>
          <span class="label">Games Played</span>
        </div>
        <div class="stat-box">
          <span class="val">{{ history.reduce((acc, curr) => acc + curr.score, 0) }}</span>
          <span class="label">Total Score</span>
        </div>
      </div>
    </div>

    <div class="history-section">
      <h2>Recent Games</h2>
      
      <div v-if="isLoading" class="loading">Loading stats...</div>
      
      <table v-else-if="history.length > 0" class="history-table">
        <thead>
          <tr>
            <th>Date</th>
            <th>Song</th>
            <th>Result</th>
            <th>Score</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(game, index) in history" :key="index">
            <td>{{ formatDate(game.date) }}</td>
            <td>{{ game.song }}</td>
            <td>
              <span :class="['badge', game.solved ? 'win' : 'loss']">
                {{ game.solved ? 'WON' : 'LOST' }}
              </span>
            </td>
            <td class="score">{{ game.score }} pts</td>
          </tr>
        </tbody>
      </table>

      <div v-else class="empty-state">
        <p>No games played yet.</p>
        <router-link to="/" class="btn-play">Play Now</router-link>
      </div>
    </div>
  </div>
</template>

<style scoped>
.profile-container { max-width: 800px; margin: 0 auto; color: white; }
.header { text-align: center; margin-bottom: 3rem; }
.stats-summary { display: flex; justify-content: center; gap: 2rem; margin-top: 1.5rem; }
.stat-box { background: #222; padding: 1.5rem; border-radius: 12px; min-width: 150px; text-align: center; border: 1px solid #333; }
.stat-box .val { display: block; font-size: 2rem; font-weight: bold; color: #41b883; }
.stat-box .label { font-size: 0.9rem; color: #aaa; }

.history-section h2 { border-bottom: 1px solid #333; padding-bottom: 10px; margin-bottom: 1rem; }
.history-table { width: 100%; border-collapse: collapse; background: #1a1a1a; border-radius: 8px; overflow: hidden; }
.history-table th, .history-table td { padding: 1rem; text-align: left; border-bottom: 1px solid #333; }
.history-table th { background: #252525; color: #888; font-weight: 600; }
.badge { padding: 4px 8px; border-radius: 4px; font-size: 0.8rem; font-weight: bold; text-transform: uppercase; }
.badge.win { background: rgba(65, 184, 131, 0.2); color: #41b883; }
.badge.loss { background: rgba(231, 76, 60, 0.2); color: #e74c3c; }
.score { font-family: monospace; font-size: 1.1rem; }

.empty-state { text-align: center; padding: 3rem; background: #222; border-radius: 8px; color: #aaa; }
.btn-play { display: inline-block; margin-top: 1rem; background: #41b883; color: black; padding: 10px 20px; border-radius: 4px; text-decoration: none; font-weight: bold; }
</style>