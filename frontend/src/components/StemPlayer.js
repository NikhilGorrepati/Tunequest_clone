import { ref, onMounted, onUnmounted, computed, watch } from 'vue'
import { Howl, Howler } from 'howler'

export default {
  props: {
    song: { type: Object, required: true },
    currentGuessCount: { type: Number, default: 0 }
  },
  emits: ['started'],
  setup(props, { emit }) {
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
          html5: false, // Web Audio API for precise sync and volume control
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
      // iOS Safari requires user interaction to unlock audio context
      if (Howler.ctx && Howler.ctx.state === 'suspended') {
        await Howler.ctx.resume()
      }

      emit('started')
      isPlaying.value = true
      currentTime.value = 0
      
      // Start ALL at once
      stems.forEach(s => {
        players[s].seek(0)
        players[s].play()
      })
      
      // Update volumes AFTER playback starts (critical for iOS)
      setTimeout(() => updateLiveVolumes(), 100)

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

    return {
      activeTab,
      isPlaying,
      isLoading,
      currentTime,
      currentRules,
      progressWidth,
      isLocked,
      selectTab,
      togglePlay
    }
  }
}
