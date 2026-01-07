import { ref, onMounted, computed } from 'vue'
import { useAuthStore } from '../stores/auth'
import ScoreTrend from '../components/ScoreTrend.vue'

export default {
  components: {
    ScoreTrend
  },
  setup() {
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

    return {
      auth,
      history,
      joinDate,
      winRate,
      currentStreak,
      averageTime,
      totalScore,
      level,
      rankTitle,
      currentXP,
      nextLevelXP,
      xpProgress
    }
  }
}
