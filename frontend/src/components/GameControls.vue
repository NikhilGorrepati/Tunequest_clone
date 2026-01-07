<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useAuthStore } from '../stores/auth'
import { useSongStore } from '../stores/songs'
import Fuse from 'fuse.js'

const props = defineProps({
  correctSongId: String,
  correctTitle: String,
  correctArtist: String, // Added for hint logic
  lyrics: String,        // Added for hint logic
  startTime: Number 
})

const emit = defineEmits(['game-over', 'guess-made'])

const auth = useAuthStore()
const songStore = useSongStore()

// --- State ---
const searchQuery = ref('')
const guesses = ref([])
const maxGuesses = 6
const gameStatus = ref('playing') 
const showHint = ref(false) // Toggle for the hint modal

// --- Fuzzy Search Engine ---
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
  await songStore.fetchTitles()
  initFuse(songStore.songTitles)
})

watch(() => songStore.songTitles, (newList) => {
  initFuse(newList)
}, { deep: true })

const filteredSongs = computed(() => {
  if (searchQuery.value.length < 2 || !fuse) return []
  const results = fuse.search(searchQuery.value)
  return results.map(r => r.item).slice(0, 5)
})

// --- Logic ---

const calculateFinalScore = (won, guessCount, timeTakenSeconds) => {
  if (!won) return 0
  const basePotential = 1000
  const multiplier = (maxGuesses - guessCount + 1)
  const timePenalty = Math.min(Math.round(timeTakenSeconds * 5), 300) 
  const finalScore = (basePotential * multiplier) - timePenalty
  return Math.max(finalScore, 100) 
}

/**
 * Hint Progression Logic:
 * Reveal more info as the user fails more attempts
 */
const currentHint = computed(() => {
  if (guesses.value.length < 2) return "Clue locked. Make 2 attempts to reveal the artist."
  if (guesses.value.length < 4) return `Artist Clue: The first name starts with "${props.correctArtist?.charAt(0)}..."`
  return `Lyric Snippet: "${props.lyrics || 'No lyrics segment available for this track.'}"`
})

const canUnlockHint = computed(() => guesses.value.length >= 2)

const handleGuess = (song) => {
  if (gameStatus.value !== 'playing') return

  const isCorrect = song.id === props.correctSongId
  
  guesses.value.push({
    title: song.title,
    artist: song.artist,
    status: isCorrect ? 'correct' : 'wrong'
  })

  emit('guess-made', guesses.value.length)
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
  } catch (err) { console.error("Failed to save stats:", err) }
}
</script>

<template>
  <div class="attempts-container card">
    <header class="attempts-header">
      <h3 class="section-title">Your Attempts ({{ guesses.length }}/6)</h3>
      <div v-if="props.startTime && gameStatus === 'playing'" class="timer">
        ⏱️ {{ ((Date.now() - props.startTime) / 1000).toFixed(1) }}s
      </div>
    </header>
    
    <!-- 6 Fixed Slots -->
    <div class="attempts-list">
      <div v-for="n in 6" :key="n" 
           class="attempt-slot" 
           :class="[
             guesses[n-1] ? guesses[n-1].status : 
             (n === guesses.length + 1 && gameStatus === 'playing') ? 'active-input' : 
             'empty'
           ]">
        
        <!-- Previous Guess -->
        <div v-if="guesses[n-1]" class="guess-content">
          <span class="g-title">{{ guesses[n-1].title }}</span>
          <span class="g-artist">{{ guesses[n-1].artist }}</span>
          <span class="g-icon">{{ guesses[n-1].status === 'correct' ? '✓' : '✕' }}</span>
        </div>
        
        <!-- Active Search Input -->
        <div v-else-if="n === guesses.length + 1 && gameStatus === 'playing'" class="search-input-wrapper">
          <input 
            v-model="searchQuery" 
            placeholder="Search song or artist..." 
            class="inline-search-input"
            @keyup.enter="handleEnter"
            autofocus
          />
        </div>
        
        <!-- Empty Slot -->
        <span v-else class="placeholder">Attempt {{ n }}</span>
      </div>
      
      <!-- Suggestions Dropdown (appears below active input) -->
      <Transition name="slide-down">
        <div v-if="filteredSongs.length && gameStatus === 'playing'" class="suggestions-dropdown">
          <ul class="suggestions">
            <li v-for="song in filteredSongs" :key="song.id" @click="handleGuess(song)">
              <div class="s-info">
                <span class="s-title">{{ song.title }}</span>
                <span class="s-artist">{{ song.artist }}</span>
              </div>
              <span class="s-arrow">→</span>
            </li>
          </ul>
        </div>
      </Transition>
    </div>

    <!-- Status Messages -->
    <Transition name="fade">
      <div v-if="gameStatus === 'won'" class="result-box win">🎉 Correct! You're a maestro.</div>
      <div v-else-if="gameStatus === 'lost'" class="result-box lose">💀 Out of tries. It was "{{ correctTitle }}"</div>
    </Transition>

    <!-- Hint Trigger -->
    <div class="hint-trigger-area" v-if="gameStatus === 'playing'">
      <button class="hint-link" @click="showHint = true">
        <span class="icon">❔</span> Need a hint?
      </button>

      <!-- HINT MODAL OVERLAY -->
      <Transition name="fade">
        <div v-if="showHint" class="hint-overlay" @click.self="showHint = false">
          <div class="hint-card card">
            <div class="card-pad">
              <div class="hint-header flex-between mb-4">
                <h3 class="hint-title">Musical Clue</h3>
                <button class="close-hint" @click="showHint = false">✕</button>
              </div>
              
              <div v-if="canUnlockHint" class="hint-content">
                <p class="hint-text">{{ currentHint }}</p>
                <p class="hint-footer">Hints help you maintain your daily streak!</p>
              </div>
              
              <div v-else class="hint-locked">
                <span class="lock-emoji">🔒</span>
                <p>Locked! Solve 2 attempts to reveal the first clue.</p>
              </div>
            </div>
          </div>
        </div>
      </Transition>
    </div>
  </div>
</template>

<style scoped>
.attempts-container {
  padding: 24px;
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid var(--border);
  border-radius: 20px;
  width: 100%;
}

.attempts-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.section-title {
  font-size: 1rem;
  font-weight: 700;
  color: var(--text);
  margin: 0;
  opacity: 0.8;
}

.timer {
  font-family: monospace;
  color: var(--accent);
  font-weight: 800;
}

.attempts-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-bottom: 30px;
}

.attempt-slot {
  height: 54px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  padding: 0 20px;
  transition: all 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275);
}

.attempt-slot.empty {
  border: 1px dashed rgba(255, 255, 255, 0.15);
  background: rgba(0, 0, 0, 0.1);
}

.attempt-slot.active-input {
  border: 2px solid var(--accent);
  background: rgba(124, 108, 255, 0.05);
  padding: 0;
}

.attempt-slot.correct {
  background: var(--success);
  color: #0b102e;
  transform: scale(1.02);
}

.attempt-slot.wrong {
  background: rgba(251, 113, 133, 0.1);
  border: 1px solid var(--danger);
  color: var(--danger);
}

.guess-content {
  display: flex;
  width: 100%;
  align-items: center;
}

.g-title { font-weight: 900; flex: 1; }
.g-artist { font-size: 0.8rem; opacity: 0.7; margin-left: 10px; }
.g-icon { margin-left: auto; font-weight: 900; }

.placeholder {
  opacity: 0.3;
  font-weight: 600;
  letter-spacing: 1px;
}

.search-input-wrapper {
  width: 100%;
  height: 100%;
}

.inline-search-input {
  width: 100%;
  height: 100%;
  background: transparent;
  border: none;
  outline: none;
  color: var(--text);
  font-size: 1rem;
  font-weight: 600;
  padding: 0 20px;
}

.inline-search-input::placeholder {
  color: var(--muted);
  opacity: 0.5;
}

.suggestions-dropdown {
  margin-top: 10px;
  width: 100%;
}

.hint-trigger-area {
  display: flex;
  justify-content: center;
  margin-top: 15px;
}

.hint-link {
  background: none;
  border: none;
  color: var(--accent);
  cursor: pointer;
  font-size: 0.95rem;
  font-weight: 700;
  opacity: 0.8;
  display: flex;
  align-items: center;
  gap: 6px;
}
.hint-link:hover { opacity: 1; text-decoration: underline; }

/* Hint Modal Overlay Styles */
.hint-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.7);
  backdrop-filter: blur(5px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  padding: 20px;
}

.hint-card {
  width: 100%;
  max-width: 400px;
  background: #111536;
  border: 1px solid var(--accent);
  box-shadow: 0 0 40px rgba(56, 189, 248, 0.3);
  animation: modalIn 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275);
}

.hint-title { margin: 0; color: var(--accent); font-weight: 900; }
.close-hint { background: none; border: none; color: white; font-size: 1.2rem; cursor: pointer; }

.hint-content { text-align: center; padding: 15px 0; }
.hint-text { font-size: 1.1rem; line-height: 1.6; font-weight: 600; color: #fff; }
.hint-footer { font-size: 0.75rem; color: var(--muted); margin-top: 15px; font-style: italic; }

.hint-locked { text-align: center; padding: 20px 0; opacity: 0.6; }
.lock-emoji { font-size: 2rem; display: block; margin-bottom: 10px; }

.suggestions {
  background: #1a1a1a;
  border: 1px solid var(--border);
  border-radius: 12px;
  margin-top: 10px;
  list-style: none;
  padding: 0;
  overflow: hidden;
}

.suggestions li {
  padding: 15px 20px;
  cursor: pointer;
  border-bottom: 1px solid rgba(255,255,255,0.05);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.suggestions li:hover { background: var(--primary); color: white; }

.s-title { font-weight: 800; }
.s-artist { font-size: 0.8rem; opacity: 0.6; display: block; }

.result-box {
  text-align: center;
  padding: 15px;
  border-radius: 12px;
  font-weight: 800;
  margin-bottom: 20px;
}
.result-box.win { background: rgba(74, 222, 128, 0.1); color: var(--success); border: 1px solid var(--success); }
.result-box.lose { background: rgba(231, 76, 60, 0.1); color: var(--danger); border: 1px solid var(--danger); }

/* Animations */
.slide-down-enter-active, .slide-down-leave-active { transition: all 0.3s ease; }
.slide-down-enter-from, .slide-down-leave-to { opacity: 0; transform: translateY(-20px); }

.fade-enter-active, .fade-leave-active { transition: opacity 0.3s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }

@keyframes modalIn {
  from { transform: scale(0.9); opacity: 0; }
  to { transform: scale(1); opacity: 1; }
}
</style>