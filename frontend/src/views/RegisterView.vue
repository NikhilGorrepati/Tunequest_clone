<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'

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
    const apiUrl = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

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
      // ✅ never show [object Object]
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
</script>

<template>
  <main class="auth-page">
    <section class="card card-pad auth-card">
      <div class="title-block">
        <h1 class="title">Create your account</h1>
        <p class="subtitle">Join TuneQuest and track your daily wins.</p>
      </div>

      <div class="form">
        <input class="input" v-model="username" placeholder="Username" />
        <input class="input" v-model="email" placeholder="Email" />
        <input class="input" v-model="password" type="password" placeholder="Password" />
        <input class="input" v-model="confirmPassword" type="password" placeholder="Confirm password" />

        <button class="btn btn-primary" @click="handleRegister">
          Sign Up
        </button>

        <div v-if="errorMsg" class="alert error-msg">
          {{ errorMsg }}
        </div>

        <div v-if="successMsg" class="alert success-msg">
          {{ successMsg }}
        </div>
      </div>

      <p class="helper">
        Already have an account?
        <router-link to="/login" class="link">Login</router-link>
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

/* ✅ Bigger card */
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

.success-msg {
  color: var(--success);
  border-color: rgba(52, 211, 153, 0.35);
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
