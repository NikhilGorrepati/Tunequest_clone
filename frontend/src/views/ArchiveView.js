import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

export default {
  setup() {
    const router = useRouter()
    const auth = useAuthStore()
    const historyMap = ref(new Map())

    const searchQuery = ref('')
    const activeFilter = ref('All')

    // Real data state
    const days = ref([])
    const isLoading = ref(true)
    const error = ref(null)

    const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000'

    const fetchArchiveDates = async () => {
      try {
        isLoading.value = true
        error.value = null

        const res = await fetch(`${apiUrl}/archive/dates?limit=60`)
        if (!res.ok) throw new Error(`Failed to fetch archive dates: ${res.status}`)

        const data = await res.json() // [{ date: "YYYY-MM-DD" }, ...]

        // Build UI objects. "id" here is just a UI label (Day 1..N).
        days.value = data.map((item, idx) => ({
          // If backend returns newest -> oldest, this makes the oldest "Day 1"
          id: data.length - idx,
          date: item.date,
          solved: null,
          attempts: null,
        }))
      } catch (e) {
        console.error(e)
        error.value = 'Could not load archive dates. Ensure backend is running.'
      } finally {
        isLoading.value = false
      }
    }

    const fetchHistory = async () => {
      if (!auth.token) {
        historyMap.value = new Map()
        return
      }

      try {
        const res = await fetch(`${apiUrl}/game/history`, {
          headers: { Authorization: `Bearer ${auth.token}` },
        })
        if (!res.ok) throw new Error(`Failed to fetch history: ${res.status}`)

        const items = await res.json()

        const map = new Map()
        for (const h of items) {
          if (!h.challenge_date) continue

          // If you ONLY want archive-mode plays to count, uncomment:
          // if (h.mode !== 'archive') continue

          map.set(h.challenge_date, {
            solved: !!h.solved,
            attempts: typeof h.guesses === 'number' ? h.guesses : null, // backend returns count
          })
        }

        historyMap.value = map
      } catch (e) {
        console.error(e)
        historyMap.value = new Map()
      }
    }

    onMounted(async () => {
      await fetchArchiveDates()
      await fetchHistory()
    })

    const daysWithStatus = computed(() => {
      return days.value.map((day) => {
        const hist = historyMap.value.get(day.date)
        return {
          ...day,
          played: !!hist,
          solved: hist ? hist.solved : null, // true/false/null
          attempts: hist ? hist.attempts : null, // number|null
        }
      })
    })

    const filteredDays = computed(() => {
      const q = searchQuery.value.trim().toLowerCase()

      return daysWithStatus.value.filter((day) => {
        const matchesSearch =
          !q || day.date.toLowerCase().includes(q) || String(day.id).includes(q)

        const matchesFilter =
          activeFilter.value === 'All' ||
          (activeFilter.value === 'Solved' && day.solved === true) ||
          (activeFilter.value === 'Unsolved' && (day.played === false || day.solved === false))

        return matchesSearch && matchesFilter
      })
    })

    const playDay = (day) => {
      router.push(`/archive/${day.date}`)
    }

    return {
      searchQuery,
      activeFilter,
      days,
      isLoading,
      error,
      filteredDays,
      playDay
    }
  }
}
