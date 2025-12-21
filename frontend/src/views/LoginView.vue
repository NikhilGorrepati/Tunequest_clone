<script setup>
import { ref } from 'vue'
import { useAuthStore } from '../stores/auth'
import { useRouter } from 'vue-router'

const auth = useAuthStore()
const router = useRouter()

const username = ref('')
const password = ref('')
const errorMsg = ref('')

const handleLogin = async () => {
  try {
    await auth.login(username.value, password.value)
    router.push('/') // Redirect to home on success
  } catch (e) {
    errorMsg.value = "Login Failed: " + e.message
  }
}
</script>

<template>
  <div class="login-container">
    <div class="card">
      <h1>TuneQuest Login</h1>
      <input v-model="username" placeholder="Username" type="text" />
      <input v-model="password" placeholder="Password" type="password" @keyup.enter="handleLogin" />
      
      <button @click="handleLogin" class="btn-primary">START PLAYING</button>
      
      <p v-if="errorMsg" class="error">{{ errorMsg }}</p>
    </div>
  </div>
</template>

<style scoped>
.login-container { display: flex; justify-content: center; margin-top: 5rem; }
.card { background: #222; padding: 2rem; border-radius: 12px; display: flex; flex-direction: column; gap: 1rem; width: 350px; text-align: center; }
input { padding: 10px; border-radius: 4px; border: 1px solid #444; background: #333; color: white; }
.btn-primary { background: #41b883; padding: 10px; border: none; font-weight: bold; cursor: pointer; color: #000; border-radius: 4px; }
.btn-primary:hover { background: #3ba575; }
.error { color: #ff6b6b; font-size: 0.9rem; }
h1 { color: white; margin-bottom: 1rem; }
</style>