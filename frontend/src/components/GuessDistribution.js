import { computed } from 'vue'
import { Bar } from 'vue-chartjs'
import { 
  Chart as ChartJS, Title, Tooltip, Legend, BarElement, CategoryScale, LinearScale 
} from 'chart.js'

ChartJS.register(Title, Tooltip, Legend, BarElement, CategoryScale, LinearScale)

export default {
  components: {
    Bar
  },
  props: {
    history: Array
  },
  setup(props) {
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
          backgroundColor: '#41b883', // TuneQuest Green
          borderRadius: 4,
          data: Object.values(distribution)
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

    return {
      chartData,
      chartOptions
    }
  }
}
