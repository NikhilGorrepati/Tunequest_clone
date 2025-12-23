<script setup>
import { ref, onMounted, computed } from 'vue'
import { useAuthStore } from '../stores/auth'
import GuessDistribution from '../components/GuessDistribution.vue'
import ScoreTrend from '../components/ScoreTrend.vue'

const auth = useAuthStore()
const history = ref([])
const isLoading = ref(true)

// --- Calculations for First Class Dashboard ---
const totalScore = computed(() => history.value.reduce((acc, curr) => acc + curr.score, 0))
const winRate = computed(() => {
  if (history.value.length === 0) return 0
  const wins = history.value.filter(g => g.solved).length
  return Math.round((wins / history.value.length) * 100)
})

const formatDate = (dateString) => {
  return new Date(dateString).toLocaleDateString(undefined, {
    month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'
  })
}

onMounted(async () => {
  if (!auth.token) return

  try {
    const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000'
    const res = await fetch(`${apiUrl}/game/history`, {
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
      <h1>{{ auth.user?.username }}'s Dashboard</h1>
      
      <div class="stats-summary" v-if="!isLoading">
        <div class="stat-box">
          <span class="val">{{ history.length }}</span>
          <span class="label">Games Played</span>
        </div>
        <div class="stat-box">
          <span class="val">{{ winRate }}%</span>
          <span class="label">Win Rate</span>
        </div>
        <div class="stat-box">
          <span class="val">{{ totalScore.toLocaleString() }}</span>
          <span class="label">Total Points</span>
        </div>
      </div>
    </div>

    <!-- Charts Section (First Class Feature) -->
    <div v-if="!isLoading && history.length > 0" class="charts-grid">
      <div class="chart-card">
        <h3>Guess Distribution</h3>
        <GuessDistribution :history="history" />
      </div>
      <div class="chart-card">
        <h3>Recent Score Trend</h3>
        <ScoreTrend :history="history" />
      </div>
    </div>

    <div class="history-section">
      <h2>Recent Activity</h2>
      
      <div v-if="isLoading" class="loading-state">
        <div class="spinner"></div>
        <p>Analyzing your musical journey...</p>
      </div>
      
      <div v-else-if="history.length > 0" class="table-wrapper">
        <table class="history-table">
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
              <td class="song-cell">{{ game.song }}</td>
              <td>
                <span :class="['badge', game.solved ? 'win' : 'loss']">
                  {{ game.solved ? 'WON' : 'LOST' }}
                </span>
              </td>
              <td class="score">{{ game.score.toLocaleString() }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-else class="empty-state">
        <p>Your history is empty. Start your first quest!</p>
        <router-link to="/" class="btn-play">Play Daily Challenge</router-link>
      </div>
    </div>
  </div>
</template>

<style scoped>
.profile-container { max-width: 1000px; margin: 0 auto; color: white; padding-bottom: 4rem; }

.header { text-align: center; margin-bottom: 3rem; }
.stats-summary { display: flex; justify-content: center; gap: 1.5rem; margin-top: 2rem; flex-wrap: wrap; }
.stat-box { 
  background: #1a1a1a; padding: 1.5rem; border-radius: 16px; 
  min-width: 160px; text-align: center; border: 1px solid #333;
  box-shadow: 0 4px 12px rgba(0,0,0,0.2);
}
.stat-box .val { display: block; font-size: 2.2rem; font-weight: 800; color: #41b883; }
.stat-box .label { font-size: 0.8rem; color: #888; text-transform: uppercase; letter-spacing: 1px; }

/* Charts Layout */
.charts-grid { 
  display: grid; grid-template-columns: repeat(auto-fit, minmax(400px, 1fr)); 
  gap: 1.5rem; margin-bottom: 3rem; 
}
.chart-card { 
  background: #1a1a1a; padding: 1.5rem; border-radius: 16px; 
  border: 1px solid #333; 
}
.chart-card h3 { font-size: 0.9rem; color: #888; margin-bottom: 1rem; text-transform: uppercase; }

/* Table Styling */
.history-section h2 { margin-bottom: 1.5rem; font-size: 1.5rem; }
.table-wrapper { background: #1a1a1a; border-radius: 16px; border: 1px solid #333; overflow: hidden; }
.history-table { width: 100%; border-collapse: collapse; }
.history-table th { background: #252525; padding: 1rem; text-align: left; color: #888; font-size: 0.85rem; }
.history-table td { padding: 1.2rem 1rem; border-bottom: 1px solid #252525; }
.song-cell { font-weight: 600; }
.badge { padding: 5px 10px; border-radius: 6px; font-size: 0.75rem; font-weight: bold; }
.badge.win { background: rgba(65, 184, 131, 0.15); color: #41b883; }
.badge.loss { background: rgba(231, 76, 60, 0.15); color: #e74c3c; }
.score { font-family: 'Courier New', monospace; font-weight: bold; color: #41b883; text-align: right; }

/* Loading & Empty States */
.loading-state { text-align: center; padding: 4rem; }
.spinner { 
  width: 40px; height: 40px; border: 3px solid #333; border-top-color: #41b883; 
  border-radius: 50%; animation: spin 1s linear infinite; margin: 0 auto 1rem;
}
@keyframes spin { to { transform: rotate(360deg); } }

.empty-state { text-align: center; padding: 4rem; background: #1a1a1a; border-radius: 16px; }
.btn-play { 
  display: inline-block; margin-top: 1.5rem; background: #41b883; 
  color: black; padding: 12px 24px; border-radius: 8px; 
  text-decoration: none; font-weight: bold; transition: transform 0.2s;
}
.btn-play:hover { transform: translateY(-2px); }

@media (max-width: 600px) {
  .charts-grid { grid-template-columns: 1fr; }
  .stat-box { flex: 1; }
}
</style>