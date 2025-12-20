import { defineStore } from 'pinia'
import { ref } from 'vue'
import { useRouter } from 'vue-router'

export const useAuthStore = defineStore('auth', () => {
  const user = ref(null)
  const token = ref(localStorage.getItem('jwt_token') || null)
  const router = useRouter()

  async function login(username, password) {
    const formData = new FormData()
    formData.append('username', username)
    formData.append('password', password)

    // CHANGE URL TO YOUR AZURE URL IN PROD
    const res = await fetch('http://localhost:8000/auth/login', {
      method: 'POST',
      body: formData,
    })

    if (!res.ok) throw new Error('Login failed')

    const data = await res.json()
    token.value = data.access_token
    localStorage.setItem('jwt_token', data.access_token)

    // Fetch user details immediately
    await fetchUser()
  }

  async function fetchUser() {
    if (!token.value) return

    const res = await fetch('http://localhost:8000/users/me', {
      headers: { Authorization: `Bearer ${token.value}` },
    })

    if (res.ok) {
      user.value = await res.json()
    } else {
      logout()
    }
  }

  function logout() {
    token.value = null
    user.value = null
    localStorage.removeItem('jwt_token')
    // router.push('/login') // Uncomment if you have router access here
  }

  return { user, token, login, logout, fetchUser }
})
