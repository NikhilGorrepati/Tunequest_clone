import { ref, computed, onMounted, watch } from 'vue'
import { useAuthStore } from '../stores/auth'
import { useSongStore } from '../stores/songs'
import Fuse from 'fuse.js'

export default {
  props: {
    correctSongId: String,
    correctTitle: String,
    correctArtist: String, // Added for hint logic
    lyrics: String,        // Added for hint logic
    startTime: Number,
    challengeDate: String,
    mode: String
  },
  emits: ['game-over', 'guess-made'],
  setup(props, { emit }) {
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
      const basePotential = 100
      const accuracyBonus = (maxGuesses - guessCount) * 10 // 0-50 bonus points
      const timePenalty = Math.min(Math.round(timeTakenSeconds * 0.5), 50) // max 50 point penalty
      const finalScore = basePotential + accuracyBonus - timePenalty
      return Math.max(finalScore, 10) 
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
            guesses: guesses.value.map(g => g.title),
            solved: won,
            score: score,
            challenge_date: props.challengeDate,
            mode: props.mode
          })
        })
      } catch (err) { console.error("Failed to save stats:", err) }
    }

    return {
      props,
      searchQuery,
      guesses,
      maxGuesses,
      gameStatus,
      filteredSongs,
      handleGuess,
      handleEnter,
      Date
    }
  }
}
