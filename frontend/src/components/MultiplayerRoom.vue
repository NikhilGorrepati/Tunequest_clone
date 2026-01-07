<template>
  <div class="multiplayer-room">
    <!-- Room Header -->
    <div class="room-header">
      <div class="header-content">
        <h2>🎮 Room: {{ room.code }}</h2>
        <div class="room-info">
          <span class="player-count">👥 {{ room.player_count }} Players</span>
          <span class="status-badge" :class="statusClass">
            {{ statusText }}
          </span>
        </div>
      </div>
      <div class="header-actions">
        <button class="btn-copy" @click="copyRoomCode" title="Copy room code">📋 Copy Code</button>
        <button class="btn-leave" @click="$emit('leave')">❌ Leave Room</button>
      </div>
    </div>

    <!-- Main Content -->
    <div class="room-content">
      <!-- Players List -->
      <div class="players-panel">
        <h3>🏆 Leaderboard</h3>
        <div class="players-list">
          <div
            v-for="(player, index) in sortedPlayers"
            :key="player.player_id"
            class="player-card"
            :class="{
              'is-you': player.player_id === playerId,
              'is-winner': room.winner === player.player_id,
              'has-solved': player.solved,
            }"
          >
            <div class="player-rank">{{ index + 1 }}</div>
            <div class="player-info">
              <div class="player-name">
                {{ player.username }}
                <span v-if="player.player_id === room.host_id" class="host-badge">👑</span>
                <span v-if="player.player_id === playerId" class="you-badge">(You)</span>
              </div>
              <div class="player-stats">
                <span>🎯 {{ player.score }} pts</span>
                <span v-if="player.solved">✅ Solved in {{ player.guesses_count }} guesses</span>
                <span v-else-if="room.status === 'playing'">
                  🤔 {{ player.guesses_count }} guesses
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Game Area -->
      <div class="game-panel">
        <!-- Waiting State -->
        <div v-if="room.status === 'waiting'" class="waiting-screen">
          <div class="waiting-content">
            <h3>⏳ Waiting for Players...</h3>
            <p>
              Share the room code <strong>{{ room.code }}</strong> with your friends!
            </p>

            <div v-if="isHost" class="host-controls">
              <p class="info-text">You are the host. Start the game when ready!</p>
              <button class="btn-start" @click="startGame" :disabled="room.player_count < 2">
                {{ room.player_count < 2 ? 'Need at least 2 players' : '🚀 Start Game' }}
              </button>
            </div>
            <div v-else class="waiting-message">
              <p>Waiting for the host to start the game...</p>
            </div>
          </div>
        </div>

        <!-- Playing State -->
        <div v-else-if="room.status === 'playing'" class="game-screen">
          <div class="game-header">
            <h3>🎵 {{ room.game_mode === 'cooperative' ? '🤝 The Band - Work Together!' : 'Guess the Song!' }}</h3>
            <div class="song-progress">
              Song {{ (room.current_song_index || 0) + 1 }} / {{ room.total_songs || 5 }}
            </div>
            <div
              class="timer"
              :class="{
                'timer-warning': 180 - gameTime <= 30,
                'timer-critical': 180 - gameTime <= 10,
              }"
            >
              ⏱️ {{ formattedTime }}
            </div>
          </div>

          <!-- Cooperative Mode Info Banner -->
          <div v-if="room.game_mode === 'cooperative'" class="coop-banner">
            <div class="coop-info">
              <span class="coop-stat">🎯 Team Guesses: {{ room.shared_guesses_count || 0 }} / 6</span>
              <span class="coop-stat">📊 Level: {{ room.shared_information_level || 1 }} / 5</span>
              <span class="coop-stat">💎 Team Score: {{ room.team_score || 0 }}</span>
            </div>
          </div>

          <!-- Audio Player Controls -->
          <div class="audio-controls">
            <button class="btn-play" @click="togglePlay">
              {{ isPlaying ? '⏸️ Pause' : '▶️ Play' }}
            </button>

            <!-- Track Volume Controls -->
            <div class="track-controls">
              <div
                v-for="track in tracks"
                :key="track"
                class="track-control"
                :class="{ 'track-locked': !unlockedTracks.includes(track) }"
              >
                <label>
                  {{ track }}
                  <span v-if="!unlockedTracks.includes(track)" class="lock-icon">🔒</span>
                </label>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.1"
                  :value="volumes[track]"
                  :disabled="!unlockedTracks.includes(track)"
                  @input="updateVolume(track, $event.target.value)"
                />
                <button
                  class="btn-mute"
                  @click="toggleMute(track)"
                  :class="{ muted: volumes[track] === 0 }"
                  :disabled="!unlockedTracks.includes(track)"
                >
                  {{ volumes[track] === 0 ? '🔇' : '🔊' }}
                </button>
              </div>
            </div>
          </div>

          <!-- Guess Input with Fuzzy Search -->
          <div class="guess-section">
            <div class="search-wrapper">
              <input
                v-model="currentGuess"
                type="text"
                :placeholder="getGuessingPlaceholder()"
                @keyup.enter="handleEnterKey"
                :disabled="!canMakeGuess"
                class="guess-input"
              />

              <!-- Guess Counter -->
              <div v-if="currentPlayer" class="guess-counter">
                <template v-if="room.game_mode === 'cooperative'">
                  🤝 Team: {{ room.shared_guesses_count || 0 }} / 6 guesses
                  <span v-if="room.shared_guesses_count >= 6" class="out-of-guesses"
                    >❌ No more team guesses!</span
                  >
                </template>
                <template v-else>
                  {{ currentPlayer.guesses_count }} / 6 guesses
                  <span v-if="currentPlayer.is_out_of_guesses" class="out-of-guesses"
                    >❌ No more guesses!</span
                  >
                </template>
              </div>

              <!-- Fuzzy Search Suggestions -->
              <transition name="slide-up">
                <ul
                  v-if="suggestedSongs.length && currentGuess.length >= 2 && canMakeGuess"
                  class="suggestions"
                >
                  <li
                    v-for="song in suggestedSongs"
                    :key="song.id"
                    @click="submitGuessFromSearch(song)"
                  >
                    <div class="suggestion-info">
                      <span class="suggestion-title">{{ song.title }}</span>
                      <span class="suggestion-artist">{{ song.artist }}</span>
                    </div>
                    <span class="suggestion-arrow">→</span>
                  </li>
                </ul>
              </transition>
            </div>
          </div>

          <!-- Guess History -->
          <div v-if="room.game_mode === 'cooperative' ? (room.shared_guess_history && room.shared_guess_history.length > 0) : (guessHistory.length > 0)" class="guess-history">
            <h4>{{ room.game_mode === 'cooperative' ? '🤝 Team Guesses:' : 'Your Guesses:' }}</h4>
            <div class="history-list">
              <!-- Cooperative: Show all team guesses with player names -->
              <template v-if="room.game_mode === 'cooperative'">
                <div
                  v-for="(guess, index) in room.shared_guess_history"
                  :key="index"
                  class="history-item"
                  :class="{ correct: guess.correct }"
                >
                  <strong>{{ guess.username }}:</strong> {{ guess.guess }} {{ guess.correct ? '✅' : '❌' }}
                </div>
              </template>
              <!-- Competitive: Show only your guesses -->
              <template v-else>
                <div
                  v-for="(guess, index) in guessHistory"
                  :key="index"
                  class="history-item"
                  :class="{ correct: guess.correct }"
                >
                  {{ guess.text }} {{ guess.correct ? '✅' : '❌' }}
                </div>
              </template>
            </div>
          </div>

          <!-- Game Feed (Other players' actions) -->
          <div class="game-feed">
            <div
              v-for="(event, index) in gameFeed"
              :key="index"
              class="feed-item"
              :class="event.type"
            >
              {{ event.message }}
            </div>
          </div>
        </div>

        <!-- Finished State -->
        <div v-else-if="room.status === 'finished'" class="finished-screen">
          <div class="winner-announcement">
            <h2>🎉 Game Over!</h2>
            
            <!-- Cooperative Mode Results -->
            <div v-if="room.game_mode === 'cooperative'" class="coop-results">
              <h3>🤝 Team Result</h3>
              <div class="team-score-display">
                <p class="team-final-score">Final Team Score: {{ room.team_score || 0 }} points</p>
                <p class="team-message">{{ room.team_score > 0 ? '✅ Great teamwork!' : '❌ Better luck next time!' }}</p>
              </div>
            </div>
            
            <!-- Competitive Mode Results -->
            <div v-else-if="room.winner" class="winner-info">
              <h3>{{ getWinnerName() }} won the game! 🏆</h3>
            </div>
          </div>

          <div class="final-standings">
            <h3>{{ room.game_mode === 'cooperative' ? '🤝 Team Members:' : 'Final Standings:' }}</h3>
            <div class="standings-list">
              <div
                v-for="(player, index) in sortedPlayers"
                :key="player.player_id"
                class="standing-item"
              >
                <span class="rank">{{ index + 1 }}.</span>
                <span class="name">{{ player.username }}</span>
                <span class="score">{{ player.score }} pts</span>
              </div>
            </div>
          </div>

          <div class="finished-actions">
            <button v-if="isHost" class="btn-new-game" @click="$emit('leave')">
              Start New Game
            </button>
            <button class="btn-secondary" @click="$emit('leave')">Return to Multiplayer</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import multiplayerService from '../services/multiplayerService'
import { SongMatcher } from '../services/SongMatcher'
import { AudioProgressionController } from '../services/AudioProgressionController'
import { useSongStore } from '../stores/songs'

export default {
  name: 'MultiplayerRoom',
  props: {
    room: {
      type: Object,
      required: true,
    },
    playerId: {
      type: String,
      required: true,
    },
    username: {
      type: String,
      required: true,
    },
  },
  emits: ['leave'],
  setup(props, { emit }) {
    const songStore = useSongStore()

    // OOP Service Instances
    const songMatcher = ref(null)
    const audioProgression = ref(new AudioProgressionController())

    // Progressive Reveal Configuration (matching single player)
    const progression = [
      { duration: 2, multipliers: { drums: 1.0, bass: 0, other: 0, vocals: 0 } }, // Level 1
      { duration: 4, multipliers: { drums: 1.0, bass: 1.0, other: 0, vocals: 0 } }, // Level 2
      { duration: 6, multipliers: { drums: 1.0, bass: 1.0, other: 1.0, vocals: 0 } }, // Level 3
      { duration: 8, multipliers: { drums: 1.0, bass: 1.0, other: 1.0, vocals: 0.5 } }, // Level 4 (50% vocals)
      { duration: 10, multipliers: { drums: 1.0, bass: 1.0, other: 1.0, vocals: 1.0 } }, // Level 5 (100% vocals)
    ]

    const currentGuess = ref('')
    const guessHistory = ref([])
    const gameFeed = ref([])
    const isPlaying = ref(false)
    const gameTime = ref(0)
    const gameTimer = ref(null)
    const durationTimer = ref(null)
    const tracks = ['vocals', 'drums', 'bass', 'other']
    const volumes = ref({
      vocals: 1,
      drums: 1,
      bass: 1,
      other: 1,
    })
    const audioElements = ref({})
    const stems = ref(null)

    // Computed properties
    const isHost = computed(() => props.room.host_id === props.playerId)

    const sortedPlayers = computed(() => {
      return [...props.room.players].sort((a, b) => {
        if (b.score !== a.score) return b.score - a.score
        if (a.time_taken !== b.time_taken) return a.time_taken - b.time_taken
        return a.guesses_count - b.guesses_count
      })
    })

    const currentPlayer = computed(() => {
      return props.room.players.find((p) => p.player_id === props.playerId)
    })

    const playerHasSolved = computed(() => {
      return currentPlayer.value?.solved || false
    })

    const unlockedTracks = computed(() => {
      // In cooperative mode, use shared unlocked tracks
      if (props.room.game_mode === 'cooperative') {
        return props.room.shared_unlocked_tracks || ['drums']
      }
      return currentPlayer.value?.unlocked_tracks || ['drums']
    })

    const currentProgression = computed(() => {
      // In cooperative mode, use shared information level
      const level = props.room.game_mode === 'cooperative' 
        ? (props.room.shared_information_level || 1)
        : (currentPlayer.value?.information_level || 1)
      return progression[Math.min(level - 1, progression.length - 1)]
    })

    const canMakeGuess = computed(() => {
      if (!currentPlayer.value) return false
      // Check if time has run out (3 minutes = 180 seconds)
      const timeRemaining = 180 - gameTime.value
      if (timeRemaining <= 0) return false

      // Cooperative mode: check shared guesses
      if (props.room.game_mode === 'cooperative') {
        const sharedGuesses = props.room.shared_guesses_count || 0
        return !currentPlayer.value.solved && sharedGuesses < 6
      }

      // Competitive mode: check individual guesses
      return (
        !currentPlayer.value.solved &&
        !currentPlayer.value.is_out_of_guesses &&
        currentPlayer.value.guesses_count < 6
      )
    })

    // Fuzzy search suggestions
    const suggestedSongs = computed(() => {
      if (!songMatcher.value || currentGuess.value.length < 2) {
        return []
      }
      return songMatcher.value.search(currentGuess.value, 5)
    })

    const statusClass = computed(() => {
      return `status-${props.room.status}`
    })

    const statusText = computed(() => {
      const statuses = {
        waiting: 'Waiting',
        playing: 'In Progress',
        finished: 'Finished',
      }
      return statuses[props.room.status] || props.room.status
    })

    const formattedTime = computed(() => {
      // Count down from 3 minutes (180 seconds)
      const timeRemaining = Math.max(0, 180 - gameTime.value)
      const minutes = Math.floor(timeRemaining / 60)
      const seconds = timeRemaining % 60
      return `${minutes}:${seconds.toString().padStart(2, '0')}`
    })

    // Methods
    const getGuessingPlaceholder = () => {
      if (!currentPlayer.value) return 'Waiting...'

      const timeRemaining = 180 - gameTime.value
      if (timeRemaining <= 0) return "⏱️ Time's up!"
      if (currentPlayer.value.solved) return '✅ You solved it!'
      if (currentPlayer.value.is_out_of_guesses || currentPlayer.value.guesses_count >= 6) {
        return '❌ Out of guesses!'
      }
      return 'Search for song or artist...'
    }

    const copyRoomCode = () => {
      navigator.clipboard.writeText(props.room.code)
      alert(`Room code ${props.room.code} copied to clipboard!`)
    }

    const startGame = () => {
      if (isHost.value && props.room.player_count >= 2) {
        multiplayerService.startGame()
      }
    }

    const togglePlay = () => {
      if (!stems.value) return

      isPlaying.value = !isPlaying.value

      if (isPlaying.value) {
        // Get current progression stage
        const stage = currentProgression.value
        const duration = stage.duration

        // Play all audio tracks with progressive reveal
        tracks.forEach((track) => {
          const audio = audioElements.value[track]
          if (audio) {
            // Apply progressive reveal with volume multipliers
            const isUnlocked = unlockedTracks.value.includes(track)
            const volumeMultiplier = stage.multipliers[track] || 0
            const effectiveVolume = isUnlocked ? volumes.value[track] * volumeMultiplier : 0
            audio.volume = effectiveVolume

            // Reset to start and play
            audio.currentTime = 0
            audio.play().catch((err) => console.error(`Error playing ${track}:`, err))
          }
        })

        // Set duration timer to stop audio after duration limit
        if (durationTimer.value) clearTimeout(durationTimer.value)
        durationTimer.value = setTimeout(() => {
          stopPlayback()
        }, duration * 1000)
      } else {
        stopPlayback()
      }
    }

    const stopPlayback = () => {
      isPlaying.value = false
      if (durationTimer.value) {
        clearTimeout(durationTimer.value)
        durationTimer.value = null
      }

      tracks.forEach((track) => {
        const audio = audioElements.value[track]
        if (audio) {
          audio.pause()
          audio.currentTime = 0
        }
      })
    }

    const loadAudio = (stemUrls) => {
      // Create audio elements for each stem
      tracks.forEach((track) => {
        if (stemUrls[track]) {
          const audio = new Audio(stemUrls[track])
          audio.loop = false
          // Start with volume based on whether track is unlocked
          const isUnlocked = unlockedTracks.value.includes(track)
          audio.volume = isUnlocked ? volumes.value[track] : 0
          audioElements.value[track] = audio

          // Sync all tracks to start at the same time
          audio.addEventListener('canplaythrough', () => {
            console.log(`${track} loaded (${isUnlocked ? 'unlocked' : 'locked'})`)
          })
        }
      })
    }

    const syncAudioPlayback = () => {
      // Synchronize all tracks to play together
      const refAudio = audioElements.value['drums']
      if (!refAudio) return

      setInterval(() => {
        const refTime = refAudio.currentTime
        tracks.forEach((track) => {
          const audio = audioElements.value[track]
          if (audio && Math.abs(audio.currentTime - refTime) > 0.3) {
            audio.currentTime = refTime
          }
        })
      }, 1000)
    }

    const updateVolume = (track, value) => {
      volumes.value[track] = parseFloat(value)

      // Update the actual audio element volume (respect progressive reveal)
      if (audioElements.value[track] && isPlaying.value) {
        const isUnlocked = unlockedTracks.value.includes(track)
        const volumeMultiplier = currentProgression.value.multipliers[track] || 0
        const effectiveVolume = isUnlocked ? parseFloat(value) * volumeMultiplier : 0
        audioElements.value[track].volume = effectiveVolume
      }
    }

    const toggleMute = (track) => {
      volumes.value[track] = volumes.value[track] === 0 ? 1 : 0

      // Update the actual audio element volume (respect progressive reveal)
      if (audioElements.value[track] && isPlaying.value) {
        const isUnlocked = unlockedTracks.value.includes(track)
        const volumeMultiplier = currentProgression.value.multipliers[track] || 0
        const effectiveVolume = isUnlocked ? volumes.value[track] * volumeMultiplier : 0
        audioElements.value[track].volume = effectiveVolume
      }
    }

    const submitGuess = (songTitle) => {
      if (!songTitle || playerHasSolved.value) return

      // Send guess to server for validation (server handles correctness check)
      multiplayerService.submitGuess(songTitle, gameTime.value)

      // Clear input
      currentGuess.value = ''
    }

    const submitGuessFromSearch = (song) => {
      submitGuess(song.title)
    }

    const handleEnterKey = () => {
      // Submit top suggestion when Enter is pressed
      if (suggestedSongs.value.length > 0) {
        submitGuessFromSearch(suggestedSongs.value[0])
      } else if (currentGuess.value.trim()) {
        // If no suggestions, submit raw text
        submitGuess(currentGuess.value.trim())
      }
    }

    const getWinnerName = () => {
      const winner = props.room.players.find((p) => p.player_id === props.room.winner)
      return winner?.username || 'Unknown'
    }

    // Start game timer
    const startGameTimer = () => {
      // SYNC FIX: Start timer from server time if available (for refreshes/late joins)
      if (props.room.time_elapsed) {
        gameTime.value = Math.floor(props.room.time_elapsed)
      } else {
        gameTime.value = 0
      }

      stopGameTimer()

      gameTimer.value = setInterval(() => {
        gameTime.value++
      }, 1000)
    }

    const stopGameTimer = () => {
      if (gameTimer.value) {
        clearInterval(gameTimer.value)
        gameTimer.value = null
      }
    }

    // WebSocket event handlers
    const handleGameStarted = (payload) => {
      console.log('Game started:', payload)

      // Store stems URLs and load audio
      if (payload.stems) {
        stems.value = payload.stems
        loadAudio(payload.stems)
        syncAudioPlayback()
      }

      // Initialize volumes from shared state in cooperative mode
      if (props.room.game_mode === 'cooperative' && props.room.shared_volumes) {
        volumes.value = { ...props.room.shared_volumes }
      }

      startGameTimer()
      gameFeed.value.unshift({
        type: 'info',
        message: '🎮 Game started! Good luck!',
      })
    }

    const handleGuessSubmitted = (payload) => {
      console.log('Guess submitted:', payload)
      if (payload.player_id !== props.playerId) {
        const message = payload.is_correct
          ? `${payload.username} guessed correctly! ✅`
          : `${payload.username} made a guess ❌`
        gameFeed.value.unshift({
          type: payload.is_correct ? 'success' : 'info',
          message,
        })
      }
    }

    const handlePlayerProgress = (payload) => {
      console.log('Player progress:', payload)

      // Update guess history for current player
      if (payload.player_id === props.playerId) {
        guessHistory.value.push({
          text: payload.guess,
          correct: payload.is_correct,
        })

        // Add to game feed
        if (payload.is_correct) {
          gameFeed.value.unshift({
            type: 'success',
            message: `✅ Correct! You guessed it!`,
          })
        } else {
          gameFeed.value.unshift({
            type: 'error',
            message: `❌ Wrong: "${payload.guess}"`,
          })
        }
      } else {
        // Other player's progress
        const message = payload.is_correct
          ? `${payload.username} guessed correctly! ✅`
          : `${payload.username} guessed: "${payload.guess}" ❌`
        gameFeed.value.unshift({
          type: payload.is_correct ? 'success' : 'info',
          message,
        })
      }
      
      // In cooperative mode, update unlocked tracks when information level changes
      if (props.room.game_mode === 'cooperative' && payload.room) {
        const newLevel = payload.room.shared_information_level
        const oldLevel = props.room.shared_information_level || 1
        
        if (newLevel > oldLevel && audioElements.value) {
          console.log('Coop mode: Information level increased to', newLevel)
          const newUnlockedTracks = payload.room.shared_unlocked_tracks || []
          
          // Update audio volumes for newly unlocked tracks
          newUnlockedTracks.forEach((track) => {
            const audio = audioElements.value[track]
            if (audio) {
              const effectiveVolume = volumes.value[track]
              audio.volume = effectiveVolume
              console.log(`Set ${track} volume to ${effectiveVolume}`)
            }
          })
          
          // Show notification for newly unlocked tracks
          const oldUnlockedTracks = props.room.shared_unlocked_tracks || ['drums']
          const newlyUnlocked = newUnlockedTracks.filter(t => !oldUnlockedTracks.includes(t))
          if (newlyUnlocked.length > 0) {
            gameFeed.value.unshift({
              type: 'info',
              message: `🔓 Team unlocked: ${newlyUnlocked.join(', ')}`,
            })
          }
        }
      }
    }

    const handleTrackUnlocked = (payload) => {
      console.log('Track unlocked:', payload)

      // Update audio volumes for newly unlocked tracks
      if (payload.player_id === props.playerId && audioElements.value) {
        console.log('Updating volumes for unlocked tracks:', payload.unlocked_tracks)
        payload.unlocked_tracks.forEach((track) => {
          const audio = audioElements.value[track]
          if (audio) {
            const effectiveVolume = volumes.value[track]
            audio.volume = effectiveVolume
            console.log(`Set ${track} volume to ${effectiveVolume}`)

            // If audio is already playing, ensure it continues with new volume
            if (isPlaying.value && audio.paused) {
              audio.play().catch((err) => console.error(`Error playing ${track}:`, err))
            }
          }
        })

        // Show notification
        const newTracks = payload.unlocked_tracks.filter(
          (t) => !currentPlayer.value?.unlocked_tracks?.includes(t),
        )
        if (newTracks.length > 0) {
          gameFeed.value.unshift({
            type: 'info',
            message: `🔓 Unlocked: ${newTracks.join(', ')}`,
          })
        }
      }
    }

    const handleFinalStand = (payload) => {
      console.log('Final stand triggered:', payload)
      gameFeed.value.unshift({
        type: 'warning',
        message: `⏱️ ${payload.first_solver_username} solved it! Final stand - ${payload.countdown_seconds} seconds!`,
      })
    }

    const handleGameFinished = (payload) => {
      console.log('Game finished:', payload)
      stopGameTimer()
      gameFeed.value.unshift({
        type: 'success',
        message: `🏆 Game over! Winner: ${payload.winner_username}`,
      })
    }

    const handleGameWon = (payload) => {
      console.log('Game won:', payload)
      stopGameTimer()
      gameFeed.value.unshift({
        type: 'success',
        message: `🏆 ${payload.winner_username} won the game!`,
      })
    }

    const handlePlayerLeft = (payload) => {
      console.log('Player left:', payload)
      gameFeed.value.unshift({
        type: 'info',
        message: `${payload.username} left the game`,
      })
    }

    const handleTrackMuted = (payload) => {
      // In cooperative mode, sync volumes for ALL players (including self)
      // In competitive mode, only sync from other players
      if (props.room.game_mode === 'cooperative') {
        volumes.value[payload.track] = payload.volume
        // Update audio volume
        if (audioElements.value[payload.track]) {
          audioElements.value[payload.track].volume = payload.volume
        }
      } else if (payload.player_id !== props.playerId) {
        // Competitive mode: only sync from other players
        volumes.value[payload.track] = payload.volume
      }
    }

    const handleNextSong = (payload) => {
      console.log('Next song:', payload)

      // Stop current audio
      stopPlayback()

      // Reset timer for new song
      gameTime.value = 0

      // Update room data with new song information (includes player scores)
      if (payload.room) {
        Object.assign(props.room, payload.room)
      }

      // Reset local player state for new song (but preserve cumulative score)
      if (currentPlayer.value) {
        currentPlayer.value.information_level = 1
        currentPlayer.value.unlocked_tracks = ['drums']
        currentPlayer.value.solved = false
        currentPlayer.value.guesses_count = 0
        currentPlayer.value.song_score = 0 // Reset song score, not total score
      }

      // Clear guess history for new song
      guessHistory.value = []

      // Show transition message
      gameFeed.value.unshift({
        type: 'info',
        message: `📻 Next song (${payload.song_index + 1}/${payload.total_songs})`,
      })

      // Update audio sources with new stems
      if (payload.stems && audioElements.value) {
        const stemData = payload.stems
        tracks.forEach((track) => {
          const audio = audioElements.value[track]
          if (audio && stemData[track]) {
            audio.src = stemData[track]
            audio.load()
          }
        })
      }

      // Clear guess input
      currentGuess.value = ''
    }

    const handleRoundFinished = (payload) => {
      console.log('Round finished:', payload)

      // Stop timers and audio
      stopGameTimer()
      stopPlayback()

      // Update room state with final data
      if (payload.room) {
        Object.assign(props.room, payload.room)
      }

      if (payload.players && Array.isArray(payload.players)) {
        // Replace players array reactively for Vue
        props.room.players.splice(0, props.room.players.length, ...payload.players)
      }

      // Ensure finished state is reflected even if payload room missed it
      props.room.status = 'finished'

      gameFeed.value.unshift({
        type: 'success',
        message: `🏆 Round Complete! Check the leaderboard!`,
      })
    }

    // Setup
    onMounted(async () => {
      // Initialize SongMatcher with song list from store
      await songStore.fetchTitles()
      songMatcher.value = new SongMatcher(songStore.songTitles)

      // SYNC FIX: If already playing on mount (refresh), start timer immediately
      if (props.room.status === 'playing') {
        startGameTimer()
      }

      // Register event listeners
      multiplayerService.on('GAME_STARTED', handleGameStarted)
      multiplayerService.on('PLAYER_PROGRESS', handlePlayerProgress)
      multiplayerService.on('TRACK_UNLOCKED', handleTrackUnlocked)
      multiplayerService.on('NEXT_SONG', handleNextSong)
      multiplayerService.on('ROUND_FINISHED', handleRoundFinished)
      multiplayerService.on('PLAYER_LEFT', handlePlayerLeft)
      multiplayerService.on('TRACK_MUTED', handleTrackMuted)
    })

    // Watch for song store updates
    watch(
      () => songStore.songTitles,
      (newTitles) => {
        if (songMatcher.value && newTitles.length > 0) {
          songMatcher.value.updateSongList(newTitles)
        }
      },
      { deep: true },
    )

    // SYNC FIX: Watch room updates for drift correction
    watch(
      () => props.room.time_elapsed,
      (newVal) => {
        if (newVal !== undefined && Math.abs(gameTime.value - newVal) > 2) {
          console.log('Syncing timer drift:', gameTime.value, '->', newVal)
          gameTime.value = Math.floor(newVal)
        }
      },
    )

    // Watch for unlocked tracks changes and update audio volumes
    watch(
      () => unlockedTracks.value,
      (newUnlockedTracks) => {
        if (audioElements.value && isPlaying.value) {
          tracks.forEach((track) => {
            const audio = audioElements.value[track]
            if (audio) {
              const isUnlocked = newUnlockedTracks.includes(track)
              const effectiveVolume = isUnlocked ? volumes.value[track] : 0
              audio.volume = effectiveVolume
              console.log(`Updated ${track} volume: ${effectiveVolume} (unlocked: ${isUnlocked})`)
            }
          })
        }
      },
      { deep: true },
    )

    // Cleanup
    onUnmounted(() => {
      stopGameTimer()
      if (durationTimer.value) {
        clearTimeout(durationTimer.value)
      }
    })

    // Watch for game status changes
    watch(
      () => props.room.status,
      (newStatus, oldStatus) => {
        if (newStatus === 'playing' && oldStatus === 'waiting') {
          startGameTimer()
        } else if (newStatus === 'finished') {
          stopGameTimer()
        }
      },
    )

    return {
      currentGuess,
      guessHistory,
      gameFeed,
      isPlaying,
      gameTime,
      tracks,
      volumes,
      isHost,
      sortedPlayers,
      playerHasSolved,
      currentPlayer,
      unlockedTracks,
      suggestedSongs,
      statusClass,
      statusText,
      formattedTime,
      getGuessingPlaceholder,
      copyRoomCode,
      startGame,
      togglePlay,
      stopPlayback,
      updateVolume,
      toggleMute,
      submitGuess,
      submitGuessFromSearch,
      handleEnterKey,
      getWinnerName,
      currentProgression,
      canMakeGuess,
    }
  },
}
</script>

<style scoped>
.multiplayer-room {
  max-width: 1400px;
  margin: 0 auto;
}

.room-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 1.5rem 2rem;
  border-radius: 12px 12px 0 0;
  margin-bottom: 0;
}

.header-content h2 {
  margin: 0 0 0.5rem 0;
  font-size: 1.8rem;
}

.room-info {
  display: flex;
  gap: 1rem;
  align-items: center;
}

.player-count {
  background: rgba(255, 255, 255, 0.2);
  padding: 0.25rem 0.75rem;
  border-radius: 20px;
  font-size: 0.9rem;
}

.status-badge {
  padding: 0.25rem 0.75rem;
  border-radius: 20px;
  font-size: 0.9rem;
  font-weight: 600;
}

.status-waiting {
  background: #ffd93d;
  color: #333;
}

.status-playing {
  background: #6bcf7f;
  color: white;
}

.status-finished {
  background: #ff6b6b;
  color: white;
}

.header-actions {
  display: flex;
  gap: 0.75rem;
}

.btn-copy,
.btn-leave {
  padding: 0.5rem 1rem;
  border: 2px solid white;
  border-radius: 8px;
  background: transparent;
  color: white;
  cursor: pointer;
  font-weight: 600;
  transition: all 0.3s;
}

.btn-copy:hover {
  background: white;
  color: #667eea;
}

.btn-leave:hover {
  background: #ff6b6b;
  border-color: #ff6b6b;
}

.room-content {
  display: grid;
  grid-template-columns: 300px 1fr;
  gap: 1.5rem;
  background: #f5f7fa;
  padding: 1.5rem;
  border-radius: 0 0 12px 12px;
  min-height: 600px;
}

/* Players Panel */
.players-panel {
  background: white;
  border-radius: 12px;
  padding: 1.5rem;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.players-panel h3 {
  margin-top: 0;
  margin-bottom: 1rem;
  font-size: 1.2rem;
  color: #1a1a2e;
}

.players-list {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.player-card {
  display: flex;
  gap: 0.75rem;
  padding: 0.75rem;
  background: #f8f9fa;
  border-radius: 8px;
  border-left: 4px solid #e0e0e0;
  transition: all 0.3s;
}

.player-card.is-you {
  background: #e3f2fd;
  border-left-color: #2196f3;
}

.player-card.is-winner {
  background: #fff9c4;
  border-left-color: #ffd700;
}

.player-card.has-solved {
  background: #e8f5e9;
  border-left-color: #4caf50;
}

.player-rank {
  font-size: 1.2rem;
  font-weight: 700;
  color: #666;
  min-width: 24px;
}

.player-info {
  flex: 1;
}

.player-name {
  font-weight: 600;
  margin-bottom: 0.25rem;
  color: #1a1a2e;
}

.host-badge,
.you-badge {
  font-size: 0.8rem;
  margin-left: 0.25rem;
}

.you-badge {
  color: #2196f3;
  font-weight: 600;
}

.player-stats {
  font-size: 0.85rem;
  color: #666;
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}

/* Game Panel */
.game-panel {
  background: white;
  border-radius: 12px;
  padding: 2rem;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.waiting-screen,
.game-screen,
.finished-screen {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.waiting-content {
  text-align: center;
  max-width: 500px;
}

.waiting-content h3 {
  font-size: 2rem;
  margin-bottom: 1rem;
  color: #1a1a2e;
}

.waiting-content strong {
  color: #667eea;
  font-size: 1.5rem;
}

.host-controls {
  margin-top: 2rem;
}

.info-text {
  color: #666;
  margin-bottom: 1rem;
}

.btn-start,
.btn-new-game {
  padding: 1rem 2rem;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 8px;
  font-size: 1.1rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s;
}

.btn-start:hover:not(:disabled),
.btn-new-game:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
}

.btn-secondary {
  padding: 0.9rem 1.6rem;
  background: #f4f6fb;
  color: #1a1a2e;
  border: 1px solid #d6dcf5;
  border-radius: 8px;
  font-size: 1rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
}

.btn-secondary:hover {
  background: #e9edfb;
  transform: translateY(-1px);
}

.finished-actions {
  display: flex;
  gap: 0.75rem;
  margin-top: 1rem;
  flex-wrap: wrap;
}

.btn-start:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* Game Screen */
.game-screen {
  width: 100%;
  align-items: stretch;
}

.game-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 2rem;
}

.game-header h3 {
  margin: 0;
  font-size: 1.5rem;
  color: #1a1a2e;
}

.song-progress {
  font-size: 1.1rem;
  font-weight: 600;
  color: #667eea;
  background: #f0f4ff;
  padding: 0.5rem 1rem;
  border-radius: 20px;
}

.timer {
  font-size: 1.5rem;
  font-weight: 700;
  color: #667eea;
  transition: all 0.3s ease;
}

.timer-warning {
  color: #ff9800;
  animation: pulse-warning 1s ease-in-out infinite;
}

.timer-critical {
  color: #f44336;
  animation: pulse-critical 0.5s ease-in-out infinite;
}

@keyframes pulse-warning {
  0%,
  100% {
    transform: scale(1);
    opacity: 1;
  }
  50% {
    transform: scale(1.05);
    opacity: 0.9;
  }
}

@keyframes pulse-critical {
  0%,
  100% {
    transform: scale(1);
    opacity: 1;
  }
  50% {
    transform: scale(1.1);
    opacity: 0.8;
  }
}

.audio-controls {
  background: #f8f9fa;
  padding: 1.5rem;
  border-radius: 8px;
  margin-bottom: 1.5rem;
}

.btn-play {
  width: 100%;
  padding: 1rem;
  background: #667eea;
  color: white;
  border: none;
  border-radius: 8px;
  font-size: 1.1rem;
  font-weight: 600;
  cursor: pointer;
  margin-bottom: 1rem;
  transition: all 0.3s;
}

.btn-play:hover {
  background: #5568d3;
  transform: translateY(-2px);
}

.track-controls {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1rem;
}

.track-control {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  transition: opacity 0.3s;
}

.track-control.track-locked {
  opacity: 0.4;
}

.track-control.track-locked label {
  color: #999;
}

.track-control label {
  font-weight: 600;
  color: #333;
  text-transform: capitalize;
  display: flex;
  align-items: center;
  gap: 0.3rem;
}

.lock-icon {
  font-size: 0.9em;
  opacity: 0.7;
}

.track-control input[type='range'] {
  width: 100%;
}

.track-control input[type='range']:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-mute {
  padding: 0.5rem;
  background: #e0e0e0;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.3s;
}

.btn-mute:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-mute.muted {
  background: #ff6b6b;
  color: white;
}

.guess-section {
  margin-bottom: 1.5rem;
  position: relative;
}

.search-wrapper {
  position: relative;
  width: 100%;
}

.guess-input {
  width: 100%;
  padding: 0.75rem 1rem;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  font-size: 1rem;
  box-sizing: border-box;
}

.guess-input:focus {
  outline: none;
  border-color: #667eea;
}

.guess-input:disabled {
  background: #f5f5f5;
  cursor: not-allowed;
  opacity: 0.6;
}

.guess-counter {
  margin-top: 0.5rem;
  font-size: 0.9rem;
  color: #666;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.out-of-guesses {
  color: #ff6b6b;
  font-weight: 600;
  animation: pulse 1s infinite;
}

@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}

/* Fuzzy Search Suggestions Dropdown */
.suggestions {
  position: absolute;
  top: 100%;
  left: 0;
  right: 0;
  background: white;
  border: 2px solid #667eea;
  border-top: none;
  border-radius: 0 0 8px 8px;
  list-style: none;
  padding: 0;
  margin: 0;
  max-height: 300px;
  overflow-y: auto;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  z-index: 1000;
}

.suggestions li {
  padding: 0.75rem 1rem;
  cursor: pointer;
  display: flex;
  justify-content: space-between;
  align-items: center;
  transition: background 0.2s;
  border-bottom: 1px solid #f0f0f0;
}

.suggestions li:last-child {
  border-bottom: none;
}

.suggestions li:hover {
  background: #f8f9fa;
}

.suggestion-info {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.suggestion-title {
  font-weight: 600;
  color: #1a1a2e;
  font-size: 0.95rem;
}

.suggestion-artist {
  font-size: 0.85rem;
  color: #666;
}

.suggestion-arrow {
  color: #667eea;
  font-size: 1.2rem;
  opacity: 0;
  transition: opacity 0.2s;
}

.suggestions li:hover .suggestion-arrow {
  opacity: 1;
}

/* Slide-up animation for suggestions */
.slide-up-enter-active,
.slide-up-leave-active {
  transition: all 0.3s ease;
}

.slide-up-enter-from {
  opacity: 0;
  transform: translateY(-10px);
}

.slide-up-leave-to {
  opacity: 0;
  transform: translateY(-10px);
}

.btn-guess {
  padding: 0.75rem 1.5rem;
  background: #6bcf7f;
  color: white;
  border: none;
  border-radius: 8px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s;
}

.btn-guess:hover:not(:disabled) {
  background: #5ab66f;
  transform: translateY(-2px);
}

.btn-guess:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.guess-history {
  margin-bottom: 1.5rem;
}

.guess-history h4 {
  margin-bottom: 0.5rem;
  color: #666;
}

.history-list {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.history-item {
  padding: 0.5rem 1rem;
  background: #ffe0e0;
  color: #d32f2f;
  border-radius: 20px;
  font-size: 0.9rem;
}

.history-item.correct {
  background: #e8f5e9;
  color: #2e7d32;
}

.game-feed {
  max-height: 200px;
  overflow-y: auto;
  padding: 1rem;
  background: #f8f9fa;
  border-radius: 8px;
}

.feed-item {
  padding: 0.5rem;
  margin-bottom: 0.5rem;
  border-left: 3px solid #e0e0e0;
  padding-left: 0.75rem;
}

.feed-item.success {
  border-left-color: #4caf50;
  color: #2e7d32;
}

.feed-item.error {
  border-left-color: #f44336;
  color: #c62828;
}

.feed-item.info {
  border-left-color: #2196f3;
  color: #1565c0;
}

/* Finished Screen */
.winner-announcement {
  text-align: center;
  margin-bottom: 2rem;
}

.winner-announcement h2 {
  font-size: 2.5rem;
  margin-bottom: 1rem;
  color: #1a1a2e;
}

.winner-info h3 {
  font-size: 1.8rem;
  color: #ffd700;
}

.final-standings {
  width: 100%;
  max-width: 500px;
  margin-bottom: 2rem;
}

.final-standings h3 {
  text-align: center;
  margin-bottom: 1rem;
  color: #1a1a2e;
}

.standings-list {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.standing-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1rem;
  background: #f8f9fa;
  border-radius: 8px;
}

.standing-item .rank {
  font-size: 1.2rem;
  font-weight: 700;
  color: #666;
  min-width: 30px;
}

.standing-item .name {
  flex: 1;
  font-weight: 600;
  color: #1a1a2e;
}

.standing-item .score {
  font-weight: 700;
  color: #667eea;
}

/* Cooperative Mode Styles */
.coop-banner {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 1rem;
  border-radius: 8px;
  margin-bottom: 1rem;
}

.coop-info {
  display: flex;
  justify-content: space-around;
  gap: 1rem;
  flex-wrap: wrap;
}

.coop-stat {
  font-weight: 600;
  font-size: 0.95rem;
  padding: 0.5rem 1rem;
  background: rgba(255, 255, 255, 0.2);
  border-radius: 20px;
}

.coop-results {
  text-align: center;
  margin: 2rem 0;
}

.coop-results h3 {
  color: #667eea;
  margin-bottom: 1rem;
}

.team-score-display {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 2rem;
  border-radius: 12px;
  margin: 1rem 0;
}

.team-final-score {
  font-size: 2rem;
  font-weight: 700;
  margin-bottom: 0.5rem;
}

.team-message {
  font-size: 1.2rem;
  font-weight: 500;
}

@media (max-width: 1024px) {
  .room-content {
    grid-template-columns: 1fr;
  }

  .track-controls {
    grid-template-columns: 1fr;
  }
  
  .coop-info {
    flex-direction: column;
    align-items: center;
  }
}
</style>
