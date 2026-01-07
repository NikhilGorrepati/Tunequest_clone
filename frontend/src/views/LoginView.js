import { ref } from 'vue'
import { useAuthStore } from '../stores/auth'
import { useRouter } from 'vue-router'

export default {
  setup() {
    const auth = useAuthStore()
    const router = useRouter()
    
    const username = ref('')
    const password = ref('')
    const errorMsg = ref('')

    const handleLogin = async () => {
      errorMsg.value = ''
      try {
        await auth.login(username.value, password.value)
        router.push('/')
      } catch (err) {
        errorMsg.value = err?.message || 'Login failed'
      }
    }

    return {
      username,
      password,
      errorMsg,
      handleLogin
    }
  }
}
