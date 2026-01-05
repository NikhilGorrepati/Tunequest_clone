<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const username = ref('')
const email = ref('')
const password = ref('')
const errorMsg = ref('')
const isLoading = ref(false)

const handleRegister = async () => {
  // Basic validation
  if (!username.value || !email.value || !password.value) {
    errorMsg.value = 'Please fill in all fields.'
    return
  }

  isLoading.value = true
  errorMsg.value = ''

  try {
    const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000'

    const res = await fetch(`${apiUrl}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        username: username.value,
        email: email.value,
        password: password.value, // The backend model expects this field name
      }),
    })

    if (!res.ok) {
      const data = await res.json()

      // Handle validation errors (422)
      if (res.status === 422 && data.detail) {
        if (Array.isArray(data.detail)) {
          // Pydantic validation errors
          const errors = data.detail.map((err) => err.msg).join(', ')
          throw new Error(errors)
        }
      }

      throw new Error(data.detail || 'Registration failed')
    }

    // Success: Redirect to login
    router.push('/login')
  } catch (e) {
    errorMsg.value = e.message
  } finally {
    isLoading.value = false
  }
}
</script>

<template>
  <div class="auth-container">
    <div class="card">
      <h1>Join TuneQuest</h1>

      <div class="form-group">
        <label>Username</label>
        <input v-model="username" type="text" placeholder="e.g. MusicFan99" />
      </div>

      <div class="form-group">
        <label>Email</label>
        <input v-model="email" type="email" placeholder="name@example.com" />
      </div>

      <div class="form-group">
        <label>Password</label>
        <input v-model="password" type="password" placeholder="••••••••" />
      </div>

      <button @click="handleRegister" :disabled="isLoading" class="btn-primary">
        {{ isLoading ? 'Creating...' : 'CREATE ACCOUNT' }}
      </button>

      <p v-if="errorMsg" class="error">{{ errorMsg }}</p>

      <p class="switch-link">
        Already have an account? <router-link to="/login">Login here</router-link>
      </p>
    </div>
  </div>
</template>

<style scoped>
.auth-container {
  display: flex;
  justify-content: center;
  margin-top: 4rem;
}
.card {
  background: #222;
  padding: 2rem;
  border-radius: 12px;
  display: flex;
  flex-direction: column;
  gap: 1rem;
  width: 100%;
  max-width: 400px;
}
.form-group {
  display: flex;
  flex-direction: column;
  text-align: left;
}
.form-group label {
  color: #aaa;
  font-size: 0.85rem;
  margin-bottom: 5px;
}
input {
  padding: 12px;
  border-radius: 6px;
  border: 1px solid #444;
  background: #333;
  color: white;
  font-size: 1rem;
}
input:focus {
  border-color: #41b883;
  outline: none;
}
.btn-primary {
  background: #41b883;
  padding: 12px;
  border: none;
  font-weight: bold;
  cursor: pointer;
  color: #000;
  border-radius: 6px;
  font-size: 1rem;
  margin-top: 10px;
  transition: background 0.2s;
}
.btn-primary:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}
.btn-primary:hover:not(:disabled) {
  background: #3ba575;
}
.error {
  color: #ff6b6b;
  font-size: 0.9rem;
  background: rgba(255, 107, 107, 0.1);
  padding: 10px;
  border-radius: 4px;
  text-align: center;
}
.switch-link {
  color: #888;
  font-size: 0.9rem;
  text-align: center;
  margin-top: 10px;
}
.switch-link a {
  color: #41b883;
  text-decoration: none;
}
.switch-link a:hover {
  text-decoration: underline;
}
h1 {
  color: white;
  text-align: center;
  margin-bottom: 1rem;
}
</style>
