<template>
  <main class="page container">
    <header class="archive-header">
      <h1 class="main-title">Archive</h1>
      <p class="subtitle">Replay past daily challenges and improve your score</p>
    </header>

    <div class="filter-bar card">
      <div class="search-box">
        <span class="search-icon"></span>
        <input
          v-model="searchQuery"
          type="text"
          placeholder="Search by day or date..."
          class="search-input"
        />
      </div>
      <div class="filter-tabs">
        <button
          v-for="t in ['All', 'Solved', 'Unsolved']"
          :key="t"
          :class="['filter-btn', { active: activeFilter === t }]"
          @click="activeFilter = t"
        >
          {{ t }}
        </button>
      </div>
    </div>
    <div v-if="isLoading" class="subtitle" style="text-align: center; margin-bottom: 20px">
      Loading archive...
    </div>

    <div
      v-else-if="error"
      class="subtitle"
      style="text-align: center; margin-bottom: 20px; color: var(--danger)"
    >
      {{ error }}
    </div>
    <div v-else class="archive-grid">
      <div
        v-for="day in filteredDays"
        :key="day.date"
        class="archive-card card"
        @click="playDay(day)"
      >
        <div class="card-top">
          <span class="date-label">{{ day.date }}</span>
          <span v-if="day.solved === true" class="status-icon solved" title="Solved">✓</span>
          <span
            v-else-if="day.played && day.solved === false"
            class="status-icon unsolved"
            title="Unsolved"
            >✕</span
          >
          <span v-else class="status-icon unsolved" style="opacity: 0.35" title="Unplayed">—</span>
        </div>
        <h2 class="day-title">Day {{ day.id }}</h2>
        <div class="card-bottom">
          <span v-if="day.played && day.attempts != null" class="attempts-text">
            {{ day.attempts }}/6 attempts
          </span>
        </div>
      </div>
    </div>
  </main>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const auth = useAuthStore()
const historyMap = ref(new Map())

const searchQuery = ref('')
const activeFilter = ref('All')

// Real data state
const days = ref([])
const isLoading = ref(true)
const error = ref(null)

const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const fetchArchiveDates = async () => {
  try {
    isLoading.value = true
    error.value = null

    const res = await fetch(`${apiUrl}/archive/dates?limit=60`)
    if (!res.ok) throw new Error(`Failed to fetch archive dates: ${res.status}`)

    const data = await res.json() // [{ date: "YYYY-MM-DD" }, ...]

    // Build UI objects. "id" here is just a UI label (Day 1..N).
    days.value = data.map((item, idx) => ({
      // If backend returns newest -> oldest, this makes the oldest "Day 1"
      id: data.length - idx,
      date: item.date,
      solved: null,
      attempts: null,
    }))
  } catch (e) {
    console.error(e)
    error.value = 'Could not load archive dates. Ensure backend is running.'
  } finally {
    isLoading.value = false
  }
}

const fetchHistory = async () => {
  if (!auth.token) {
    historyMap.value = new Map()
    return
  }

  try {
    const res = await fetch(`${apiUrl}/game/history`, {
      headers: { Authorization: `Bearer ${auth.token}` },
    })
    if (!res.ok) throw new Error(`Failed to fetch history: ${res.status}`)

    const items = await res.json()

    const map = new Map()
    for (const h of items) {
      if (!h.challenge_date) continue

      // If you ONLY want archive-mode plays to count, uncomment:
      // if (h.mode !== 'archive') continue

      map.set(h.challenge_date, {
        solved: !!h.solved,
        attempts: typeof h.guesses === 'number' ? h.guesses : null, // backend returns count
      })
    }

    historyMap.value = map
  } catch (e) {
    console.error(e)
    historyMap.value = new Map()
  }
}

onMounted(async () => {
  await fetchArchiveDates()
  await fetchHistory()
})

const daysWithStatus = computed(() => {
  return days.value.map((day) => {
    const hist = historyMap.value.get(day.date)
    return {
      ...day,
      played: !!hist,
      solved: hist ? hist.solved : null, // true/false/null
      attempts: hist ? hist.attempts : null, // number|null
    }
  })
})

const filteredDays = computed(() => {
  const q = searchQuery.value.trim().toLowerCase()

  return daysWithStatus.value.filter((day) => {
    const matchesSearch =
      !q || day.date.toLowerCase().includes(q) || String(day.id).includes(q)

    const matchesFilter =
      activeFilter.value === 'All' ||
      (activeFilter.value === 'Solved' && day.solved === true) ||
      (activeFilter.value === 'Unsolved' && (day.played === false || day.solved === false))


    return matchesSearch && matchesFilter
  })
})



const playDay = (day) => {
  router.push(`/archive/${day.date}`)
}
</script>

<style scoped>
.archive-header {
  text-align: center;
  margin-bottom: 30px;
}

.main-title {
  font-size: 3rem;
  font-weight: 900;
  margin-bottom: 8px;
}

.subtitle {
  color: var(--muted);
  font-size: 1.1rem;
}

.filter-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 20px;
  margin-bottom: 40px;
  background: rgba(255, 255, 255, 0.05);
}

.search-box {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 1;
}

.search-input {
  background: none;
  border: none;
  color: white;
  width: 100%;
  font-size: 1rem;
  outline: none;
}

.filter-tabs {
  display: flex;
  gap: 8px;
  background: rgba(0, 0, 0, 0.2);
  padding: 4px;
  border-radius: 10px;
}

.filter-btn {
  padding: 8px 20px;
  border-radius: 8px;
  border: none;
  background: transparent;
  color: var(--muted);
  font-weight: 700;
  cursor: pointer;
  transition: 0.2s;
}

.filter-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.filter-btn.active {
  background: var(--primary);
  color: white;
}

.archive-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
  gap: 20px;
}

.archive-card {
  padding: 20px;
  cursor: pointer;
  transition: transform 0.2s;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid var(--border);
}

.archive-card:hover {
  transform: translateY(-5px);
  border-color: var(--accent);
}

.card-top {
  display: flex;
  justify-content: space-between;
  margin-bottom: 12px;
}

.date-label {
  font-size: 0.8rem;
  color: var(--muted);
  font-weight: 700;
}

.status-icon {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.7rem;
  font-weight: 900;
}

.status-icon.solved {
  border: 1px solid var(--success);
  color: var(--success);
}

.status-icon.unsolved {
  border: 1px solid var(--danger);
  color: var(--danger);
  opacity: 0.5;
}

.day-title {
  font-size: 1.5rem;
  font-weight: 900;
  margin: 0;
}

.attempts-text {
  font-size: 0.85rem;
  color: var(--muted);
  margin-top: 10px;
  display: block;
}

@media (max-width: 768px) {
  .archive-grid {
    grid-template-columns: repeat(2, 1fr);
    gap: 12px;
  }

  .main-title {
    font-size: 2.2rem;
  }

  .subtitle {
    font-size: 1rem;
  }

  .filter-bar {
    flex-direction: column;
    gap: 12px;
  }

  .search-box {
    width: 100%;
  }
}

@media (max-width: 520px) {
  .archive-grid {
    grid-template-columns: 1fr;
  }

  .main-title {
    font-size: 1.8rem;
  }

  .archive-card {
    padding: 16px;
  }

  .day-title {
    font-size: 1.2rem;
  }
}
</style>
