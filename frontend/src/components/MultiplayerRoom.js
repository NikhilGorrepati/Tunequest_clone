import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import multiplayerService from '../services/multiplayerService'
import { SongMatcher } from '../services/SongMatcher'
import { useSongStore } from '../stores/songs'
import StemPlayer from './StemPlayer.vue'

export default {
  components: {
    StemPlayer
  },
  props: ['room', 'playerId', 'username'],
  emits: ['leave'],
  setup(props, { emit }) {
    const songStore = useSongStore()
    const songMatcher = ref(null)

    // Game State
    const currentGuess = ref('')
    const guessHistory = ref([])
    const gameFeed = ref([])
    const timeRemaining = ref(180)
    const gameTimer = ref(null)
    const currentSong = ref(null)

    // Progression data (from original)
    const progression = [
      { d: 2,  m: { drums: 1.0, bass: 0,   other: 0,   vocals: 0   } },
      { d: 4,  m: { drums: 1.0, bass: 1.0, other: 0,   vocals: 0   } },
      { d: 6,  m: { drums: 1.0, bass: 1.0, other: 1.0, vocals: 0   } },
      { d: 8,  m: { drums: 1.0, bass: 1.0, other: 1.0, vocals: 0.4 } },
      { d: 10, m: { drums: 1.0, bass: 1.0, other: 1.0, vocals: 1.0 } },
      { d: 10, m: { drums: 1.0, bass: 1.0, other: 1.0, vocals: 1.0 } }
    ]

    // Computeds
    const isHost = computed(() => props.room.host_id === props.playerId)
    const currentPlayer = computed(() => props.room.players.find(p => p.player_id === props.playerId))
    const sortedPlayers = computed(() => [...props.room.players].sort((a, b) => (b.score || 0) - (a.score || 0)))
    const playerHasSolved = computed(() => currentPlayer.value?.solved)
    const canMakeGuess = computed(() => (currentPlayer.value?.guesses_count || 0) < 6 && timeRemaining.value > 0)
    const unlockedTracks = computed(() => props.room.game_mode === 'cooperative' ? props.room.shared_unlocked_tracks || ['drums'] : currentPlayer.value?.unlocked_tracks || ['drums'])
    const currentProgression = computed(() => progression[Math.min((currentPlayer.value?.information_level || 1) - 1, 5)])
    const suggestedSongs = computed(() => (songMatcher.value && currentGuess.value.length >= 2) ? songMatcher.value.search(currentGuess.value, 5) : [])
    const displayedHistory = computed(() => props.room.game_mode === 'cooperative' ? props.room.shared_guess_history || [] : guessHistory.value)
    const formattedTime = computed(() => `${Math.floor(timeRemaining.value / 60)}:${(timeRemaining.value % 60).toString().padStart(2, '0')}`)
    const statusClass = computed(() => `status-${props.room.status}`)
    const statusText = computed(() => props.room.status === 'playing' ? 'In Progress' : 'Finishing...')

    // Current song data formatted for StemPlayer
    const currentSongData = computed(() => {
      if (!currentSong.value) return null
      return {
        _id: currentSong.value.id,
        id: currentSong.value.id,
        title: currentSong.value.title,
        artist: currentSong.value.artist,
        stems: currentSong.value.stems || {}
      }
    })

    const currentGuessCount = computed(() => {
      if (props.room.game_mode === 'cooperative') {
        // In cooperative mode, use shared guess count
        return props.room.shared_guesses_count || guessHistory.value.length || 0
      } else {
        // In competitive mode, use individual player's guess count
        return currentPlayer.value?.guesses_count || 0
      }
    })

    // Actions
    const startGame = () => multiplayerService.startGame()
    const changeGameMode = (mode) => {
      console.log('changeGameMode called:', mode, 'isHost:', isHost.value, 'status:', props.room.status)
      if (isHost.value && props.room.status === 'waiting') {
        console.log('Sending CHANGE_GAME_MODE to server')
        multiplayerService.changeGameMode(mode)
      } else {
        console.log('Cannot change mode - not host or game not waiting')
      }
    }
    const submitGuessFromSearch = (song) => { multiplayerService.submitGuess(song.title, 180 - timeRemaining.value); currentGuess.value = ''; }
    const handleEnterKey = () => suggestedSongs.value.length ? submitGuessFromSearch(suggestedSongs.value[0]) : (currentGuess.value.trim() && submitGuessFromSearch({ title: currentGuess.value }))
    const copyRoomCode = () => { navigator.clipboard.writeText(props.room.code); alert('Code Copied!'); }

    onMounted(async () => {
      await songStore.fetchTitles()
      multiplayerService.on('GAME_STARTED', (payload) => {
        console.log('GAME_STARTED payload:', payload)
        // Backend sends stems and song_info separately
        currentSong.value = {
          id: payload.song_id,
          title: payload.song_info?.title || 'Unknown',
          artist: payload.song_info?.artist || 'Unknown',
          stems: payload.stems || {}
        }
        console.log('Current song set to:', currentSong.value)
        props.room.status = 'playing'
        timeRemaining.value = 180
        gameTimer.value = setInterval(() => { if (timeRemaining.value > 0) timeRemaining.value-- }, 1000)
      })
      multiplayerService.on('PLAYER_PROGRESS', (p) => {
        const target = props.room.players.find(player => player.player_id === p.player_id)
        if (target) Object.assign(target, p)
        
        // In cooperative mode, add ALL guesses to history for everyone
        // In competitive mode, only add own guesses
        if (props.room.game_mode === 'cooperative' || p.player_id === props.playerId) {
          guessHistory.value.push({ text: p.guess, correct: p.is_correct })
        }
        
        gameFeed.value.unshift({
          type: p.is_correct ? 'success' : 'error',
          message: p.is_correct ? `🎉 ${p.username} solved it!` : `❌ ${p.username} guessed wrong`
        })
        if (gameFeed.value.length > 10) gameFeed.value.pop()
      })
      multiplayerService.on('NEXT_SONG', (payload) => {
        console.log('NEXT_SONG received:', payload)
        Object.assign(props.room, payload.room)
        
        // Try to find song info from the song store if not provided
        let songTitle = 'Unknown'
        let songArtist = 'Unknown'
        
        if (payload.song_info) {
          songTitle = payload.song_info.title
          songArtist = payload.song_info.artist
        } else if (payload.song_id && songStore.songTitles.length > 0) {
          // Try to find in song store
          const foundSong = songStore.songTitles.find(s => s.id === payload.song_id)
          if (foundSong) {
            songTitle = foundSong.title
            songArtist = foundSong.artist
          }
        }
        
        currentSong.value = {
          id: payload.song_id,
          title: songTitle,
          artist: songArtist,
          stems: payload.stems || {}
        }
        console.log('Next song set to:', currentSong.value)
        timeRemaining.value = 180
        guessHistory.value = []
      })
      multiplayerService.on('ROUND_FINISHED', () => { 
        props.room.status = 'finished'
        clearInterval(gameTimer.value)
      })
    })

    watch(() => songStore.songTitles, (newList) => {
      if (newList.length > 0) songMatcher.value = new SongMatcher([...newList])
    }, { immediate: true })

    watch(() => currentSongData.value, (newData) => {
      console.log('currentSongData changed:', newData)
    }, { immediate: true })

    onUnmounted(() => { 
      clearInterval(gameTimer.value)
    })

    return {
      songMatcher,
      currentGuess,
      guessHistory,
      gameFeed,
      timeRemaining,
      gameTimer,
      currentSong,
      isHost,
      currentPlayer,
      sortedPlayers,
      playerHasSolved,
      canMakeGuess,
      unlockedTracks,
      currentProgression,
      suggestedSongs,
      displayedHistory,
      formattedTime,
      statusClass,
      statusText,
      currentSongData,
      currentGuessCount,
      startGame,
      changeGameMode,
      submitGuessFromSearch,
      handleEnterKey,
      copyRoomCode
    }
  }
}