<script setup>
import { ref, onMounted, onUnmounted, computed, watch } from 'vue'
import { Howl, Howler } from 'howler'

const props = defineProps({
  song: { type: Object, required: true },
  currentGuessCount: { type: Number, default: 0 }
})

const emit = defineEmits(['started'])

// --- State ---
const activeTab = ref('All') 
const isPlaying = ref(false)
const isLoading = ref(true)
const currentTime = ref(0)
const players = {} 
const stems = ['vocals', 'drums', 'bass', 'other']
const stemMapping = { 'Vocals': 'vocals', 'Drums': 'drums', 'Bass': 'bass', 'Melody': 'other' }

let stopTimeout = null 
let progressTimer = null
let syncInterval = null

// --- Band Progression (Layering Logic) ---
const progression = [
  { d: 2,  m: { drums: 1.0, bass: 0,   other: 0,   vocals: 0   } }, // Try 1
  { d: 4,  m: { drums: 1.0, bass: 1.0, other: 0,   vocals: 0   } }, // Try 2: Layered
  { d: 6,  m: { drums: 1.0, bass: 1.0, other: 1.0, vocals: 0   } }, // Try 3: Layered
  { d: 8,  m: { drums: 1.0, bass: 1.0, other: 1.0, vocals: 0.4 } }, // Try 4: Layered
  { d: 10, m: { drums: 1.0, bass: 1.0, other: 1.0, vocals: 1.0 } }, // Try 5: Layered
  { d: 10, m: { drums: 1.0, bass: 1.0, other: 1.0, vocals: 1.0 } }  
]

const currentRules = computed(() => progression[props.currentGuessCount] || progression[0])

const progressWidth = computed(() => `${(currentTime.value / currentRules.value.d) * 100}%`)

const isLocked = (tabName) => {
  if (tabName === 'All') return false
  return currentRules.value.m[stemMapping[tabName]] === 0
}

const selectTab = (tab) => {
  if (isLocked(tab)) return
  activeTab.value = tab
  if (isPlaying.value) updateLiveVolumes()
}

// --- Audio Core logic ---

const initializeAudio = () => {
  let loadedCount = 0
  stems.forEach((stem) => {
    players[stem] = new Howl({
      src: [props.song.stems[stem]],
      format: ['mp3'],
      html5: false, // Essential for sync
      preload: true,
      volume: 0,
      onload: () => {
        loadedCount++
        if (loadedCount === 4) isLoading.value = false
      },
      onloaderror: (id, err) => console.error("Audio Load Error:", stem, err)
    })
  })
}

const updateLiveVolumes = () => {
  stems.forEach((stem) => {
    if (!players[stem]) return
    const progressionMult = currentRules.value.m[stem]
    
    let finalVol = 0
    if (activeTab.value === 'All') {
      // Band Mode: play everything unlocked so far
      finalVol = progressionMult
    } else {
      // Solo Mode: only play if this specific tab matches the stem
      finalVol = (stemMapping[activeTab.value] === stem) ? 1.0 : 0
    }
    players[stem].volume(finalVol)
  })
}

const startPlayback = async () => {
  if (Howler.ctx && Howler.ctx.state === 'suspended') await Howler.ctx.resume()

  emit('started')
  isPlaying.value = true
  currentTime.value = 0
  updateLiveVolumes()
  
  // Start ALL at once
  stems.forEach(s => {
    players[s].seek(0)
    players[s].play()
  })

  // Sync logic to prevent drifting
  syncInterval = setInterval(() => {
    const masterPos = players['drums'].seek()
    stems.forEach(s => {
      if (Math.abs(players[s].seek() - masterPos) > 0.05) {
        players[s].seek(masterPos)
      }
    })
  }, 1000)

  progressTimer = setInterval(() => {
    if (currentTime.value < currentRules.value.d) currentTime.value += 0.1
  }, 100)

  stopTimeout = setTimeout(() => stopPlayback(), currentRules.value.d * 1000)
}

const stopPlayback = () => {
  isPlaying.value = false
  currentTime.value = 0
  clearInterval(syncInterval)
  clearInterval(progressTimer)
  clearTimeout(stopTimeout)
  stems.forEach(s => { if (players[s]) players[s].stop() })
}

const togglePlay = () => isPlaying.value ? stopPlayback() : startPlayback()

onMounted(() => initializeAudio())

// Watch for song changes and reinitialize audio
watch(() => props.song.stems, (newStems, oldStems) => {
  // Check if stems actually changed (compare URLs)
  const stemsChanged = stems.some(stem => newStems?.[stem] !== oldStems?.[stem])
  
  if (stemsChanged) {
    console.log('Song changed, reinitializing audio...')
    // Stop current playback
    stopPlayback()
    
    // Unload old audio
    stems.forEach(s => {
      if (players[s]) {
        players[s].unload()
        delete players[s]
      }
    })
    
    // Reset state
    isLoading.value = true
    activeTab.value = 'All'
    currentTime.value = 0
    
    // Reinitialize with new song
    initializeAudio()
  }
}, { deep: true })

onUnmounted(() => {
  stopPlayback()
  stems.forEach(s => players[s]?.unload())
})
</script>
<template>
  <div class="player-container card">
    <!-- Stem Selection Tabs -->
    <div class="stem-tabs">
      <button 
        v-for="s in ['All', 'Vocals', 'Drums', 'Bass', 'Melody']" 
        :key="s" 
        class="stem-tab" 
        :class="{ active: activeTab === s, disabled: isLocked(s) }"
        @click="selectTab(s)"
      >
        <span v-if="isLocked(s)" class="lock-icon">🔒</span>
        {{ s }}
      </button>
    </div>

    <!-- Waveform Area -->
    <div class="waveform-box">
      <div v-if="isLoading" class="loader-content">
        <div class="spinner"></div>
        <p>Tuning Stems...</p>
      </div>
      <div v-else class="bars">
        <div v-for="n in 40" :key="n" 
          class="bar" 
          :class="{ animate: isPlaying }" 
          :style="{ 
            height: `${20 + Math.random() * 60}%`,
            animationDelay: `${n * 0.05}s` 
          }"
        ></div>
      </div>
    </div>

    <!-- Controls Row -->
    <div class="player-controls">
      <button @click="togglePlay" class="main-play-btn" :class="{ playing: isPlaying }" :disabled="isLoading">
        <span v-if="!isPlaying">▶</span>
        <span v-else>⏸</span>
      </button>

      <div class="time-info">
        <span class="time-label">{{ currentTime.toFixed(1) }}s</span>
        <div class="progress-bg">
          <div class="progress-fill" :style="{ width: progressWidth }"></div>
        </div>
        <span class="time-label">{{ currentRules.d }}s</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.player-container {
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid var(--border);
  padding: 24px;
  border-radius: 20px;
}

.stem-tabs {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  background: rgba(0, 0, 0, 0.3);
  padding: 4px;
  border-radius: 12px;
  margin-bottom: 24px;
  border: 1px solid var(--border);
}

.stem-tab {
  background: transparent;
  border: none;
  color: var(--muted);
  padding: 10px 5px;
  font-size: 0.85rem;
  font-weight: 800;
  cursor: pointer;
  border-radius: 10px;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
}

.stem-tab.active {
  background: var(--primary);
  color: white;
  box-shadow: 0 4px 15px rgba(124, 108, 255, 0.3);
}

.stem-tab.disabled {
  opacity: 0.25;
  cursor: not-allowed;
}

.lock-icon { font-size: 0.7rem; }

.waveform-box {
  height: 100px;
  background: rgba(0, 0, 0, 0.2);
  border-radius: 12px;
  margin-bottom: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1px solid rgba(255, 255, 255, 0.05);
}

.bars {
  display: flex;
  align-items: center;
  gap: 4px;
  height: 60px;
  width: 90%;
  justify-content: center;
}

.bar {
  width: 4px;
  background: var(--accent);
  border-radius: 10px;
  opacity: 0.2;
  transition: height 0.2s;
}

.bar.animate {
  opacity: 0.7;
  animation: pulse 0.6s infinite ease-in-out alternate;
}

@keyframes pulse {
  from { transform: scaleY(1); opacity: 0.4; }
  to { transform: scaleY(1.6); opacity: 1; }
}

.player-controls {
  display: flex;
  align-items: center;
  gap: 16px;
}

.main-play-btn {
  width: 60px;
  height: 60px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--primary), var(--accent));
  border: none;
  color: #0b102e;
  font-size: 1.4rem;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 20px rgba(56, 189, 248, 0.3);
}

.main-play-btn:disabled { opacity: 0.5; cursor: wait; }

.time-info {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 12px;
}

.time-label {
  font-family: monospace;
  font-size: 0.85rem;
  color: var(--muted);
  min-width: 35px;
}

.progress-bg {
  flex: 1;
  height: 8px;
  background: rgba(255, 255, 255, 0.1);
  border-radius: 10px;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  background: var(--accent);
  border-radius: 10px;
  transition: width 0.1s linear;
}

.footer-status {
  margin-top: 24px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.status-text { color: var(--muted); font-size: 0.9rem; margin: 0; }

.badge-set {
  background: rgba(56, 189, 248, 0.1);
  color: var(--accent);
  padding: 5px 12px;
  border-radius: 8px;
  font-size: 0.75rem;
  font-weight: 800;
  text-transform: uppercase;
}

.loader-content { text-align: center; }
.loader-content p { font-size: 0.8rem; color: var(--muted); margin-top: 8px; }

.spinner {
  width: 28px;
  height: 28px;
  border: 3px solid rgba(255, 255, 255, 0.1);
  border-top-color: var(--accent);
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin: 0 auto;
}

@keyframes spin { to { transform: rotate(360deg); } }

@media (max-width: 768px) {
  .stem-player {
    padding: 20px;
  }
  .player-title {
    font-size: 1rem;
  }
  .track-row {
    padding: 12px;
    gap: 12px;
  }
  .track-name {
    font-size: 0.85rem;
  }
  .volume-slider {
    width: 80px;
  }
}

@media (max-width: 520px) {
  .stem-player {
    padding: 16px;
  }
  .player-title {
    font-size: 0.9rem;
  }
  .track-row {
    padding: 10px;
    gap: 10px;
  }
  .track-icon {
    width: 32px;
    height: 32px;
    font-size: 0.9rem;
  }
  .track-name {
    font-size: 0.8rem;
  }
  .volume-slider {
    width: 60px;
  }
  .toggle-btn {
    padding: 8px;
    font-size: 0.85rem;
  }
  .status-text {
    font-size: 0.8rem;
  }
}
</style>