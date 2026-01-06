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
  errorMsg.value = ''
  try {
    await auth.login(username.value, password.value)
    router.push('/')
  } catch (err) {
    errorMsg.value = err?.message || 'Login failed'
  }
}
</script>

<template>
  <main class="auth-page">
    <section class="card card-pad auth-card">
      <div class="title-block">
        <h1 class="title">Login</h1>
        <p class="subtitle">Welcome back to TuneQuest</p>
      </div>

      <div class="form">
        <input class="input" v-model="username" placeholder="Username" />

        <input
          class="input"
          v-model="password"
          type="password"
          placeholder="Password"
          @keyup.enter="handleLogin"
        />

        <button class="btn btn-primary" @click="handleLogin">
          Login
        </button>

        <div v-if="errorMsg" class="alert error-msg">
          {{ errorMsg }}
        </div>
      </div>

      <p class="helper">
        Don’t have an account?
        <router-link to="/register" class="link">Sign up</router-link>
      </p>
    </section>
  </main>
</template>

<style scoped>
/* ✅ Bigger centered page */
.auth-page {
  min-height: calc(100vh - 110px);
  display: grid;
  place-items: center;
  padding: 44px 18px;
}

/* ✅ Bigger card (same size as register) */
.auth-card {
  width: min(640px, 94vw);
  padding: 34px 30px;
}

/* ✅ Bigger title */
.title-block {
  text-align: center;
  margin-bottom: 18px;
}

.title {
  margin: 0;
  font-weight: 950;
  letter-spacing: 0.2px;
  font-size: 2.05rem;
}

.subtitle {
  margin: 10px 0 0 0;
  color: var(--muted);
  font-size: 1.05rem;
}

/* ✅ More spacing + bigger inputs */
.form {
  display: grid;
  gap: 14px;
  margin-top: 14px;
}

.input {
  font-size: 1.08rem;
  padding: 14px 14px;
}

/* ✅ Bigger button */
.btn {
  font-size: 1.08rem;
  padding: 13px 16px;
  margin-top: 6px;
}

/* Alerts */
.error-msg {
  color: var(--danger);
  border-color: rgba(251, 113, 133, 0.35);
}

.helper {
  margin: 14px 0 0 0;
  text-align: center;
  color: var(--muted);
  font-size: 1rem;
}

.link {
  color: var(--accent);
  font-weight: 800;
  text-decoration: none;
}
.link:hover {
  text-decoration: underline;
}

/* ✅ Mobile adjustments */
@media (max-width: 520px) {
  .auth-card {
    padding: 26px 18px;
  }

  .title {
    font-size: 1.7rem;
  }

  .subtitle {
    font-size: 0.98rem;
  }
}
</style>
