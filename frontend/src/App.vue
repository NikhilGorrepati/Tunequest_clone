<script setup>
import { RouterView, RouterLink } from 'vue-router'
import { useAuthStore } from './stores/auth'
import { onMounted } from 'vue'

const auth = useAuthStore()

onMounted(() => {
  auth.fetchUser()
})
</script>

<template>
  <div class="app-container">
    <header>
      <div class="nav-wrapper">
        <RouterLink to="/" class="logo-link">
          <h1 class="brand">TuneQuest</h1>
        </RouterLink>

        <nav>
          <template v-if="auth.user">
            <RouterLink to="/multiplayer" class="nav-link">Multiplayer</RouterLink>
            <RouterLink to="/profile" class="welcome-link">
              <span class="welcome">Hi, {{ auth.user.username }}</span>
            </RouterLink>

            <button @click="auth.logout()" class="nav-btn">Logout</button>
          </template>

          <template v-else>
            <RouterLink to="/login" class="nav-link">Login</RouterLink>
            <RouterLink to="/register" class="nav-btn primary">Sign Up</RouterLink>
          </template>
        </nav>
      </div>
    </header>

    <RouterView />
  </div>
</template>

<style scoped>
header {
  width: 100%;
  padding: 1.5rem 0;
  border-bottom: 1px solid var(--color-border);
  margin-bottom: 2rem;
}

.nav-wrapper {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.logo-link {
  text-decoration: none;
}

.brand {
  font-size: 1.8rem;
  font-weight: 800;
  background: -webkit-linear-gradient(315deg, #42d392 25%, #647eff);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  margin: 0;
}

nav {
  display: flex;
  gap: 15px;
  align-items: center;
}

.nav-link {
  color: var(--color-text);
  text-decoration: none;
  font-weight: 500;
}
.nav-link:hover {
  color: #41b883;
}

.nav-btn {
  padding: 8px 16px;
  border-radius: 4px;
  text-decoration: none;
  font-size: 0.9rem;
  font-weight: bold;
  cursor: pointer;
  background: transparent;
  border: 1px solid var(--color-border);
  color: var(--color-text);
}

.nav-btn.primary {
  background: #41b883;
  color: black;
  border: none;
}

.nav-btn:hover {
  opacity: 0.9;
}
.welcome {
  color: #888;
  font-size: 0.9rem;
}

.app-container {
  width: 100%;
  max-width: 1280px;
  margin: 0 auto;
  padding: 0 2rem;
}

.welcome-link {
  text-decoration: none;
  display: flex;
  align-items: center;
}

.welcome-link:hover .welcome {
  color: #41b883; /* Green hover effect */
  cursor: pointer;
}
</style>
