<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useAuthStore } from '../stores/auth'
import { useSongStore } from '../stores/songs'
import Fuse from 'fuse.js'

const props = defineProps({
  correctSongId: String,
  correctTitle: String,
  correctArtist: String,
  lyrics: String,
  startTime: Number,
  challengeDate: { type: String, default: null }, // YYYY-MM-DD
  mode: { type: String, default: 'daily' }, // 'daily' | 'archive'
})

const emit = defineEmits(['game-over', 'guess-made'])

const auth = useAuthStore()
const songStore = useSongStore()

// --- State ---
const searchQuery = ref('')
const guesses = ref([])
const maxGuesses = 6
const gameStatus = ref('playing')

// --- Fuzzy Search Engine ---
let fuse = null
const fuseOptions = {
  keys: ['title', 'artist'],
  threshold: 0.4,
  distance: 100,
  ignoreLocation: true,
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
        guesses: guesses.value.map((g) => g.title),
        solved: won,
        score: score,
        challenge_date: props.challengeDate,
        mode: props.mode,
      }),
    })
  } catch (err) {
    console.error('Failed to save stats:', err)
  }
}
</script>

<template>
  <div class="attempts-container card">
    <header class="attempts-header">
      <h3 class="section-title">Your Attempts ({{ guesses.length }}/6)</h3>
      <div v-if="props.startTime && gameStatus === 'playing'" class="timer">
        {{ ((Date.now() - props.startTime) / 1000).toFixed(1) }}s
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
          <span class="g-icon">{{ guesses[n-1].status === 'correct' ? 'Correct' : 'Wrong' }}</span>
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
        <div v-if="filteredSongs.length && gameStatus === 'playing'"
             class="suggestions-dropdown"
             :style="{ top: `${guesses.length * 66 + 62}px` }">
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
      <div v-if="gameStatus === 'won'" class="result-box win">🎉 Congratulations! You guessed it right.</div>
      <div v-else-if="gameStatus === 'lost'" class="result-box lose">💀 Out of tries. It was "{{ correctTitle }}"</div>
    </Transition>


  </div>
</template>

<style scoped>
.attempts-container {
  padding: 24px;
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid var(--border);
  border-radius: 20px;
  width: 100%;
  overflow: visible;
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
  position: relative;
  overflow: visible;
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
  position: absolute;
  left: 0;
  right: 0;
  z-index: 9999;
  margin-top: 0;
}

/* Suggestions Styles */
.suggestions {
  background: #1a1a1a;
  border: 1px solid var(--border);
  border-radius: 12px;
  list-style: none;
  padding: 0;
  overflow-y: auto;
  max-height: 300px;
  box-shadow: 0 10px 40px rgba(0,0,0,0.5);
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

@media (max-width: 768px) {
  .attempts-container {
    padding: 20px;
  }
  .section-title {
    font-size: 0.9rem;
  }
  .attempt-slot {
    height: 48px;
    padding: 0 16px;
  }
  .g-title {
    font-size: 0.9rem;
  }
  .g-artist {
    font-size: 0.75rem;
  }
  .inline-search-input {
    font-size: 0.9rem;
    padding: 0 16px;
  }
}

@media (max-width: 520px) {
  .attempts-container {
    padding: 16px;
  }
  .section-title {
    font-size: 0.85rem;
  }
  .timer {
    font-size: 0.85rem;
  }
  .attempt-slot {
    height: 44px;
    padding: 0 12px;
    font-size: 0.85rem;
  }
  .g-title {
    font-size: 0.85rem;
  }
  .g-artist {
    font-size: 0.7rem;
  }
  .inline-search-input {
    font-size: 0.85rem;
    padding: 0 12px;
  }
  .suggestions li {
    padding: 12px 16px;
  }
  .s-title {
    font-size: 0.9rem;
  }
  .s-artist {
    font-size: 0.75rem;
  }
}
</style>
