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
            <span class="rank-badge">{{ rankTitle }}</span>
          </div>
          <p class="user-email">{{ auth.user.email }}</p>
          <div class="user-tags">
            <span class="tag">Member since {{ joinDate }}</span>
            <span class="tag">ID: #{{ auth.user._id?.slice(-6) || '002134' }}</span>
          </div>
        </div>
      </div>
    </section>

    <!-- 2. MUSICAL RANK -->
    <section class="card achievement-card mt-8">
      <div class="card-pad">
        <h3 class="section-title">Level {{ level }}</h3>
        <div class="progress-container">
          <div class="flex-between mb-2">
            <span class="label">{{ currentXP }} / {{ nextLevelXP }} XP</span>
          </div>
          <div class="xp-bar-bg">
            <div class="xp-bar-fill" :style="{ width: xpProgress + '%' }"></div>
          </div>
          <p class="description mt-3">{{ nextLevelXP - currentXP }} XP to next level</p>
        </div>
      </div>
    </section>

    <!-- 3. INTEGRATED STATS -->
    <div class="stats-divider">
      <span>History & Performance</span>
    </div>

    <!-- Top Summary Row -->
    <div class="summary-grid">
      <div class="stat-card card">
        <span class="stat-icon orange"></span>
        <h2 class="stat-value">{{ currentStreak }}</h2>
        <p class="stat-label">Day Streak</p>
      </div>
      <div class="stat-card card">
        <span class="stat-icon yellow"></span>
        <h2 class="stat-value">{{ history.filter(g => g.solved).length }}</h2>
        <p class="stat-label">Total Solved</p>
      </div>
      <div class="stat-card card">
        <span class="stat-icon green"></span>
        <h2 class="stat-value">{{ winRate }}%</h2>
        <p class="stat-label">Win Rate</p>
      </div>
      <div class="stat-card card">
        <span class="stat-icon blue"></span>
        <h2 class="stat-value">{{ averageTime }}</h2>
        <p class="stat-label">Avg Time</p>
      </div>
    </div>

    <!-- Re-using existing charts -->
    <section class="card chart-card">
      <div class="card-pad">
        <h3 class="chart-title">Score Trend</h3>
        <ScoreTrend :history="history" />
      </div>
    </section>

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

const currentStreak = computed(() => {
  if (!history.value.length) return 0
  
  // Sort by date descending (most recent first)
  const sorted = [...history.value].sort((a, b) => new Date(b.date) - new Date(a.date))
  
  let streak = 0
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  
  for (let i = 0; i < sorted.length; i++) {
    const gameDate = new Date(sorted[i].date)
    gameDate.setHours(0, 0, 0, 0)
    
    const expectedDate = new Date(today)
    expectedDate.setDate(today.getDate() - streak)
    
    if (gameDate.getTime() === expectedDate.getTime()) {
      streak++
    } else {
      break
    }
  }
  
  return streak
})

const averageTime = computed(() => {
  if (!history.value.length) return '0:00'
  const totalSeconds = history.value.reduce((sum, g) => sum + (g.time_taken || 0), 0)
  const avgSeconds = Math.round(totalSeconds / history.value.length)
  const minutes = Math.floor(avgSeconds / 60)
  const seconds = avgSeconds % 60
  return `${minutes}:${seconds.toString().padStart(2, '0')}`
})

const totalScore = computed(() => {
  return history.value.reduce((sum, g) => sum + (g.score || 0), 0)
})

// Simple progressive XP system
// Level 1: 100 XP, Level 2: 283 XP, Level 3: 520 XP, etc.
const getXPNeededForLevel = (targetLevel) => {
  return Math.floor(100 * Math.pow(targetLevel, 1.5))
}

// Calculate level from total XP
const calculateLevel = (totalXP) => {
  if (totalXP < 100) return 1
  
  let lvl = 1
  let xpSpent = 0
  
  while (xpSpent + getXPNeededForLevel(lvl) <= totalXP) {
    xpSpent += getXPNeededForLevel(lvl)
    lvl++
  }
  
  return lvl
}

const level = computed(() => {
  return calculateLevel(totalScore.value)
})

// Rank titles based on level
const rankTitle = computed(() => {
  const lvl = level.value
  if (lvl >= 50) return 'Legendary Maestro'
  if (lvl >= 40) return 'Grand Maestro'
  if (lvl >= 30) return 'Maestro'
  if (lvl >= 25) return 'Virtuoso'
  if (lvl >= 20) return 'Expert Listener'
  if (lvl >= 15) return 'Elite Listener'
  if (lvl >= 10) return 'Pro Listener'
  if (lvl >= 7) return 'Advanced Listener'
  if (lvl >= 5) return 'Skilled Listener'
  if (lvl >= 3) return 'Apprentice'
  return 'Novice'
})

const currentXP = computed(() => {
  const xp = totalScore.value
  const lvl = level.value
  let xpSpent = 0
  
  for (let i = 1; i < lvl; i++) {
    xpSpent += getXPNeededForLevel(i)
  }
  
  return xp - xpSpent
})

const nextLevelXP = computed(() => {
  return getXPNeededForLevel(level.value)
})

const xpProgress = computed(() => {
  return Math.round((currentXP.value / nextLevelXP.value) * 100)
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

.summary-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 20px; margin-bottom: 30px; }
.stat-card { text-align: center; padding: 30px 20px; }
.stat-value { font-size: 2.4rem; font-weight: 900; margin: 0; }
.chart-card { margin-top: 20px; }

@media (max-width: 800px) {
  .user-info-wrapper { 
    flex-direction: column; 
    text-align: center;
    align-items: center;
  }
  .user-actions { margin: 20px 0 0 0; }
  .summary-grid { grid-template-columns: repeat(2, 1fr); }
  .user-name { font-size: 2rem; }
  .user-avatar-large {
    width: 80px;
    height: 80px;
    font-size: 2.5rem;
  }
}

@media (max-width: 520px) {
  .user-name { font-size: 1.6rem; }
  .user-avatar-large {
    width: 70px;
    height: 70px;
    font-size: 2rem;
  }
  .rank-badge {
    font-size: 0.65rem;
    padding: 3px 10px;
  }
  .summary-grid { 
    grid-template-columns: 1fr;
    gap: 12px;
  }
  .stat-card {
    padding: 20px 16px;
  }
  .stat-value { font-size: 2rem; }
  .stat-label { font-size: 0.85rem; }
  .section-title { font-size: 0.9rem; }
}
</style>