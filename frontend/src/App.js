import { onMounted } from 'vue'
import { RouterView, RouterLink, useRouter } from 'vue-router'
import { useAuthStore } from './stores/auth'

export default {
  components: {
    RouterView,
    RouterLink
  },
  setup() {
    const auth = useAuthStore()
    const router = useRouter()

    const handleLogout = () => {
      auth.logout()
      router.push('/login')
    }

    onMounted(() => {
      auth.fetchUser()
    })

    return {
      auth,
      handleLogout
    }
  }
}
