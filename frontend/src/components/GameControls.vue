<script setup>
import { ref, computed, onMounted } from 'vue'
import { useAuthStore } from '../stores/auth'

const props = defineProps({
  correctSongId: String,
  correctTitle: String
})

const emit = defineEmits(['game-over'])
const auth = useAuthStore()

// State
const searchQuery = ref('')
const allSongs = ref([])
const guesses = ref([])
const maxGuesses = 6
const gameStatus = ref('playing') // 'playing', 'won', 'lost'

// Fetch song list for autocomplete
onMounted(async () => {
  const res = await fetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/songs/titles`)
  allSongs.value = await res.json()
})

// Filter songs based on search
const filteredSongs = computed(() => {
  if (searchQuery.value.length < 2) return []
  return allSongs.value.filter(s => 
    s.title.toLowerCase().includes(searchQuery.value.toLowerCase()) ||
    s.artist.toLowerCase().includes(searchQuery.value.toLowerCase())
  ).slice(0, 5) // Limit to 5 results
})

// Submit Guess Logic
const handleGuess = (song) => {
  if (gameStatus.value !== 'playing') return

  const isCorrect = song.title === props.correctTitle
  
  guesses.value.push({
    title: song.title,
    artist: song.artist,
    status: isCorrect ? 'correct' : 'wrong'
  })

  searchQuery.value = '' // Reset search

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

const saveStats = async (won) => {
  if (!auth.token) return // Don't save if not logged in

  const score = won ? (maxGuesses - guesses.value.length + 1) * 100 : 0
  
  await fetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/game/submit`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${auth.token}`
    },
    body: JSON.stringify({
      song_id: props.correctSongId, // You might need to adjust based on your model linking
      time_taken: 0, // Implement timer later
      guesses: guesses.value.map(g => g.title),
      solved: won,
      score: score
    })
  })
}
</script>

<template>
  <div class="game-controls">
    <!-- Status Message -->
    <div v-if="gameStatus === 'won'" class="result win">🎉 You got it!</div>
    <div v-if="gameStatus === 'lost'" class="result lose">💀 Game Over. It was {{ correctTitle }}</div>

    <!-- Guess History -->
    <div class="guesses">
      <div v-for="(guess, i) in guesses" :key="i" :class="['guess-box', guess.status]">
        {{ guess.title }} - {{ guess.artist }}
      </div>
      <!-- Empty slots -->
      <div v-for="n in (maxGuesses - guesses.length)" :key="'empty'+n" class="guess-box empty"></div>
    </div>

    <!-- Search Input -->
    <div v-if="gameStatus === 'playing'" class="search-wrapper">
      <input 
        v-model="searchQuery" 
        placeholder="Search for the song..." 
        class="search-input"
      />
      <!-- Autocomplete Dropdown -->
      <ul v-if="filteredSongs.length" class="suggestions">
        <li v-for="song in filteredSongs" :key="song.id" @click="handleGuess(song)">
          {{ song.title }} <span class="artist">by {{ song.artist }}</span>
        </li>
      </ul>
    </div>
  </div>
</template>

<style scoped>
.game-controls { max-width: 500px; margin: 2rem auto; width: 100%; }
.search-wrapper { position: relative; }
.search-input { width: 100%; padding: 12px; border-radius: 8px; border: 1px solid #444; background: #222; color: white; font-size: 1.1rem; }
.suggestions { position: absolute; width: 100%; background: #333; list-style: none; padding: 0; margin: 5px 0; border-radius: 8px; z-index: 10; border: 1px solid #444; }
.suggestions li { padding: 10px; cursor: pointer; border-bottom: 1px solid #444; }
.suggestions li:hover { background: #41b883; color: black; }
.artist { font-size: 0.8rem; color: #aaa; }
.suggestions li:hover .artist { color: #333; }

.guesses { display: flex; flex-direction: column; gap: 8px; margin-bottom: 20px; }
.guess-box { padding: 10px; border: 1px solid #444; border-radius: 4px; background: #222; text-align: center; }
.guess-box.correct { background: #41b883; color: black; border-color: #41b883; }
.guess-box.wrong { background: #e74c3c; border-color: #c0392b; }
.guess-box.empty { height: 42px; background: rgba(255,255,255,0.05); }

.result { text-align: center; font-size: 1.5rem; font-weight: bold; margin-bottom: 1rem; }
.win { color: #41b883; }
.lose { color: #e74c3c; }
</style>