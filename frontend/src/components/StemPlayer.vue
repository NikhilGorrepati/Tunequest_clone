<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { Howl } from 'howler'

// Props: Receive the song data from the parent view
const props = defineProps({
  song: {
    type: Object,
    required: true,
  },
})

// State
const isPlaying = ref(false)
const isLoading = ref(true)
const players = {} // Will hold the 4 Howl instances
const stems = ['vocals', 'drums', 'bass', 'other']

// Volume State (1.0 = Max, 0.0 = Muted)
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
      html5: true, // Forces streaming (good for large files)
      preload: true,
      volume: 1.0,
      onload: () => {
        loadedCount++
        // When all 4 are loaded, we are ready
        if (loadedCount === 4) {
          isLoading.value = false
          console.log('All stems loaded!')
        }
      },
      onend: () => {
        // When audio finishes, reset state
        if (stem === 'vocals') isPlaying.value = false
      },
    })
  })
}

const togglePlay = () => {
  if (isPlaying.value) {
    // Pause all
    stems.forEach((stem) => players[stem].pause())
  } else {
    // Play all (Sync them)
    stems.forEach((stem) => players[stem].play())
  }
  isPlaying.value = !isPlaying.value
}

// Handle Volume Sliders
const updateVolume = (stem, event) => {
  const newVol = parseFloat(event.target.value)
  volumes.value[stem] = newVol
  if (players[stem]) {
    players[stem].volume(newVol)
  }
}

// Lifecycle Hooks
onMounted(() => {
  initializeAudio()
})

onUnmounted(() => {
  // Cleanup to stop audio if user leaves page
  stems.forEach((stem) => {
    if (players[stem]) players[stem].unload()
  })
})
</script>

<template>
  <div class="player-card">
    <h2>{{ song.title }} - {{ song.artist }}</h2>

    <div v-if="isLoading" class="loading">Loading Audio Stems...</div>

    <div v-else class="controls">
      <!-- Main Play Button -->
      <button @click="togglePlay" class="play-btn">
        {{ isPlaying ? 'PAUSE' : 'PLAY' }}
      </button>

      <!-- Mixer Board -->
      <div class="mixer">
        <div v-for="stem in stems" :key="stem" class="stem-control">
          <label>{{ stem.toUpperCase() }}</label>
          <input
            type="range"
            min="0"
            max="1"
            step="0.1"
            :value="volumes[stem]"
            @input="(event) => updateVolume(stem, event)"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.player-card {
  background: #222;
  padding: 2rem;
  border-radius: 12px;
  color: white;
  text-align: center;
  max-width: 500px;
  margin: 0 auto;
}

.play-btn {
  background: #41b883; /* Vue Green */
  border: none;
  padding: 15px 40px;
  font-size: 1.2rem;
  border-radius: 30px;
  cursor: pointer;
  font-weight: bold;
  margin-bottom: 20px;
  transition: transform 0.1s;
}

.play-btn:active {
  transform: scale(0.95);
}

.mixer {
  display: grid;
  gap: 15px;
  background: #333;
  padding: 15px;
  border-radius: 8px;
}

.stem-control {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

label {
  width: 60px;
  text-align: left;
  font-weight: bold;
  font-size: 0.9rem;
}

input[type='range'] {
  flex: 1;
  margin-left: 10px;
  cursor: pointer;
}
</style>
