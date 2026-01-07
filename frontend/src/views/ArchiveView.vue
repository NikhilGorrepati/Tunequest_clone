<template>
  <main class="page container">
    <header class="archive-header">
      <h1 class="main-title">Archive</h1>
      <p class="subtitle">Replay past daily challenges and improve your score</p>
    </header>

    <div class="filter-bar card">
      <div class="search-box">
        <span class="search-icon"></span>
        <input v-model="searchQuery" type="text" placeholder="Search by day or date..." class="search-input" />
      </div>
      <div class="filter-tabs">
        <button v-for="t in ['All', 'Solved', 'Unsolved']" :key="t" 
                :class="['filter-btn', { active: activeFilter === t }]"
                @click="activeFilter = t">
          {{ t }}
        </button>
      </div>
    </div>

    <div class="archive-grid">
      <div v-for="day in filteredDays" :key="day.id" class="archive-card card" @click="playDay(day.id)">
        <div class="card-top">
          <span class="date-label">{{ day.date }}</span>
          <span :class="['status-icon', day.solved ? 'solved' : 'unsolved']">
            {{ day.solved ? 'Solved' : 'Unsolved' }}
          </span>
        </div>
        <h2 class="day-title">Day {{ day.id }}</h2>
        <div class="card-bottom">
          <span v-if="day.solved" class="attempts-text">{{ day.attempts }}/6 attempts</span>
        </div>
      </div>
    </div>
  </main>
</template>

<script setup>
import { ref, computed } from 'vue'

const searchQuery = ref('')
const activeFilter = ref('All')

// Mock data based on your image
const archiveDays = ref(Array.from({ length: 42 }, (_, i) => ({
  id: 42 - i,
  date: `Dec ${12 - i > 0 ? 12 - i : 30 + (12 - i)}`,
  solved: Math.random() > 0.3,
  attempts: Math.floor(Math.random() * 6) + 1
})))

const filteredDays = computed(() => {
  return archiveDays.value.filter(day => {
    const matchesSearch = day.id.toString().includes(searchQuery.value) || day.date.toLowerCase().includes(searchQuery.value.toLowerCase())
    const matchesFilter = activeFilter.value === 'All' || 
                         (activeFilter.value === 'Solved' && day.solved) || 
                         (activeFilter.value === 'Unsolved' && !day.solved)
    return matchesSearch && matchesFilter
  })
})

const playDay = (id) => { console.log(`Playing Day ${id}`) }
</script>

<style scoped>
.archive-header { text-align: center; margin-bottom: 30px; }
.main-title { font-size: 3rem; font-weight: 900; margin-bottom: 8px; }
.subtitle { color: var(--muted); font-size: 1.1rem; }

.filter-bar {
  display: flex; justify-content: space-between; align-items: center;
  padding: 12px 20px; margin-bottom: 40px; background: rgba(255,255,255,0.05);
}
.search-box { display: flex; align-items: center; gap: 12px; flex: 1; }
.search-input { background: none; border: none; color: white; width: 100%; font-size: 1rem; outline: none; }
.filter-tabs { display: flex; gap: 8px; background: rgba(0,0,0,0.2); padding: 4px; border-radius: 10px; }
.filter-btn { 
  padding: 8px 20px; border-radius: 8px; border: none; background: transparent; 
  color: var(--muted); font-weight: 700; cursor: pointer; transition: 0.2s;
}
.filter-btn.active { background: var(--primary); color: white; }

.archive-grid {
  display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 20px;
}
.archive-card {
  padding: 20px; cursor: pointer; transition: transform 0.2s; 
  background: rgba(255,255,255,0.03); border: 1px solid var(--border);
}
.archive-card:hover { transform: translateY(-5px); border-color: var(--accent); }
.card-top { display: flex; justify-content: space-between; margin-bottom: 12px; }
.date-label { font-size: 0.8rem; color: var(--muted); font-weight: 700; }
.status-icon { width: 20px; height: 20px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 0.7rem; font-weight: 900; }
.status-icon.solved { border: 1px solid var(--success); color: var(--success); }
.status-icon.unsolved { border: 1px solid var(--danger); color: var(--danger); opacity: 0.5; }
.day-title { font-size: 1.5rem; font-weight: 900; margin: 0; }
.attempts-text { font-size: 0.85rem; color: var(--muted); margin-top: 10px; display: block; }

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