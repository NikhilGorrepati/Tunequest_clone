import { ref } from 'vue'
import { useRouter } from 'vue-router'

export default {
  setup() {
    const router = useRouter()
    
    const username = ref('')
    const email = ref('')
    const password = ref('')
    const confirmPassword = ref('')
    const errorMsg = ref('')
    const successMsg = ref('')

    const handleRegister = async () => {
      errorMsg.value = ''
      successMsg.value = ''

      if (password.value !== confirmPassword.value) {
        errorMsg.value = 'Passwords do not match'
        return
      }

      try {
        const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000'

        const res = await fetch(`${apiUrl}/auth/register`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            username: username.value,
            email: email.value,
            password: password.value,
          }),
        })

        const data = await res.json()

        if (!res.ok) {
          if (Array.isArray(data?.detail)) {
            errorMsg.value = data.detail.map((d) => d.msg).join(' | ')
          } else {
            errorMsg.value = data?.detail || 'Registration failed'
          }
          return
        }

        successMsg.value = 'Account created! Redirecting to login...'
        setTimeout(() => router.push('/login'), 1200)
      } catch (err) {
        errorMsg.value = 'Network error'
      }
    }

    return {
      username,
      email,
      password,
      confirmPassword,
      errorMsg,
      successMsg,
      handleRegister
    }
  }
}
