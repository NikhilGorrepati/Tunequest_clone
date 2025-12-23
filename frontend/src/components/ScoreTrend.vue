<script setup>
import { computed } from 'vue'
import { Line } from 'vue-chartjs'
import { 
  Chart as ChartJS, Title, Tooltip, Legend, LineElement, PointElement, CategoryScale, LinearScale 
} from 'chart.js'

ChartJS.register(Title, Tooltip, Legend, LineElement, PointElement, CategoryScale, LinearScale)

const props = defineProps({
  history: Array
})

const chartData = computed(() => {
  // Sort history by date (ascending) for the trend line
  const sorted = [...props.history].sort((a, b) => new Date(a.date) - new Date(b.date))
  
  return {
    labels: sorted.map(g => new Date(g.date).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })),
    datasets: [{
      label: 'Score',
      borderColor: '#42d392',
      backgroundColor: 'rgba(66, 211, 146, 0.2)',
      fill: true,
      tension: 0.4, // Smooth curve
      data: sorted.map(g => g.score)
    }]
  }
})

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: { legend: { display: false } },
  scales: {
    y: { beginAtZero: true, grid: { color: '#333' } },
    x: { grid: { display: false } }
  }
}
</script>

<template>
  <div class="chart-container">
    <Line :data="chartData" :options="chartOptions" />
  </div>
</template>

<style scoped>
.chart-container { height: 250px; background: #1a1a1a; padding: 1rem; border-radius: 8px; }
</style>