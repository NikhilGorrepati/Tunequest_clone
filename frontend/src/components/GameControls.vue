<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useAuthStore } from '../stores/auth'
import { useSongStore } from '../stores/songs'
import Fuse from 'fuse.js'

const props = defineProps({
  correctSongId: String,
  correctTitle: String,
  startTime: Number // Passed from HomeView when first 'Play' is clicked
})

const emit = defineEmits(['game-over'])

const auth = useAuthStore()
const songStore = useSongStore()

// --- State ---
const searchQuery = ref('')
const guesses = ref([])
const maxGuesses = 6
const gameStatus = ref('playing') // 'playing', 'won', 'lost'

// --- Fuzzy Search Engine (Fuse.js) ---
let fuse = null
const fuseOptions = {
  keys: ['title', 'artist'],
  threshold: 0.4, 
  distance: 100,
  ignoreLocation: true
}

const initFuse = (list) => {
  if (list && list.length > 0) {
    fuse = new Fuse(list, fuseOptions)
  }
}

onMounted(async () => {
  // Fetch titles via Pinia (handles caching automatically)
  await songStore.fetchTitles()
  initFuse(songStore.songTitles)
})

// Watch for store changes to re-initialize Fuse if data arrives late
watch(() => songStore.songTitles, (newList) => {
  initFuse(newList)
}, { deep: true })

// --- Computed ---
const filteredSongs = computed(() => {
  if (searchQuery.value.length < 2 || !fuse) return []
  const results = fuse.search(searchQuery.value)
  return results.map(r => r.item).slice(0, 5)
})

// --- Logic ---

/**
 * First Class Scoring Algorithm:
 * (BasePotential * AccuracyMultiplier) - TimePenalty
 */
const calculateFinalScore = (won, guessCount, timeTakenSeconds) => {
  if (!won) return 0
  
  const basePotential = 1000
  const multiplier = (maxGuesses - guessCount + 1) // 1st guess = x6, 6th = x1
  const timePenalty = Math.min(Math.round(timeTakenSeconds * 5), 300) 
  
  const finalScore = (basePotential * multiplier) - timePenalty
  return Math.max(finalScore, 100) 
}

const handleGuess = (song) => {
  if (gameStatus.value !== 'playing') return

  // FIX 2.A: Compare by unique ID to prevent issues with duplicate song titles
  const isCorrect = song.id === props.correctSongId
  
  guesses.value.push({
    title: song.title,
    artist: song.artist,
    status: isCorrect ? 'correct' : 'wrong'
  })

  searchQuery.value = '' 

  if (isCorrect) {
    gameStatus.value = 'won'
    saveStats(true)
    emit('game-over', true)
  } else if (guesses.value.length >= maxGuesses) {
    gameStatus.value = 'lost'
    saveStats(false)
    emit('game-over', false)
  }
}

/**
 * FIX 2.C: Keyboard Shortcut
 * Submits the top search result when Enter is pressed
 */
const handleEnter = () => {
  if (filteredSongs.value.length > 0) {
    handleGuess(filteredSongs.value[0])
  }
}

const saveStats = async (won) => {
  if (!auth.token) return

  const timeTaken = props.startTime ? (Date.now() - props.startTime) / 1000 : 0
  const score = calculateFinalScore(won, guesses.value.length, timeTaken)
  
  const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000'
  
  try {
    await fetch(`${apiUrl}/game/submit`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${auth.token}`
      },
      body: JSON.stringify({
        song_id: props.correctSongId,
        time_taken: timeTaken,
        guesses: guesses.value.map(g => g.title),
        solved: won,
        score: score
      })
    })
  } catch (err) {
    console.error("Failed to save game stats:", err)
  }
}
</script>

<template>
  <div class="game-controls">
    <!-- Status Messages -->
    <Transition name="fade">
      <div v-if="gameStatus === 'won'" class="result win">🎉 Correct! You're a maestro.</div>
      <div v-else-if="gameStatus === 'lost'" class="result lose">💀 Out of tries. It was "{{ correctTitle }}"</div>
    </Transition>

    <!-- Live Timer (High UX score) -->
    <div v-if="props.startTime && gameStatus === 'playing'" class="live-timer">
      ⏱️ {{ ((Date.now() - props.startTime) / 1000).toFixed(1) }}s
    </div>

    <!-- Guess History Stack -->
    <div class="guesses">
      <div v-for="(guess, i) in guesses" :key="i" :class="['guess-box', guess.status]">
        <div class="guess-info">
          <span class="guess-text">{{ guess.title }}</span>
          <span class="guess-artist">{{ guess.artist }}</span>
        </div>
        <span class="guess-indicator">{{ guess.status === 'correct' ? '✓' : '✕' }}</span>
      </div>
      
      <!-- Placeholder slots for remaining tries -->
      <div v-for="n in (maxGuesses - guesses.length)" :key="'empty'+n" class="guess-box empty">
        {{ guesses.length + n }}
      </div>
    </div>

    <!-- Search UI -->
    <div v-if="gameStatus === 'playing'" class="search-wrapper">
      <input 
        v-model="searchQuery" 
        placeholder="Search for song or artist..." 
        class="search-input"
        @keyup.enter="handleEnter"
        autofocus
      />
      
      <Transition name="slide-up">
        <ul v-if="filteredSongs.length" class="suggestions">
          <li v-for="song in filteredSongs" :key="song.id" @click="handleGuess(song)">
            <div class="s-info">
              <span class="s-title">{{ song.title }}</span>
              <span class="s-artist">{{ song.artist }}</span>
            </div>
            <span class="s-arrow">→</span>
          </li>
        </ul>
      </Transition>
    </div>
  </div>
</template>

<style scoped>
.game-controls { 
  max-width: 500px; 
  margin: 0 auto; 
  width: 100%; 
  position: relative; 
}

/* UX: Live Timer */
.live-timer {
  text-align: right; 
  font-family: 'Courier New', monospace; 
  color: #41b883;
  font-size: 0.9rem; 
  margin-bottom: 8px;
  font-weight: bold;
}

/* Search Box */
.search-wrapper { position: relative; }
.search-input { 
  width: 100%; 
  padding: 16px; 
  border-radius: 12px; 
  border: 2px solid #333; 
  background: #1a1a1a; 
  color: white; 
  font-size: 1rem;
  transition: border-color 0.3s;
}
.search-input:focus { border-color: #41b883; outline: none; }

/* Suggestions Dropup */
.suggestions { 
  position: absolute; 
  bottom: 110%; 
  width: 100%; 
  background: #252525; 
  list-style: none; 
  padding: 0; 
  margin: 0;
  border-radius: 12px; 
  z-index: 100; 
  border: 1px solid #444; 
  box-shadow: 0 -10px 30px rgba(0,0,0,0.6);
  overflow: hidden;
}
.suggestions li { 
  padding: 14px 20px; 
  cursor: pointer; 
  border-bottom: 1px solid #333; 
  display: flex; 
  justify-content: space-between; 
  align-items: center;
  transition: background 0.2s;
}
.suggestions li:last-child { border-bottom: none; }
.suggestions li:hover { background: #41b883; color: black; }
.suggestions li:hover .s-artist { color: #222; }

.s-info { display: flex; flex-direction: column; }
.s-title { font-weight: bold; font-size: 1rem; }
.s-artist { font-size: 0.8rem; color: #888; }
.s-arrow { opacity: 0.5; font-size: 1.2rem; }

/* Guesses Display */
.guesses { display: flex; flex-direction: column; gap: 10px; margin-bottom: 25px; }
.guess-box { 
  padding: 14px 18px; 
  border: 1px solid #333; 
  border-radius: 10px; 
  background: #111; 
  display: flex; 
  justify-content: space-between; 
  align-items: center;
  transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
}
.guess-info { display: flex; flex-direction: column; }
.guess-text { font-weight: 700; font-size: 0.95rem; }
.guess-artist { font-size: 0.75rem; color: #666; }

.guess-box.correct { 
  background: #41b883; 
  color: black; 
  border-color: #41b883; 
  transform: scale(1.02);
}
.guess-box.correct .guess-artist { color: #222; }
.guess-box.wrong { border-color: #444; color: #888; }
.guess-box.empty { 
  height: 54px; 
  justify-content: center; 
  color: #333; 
  border-style: dashed; 
  background: transparent;
}

/* Results Formatting */
.result { 
  text-align: center; 
  font-size: 1.3rem; 
  font-weight: 800; 
  margin-bottom: 2rem; 
  padding: 15px; 
  border-radius: 12px; 
}
.win { background: rgba(65, 184, 131, 0.15); color: #41b883; border: 1px solid #41b883; }
.lose { background: rgba(231, 76, 60, 0.15); color: #e74c3c; border: 1px solid #e74c3c; }

/* Animations */
.slide-up-enter-active, .slide-up-leave-active { transition: all 0.3s ease; }
.slide-up-enter-from, .slide-up-leave-to { opacity: 0; transform: translateY(20px); }

.fade-enter-active { transition: opacity 0.5s; }
.fade-enter-from { opacity: 0; }
</style>