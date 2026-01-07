import { ref, computed } from 'vue'

export default {
  setup() {
    const searchQuery = ref('')
    const activeFilter = ref('All')

    // Mock data based on your image
    const archiveDays = ref(Array.from({ length: 42 }, (_, i) => ({
      id: 42 - i,
      date: `Dec ${12 - i > 0 ? 12 - i : 30 + (12 - i)}`,
      solved: Math.random() > 0.3,
      attempts: Math.floor(Math.random() * 6) + 1
    })))

    const filteredDays = computed(() => {
      return archiveDays.value.filter(day => {
        const matchesSearch = day.id.toString().includes(searchQuery.value) || day.date.toLowerCase().includes(searchQuery.value.toLowerCase())
        const matchesFilter = activeFilter.value === 'All' || 
                             (activeFilter.value === 'Solved' && day.solved) || 
                             (activeFilter.value === 'Unsolved' && !day.solved)
        return matchesSearch && matchesFilter
      })
    })

    const playDay = (id) => { console.log(`Playing Day ${id}`) }

    return {
      searchQuery,
      activeFilter,
      archiveDays,
      filteredDays,
      playDay
    }
  }
}
