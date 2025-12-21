import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useAuthStore = defineStore('auth', () => {
  const user = ref(null)
  const token = ref(localStorage.getItem('access_token') || null)

  async function login(username, password) {
    // 1. Prepare form data (OAuth2 standard)
    const formData = new URLSearchParams()
    formData.append('username', username)
    formData.append('password', password)

    // 2. Send request to your FastAPI backend
    const res = await fetch('http://localhost:8000/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: formData
    })

    if (!res.ok) {
      const error = await res.json()
      throw new Error(error.detail || 'Login failed')
    }

    // 3. Save token
    const data = await res.json()
    token.value = data.access_token
    localStorage.setItem('access_token', data.access_token)
    
    // 4. Fetch User Details immediately
    await fetchUser()
  }

  async function fetchUser() {
    if (!token.value) return

    const res = await fetch('http://localhost:8000/users/me', {
      headers: { 'Authorization': `Bearer ${token.value}` }
    })

    if (res.ok) {
      user.value = await res.json()
    } else {
      // Token invalid/expired
      logout()
    }
  }

  function logout() {
    token.value = null
    user.value = null
    localStorage.removeItem('access_token')
  }

  return { user, token, login, logout, fetchUser }
})