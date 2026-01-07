<template>
  <div class="multiplayer-room">
    <!-- 1. GLOBAL HEADER -->
    <header class="room-header-large mb-6">
      <div class="header-main">
        <span class="text-xs uppercase tracking-widest text-muted">
          {{ room.status === 'waiting' ? 'Multiplayer Lobby' : 'Set List: 5 Songs' }}
        </span>
        <h1 class="room-title">{{ room.status === 'waiting' ? 'Lobby' : 'Day 42 Quest' }}</h1>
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
            <button class="copy-icon-btn" @click="copyRoomCode">Copy</button>
          </div>
          <p class="share-text">Share this code with your crew to start the quest</p>
        </div>
      </section>

      <div class="lobby-grid">
        <section class="card card-pad">
          <h3 class="section-heading">Game Mode</h3>
          <div class="mode-stack">
            <div 
              class="mode-tile competitive" 
              :class="{ active: room.game_mode === 'competitive', clickable: isHost }"
              @click="changeGameMode('competitive')"
            >
              <div class="mode-icon"></div>
              <div class="mode-info">
                <h4>Competitive</h4>
                <p>Race against friends. First correct guess wins!</p>
              </div>
            </div>
            <div 
              class="mode-tile coop" 
              :class="{ active: room.game_mode === 'cooperative', clickable: isHost }"
              @click="changeGameMode('cooperative')"
            >
              <div class="mode-icon"></div>
              <div class="mode-info">
                <h4>Co-op</h4>
                <p>Combine your knowledge to solve the song.</p>
              </div>
            </div>
          </div>
        </section>

        <section class="card card-pad">
          <h3 class="section-heading">Players ({{ room.players.length }}/8)</h3>
          <div class="player-slots-list">
            <div v-for="player in room.players" :key="player.player_id" class="player-slot active">
              <div class="p-avatar">{{ player.username.charAt(0).toUpperCase() }}</div>
              <div class="p-info">
                <span class="p-name">{{ player.username }} <span v-if="player.player_id === room.host_id">[Host]</span></span>
                <span class="p-status ready">Ready</span>
              </div>
              <div class="p-check">Ready</div>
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
    <div v-else-if="room.status === 'playing'" class="gameplay-view fade-in">
      <div class="content-wrapper">
        <!-- Game Header -->
        <header class="game-header">
          <div class="challenge-badge">
            {{ room.game_mode === 'competitive' ? 'Competitive' : 'Co-op' }} • Song {{ (room.current_song_index || 0) + 1 }}/5
          </div>
          <h1 class="main-title">Guess the Song in 6 Tries</h1>
          <p class="subtitle">Listen to the audio stems and make your guess</p>
          <div class="header-meta">
            <span class="timer-badge" :class="{ 'critical': timeRemaining < 30 }">
              {{ formattedTime }}
            </span>
          </div>
        </header>

        <!-- Audio Player Section -->
        <section class="player-section">
          <div v-if="!currentSongData" class="player-loading card">
            <div class="card-pad text-center">
              <div class="spinner"></div>
              <p>Loading audio stems...</p>
            </div>
          </div>
          <StemPlayer 
            v-else
            :song="currentSongData"
            :currentGuessCount="currentGuessCount"
            @started="() => {}"
          />
        </section>

        <!-- Attempts and Search Section -->
        <section class="controls-section">
          <div class="attempts-container card">
            <header class="attempts-header">
              <h3 class="section-title">Your Attempts ({{ guessHistory.length }}/6)</h3>
            </header>
            
            <!-- 6 Fixed Slots -->
            <div class="attempts-list">
              <div v-for="n in 6" :key="n" 
                   class="attempt-slot" 
                   :class="[
                     guessHistory[n-1] ? (guessHistory[n-1].correct ? 'correct' : 'wrong') : 
                     (n === guessHistory.length + 1 && !playerHasSolved) ? 'active-input' : 
                     'empty'
                   ]">
                
                <!-- Previous Guess -->
                <div v-if="guessHistory[n-1]" class="guess-content">
                  <span class="g-title">{{ guessHistory[n-1].text }}</span>
                  <span class="g-icon">{{ guessHistory[n-1].correct ? 'Correct' : 'Wrong' }}</span>
                </div>
                
                <!-- Active Search Input -->
                <div v-else-if="n === guessHistory.length + 1 && !playerHasSolved" class="search-input-wrapper">
                  <input 
                    v-model="currentGuess" 
                    placeholder="Search song or artist..." 
                    class="inline-search-input"
                    @keyup.enter="handleEnterKey"
                    autocomplete="off"
                    autofocus
                  />
                </div>
                
                <!-- Empty Slot -->
                <span v-else class="placeholder">Attempt {{ n }}</span>
              </div>
              
              <!-- Suggestions Dropdown (appears below active input) -->
              <Transition name="slide-down">
                <div v-if="suggestedSongs.length && currentGuess.length >= 2 && !playerHasSolved" 
                     class="suggestions-dropdown"
                     :style="{ top: `${guessHistory.length * 66 + 62}px` }">
                  <ul class="suggestions">
                    <li v-for="song in suggestedSongs" :key="song.id" @click="submitGuessFromSearch(song)">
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
              <div v-if="playerHasSolved" class="result-box win">Correct! Waiting for others...</div>
            </Transition>
          </div>
        </section>

        <!-- Player Status Footer -->
        <footer class="game-footer">
          <div class="players-status">
            <div v-for="player in sortedPlayers" :key="player.player_id" 
                 class="player-mini" :class="{ 'solved': player.solved, 'is-you': player.player_id === playerId }">
              <div class="mini-avatar">{{ player.username.charAt(0).toUpperCase() }}</div>
              <div class="mini-info">
                <span class="mini-name">{{ player.username }}</span>
                <span class="mini-status">{{ player.solved ? 'Solved' : `${player.guesses_count}/6` }}</span>
              </div>
            </div>
          </div>
        </footer>
      </div>
    </div>

    <!-- STATE 3: FINISHED -->
    <div v-else class="quest-finished-container fade-in">
      <div class="text-center mb-10">
        <h1 class="giant-text text-accent mb-2">Quest Complete!</h1>
        <p v-if="room.game_mode === 'competitive'" class="text-xl opacity-70">Final standings across the 5-song set</p>
        <p v-else class="text-xl opacity-70">Team performance across the 5-song set</p>
      </div>

      <!-- COMPETITIVE MODE: Leaderboard -->
      <div v-if="room.game_mode === 'competitive'" class="final-results-grid">
        <div v-for="(player, index) in sortedPlayers" :key="player.player_id" 
             class="final-player-row card" :class="{ 'is-winner': index === 0 }">
          <div class="final-rank">
             <span v-if="index === 0" class="crown-icon">#1</span>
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

      <!-- COOPERATIVE MODE: Team Summary -->
      <div v-else class="coop-results card">
        <div class="card-pad">
          <div class="team-stats">
            <div class="stat-box">
              <div class="stat-icon"></div>
              <div class="stat-content">
                <h3 class="stat-value">{{ room.players.filter(p => p.solved).length }}/5</h3>
                <p class="stat-label">Songs Solved</p>
              </div>
            </div>
            <div class="stat-box">
              <div class="stat-icon"></div>
              <div class="stat-content">
                <h3 class="stat-value">{{ Math.max(...room.players.map(p => p.score || 0)) }}</h3>
                <p class="stat-label">Team Score</p>
              </div>
            </div>
            <div class="stat-box">
              <div class="stat-icon"></div>
              <div class="stat-content">
                <h3 class="stat-value">{{ room.players.length }}</h3>
                <p class="stat-label">Team Members</p>
              </div>
            </div>
          </div>

          <div class="team-members mt-8">
            <h3 class="section-heading text-center mb-4">Team Members</h3>
            <div class="members-grid">
              <div v-for="player in room.players" :key="player.player_id" class="member-card">
                <div class="member-avatar">{{ player.username.charAt(0).toUpperCase() }}</div>
                <span class="member-name">{{ player.username }}</span>
              </div>
            </div>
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
import StemPlayer from './StemPlayer.vue'

const props = defineProps(['room', 'playerId', 'username'])
const emit = defineEmits(['leave'])
const songStore = useSongStore()
const songMatcher = ref(null)

// Game State
const currentGuess = ref('')
const guessHistory = ref([])
const gameFeed = ref([])
const timeRemaining = ref(180)
const gameTimer = ref(null)
const currentSong = ref(null)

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
</script>

<style scoped>
.multiplayer-room { width: 100%; min-height: calc(100vh - 80px); display: flex; flex-direction: column; padding: 40px 20px; }

/* SHARED HEADER */
.room-header-large {
  display: flex; justify-content: space-between; align-items: center;
  background: rgba(255, 255, 255, 0.05); padding: 25px 40px; border-radius: var(--r-lg); border: 1px solid var(--border);
  margin-bottom: 30px; max-width: 1440px; width: 100%; margin-left: auto; margin-right: auto;
}
.room-title { font-size: 2.5rem; font-weight: 950; margin: 0; color: var(--accent); }

/* GAMEPLAY VIEW - CENTERED VERTICAL LAYOUT */
.gameplay-view {
  width: 100%; display: flex; justify-content: center;
}

.content-wrapper {
  width: 100%; max-width: 680px;
  display: flex; flex-direction: column; gap: 30px;
}

/* Header Styling */
.game-header {
  text-align: center; margin-bottom: 10px;
}

.challenge-badge {
  display: inline-block; background: rgba(124, 108, 255, 0.15);
  color: var(--accent); padding: 6px 16px; border-radius: 20px;
  font-size: 0.85rem; font-weight: 800;
  border: 1px solid rgba(56, 189, 248, 0.2);
  margin-bottom: 16px; letter-spacing: 0.5px;
}

.main-title {
  font-size: 2.8rem; font-weight: 950;
  margin: 0 0 10px 0; line-height: 1.1; letter-spacing: -1px;
}

.subtitle {
  color: var(--muted); font-size: 1.1rem; font-weight: 500;
}

.header-meta {
  margin-top: 15px;
}

.timer-badge {
  display: inline-block; background: rgba(255, 255, 255, 0.05);
  padding: 8px 16px; border-radius: 12px;
  font-family: monospace; font-size: 1rem;
  color: var(--accent); font-weight: 800;
  border: 1px solid var(--border);
}

.timer-badge.critical {
  background: rgba(251, 113, 133, 0.1);
  color: var(--danger); border-color: var(--danger);
  animation: pulse 1s infinite;
}

/* Section Transitions */
.player-section, .controls-section {
  width: 100%; animation: slideUp 0.6s cubic-bezier(0.16, 1, 0.3, 1);
}

/* Attempts Container - Matching GameControls */
.attempts-container {
  padding: 24px; background: rgba(255, 255, 255, 0.02);
  border: 1px solid var(--border); border-radius: 20px; width: 100%;
  overflow: visible;
}

.attempts-header {
  display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;
}

.section-title {
  font-size: 1rem; font-weight: 700; color: var(--text); margin: 0; opacity: 0.8;
}

.attempts-list {
  display: flex; flex-direction: column; gap: 12px; margin-bottom: 30px;
  position: relative; overflow: visible;
}

.attempt-slot {
  height: 54px; border-radius: 12px; display: flex; align-items: center;
  padding: 0 20px; transition: all 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275);
}

.attempt-slot.empty {
  border: 1px dashed rgba(255, 255, 255, 0.15); background: rgba(0, 0, 0, 0.1);
}

.attempt-slot.active-input {
  border: 2px solid var(--accent); background: rgba(124, 108, 255, 0.05); padding: 0;
}

.attempt-slot.correct {
  background: var(--success); color: #0b102e; transform: scale(1.02);
}

.attempt-slot.wrong {
  background: rgba(251, 113, 133, 0.1); border: 1px solid var(--danger); color: var(--danger);
}

.guess-content {
  display: flex; width: 100%; align-items: center;
}

.g-title { font-weight: 900; flex: 1; }
.g-icon { margin-left: auto; font-weight: 900; }

.placeholder {
  opacity: 0.3; font-weight: 600; letter-spacing: 1px;
}

.search-input-wrapper {
  width: 100%; height: 100%;
}

.inline-search-input {
  width: 100%; height: 100%; background: transparent;
  border: none; outline: none; color: var(--text);
  font-size: 1rem; font-weight: 600; padding: 0 20px;
}

.inline-search-input::placeholder {
  color: var(--muted); opacity: 0.5;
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
  background: #1a1a1a; border: 1px solid var(--border);
  border-radius: 12px; list-style: none;
  padding: 0; overflow-y: auto; max-height: 300px;
  box-shadow: 0 10px 40px rgba(0,0,0,0.5);
}

.suggestions li {
  padding: 15px 20px; cursor: pointer;
  border-bottom: 1px solid rgba(255,255,255,0.05);
  display: flex; justify-content: space-between; align-items: center;
}

.suggestions li:hover { background: var(--primary); color: white; }

.s-title { font-weight: 800; }
.s-artist { font-size: 0.8rem; opacity: 0.6; display: block; }
.s-info { display: flex; flex-direction: column; }

.result-box {
  text-align: center; padding: 15px; border-radius: 12px;
  font-weight: 800; margin-bottom: 20px;
}
.result-box.win { 
  background: rgba(74, 222, 128, 0.1); color: var(--success);
  border: 1px solid var(--success);
}

/* Player Status Footer */
.game-footer {
  text-align: center; padding: 20px 0; margin-top: 10px;
}

/* Loading State */
.player-loading {
  min-height: 300px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.spinner {
  border: 4px solid rgba(255, 255, 255, 0.1);
  width: 50px;
  height: 50px;
  border-radius: 50%;
  border-left-color: var(--accent);
  animation: spin 1s linear infinite;
  margin: 0 auto 15px;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.players-status {
  display: flex; gap: 12px; justify-content: center; flex-wrap: wrap;
}

.player-mini {
  display: flex; align-items: center; gap: 10px;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid var(--border); border-radius: 12px;
  padding: 10px 16px; min-width: 140px;
}

.player-mini.is-you {
  border-color: var(--accent); background: rgba(124, 108, 255, 0.05);
}

.player-mini.solved {
  background: rgba(74, 222, 128, 0.05); border-color: var(--success);
}

.mini-avatar {
  width: 32px; height: 32px; border-radius: 50%;
  background: var(--primary); display: flex;
  align-items: center; justify-content: center;
  font-weight: 900; font-size: 0.9rem;
}

.mini-info {
  display: flex; flex-direction: column; align-items: flex-start;
}

.mini-name {
  font-size: 0.85rem; font-weight: 700;
}

.mini-status {
  font-size: 0.7rem; opacity: 0.6;
}

/* Animations */
.slide-down-enter-active, .slide-down-leave-active { transition: all 0.3s ease; }
.slide-down-enter-from, .slide-down-leave-to { opacity: 0; transform: translateY(-20px); }

.fade-enter-active, .fade-leave-active { transition: opacity 0.3s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }

@keyframes slideUp {
  from { opacity: 0; transform: translateY(30px); }
  to { opacity: 1; transform: translateY(0); }
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}

/* LOBBY VIEW */
.lobby-view {
  max-width: 1200px; margin: 0 auto; width: 100%;
}

.code-hero {
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid var(--border);
}

.label-tiny {
  font-size: 0.75rem; font-weight: 800; letter-spacing: 2px;
  color: var(--muted); text-transform: uppercase; margin-bottom: 10px;
}

.code-display-group {
  display: flex; align-items: center; justify-content: center; gap: 15px; margin: 15px 0;
}

.code-box {
  background: #000; padding: 15px 40px; border-radius: 12px;
  font-size: 3rem; font-weight: 900; letter-spacing: 5px;
  border: 2px solid var(--accent); color: #fff;
}

.copy-icon-btn {
  background: rgba(255, 255, 255, 0.05); border: 1px solid var(--border);
  padding: 12px 16px; border-radius: 10px; cursor: pointer;
  font-size: 1.5rem; transition: all 0.2s;
}

.copy-icon-btn:hover {
  background: var(--primary); transform: scale(1.1);
}

.share-text {
  color: var(--muted); font-size: 0.9rem; margin-top: 10px;
}

.lobby-grid {
  display: grid; grid-template-columns: 1fr 1fr; gap: 24px;
}

.section-heading {
  font-size: 1.1rem; font-weight: 900; margin: 0 0 20px 0;
}

.mode-stack {
  display: flex; flex-direction: column; gap: 15px;
}

.mode-tile {
  display: flex; align-items: center; gap: 20px;
  padding: 20px; border-radius: 14px;
  border: 2px solid var(--border);
  background: rgba(255, 255, 255, 0.02);
  transition: all 0.3s;
}

.mode-tile.clickable {
  cursor: pointer;
}

.mode-tile.clickable:hover {
  border-color: var(--primary);
  background: rgba(124, 108, 255, 0.08);
  transform: translateY(-2px);
}

.mode-tile.active {
  border-color: var(--accent);
  background: rgba(56, 189, 248, 0.1);
}

.mode-tile.active.clickable:hover {
  border-color: var(--accent);
  background: rgba(56, 189, 248, 0.15);
}

.mode-icon {
  font-size: 2.5rem;
}

.mode-info h4 {
  margin: 0 0 5px 0; font-size: 1.2rem; font-weight: 900;
}

.mode-info p {
  margin: 0; color: var(--muted); font-size: 0.85rem;
}

.player-slots-list {
  display: flex; flex-direction: column; gap: 12px;
}

.player-slot {
  display: flex; align-items: center; gap: 15px;
  padding: 15px 20px; border-radius: 12px;
  border: 1px solid var(--border);
  background: rgba(255, 255, 255, 0.02);
}

.player-slot.active {
  border-color: var(--success);
  background: rgba(74, 222, 128, 0.05);
}

.player-slot.empty {
  opacity: 0.4;
}

.p-avatar {
  width: 40px; height: 40px; border-radius: 50%;
  background: var(--primary); display: flex;
  align-items: center; justify-content: center;
  font-weight: 900; font-size: 1.1rem;
}

.p-info {
  flex: 1; display: flex; flex-direction: column;
}

.p-name {
  font-weight: 800; font-size: 0.95rem;
}

.p-name.faded {
  opacity: 0.5;
}

.p-status {
  font-size: 0.75rem; opacity: 0.6;
}

.p-status.ready {
  color: var(--success);
}

.p-check {
  font-size: 1.2rem; color: var(--success);
}

.lobby-footer {
  max-width: 600px; margin: 0 auto;
}

.status-msg {
  text-align: center; padding: 20px;
  color: var(--muted); font-weight: 700;
}

/* FINISHED STATE */
.quest-finished-container {
  max-width: 900px; margin: 40px auto; padding: 40px;
}

.giant-text {
  font-size: 4rem; font-weight: 950;
}

.final-results-grid {
  display: flex; flex-direction: column; gap: 20px;
}

.final-player-row {
  display: flex; align-items: center; gap: 30px; padding: 25px 40px;
  background: rgba(255,255,255,0.04); border-radius: 20px;
  transition: transform 0.3s; border: 1px solid var(--border);
}

.final-player-row.is-winner {
  border: 3px solid var(--accent);
  background: linear-gradient(90deg, rgba(56, 189, 248, 0.1), transparent);
  transform: scale(1.05);
}

.final-rank {
  font-size: 2rem; font-weight: 950; min-width: 60px; color: var(--muted);
}

.crown-icon {
  font-size: 2.5rem;
}

.final-avatar {
  width: 60px; height: 60px; border-radius: 20px; background: var(--primary);
  display: flex; align-items: center; justify-content: center;
  font-size: 1.8rem; font-weight: 950; color: #0b102e;
}

.final-details {
  flex: 1;
}

.final-name {
  font-size: 1.8rem; font-weight: 950; margin: 0;
}

.final-meta {
  color: var(--muted); margin: 5px 0 0 0;
}

.final-score {
  text-align: right;
}

.score-val {
  display: block; font-size: 2.8rem; font-weight: 950;
  color: var(--accent); line-height: 1;
}

.score-label {
  font-size: 0.75rem; font-weight: 800; letter-spacing: 2px; color: var(--muted);
}

/* COOPERATIVE RESULTS */
.coop-results {
  max-width: 700px;
  margin: 0 auto;
  background: rgba(255, 255, 255, 0.03);
}

.team-stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
  margin-bottom: 30px;
}

.stat-box {
  display: flex;
  align-items: center;
  gap: 15px;
  padding: 20px;
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid var(--border);
  border-radius: 14px;
}

.stat-icon {
  font-size: 2.5rem;
}

.stat-content {
  flex: 1;
}

.stat-value {
  font-size: 2rem;
  font-weight: 950;
  margin: 0;
  color: var(--accent);
  line-height: 1;
}

.stat-label {
  font-size: 0.85rem;
  color: var(--muted);
  margin: 5px 0 0 0;
}

.team-members {
  border-top: 1px solid var(--border);
  padding-top: 30px;
}

.members-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 15px;
}

.member-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  padding: 20px;
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid var(--border);
  border-radius: 12px;
}

.member-avatar {
  width: 50px;
  height: 50px;
  border-radius: 50%;
  background: var(--primary);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.5rem;
  font-weight: 900;
  color: #0b102e;
}

.member-name {
  font-size: 0.9rem;
  font-weight: 700;
  text-align: center;
}

/* UTILITY CLASSES */
.card {
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid var(--border);
  border-radius: var(--r-lg);
}

.card-pad {
  padding: 24px;
}

.btn {
  padding: 10px 20px; border-radius: 10px; font-weight: 700;
  cursor: pointer; transition: all 0.2s; border: 1px solid transparent;
}

.btn-ghost {
  background: transparent; border-color: var(--border); color: var(--text);
}

.btn-ghost:hover {
  background: rgba(255, 255, 255, 0.05);
}

.btn-primary {
  background: linear-gradient(90deg, var(--primary), var(--accent));
  color: #0b102e; border: none;
}

.btn-primary:hover {
  transform: translateY(-2px);
}

.btn-primary:disabled {
  opacity: 0.5; cursor: not-allowed;
}

.btn-lg {
  padding: 12px 24px; font-size: 1rem;
}

.btn-giant {
  padding: 18px 36px; font-size: 1.2rem; font-weight: 900;
}

.w-full {
  width: 100%;
}

.text-center {
  text-align: center;
}

.mb-2 { margin-bottom: 0.5rem; }
.mb-3 { margin-bottom: 0.75rem; }
.mb-4 { margin-bottom: 1rem; }
.mb-6 { margin-bottom: 1.5rem; }
.mb-8 { margin-bottom: 2rem; }
.mb-10 { margin-bottom: 2.5rem; }
.mt-3 { margin-top: 0.75rem; }
.mt-4 { margin-top: 1rem; }
.mt-8 { margin-top: 2rem; }
.mt-12 { margin-top: 3rem; }
.mr-3 { margin-right: 0.75rem; }

.px-12 {
  padding-left: 3rem; padding-right: 3rem;
}

.text-xs {
  font-size: 0.75rem;
}

.text-xl {
  font-size: 1.25rem;
}

.uppercase {
  text-transform: uppercase;
}

.tracking-widest {
  letter-spacing: 0.1em;
}

.text-muted {
  color: var(--muted);
}

.text-accent {
  color: var(--accent);
}

.text-danger {
  color: var(--danger);
}

.border-accent {
  border-color: var(--accent);
}

.border-danger {
  border-color: var(--danger);
}

.opacity-70 {
  opacity: 0.7;
}

.flex-between {
  display: flex; justify-content: space-between;
}

.items-center {
  align-items: center;
}

.m-0 {
  margin: 0;
}

.badge {
  display: inline-block;
  padding: 6px 12px;
  border-radius: 8px;
  font-size: 0.85rem;
  font-weight: 800;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid var(--border);
}

.badge-lg {
  padding: 8px 16px;
  font-size: 0.9rem;
}

.header-main {
  flex: 1;
}

.header-badges {
  display: flex;
  gap: 10px;
  margin-top: 10px;
}

.header-actions {
  display: flex;
  align-items: center;
}

.status-waiting {
  background: rgba(251, 191, 36, 0.1);
  border-color: #fbbf24;
  color: #fbbf24;
}

.status-playing {
  background: rgba(74, 222, 128, 0.1);
  border-color: var(--success);
  color: var(--success);
}

.fade-in {
  animation: fadeIn 0.5s ease-out;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(20px); }
  to { opacity: 1; transform: translateY(0); }
}

@media (max-width: 1024px) {
  .lobby-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .room-header-large {
    padding: 16px 0;
  }
  .room-title {
    font-size: 2rem;
  }
  .header-actions {
    flex-wrap: wrap;
    gap: 8px;
  }
  .btn-lg {
    padding: 10px 16px;
    font-size: 0.9rem;
  }
  .code-box {
    font-size: 2.5rem;
    padding: 16px 24px;
  }
  .section-heading {
    font-size: 1rem;
  }
  .player-slot {
    padding: 12px;
  }
  .main-title {
    font-size: 1.8rem;
  }
  .subtitle {
    font-size: 0.95rem;
  }
}

@media (max-width: 520px) {
  .room-title {
    font-size: 1.5rem;
  }
  .btn-lg {
    padding: 8px 12px;
    font-size: 0.8rem;
  }
  .code-box {
    font-size: 2rem;
    padding: 12px 20px;
  }
  .copy-icon-btn {
    padding: 8px 12px;
    font-size: 0.8rem;
  }
  .mode-tile h4 {
    font-size: 1rem;
  }
  .mode-tile p {
    font-size: 0.85rem;
  }
  .p-name {
    font-size: 0.9rem;
  }
  .main-title {
    font-size: 1.5rem;
  }
  .challenge-badge {
    font-size: 0.75rem;
    padding: 4px 10px;
  }
  .attempt-slot {
    height: 48px;
    font-size: 0.9rem;
  }
  .inline-search-input {
    font-size: 0.9rem;
  }
  .final-player-row {
    padding: 12px;
  }
  .final-name {
    font-size: 1rem;
  }
  .score-val {
    font-size: 1.3rem;
  }
}
</style>