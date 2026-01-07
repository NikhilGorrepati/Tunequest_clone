<template>
  <div class="multiplayer-room">
    <!-- 1. GLOBAL HEADER -->
    <header class="room-header-large mb-6">
      <div class="header-main">
        <span class="text-xs uppercase tracking-widest text-muted">
          {{ room.status === 'waiting' ? 'Multiplayer Lobby' : 'Set List: 5 Songs' }}
        </span>
        <h1 class="room-title">{{ room.status === 'waiting' ? 'Lobby' : 'Day 42 Quest' }}</h1>
        <div class="header-badges">
          <span class="badge badge-lg">👥 {{ room.players.length }}/8 Players</span>
          <span class="badge badge-lg" :class="statusClass">{{ statusText }}</span>
          <span class="badge badge-lg border-accent text-accent">{{ room.game_mode.toUpperCase() }}</span>
        </div>
      </div>
      <div class="header-actions">
        <button class="btn btn-ghost btn-lg mr-3" @click="copyRoomCode">Copy Code</button>
        <button class="btn btn-ghost btn-lg border-danger text-danger" @click="$emit('leave')">Leave</button>
      </div>
    </header>

    <!-- STATE 1: WAITING IN LOBBY -->
    <div v-if="room.status === 'waiting'" class="lobby-view fade-in">
      <section class="code-hero card mb-8">
        <div class="card-pad text-center">
          <p class="label-tiny">Invite Code</p>
          <div class="code-display-group">
            <div class="code-box">{{ room.code }}</div>
            <button class="copy-icon-btn" @click="copyRoomCode">📋</button>
          </div>
          <p class="share-text">Share this code with your crew to start the quest</p>
        </div>
      </section>

      <div class="lobby-grid">
        <section class="card card-pad">
          <h3 class="section-heading">⚔️ Game Mode</h3>
          <div class="mode-stack">
            <div class="mode-tile competitive" :class="{ active: room.game_mode === 'competitive' }">
              <div class="mode-icon">⚔️</div>
              <div class="mode-info">
                <h4>Competitive</h4>
                <p>Race against friends. First correct guess wins!</p>
              </div>
            </div>
            <div class="mode-tile coop" :class="{ active: room.game_mode === 'cooperative' }">
              <div class="mode-icon">❤️</div>
              <div class="mode-info">
                <h4>Co-op</h4>
                <p>Combine your knowledge to solve the song.</p>
              </div>
            </div>
          </div>
        </section>

        <section class="card card-pad">
          <h3 class="section-heading">👥 Players ({{ room.players.length }}/8)</h3>
          <div class="player-slots-list">
            <div v-for="player in room.players" :key="player.player_id" class="player-slot active">
              <div class="p-avatar">{{ player.username.charAt(0).toUpperCase() }}</div>
              <div class="p-info">
                <span class="p-name">{{ player.username }} <span v-if="player.player_id === room.host_id">👑</span></span>
                <span class="p-status ready">Ready</span>
              </div>
              <div class="p-check">✓</div>
            </div>
            <div v-for="n in (8 - room.players.length)" :key="'empty'+n" class="player-slot empty">
              <div class="p-avatar">?</div>
              <span class="p-name faded">Waiting for player...</span>
            </div>
          </div>
        </section>
      </div>

      <footer class="lobby-footer mt-8">
        <button v-if="isHost" class="btn btn-primary btn-giant w-full" @click="startGame" :disabled="room.players.length < 2">
          START QUEST
        </button>
        <div v-else class="status-msg animate-pulse">Host is preparing the audio stems...</div>
      </footer>
    </div>

    <!-- STATE 2: PLAYING -->
    <div v-else-if="room.status === 'playing'" class="gameplay-layout fade-in">
      <aside class="leaderboard-sidebar card">
        <div class="card-pad">
          <h3 class="sidebar-title">🏆 Current Standings</h3>
          <div class="leader-list">
            <div v-for="(player, index) in sortedPlayers" :key="player.player_id" 
                 class="leader-row" :class="{ 'is-you': player.player_id === playerId, 'solved': player.solved }">
              <div class="rank">#{{ index + 1 }}</div>
              <div class="p-avatar-box">{{ player.username.charAt(0).toUpperCase() }}</div>
              <div class="p-main-info">
                <span class="p-username">{{ player.username }}</span>
                <span class="p-substats">{{ player.guesses_count }}/6 Guesses</span>
              </div>
              <div class="p-score-box">
                <span class="p-points">{{ player.score }}</span>
                <span class="p-unit">pts</span>
              </div>
            </div>
          </div>
        </div>
      </aside>

      <main class="game-main">
        <section class="card mb-4">
          <div class="card-pad flex-between items-center">
            <div class="song-count">
              <p class="label-tiny m-0">Current Track</p>
              <h2 class="m-0">Song {{ (room.current_song_index || 0) + 1 }} / 5</h2>
            </div>
            <div class="timer-display" :class="{ 'critical': timeRemaining < 30 }">
              {{ formattedTime }}
            </div>
          </div>
        </section>

        <section class="card mb-4 game-card">
          <div class="card-pad">
            <button class="btn btn-primary btn-giant w-full mb-6" @click="togglePlay" :disabled="audioLoading">
              <span v-if="!isPlaying">▶ PLAY CLIP</span>
              <span v-else>⏸ STOP AUDIO</span>
            </button>
            <div class="mixer-grid">
              <div v-for="track in tracks" :key="track" class="stem-control" :class="{ 'locked': !unlockedTracks.includes(track) }">
                <div class="stem-label">
                  <span>{{ track.toUpperCase() }}</span>
                  <span v-if="!unlockedTracks.includes(track)">🔒</span>
                </div>
                <input type="range" min="0" max="1" step="0.1" v-model="volumes[track]" 
                       :disabled="!unlockedTracks.includes(track)" @input="handleVolumeChange(track)" class="cosmic-range" />
              </div>
            </div>
          </div>
        </section>

        <section class="guess-section">
          <Transition name="zoom">
            <div v-if="playerHasSolved" class="success-card card">
              <div class="card-pad text-center">
                <div class="celebration-icon">✨</div>
                <h2 class="celebration-title">You Guessed Right!</h2>
                <p class="celebration-sub">Waiting for other players to finish...</p>
              </div>
            </div>
          </Transition>

          <div v-if="!playerHasSolved && canMakeGuess" class="search-container">
            <input v-model="currentGuess" type="text" class="input giant-search" 
                   placeholder="Search song or artist..." @keyup.enter="handleEnterKey" autocomplete="off" />
            <Transition name="fade">
              <ul v-if="suggestedSongs.length && currentGuess.length >= 2" class="multi-suggestions">
                <li v-for="song in suggestedSongs" :key="song.id" @click="submitGuessFromSearch(song)">
                  <div class="suggestion-content">
                    <span class="s-title">{{ song.title }}</span>
                    <span class="s-artist">{{ song.artist }}</span>
                  </div>
                  <span class="s-arrow">→</span>
                </li>
              </ul>
            </Transition>
          </div>

          <div class="attempts-stack mt-4">
            <h4 class="label-tiny mb-2">Your Attempts</h4>
            <div class="attempts-grid">
              <div v-for="n in 6" :key="n" class="attempt-row" 
                   :class="[guessHistory[n-1] ? (guessHistory[n-1].correct ? 'correct' : 'wrong') : 'empty']">
                <div class="a-num">{{ n }}</div>
                <div class="a-content">
                  <span v-if="guessHistory[n-1]">{{ guessHistory[n-1].text }}</span>
                  <span v-else class="a-placeholder">Attempt {{ n }}</span>
                </div>
                <div v-if="guessHistory[n-1]" class="a-icon">{{ guessHistory[n-1].correct ? '✓' : '✕' }}</div>
              </div>
            </div>
          </div>
        </section>
      </main>

      <aside class="feed-sidebar card">
        <div class="card-pad">
          <h3 class="sidebar-title">📡 Live Signal</h3>
          <div class="feed-log">
            <TransitionGroup name="list">
              <div v-for="(msg, i) in gameFeed" :key="i" class="feed-item-v2" :class="msg.type">
                <div class="feed-indicator"></div>
                <span class="feed-msg-text">{{ msg.message }}</span>
              </div>
            </TransitionGroup>
          </div>
        </div>
      </aside>
    </div>

    <!-- STATE 3: FINISHED (Leaderboard Integrated) -->
    <div v-else class="quest-finished-container fade-in">
      <div class="text-center mb-10">
        <h1 class="giant-text text-accent mb-2">Quest Complete!</h1>
        <p class="text-xl opacity-70">Final standings across the 5-song set</p>
      </div>

      <div class="final-results-grid">
        <div v-for="(player, index) in sortedPlayers" :key="player.player_id" 
             class="final-player-row card" :class="{ 'is-winner': index === 0 }">
          <div class="final-rank">
             <span v-if="index === 0" class="crown-icon">👑</span>
             <span v-else>#{{ index + 1 }}</span>
          </div>
          <div class="final-avatar">{{ player.username.charAt(0).toUpperCase() }}</div>
          <div class="final-details">
            <h3 class="final-name">{{ player.username }}</h3>
            <p class="final-meta">Mastered {{ player.score > 20000 ? 'Expert' : 'Maestro' }} rank</p>
          </div>
          <div class="final-score">
            <span class="score-val">{{ player.score }}</span>
            <span class="score-label">TOTAL PTS</span>
          </div>
        </div>
      </div>

      <div class="text-center mt-12">
        <button class="btn btn-primary btn-giant px-12" @click="$emit('leave')">
          Return to Lobby
        </button>
      </div>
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

// Game State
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

// Actions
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
const copyRoomCode = () => { navigator.clipboard.writeText(props.room.code); alert('Code Copied!'); }

onMounted(async () => {
  await songStore.fetchTitles()
  multiplayerService.on('GAME_STARTED', (payload) => {
    tracks.forEach(t => audioElements.value[t] = new Audio(payload.stems[t]))
    props.room.status = 'playing'; timeRemaining.value = 180
    gameTimer.value = setInterval(() => { if (timeRemaining.value > 0) timeRemaining.value-- }, 1000)
  })
  multiplayerService.on('PLAYER_PROGRESS', (p) => {
    const target = props.room.players.find(player => player.player_id === p.player_id)
    if (target) Object.assign(target, p)
    if (p.player_id === props.playerId) guessHistory.value.push({ text: p.guess, correct: p.is_correct })
    gameFeed.value.unshift({
      type: p.is_correct ? 'success' : 'error',
      message: p.is_correct ? `🎉 ${p.username} solved it!` : `❌ ${p.username} guessed wrong`
    })
    if (gameFeed.value.length > 10) gameFeed.value.pop()
  })
  multiplayerService.on('NEXT_SONG', (payload) => {
    stopPlayback(); Object.assign(props.room, payload.room); timeRemaining.value = 180; guessHistory.value = []
    tracks.forEach(t => { if (audioElements.value[t]) audioElements.value[t].src = payload.stems[t] })
  })
  multiplayerService.on('ROUND_FINISHED', () => { props.room.status = 'finished'; clearInterval(gameTimer.value); stopPlayback(); })
})

watch(() => songStore.songTitles, (newList) => {
  if (newList.length > 0) songMatcher.value = new SongMatcher([...newList])
}, { immediate: true })

onUnmounted(() => { clearInterval(gameTimer.value); stopPlayback(); })
</script>

<style scoped>
.multiplayer-room { width: 100%; max-width: 1440px; margin: 0 auto; padding-bottom: 60px; }

/* SHARED HEADER */
.room-header-large {
  display: flex; justify-content: space-between; align-items: center;
  background: rgba(255, 255, 255, 0.05); padding: 25px 40px; border-radius: var(--r-lg); border: 1px solid var(--border);
}
.room-title { font-size: 2.5rem; font-weight: 950; margin: 0; color: var(--accent); }

/* GAMEPLAY VIEW */
.gameplay-layout { display: grid; grid-template-columns: 340px 1fr 320px; gap: 25px; align-items: start; }
.sidebar-title { font-size: 1rem; color: var(--muted); font-weight: 800; margin-bottom: 25px; letter-spacing: 1px; }

.leader-list { display: flex; flex-direction: column; gap: 12px; }
.leader-row { display: flex; align-items: center; gap: 15px; padding: 15px 20px; border-radius: 14px; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.05); }
.leader-row.is-you { border: 1px solid var(--accent); background: rgba(56, 189, 248, 0.08); }
.p-avatar-box { width: 40px; height: 40px; border-radius: 10px; background: var(--primary); display: flex; align-items: center; justify-content: center; font-weight: 900; color: #0b102e; }
.p-points { display: block; font-size: 1.3rem; font-weight: 950; color: var(--accent); }

.timer-display { font-size: 4.5rem; font-weight: 950; font-family: monospace; color: var(--accent); }
.mixer-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 15px; }
.stem-control { background: rgba(0,0,0,0.2); padding: 15px; border-radius: 12px; border: 1px solid var(--border); }
.giant-search { height: 65px; font-size: 1.25rem; font-weight: 800; text-align: center; border: 2px solid var(--border); background: rgba(0, 0, 0, 0.4); }

.multi-suggestions { position: absolute; top: 100%; left: 0; right: 0; background: #111536; border: 2px solid var(--accent); border-radius: 14px; z-index: 1000; box-shadow: 0 20px 60px rgba(0,0,0,0.8); list-style: none; padding: 0; }

.attempts-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 15px; }
.attempt-row { display: flex; align-items: center; gap: 15px; padding: 15px 20px; border-radius: 12px; border: 1px solid var(--border); background: rgba(255,255,255,0.02); }
.attempt-row.correct { border-color: var(--success); background: rgba(74, 222, 128, 0.1); }
.attempt-row.wrong { border-color: var(--danger); background: rgba(251, 113, 133, 0.05); }

/* --- FINAL RESULTS STYLING (THE FIX) --- */
.quest-finished-container { max-width: 900px; margin: 40px auto; padding: 40px; }
.final-results-grid { display: flex; flex-direction: column; gap: 20px; }
.final-player-row { 
  display: flex; align-items: center; gap: 30px; padding: 25px 40px; 
  background: rgba(255,255,255,0.04); border-radius: 20px; transition: transform 0.3s;
}
.final-player-row.is-winner { 
  border: 3px solid var(--accent); 
  background: linear-gradient(90deg, rgba(56, 189, 248, 0.1), transparent);
  transform: scale(1.05);
}
.final-rank { font-size: 2rem; font-weight: 950; min-width: 60px; color: var(--muted); }
.crown-icon { font-size: 2.5rem; }
.final-avatar { 
  width: 60px; height: 60px; border-radius: 20px; background: var(--primary); 
  display: flex; align-items: center; justify-content: center; font-size: 1.8rem; font-weight: 950; color: #0b102e;
}
.final-details { flex: 1; }
.final-name { font-size: 1.8rem; font-weight: 950; margin: 0; }
.final-meta { color: var(--muted); margin: 5px 0 0 0; }
.final-score { text-align: right; }
.score-val { display: block; font-size: 2.8rem; font-weight: 950; color: var(--accent); line-height: 1; }
.score-label { font-size: 0.75rem; font-weight: 800; letter-spacing: 2px; color: var(--muted); }

/* LOBBY ELEMENTS */
.lobby-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }
.code-box { background: #000; padding: 15px 40px; border-radius: 12px; font-size: 3rem; font-weight: 900; letter-spacing: 5px; border: 2px solid var(--accent); color: #fff; }

/* UTILS */
.giant-text { font-size: 4rem; font-weight: 950; }
.fade-in { animation: fadeIn 0.5s ease-out; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(20px); } to { opacity: 1; transform: translateY(0); } }

@media (max-width: 1300px) {
  .gameplay-layout { grid-template-columns: 1fr; }
  .leaderboard-sidebar, .feed-sidebar { display: none; }
}
</style>