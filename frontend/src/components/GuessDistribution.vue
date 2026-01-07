<script setup>
import { computed } from 'vue'
import { Bar } from 'vue-chartjs'
import { 
  Chart as ChartJS, Title, Tooltip, Legend, BarElement, CategoryScale, LinearScale 
} from 'chart.js'

ChartJS.register(Title, Tooltip, Legend, BarElement, CategoryScale, LinearScale)

const props = defineProps({
  history: Array
})

const chartData = computed(() => {
  // Initialize counts for 1-6 guesses
  const distribution = { 1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0 }
  
  // Count frequency
  props.history.forEach(game => {
    if (game.solved && game.guesses >= 1 && game.guesses <= 6) {
      distribution[game.guesses]++
    }
  })

  return {
    labels: ['1', '2', '3', '4', '5', '6'],
    datasets: [{
      label: 'Wins',
      backgroundColor: (context) => {
        const chart = context.chart;
        const {ctx, chartArea} = chart;
        if (!chartArea) return null;
        const gradient = ctx.createLinearGradient(chartArea.left, 0, chartArea.right, 0);
        gradient.addColorStop(0, '#a855f7'); // Purple
        gradient.addColorStop(1, '#3b82f6'); // Blue
        return gradient;
      },
      borderRadius: 10, // Rounded bars like the Figma
      data: Object.values(distribution),
      barThickness: 25
    }]
  }
})

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  indexAxis: 'y', // Makes it a horizontal bar chart like Wordle
  plugins: {
    legend: { display: false },
    tooltip: { enabled: true }
  },
  scales: {
    x: { grid: { display: false }, ticks: { stepSize: 1 } },
    y: { grid: { display: false } }
  }
}
</script>

<template>
  <div class="chart-container">
    <Bar :data="chartData" :options="chartOptions" />
  </div>
</template>

<style scoped>
.chart-container { height: 250px; background: #1a1a1a; padding: 1rem; border-radius: 8px; }
</style>