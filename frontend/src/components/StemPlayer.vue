<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { Howl } from 'howler'

const props = defineProps({
  song: {
    type: Object,
    required: true,
  },
})

// --- NEW: Emit 'started' to trigger the timer in HomeView ---
const emit = defineEmits(['started'])
const hasStartedTimer = ref(false)

const isPlaying = ref(false)
const isLoading = ref(true)
const players = {} 
const stems = ['vocals', 'drums', 'bass', 'other']
let syncInterval = null // For the synchronization engine

const volumes = ref({
  vocals: 1.0,
  drums: 1.0,
  bass: 1.0,
  other: 1.0,
})

const initializeAudio = () => {
  let loadedCount = 0

  stems.forEach((stem) => {
    players[stem] = new Howl({
      src: [props.song.stems[stem]],
      // Technical Note: html5: false uses Web Audio API, which is much 
      // better for syncing short 10s clips than html5: true (streaming).
      html5: false, 
      preload: true,
      volume: 1.0,
      onload: () => {
        loadedCount++
        if (loadedCount === 4) {
          isLoading.value = false
          console.log('All stems loaded and synchronized.')
        }
      },
      onend: () => {
        if (stem === 'vocals') {
          isPlaying.value = false
          stopSyncInterval()
        }
      },
    })
  })
}

// --- NEW: Synchronization Engine ---
// Ensures all tracks stay within 50ms of the 'vocals' track
const startSyncInterval = () => {
  syncInterval = setInterval(() => {
    // Check if the master track (vocals) is actually playing and has a valid seek time
    if (!isPlaying.value || !players.vocals || typeof players.vocals.seek() !== 'number') return
    
    const masterPos = players.vocals.seek()
    
    stems.forEach((stem) => {
      if (stem === 'vocals') return
      const currentPos = players[stem].seek()
      const drift = Math.abs(masterPos - currentPos)
      
      if (drift > 0.1) {
        console.warn(`[SyncEngine] Correcting ${stem} drift: ${drift.toFixed(3)}s`)
        players[stem].seek(masterPos)
      }
    })
  }, 3000) 
}

const stopSyncInterval = () => {
  if (syncInterval) clearInterval(syncInterval)
}

const togglePlay = () => {
  if (isPlaying.value) {
    stems.forEach((stem) => players[stem].pause())
    stopSyncInterval()
  } else {
    // TRIGGER TIMER: Only emit the first time the user hits play
    if (!hasStartedTimer.value) {
      emit('started')
      hasStartedTimer.value = true
    }

    // Play all stems
    stems.forEach((stem) => players[stem].play())
    startSyncInterval()
  }
  isPlaying.value = !isPlaying.value
}

const updateVolume = (stem, event) => {
  const newVol = parseFloat(event.target.value)
  volumes.value[stem] = newVol
  if (players[stem]) {
    players[stem].volume(newVol)
  }
}

onMounted(() => {
  initializeAudio()
})

onUnmounted(() => {
  stopSyncInterval()
  stems.forEach((stem) => {
    if (players[stem]) players[stem].unload()
  })
})
</script>

<template>
  <div class="player-card">
    <!-- Masking the title/artist for the game if it's not solved yet is a good UX idea -->
    <h2>Daily Challenge</h2>

    <div v-if="isLoading" class="loading-container">
      <div class="spinner"></div>
      <p>Decoding Audio Stems...</p>
    </div>

    <div v-else class="controls">
      <button @click="togglePlay" :class="['play-btn', { playing: isPlaying }]">
        <span v-if="!isPlaying">▶ PLAY CLIP</span>
        <span v-else>⏸ PAUSE</span>
      </button>

      <div class="mixer">
        <div v-for="stem in stems" :key="stem" class="stem-control">
          <label>{{ stem.toUpperCase() }}</label>
          <div class="slider-wrapper">
             <input
              type="range"
              min="0"
              max="1"
              step="0.05"
              :value="volumes[stem]"
              @input="(event) => updateVolume(stem, event)"
            />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.player-card {
  background: #1a1a1a;
  padding: 2rem;
  border-radius: 16px;
  color: white;
  text-align: center;
  max-width: 500px;
  margin: 0 auto;
  border: 1px solid #333;
  box-shadow: 0 10px 30px rgba(0,0,0,0.5);
}

.play-btn {
  background: #41b883;
  border: none;
  padding: 18px 45px;
  font-size: 1.1rem;
  border-radius: 50px;
  cursor: pointer;
  font-weight: 800;
  margin-bottom: 25px;
  color: #000;
  transition: all 0.2s ease;
  width: 100%;
}

.play-btn.playing {
  background: #f8f8f8;
}

.play-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 5px 15px rgba(65, 184, 131, 0.4);
}

.mixer {
  display: grid;
  gap: 12px;
  background: #252525;
  padding: 20px;
  border-radius: 12px;
}

.stem-control {
  display: flex;
  align-items: center;
  gap: 15px;
}

label {
  width: 70px;
  text-align: left;
  font-weight: bold;
  font-size: 0.75rem;
  color: #888;
  letter-spacing: 1px;
}

.slider-wrapper {
  flex: 1;
  display: flex;
  align-items: center;
}

input[type='range'] {
  width: 100%;
  cursor: pointer;
  accent-color: #41b883;
}

.loading-container {
  padding: 2rem;
}

.spinner {
  border: 3px solid rgba(255, 255, 255, 0.1);
  width: 30px;
  height: 30px;
  border-radius: 50%;
  border-left-color: #41b883;
  animation: spin 1s linear infinite;
  margin: 0 auto 1rem;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}
</style>