<template>
  <main class="page container profile-page" v-if="auth.user">
    <!-- 1. PERSONAL HERO SECTION (The ID Card) -->
    <section class="user-hero card">
      <div class="card-pad user-info-wrapper">
        <div class="user-avatar-large">
          {{ auth.user.username.charAt(0).toUpperCase() }}
        </div>
        <div class="user-meta">
          <div class="name-row">
            <h1 class="user-name">{{ auth.user.username }}</h1>
            <span class="rank-badge">Elite Listener</span>
          </div>
          <p class="user-email">{{ auth.user.email }}</p>
          <div class="user-tags">
            <span class="tag">Member since {{ joinDate }}</span>
            <span class="tag">ID: #{{ auth.user._id?.slice(-6) || '002134' }}</span>
          </div>
        </div>
        <div class="user-actions">
          <RouterLink to="/settings" class="btn btn-ghost">Edit Profile</RouterLink>
        </div>
      </div>
    </section>

    <!-- 2. MUSICAL ACHIEVEMENTS (Gamification) -->
    <div class="grid grid-2 mt-8">
      <section class="card achievement-card">
        <div class="card-pad">
          <h3 class="section-title">🏆 Musical Rank</h3>
          <div class="progress-container">
            <div class="flex-between mb-2">
              <span class="label">Level 14</span>
              <span class="muted">2,450 / 3,000 XP</span>
            </div>
            <div class="xp-bar-bg">
              <div class="xp-bar-fill" style="width: 75%"></div>
            </div>
            <p class="description mt-3">Solve 3 more daily challenges to reach **Maestro** status!</p>
          </div>
        </div>
      </section>

      <section class="card badge-card">
        <div class="card-pad">
          <h3 class="section-title">🏅 Earned Badges</h3>
          <div class="badge-grid">
            <div class="badge-item" title="7 Day Streak">🔥</div>
            <div class="badge-item" title="Perfect Solve (1st try)">🎯</div>
            <div class="badge-item" title="Early Bird (Solved before 8am)">🌅</div>
            <div class="badge-item locked" title="100% Weekly Score">👑</div>
          </div>
        </div>
      </section>
    </div>

    <!-- 3. INTEGRATED STATS (The Figma Dashboard) -->
    <div class="stats-divider">
      <span>History & Performance</span>
    </div>

    <!-- Top Summary Row -->
    <div class="summary-grid">
      <div class="stat-card card">
        <span class="stat-icon orange">🔥</span>
        <h2 class="stat-value">12</h2>
        <p class="stat-label">Day Streak</p>
      </div>
      <div class="stat-card card">
        <span class="stat-icon yellow">🏆</span>
        <h2 class="stat-value">{{ history.filter(g => g.solved).length }}</h2>
        <p class="stat-label">Total Solved</p>
      </div>
      <div class="stat-card card">
        <span class="stat-icon green">🎯</span>
        <h2 class="stat-value">{{ winRate }}%</h2>
        <p class="stat-label">Win Rate</p>
      </div>
      <div class="stat-card card">
        <span class="stat-icon blue">🕒</span>
        <h2 class="stat-value">2:18</h2>
        <p class="stat-label">Avg Time</p>
      </div>
    </div>

    <!-- Re-using existing charts -->
    <div class="charts-grid">
      <section class="card chart-card">
        <div class="card-pad">
          <h3 class="chart-title">🔥 Weekly Streak</h3>
          <div class="weekly-bar-container">
            <div v-for="(day, i) in ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']" :key="i" class="bar-wrapper">
              <div class="bar-fill" :style="{ height: i === 3 ? '0%' : '100%' }"></div>
              <span class="day-label">{{ day }}</span>
            </div>
          </div>
        </div>
      </section>

      <section class="card chart-card">
        <div class="card-pad">
          <h3 class="chart-title">📈 Score Trend</h3>
          <ScoreTrend :history="history" />
        </div>
      </section>
    </div>

  </main>

  <!-- Loading State -->
  <main v-else class="page container flex-center">
    <div class="spinner"></div>
  </main>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useAuthStore } from '../stores/auth'
import ScoreTrend from '../components/ScoreTrend.vue'

const auth = useAuthStore()
const history = ref([])

const joinDate = computed(() => {
  if (!auth.user?.created_at) return 'Oct 2023'
  return new Date(auth.user.created_at).toLocaleDateString('en-US', {
    month: 'short',
    year: 'numeric'
  })
})

const winRate = computed(() => {
  if (!history.value.length) return 0
  const wins = history.value.filter(g => g.solved).length
  return Math.round((wins / history.value.length) * 100)
})

onMounted(async () => {
  if (!auth.token) return
  const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000'
  const res = await fetch(`${apiUrl}/game/history`, {
    headers: { 'Authorization': `Bearer ${auth.token}` }
  })
  if (res.ok) history.value = await res.json()
})
</script>

<style scoped>
/* Profile Specific Styles */
.user-hero {
  background: linear-gradient(135deg, rgba(124, 108, 255, 0.1), rgba(56, 189, 248, 0.05));
  border-color: var(--border);
  margin-bottom: 2rem;
}

.user-info-wrapper {
  display: flex;
  align-items: center;
  gap: 30px;
}

.user-avatar-large {
  width: 100px;
  height: 100px;
  border-radius: 30px;
  background: linear-gradient(135deg, var(--primary), var(--accent));
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 3rem;
  font-weight: 950;
  color: #0b102e;
  box-shadow: 0 10px 30px rgba(124, 108, 255, 0.3);
}

.user-name { font-size: 2.5rem; font-weight: 950; margin: 0; }
.user-email { color: var(--muted); margin: 4px 0 12px 0; }

.rank-badge {
  background: var(--accent);
  color: #0b102e;
  padding: 4px 12px;
  border-radius: 8px;
  font-size: 0.75rem;
  font-weight: 900;
  text-transform: uppercase;
  margin-left: 15px;
}

.user-tags { display: flex; gap: 10px; }
.tag {
  background: rgba(255, 255, 255, 0.05);
  padding: 4px 10px;
  border-radius: 6px;
  font-size: 0.8rem;
  color: var(--muted);
}

.user-actions { margin-left: auto; }

/* XP Bar */
.xp-bar-bg { height: 10px; background: rgba(0,0,0,0.3); border-radius: 5px; overflow: hidden; }
.xp-bar-fill { height: 100%; background: var(--accent); border-radius: 5px; box-shadow: 0 0 10px var(--accent); }

/* Badges */
.badge-grid { display: flex; gap: 15px; }
.badge-item {
  width: 50px;
  height: 50px;
  background: rgba(255,255,255,0.05);
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.5rem;
  border: 1px solid var(--border);
}
.badge-item.locked { opacity: 0.2; filter: grayscale(1); }

/* Divider */
.stats-divider {
  text-align: center;
  position: relative;
  margin: 50px 0 30px 0;
}
.stats-divider::before {
  content: ""; position: absolute; top: 50%; left: 0; right: 0;
  height: 1px; background: var(--border); z-index: -1;
}
.stats-divider span {
  background: #0b102e; /* Matches body bg */
  padding: 0 20px;
  color: var(--muted);
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 2px;
  font-size: 0.8rem;
}

/* Reusing existing summary/chart styles from previous prompt */
.summary-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 20px; margin-bottom: 30px; }
.stat-card { text-align: center; padding: 30px 20px; }
.stat-value { font-size: 2.4rem; font-weight: 900; margin: 0; }
.charts-grid { display: grid; grid-template-columns: 1fr 1.5fr; gap: 20px; }
.weekly-bar-container { display: flex; justify-content: space-between; align-items: flex-end; height: 180px; }
.bar-fill { width: 30px; background: linear-gradient(to top, var(--accent), var(--primary)); border-radius: 6px; }

@media (max-width: 800px) {
  .user-info-wrapper { flex-direction: column; text-align: center; }
  .user-actions { margin: 20px 0 0 0; }
  .summary-grid { grid-template-columns: repeat(2, 1fr); }
  .charts-grid { grid-template-columns: 1fr; }
}
</style>