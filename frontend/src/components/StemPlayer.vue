<script setup>
import { ref, onMounted, onUnmounted, computed } from 'vue'
import { Howl } from 'howler'

const props = defineProps({
  song: {
    type: Object,
    required: true,
  },
  // Passed from HomeView to track progression (0 to 5)
  currentGuessCount: {
    type: Number,
    default: 0
  }
})

const emit = defineEmits(['started'])

// --- Progression Configuration ---
// d: duration in seconds
// m: volume multipliers for each stem
const progression = [
  { d: 2,  m: { drums: 1.0, bass: 0,   other: 0,   vocals: 0   } }, // Guess 1
  { d: 4,  m: { drums: 1.0, bass: 1.0, other: 0,   vocals: 0   } }, // Guess 2
  { d: 6,  m: { drums: 1.0, bass: 1.0, other: 1.0, vocals: 0   } }, // Guess 3
  { d: 8,  m: { drums: 1.0, bass: 1.0, other: 1.0, vocals: 0.3 } }, // Guess 4 (Ghost Vocals)
  { d: 10, m: { drums: 1.0, bass: 1.0, other: 1.0, vocals: 1.0 } }, // Guess 5
  { d: 10, m: { drums: 1.0, bass: 1.0, other: 1.0, vocals: 1.0 } }  // Guess 6
]

const currentRules = computed(() => progression[props.currentGuessCount] || progression[0])

// --- State ---
const hasStartedTimer = ref(false)
const isPlaying = ref(false)
const isLoading = ref(true)
const players = {} 
const stems = ['vocals', 'drums', 'bass', 'other']
let syncInterval = null 
let stopTimeout = null // To handle the duration cutoff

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
      html5: false, 
      preload: true,
      volume: 0, // Start at 0, startPlayback() will set correct volume
      onload: () => {
        loadedCount++
        if (loadedCount === 4) isLoading.value = false
      },
      onend: () => {
        if (stem === 'vocals') stopPlayback()
      },
    })
  })
}

const startSyncInterval = () => {
  syncInterval = setInterval(() => {
    if (!isPlaying.value || !players.vocals) return
    const masterPos = players.vocals.seek()
    stems.forEach((stem) => {
      if (stem === 'vocals') return
      const currentPos = players[stem].seek()
      if (Math.abs(masterPos - currentPos) > 0.1) {
        players[stem].seek(masterPos)
      }
    })
  }, 2000) 
}

const stopSyncInterval = () => {
  if (syncInterval) clearInterval(syncInterval)
}

const startPlayback = () => {
  if (!hasStartedTimer.value) {
    emit('started')
    hasStartedTimer.value = true
  }

  isPlaying.value = true
  
  stems.forEach((stem) => {
    // Final Volume = User's Slider * Progression Multiplier
    const multiplier = currentRules.value.m[stem]
    const finalVol = volumes.value[stem] * multiplier
    
    players[stem].volume(finalVol)
    players[stem].play()
  })

  startSyncInterval()

  // Cut off playback after the allowed duration for this guess
  stopTimeout = setTimeout(() => {
    if (isPlaying.value) stopPlayback()
  }, currentRules.value.d * 1000)
}

const stopPlayback = () => {
  isPlaying.value = false
  if (stopTimeout) clearTimeout(stopTimeout)
  
  stems.forEach((stem) => {
    players[stem].pause()
    players[stem].seek(0) // Reset to start for next play
  })
  stopSyncInterval()
}

const togglePlay = () => {
  if (isPlaying.value) stopPlayback()
  else startPlayback()
}

const updateVolume = (stem, event) => {
  const newVol = parseFloat(event.target.value)
  volumes.value[stem] = newVol
  
  // Real-time update if playing, respecting the multiplier
  if (players[stem]) {
    const multiplier = currentRules.value.m[stem]
    players[stem].volume(newVol * multiplier)
  }
}

onMounted(() => initializeAudio())

onUnmounted(() => {
  stopSyncInterval()
  if (stopTimeout) clearTimeout(stopTimeout)
  stems.forEach((stem) => {
    if (players[stem]) players[stem].unload()
  })
})
</script>

<template>
  <div class="player-card">
    <div class="header-row">
      <h2>Daily Challenge</h2>
      <div v-if="!isLoading" class="duration-badge">
        {{ currentRules.d }}s Clip
      </div>
    </div>

    <div v-if="isLoading" class="loading-container">
      <div class="spinner"></div>
      <p>Decoding Audio Stems...</p>
    </div>

    <div v-else class="controls">
      <button @click="togglePlay" :class="['play-btn', { playing: isPlaying }]">
        <span v-if="!isPlaying">▶ PLAY {{ currentRules.d }}s CLIP</span>
        <span v-else>⏸ STOP</span>
      </button>

      <div class="mixer">
        <div 
          v-for="stem in stems" 
          :key="stem" 
          class="stem-control"
          :class="{ 
            locked: currentRules.m[stem] === 0,
            ghost: currentRules.m[stem] > 0 && currentRules.m[stem] < 1 
          }"
        >
          <div class="label-box">
            <label>{{ stem.toUpperCase() }}</label>
            <span v-if="currentRules.m[stem] === 0" class="icon">🔒</span>
            <span v-else-if="currentRules.m[stem] < 1" class="icon">👻</span>
          </div>
          
          <div class="slider-wrapper">
             <input
              type="range"
              min="0"
              max="1"
              step="0.05"
              :disabled="currentRules.m[stem] === 0"
              :value="volumes[stem]"
              @input="(event) => updateVolume(stem, event)"
            />
          </div>
        </div>
      </div>
      <p class="hint-text" v-if="currentRules.m.vocals === 0.3">
        Vocal "Ghost Mode" Active — Listen closely...
      </p>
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

.header-row {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 15px;
  margin-bottom: 20px;
}

.duration-badge {
  background: #41b883;
  color: black;
  font-size: 0.7rem;
  font-weight: bold;
  padding: 4px 8px;
  border-radius: 4px;
  text-transform: uppercase;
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

.play-btn.playing { background: #f8f8f8; }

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
  transition: opacity 0.3s ease;
}

.stem-control.locked {
  opacity: 0.2;
  filter: grayscale(1);
}

.stem-control.ghost label {
  color: #f1c40f; /* Ghostly Gold */
}

.label-box {
  width: 90px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

label {
  text-align: left;
  font-weight: bold;
  font-size: 0.7rem;
  color: #888;
  letter-spacing: 1px;
}

.icon { font-size: 0.9rem; }

.slider-wrapper { flex: 1; display: flex; align-items: center; }

input[type='range'] {
  width: 100%;
  cursor: pointer;
  accent-color: #41b883;
}

.hint-text {
  margin-top: 15px;
  font-size: 0.8rem;
  color: #f1c40f;
  font-style: italic;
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

@keyframes spin { to { transform: rotate(360deg); } }
</style>