<template>
  <div class="multiplayer-room">
    <!-- 1. ROOM BOX AT THE TOP -->
    <header class="room-header-large mb-8">
      <div class="header-main">
        <span class="text-xs uppercase tracking-widest text-muted">Room Code</span>
        <h1 class="room-code-display">{{ room.code }}</h1>
        <div class="header-badges">
          <span class="badge badge-lg">👥 {{ room.player_count }} Players</span>
          <span class="badge badge-lg" :class="statusClass">{{ statusText }}</span>
          <span class="badge badge-lg border-accent text-accent">{{ room.game_mode.toUpperCase() }}</span>
        </div>
      </div>
      <div class="header-actions">
        <button class="btn btn-ghost btn-lg mr-3" @click="copyRoomCode">Copy</button>
        <button class="btn btn-ghost btn-lg border-danger text-danger" @click="$emit('leave')"> Leave</button>
      </div>
    </header>

    <!-- 2. MAIN GRID -->
    <div class="main-layout-grid">
      <aside class="card leaderboard-card">
        <div class="card-pad">
          <h2 class="section-title">🏆 Leaderboard</h2>
          <div class="players-list-large">
            <div v-for="(player, index) in sortedPlayers" :key="player.player_id" 
                 class="player-row-large" :class="{ 'is-you': player.player_id === playerId, 'has-solved': player.solved }">
              <div class="p-rank">{{ index + 1 }}</div>
              <div class="p-info">
                <div class="p-name">{{ player.username }} <span v-if="player.player_id === room.host_id"></span></div>
                <div class="p-meta">{{ player.score }} pts • {{ player.guesses_count }}/6 guesses</div>
              </div>
              <div v-if="player.solved" class="p-status"></div>
            </div>
          </div>
        </div>
      </aside>

      <main class="card game-card">
        <div class="card-pad">
          <div v-if="room.status === 'playing'" class="game-engine">
            <div class="game-top-bar flex-between mb-8">
              <div>
                <h2 class="m-0">Song {{ (room.current_song_index || 0) + 1 }} / 5</h2>
                <p class="text-accent text-lg font-bold" v-if="room.game_mode === 'cooperative'">Team Effort</p>
              </div>
              <div class="timer-display-giant" :class="{ 'critical': timeRemaining < 30 }">{{ formattedTime }}</div>
            </div>

            <div class="mixer-section-large mb-8">
              <button class="btn btn-primary btn-giant w-full mb-8" @click="togglePlay" :disabled="audioLoading">
                {{ isPlaying ? '⏸ STOP AUDIO' : '▶ PLAY CLIP' }}
              </button>
              <div class="mixer-grid-large">
                <div v-for="track in tracks" :key="track" class="stem-box" :class="{ 'locked': !unlockedTracks.includes(track) }">
                  <div class="stem-label-large"><span>{{ track }}</span><span v-if="!unlockedTracks.includes(track)">🔒</span></div>
                  <input type="range" min="0" max="1" step="0.1" v-model="volumes[track]" :disabled="!unlockedTracks.includes(track)" @input="handleVolumeChange(track)" class="giant-slider" />
                </div>
              </div>
            </div>

            <!-- GUESS AREA WITH FIXED DROPDOWN -->
           <div class="guess-area-large relative">
  <div v-if="!playerHasSolved && canMakeGuess" class="relative w-full">
    <input
      v-model="currentGuess"
      type="text"
      class="input giant-input"
      :placeholder="getGuessingPlaceholder()"
      @keyup.enter="handleEnterKey"
      autocomplete="off"
    />
    <!-- FUZZY LIST: Ensure it's inside the 'relative' div -->
    <ul v-if="suggestedSongs.length && currentGuess.length >= 2" class="giant-suggestions">
      <li v-for="song in suggestedSongs" :key="song.id" @click="submitGuessFromSearch(song)">
        <span class="s-title">{{ song.title }}</span>
        <span class="s-artist text-muted">{{ song.artist }}</span>
      </li>
    </ul>
  </div>
  <div v-else-if="playerHasSolved" class="status-msg success-glow">CORRECT! WAITING...</div>
  <div v-else class="status-msg text-danger">OUT OF TRIES</div>
</div>

            <div class="activity-footer mt-8">
               <div class="footer-box">
                 <h4 class="text-muted uppercase text-xs mb-3">History</h4>
                 <div class="history-pills">
                   <span v-for="(g, i) in displayedHistory" :key="i" class="badge badge-lg" :class="g.correct ? 'border-success' : 'border-danger'">{{ g.guess || g.text }}</span>
                 </div>
               </div>
               <!-- Inside <div class="activity-footer"> -->
<div class="footer-box">
  <h4 class="text-muted uppercase text-xs mb-3">History</h4>
  <div class="history-pills">
    <span 
      v-for="(g, i) in displayedHistory" :key="i" 
      class="badge badge-lg" 
      :class="g.correct ? 'border-success text-success' : 'border-danger text-danger'"
    >
      {{ g.guess || g.text }} {{ g.correct ? 'correct' : 'wrong' }}
    </span>
  </div>
</div>
            </div>
          </div>

          <div v-else-if="room.status === 'waiting'" class="py-12 text-center">
             <h1 class="giant-text mb-4">⏳ Waiting...</h1>
             <button v-if="isHost" class="btn btn-primary btn-giant w-full max-w-lg" @click="startGame" :disabled="room.player_count < 2">START GAME</button>
             <p v-else class="text-accent text-2xl animate-pulse">Host is preparing the quest!</p>
          </div>
          <div v-else class="py-12 text-center"><h1 class="giant-text text-accent">Quest Over!</h1><button class="btn btn-primary btn-lg mt-6" @click="$emit('leave')">Back to Lobby</button></div>
        </div>
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import multiplayerService from '../services/multiplayerService'
import { SongMatcher } from '../services/SongMatcher'
import { useSongStore } from '../stores/songs'

const props = defineProps(['room', 'playerId', 'username'])
const emit = defineEmits(['leave'])
const songStore = useSongStore()
const songMatcher = ref(null)
const currentGuess = ref('')
const guessHistory = ref([])
const gameFeed = ref([])
const isPlaying = ref(false)
const audioLoading = ref(false)
const timeRemaining = ref(180)
const gameTimer = ref(null)
const playbackTimeout = ref(null)
const tracks = ['drums', 'bass', 'other', 'vocals']
const volumes = ref({ vocals: 1, drums: 1, bass: 1, other: 1 })
const audioElements = ref({})

const progression = [
  { duration: 2, multipliers: { drums: 1.0, bass: 0, other: 0, vocals: 0 } },
  { duration: 4, multipliers: { drums: 1.0, bass: 1.0, other: 0, vocals: 0 } },
  { duration: 6, multipliers: { drums: 1.0, bass: 1.0, other: 1.0, vocals: 0 } },
  { duration: 8, multipliers: { drums: 1.0, bass: 1.0, other: 1.0, vocals: 0.5 } },
  { duration: 10, multipliers: { drums: 1.0, bass: 1.0, other: 1.0, vocals: 1.0 } },
  { duration: 10, multipliers: { drums: 1.0, bass: 1.0, other: 1.0, vocals: 1.0 } },
]

const isHost = computed(() => props.room.host_id === props.playerId)
const currentPlayer = computed(() => props.room.players.find(p => p.player_id === props.playerId))
const sortedPlayers = computed(() => [...props.room.players].sort((a, b) => b.score - a.score))
const playerHasSolved = computed(() => currentPlayer.value?.solved)
const canMakeGuess = computed(() => (currentPlayer.value?.guesses_count || 0) < 6 && timeRemaining.value > 0)
const unlockedTracks = computed(() => props.room.game_mode === 'cooperative' ? props.room.shared_unlocked_tracks || ['drums'] : currentPlayer.value?.unlocked_tracks || ['drums'])
const currentProgression = computed(() => progression[Math.min((currentPlayer.value?.information_level || 1) - 1, 5)])
const suggestedSongs = computed(() => (songMatcher.value && currentGuess.value.length >= 2) ? songMatcher.value.search(currentGuess.value, 5) : [])
const displayedHistory = computed(() => props.room.game_mode === 'cooperative' ? props.room.shared_guess_history || [] : guessHistory.value)
const formattedTime = computed(() => `${Math.floor(timeRemaining.value / 60)}:${(timeRemaining.value % 60).toString().padStart(2, '0')}`)
const statusClass = computed(() => `status-${props.room.status}`)
const statusText = computed(() => props.room.status === 'playing' ? 'In Progress' : props.room.status)

const startGame = () => multiplayerService.startGame()
const togglePlay = () => isPlaying.value ? stopPlayback() : startPlayback()

const startPlayback = () => {
  isPlaying.value = true
  const stage = currentProgression.value
  tracks.forEach(track => {
    const audio = audioElements.value[track]
    if (audio) {
      audio.volume = unlockedTracks.value.includes(track) ? (volumes.value[track] * stage.multipliers[track]) : 0
      audio.currentTime = 0
      audio.play().catch(() => {})
    }
  })
  playbackTimeout.value = setTimeout(() => stopPlayback(), stage.duration * 1000)
}

const stopPlayback = () => {
  isPlaying.value = false
  if (playbackTimeout.value) clearTimeout(playbackTimeout.value)
  tracks.forEach(t => { if (audioElements.value[t]) { audioElements.value[t].pause(); audioElements.value[t].currentTime = 0; } })
}

const handleVolumeChange = (track) => { if (props.room.game_mode === 'cooperative') multiplayerService.muteTrack(track, volumes.value[track]); }
const submitGuessFromSearch = (song) => { multiplayerService.submitGuess(song.title, 180 - timeRemaining.value); currentGuess.value = ''; }
const handleEnterKey = () => suggestedSongs.value.length ? submitGuessFromSearch(suggestedSongs.value[0]) : (currentGuess.value.trim() && submitGuessFromSearch({ title: currentGuess.value }))
const getGuessingPlaceholder = () => timeRemaining.value <= 0 ? "Time's up!" : "Search song or artist..."
const copyRoomCode = () => { navigator.clipboard.writeText(props.room.code); alert('Copied!'); }

const onGameStarted = (payload) => {
  tracks.forEach(t => audioElements.value[t] = new Audio(payload.stems[t]))
  props.room.status = 'playing'; timeRemaining.value = 180
  gameTimer.value = setInterval(() => { if (timeRemaining.value > 0) timeRemaining.value-- }, 1000)
}

const onPlayerProgress = (p) => {
  // 1. Update the local data for the player in the leaderboard
  const target = props.room.players.find(player => player.player_id === p.player_id)
  if (target) Object.assign(target, p)
  
  // 2. Cooperative mode sync (unchanged)
  if (p.game_mode === 'cooperative') {
    props.room.shared_guesses_count = p.shared_guesses_count
    props.room.shared_information_level = p.shared_information_level
    props.room.shared_unlocked_tracks = p.shared_unlocked_tracks
    props.room.shared_guess_history = p.shared_guess_history
    props.room.team_score = p.team_score
  }

  // 3. Personal History Update
  if (p.player_id === props.playerId) {
    guessHistory.value.push({ text: p.guess, correct: p.is_correct })
  }

  // 4. IMPROVED FEED MESSAGE
  const message = p.is_correct 
    ? ` ${p.username} solved it correctly!` 
    : ` ${p.username} guessed "${p.guess}" (Wrong Guess)`

  gameFeed.value.unshift({
    type: p.is_correct ? 'success' : 'error', // Using 'error' for red color
    message: message
  })
}

watch(() => songStore.songTitles, (newList) => {
  if (newList.length > 0) songMatcher.value = new SongMatcher([...newList])
}, { immediate: true })

onMounted(async () => {
  await songStore.fetchTitles()
  multiplayerService.on('GAME_STARTED', onGameStarted)
  multiplayerService.on('PLAYER_PROGRESS', onPlayerProgress)
  multiplayerService.on('NEXT_SONG', (payload) => {
    stopPlayback(); Object.assign(props.room, payload.room); timeRemaining.value = 180; guessHistory.value = []
    tracks.forEach(t => { if (audioElements.value[t]) audioElements.value[t].src = payload.stems[t] })
  })
  multiplayerService.on('ROUND_FINISHED', () => { props.room.status = 'finished'; clearInterval(gameTimer.value); stopPlayback(); })
})

onUnmounted(() => { clearInterval(gameTimer.value); stopPlayback(); })
</script>
<style scoped>
/* --- 1. CORE LAYOUT & TYPOGRAPHY --- */
.multiplayer-room {
  width: 100%;
  max-width: 1400px;
  margin: 0 auto;
  font-size: 1.1rem;
  padding-bottom: 40px;
}

/* --- 2. ROOM HEADER (TOP BOX) --- */
.room-header-large {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: rgba(255, 255, 255, 0.05);
  padding: 30px 40px;
  border-radius: var(--r-lg);
  border: 1px solid var(--border);
  backdrop-filter: blur(10px);
}

.room-code-display {
  font-size: 4rem; /* Giant Room Code */
  font-weight: 950;
  margin: 0;
  line-height: 1;
  letter-spacing: -2px;
  color: var(--accent);
}

.header-badges {
  display: flex;
  gap: 12px;
  margin-top: 10px;
}

.badge-lg {
  padding: 10px 18px;
  font-size: 1.1rem;
  font-weight: 800;
}

/* --- 3. MAIN CENTERED GRID --- */
.main-layout-grid {
  display: grid;
  grid-template-columns: 420px 1fr; /* Wider leaderboard */
  gap: 30px;
  align-items: stretch; /* Keep heights equal */
  margin-top: 30px;
}

/* Ensure the game card doesn't hide the search dropdown */
.game-card {
  overflow: visible !important; 
  display: flex;
  flex-direction: column;
}

/* --- 4. LEADERBOARD --- */
.section-title {
  font-size: 2rem;
  font-weight: 950;
  margin-bottom: 25px;
}

.player-row-large {
  display: flex;
  align-items: center;
  gap: 20px;
  padding: 24px;
  background: rgba(255, 255, 255, 0.03);
  border-radius: var(--r-md);
  margin-bottom: 15px;
  border: 1px solid rgba(255,255,255,0.05);
}

.player-row-large.is-you {
  border-color: var(--accent);
  background: rgba(56, 189, 248, 0.1);
  box-shadow: 0 0 20px rgba(56, 189, 248, 0.1);
}

.p-rank { font-size: 2rem; font-weight: 950; color: var(--muted); width: 40px; }
.p-name { font-size: 1.4rem; font-weight: 900; }
.p-meta { font-size: 1.1rem; color: var(--muted); margin-top: 4px; }
.p-status { font-size: 1.5rem; margin-left: auto; }

/* --- 5. GAME ENGINE TYPOGRAPHY --- */
.timer-display-giant {
  font-size: 4.5rem; /* Massive Timer */
  font-weight: 950;
  font-family: 'Courier New', monospace;
  color: var(--text);
  line-height: 1;
}
/* Update/Add these in your CSS section */
.feed-item-large.success { 
  border-left-color: var(--success); 
  color: var(--success); 
}

.feed-item-large.error { 
  border-left-color: var(--danger); 
  color: var(--danger); 
  background: rgba(251, 113, 133, 0.05); /* Very subtle red background */
}

/* Ensure history badges look like buttons/pills */
.history-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.badge.border-danger {
  border: 1px solid var(--danger) !important;
  color: var(--danger) !important;
}

.badge.border-success {
  border: 1px solid var(--success) !important;
  color: var(--success) !important;
}

.timer-display-giant.critical { 
  color: var(--danger); 
  text-shadow: 0 0 30px rgba(251, 113, 133, 0.6); 
}

.btn-giant {
  font-size: 1.8rem;
  padding: 30px;
  font-weight: 950;
  border-radius: var(--r-lg);
  box-shadow: 0 10px 40px rgba(124, 108, 255, 0.3);
}

.mixer-grid-large {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 30px;
}

.stem-box {
  background: rgba(0, 0, 0, 0.3);
  padding: 25px;
  border-radius: var(--r-md);
  border: 1px solid rgba(255,255,255,0.05);
}

.stem-box.locked { opacity: 0.15; filter: grayscale(1); }

.stem-label-large {
  display: flex;
  justify-content: space-between;
  font-weight: 900;
  text-transform: uppercase;
  font-size: 1.1rem;
  margin-bottom: 20px;
  letter-spacing: 2px;
}

.giant-slider {
  width: 100%;
  height: 14px;
  cursor: pointer;
}

/* --- 6. GIANT INPUT & FUZZY SEARCH --- */
.guess-area-large {
  position: relative;
  width: 100%;
}

.giant-input {
  height: 90px;
  font-size: 2.2rem; /* Massive input text */
  font-weight: 800;
  padding: 0 40px;
  text-align: center;
  border-width: 4px;
  border-color: var(--border);
  background: rgba(0,0,0,0.4);
  width: 100%;
}

.giant-input:focus {
  border-color: var(--accent);
  box-shadow: 0 0 30px rgba(34, 211, 238, 0.2);
}

.giant-suggestions {
  position: absolute;
  top: 100%; /* Drops down below input */
  left: 0;
  right: 0;
  background: #0b102e; /* Deep space dark */
  border: 3px solid var(--accent);
  border-radius: var(--r-md);
  z-index: 99999; /* ABOVE EVERYTHING */
  margin-top: 12px;
  list-style: none;
  padding: 0;
  max-height: 400px;
  overflow-y: auto;
  box-shadow: 0 25px 80px rgba(0, 0, 0, 0.9);
}

.giant-suggestions li {
  padding: 25px 40px;
  font-size: 1.6rem; /* Huge readable results */
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
  cursor: pointer;
  display: flex;
  flex-direction: column;
  text-align: left;
}

.giant-suggestions li:hover {
  background: var(--accent);
  color: #000;
}

.s-title { font-weight: 950; }
.s-artist { font-size: 1.1rem; opacity: 0.8; }

.status-msg {
  font-size: 2.5rem;
  font-weight: 950;
  text-align: center;
  padding: 30px;
}

.success-glow { 
  color: var(--success); 
  text-shadow: 0 0 30px rgba(74, 222, 128, 0.5); 
}

/* --- 7. FOOTER ACTIVITY --- */
.activity-footer {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 25px;
}

.footer-box {
  background: rgba(0, 0, 0, 0.2);
  padding: 25px;
  border-radius: var(--r-md);
  min-height: 180px;
}

.feed-item-large {
  font-size: 1.2rem;
  margin-bottom: 12px;
  padding-left: 15px;
  border-left: 4px solid var(--accent);
}

/* --- 8. ANIMATIONS & UTILS --- */
.giant-text { font-size: 4rem; font-weight: 950; line-height: 1.1; }

.animate-pulse { animation: pulse 2s infinite; }
@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.5; } }

@media (max-width: 1200px) {
  .main-layout-grid { grid-template-columns: 1fr; }
  .room-header-large { flex-direction: column; text-align: center; gap: 25px; }
  .timer-display-giant { font-size: 3rem; }
}
</style>