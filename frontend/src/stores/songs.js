import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useSongStore = defineStore('songs', () => {
  const songTitles = ref([])
  const isLoading = ref(false)
  const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000'

  async function fetchTitles() {
    // CACHE LOGIC: If we already have titles, don't fetch again
    if (songTitles.value.length > 0) return

    isLoading.value = true
    try {
      const res = await fetch(`${apiUrl}/songs/titles`)
      if (res.ok) {
        songTitles.value = await res.json()
      }
    } catch (err) {
      console.error("Failed to fetch song titles:", err)
    } finally {
      isLoading.value = false
    }
  }

  return { songTitles, isLoading, fetchTitles }
})