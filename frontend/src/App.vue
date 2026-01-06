<script setup>
import { RouterView, RouterLink } from 'vue-router'
import { useAuthStore } from './stores/auth'
import { onMounted } from 'vue'

const auth = useAuthStore()

onMounted(() => {
  // Restore session on page load/refresh
  auth.fetchUser()
})
</script>

<template>
  <div class="app-shell">
    <header class="app-header">
      <div class="nav-wrapper">
        <!-- Logo / Home Link -->
        <RouterLink to="/" class="logo-link">
          <h1 class="brand">TuneQuest</h1>
        </RouterLink>

        <!-- Navigation Links -->
        <nav class="nav">
          <!-- Auth State: Logged In -->
          <template v-if="auth.user">
            <RouterLink to="/multiplayer" class="nav-link">Multiplayer</RouterLink>
            
            <RouterLink to="/profile" class="welcome-link">
              <span class="welcome">Hi, {{ auth.user.username }}</span>
            </RouterLink>

            <button @click="auth.logout()" class="btn btn-ghost btn-sm">
              Logout
            </button>
          </template>

          <!-- Auth State: Guest -->
          <template v-else>
            <RouterLink to="/login" class="nav-link">Login</RouterLink>
            <RouterLink to="/register" class="btn btn-primary btn-sm">
              Sign Up
            </RouterLink>
          </template>
        </nav>
      </div>
    </header>

    <!-- Main Content Area -->
    <RouterView />
  </div>
</template>

<style scoped>
.app-header {
  width: 100%;
  padding: 1.2rem 0;
  border-bottom: 1px solid var(--border);
  background: rgba(11, 16, 46, 0.4); /* Subtle transparent space blue */
  backdrop-filter: blur(12px);
  position: sticky;
  top: 0;
  z-index: 1000;
}

.nav-wrapper {
  max-width: var(--container);
  margin: 0 auto;
  padding: 0 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.logo-link {
  text-decoration: none;
}

.brand {
  margin: 0;
  font-weight: 950;
  letter-spacing: -0.5px;
  font-size: 1.8rem;
  background: linear-gradient(135deg, var(--text), var(--accent));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  transition: filter 0.3s ease;
}

.logo-link:hover .brand {
  filter: brightness(1.2);
}

nav {
  display: flex;
  align-items: center;
  gap: 20px;
}

.nav-link {
  color: var(--muted);
  text-decoration: none;
  font-weight: 800;
  font-size: 0.95rem;
  transition: color 0.2s ease;
}

.nav-link:hover, .nav-link.router-link-active {
  color: var(--accent);
}

.welcome-link {
  text-decoration: none;
}

.welcome {
  color: var(--text);
  font-size: 0.95rem;
  font-weight: 800;
  padding: 6px 12px;
  background: rgba(255, 255, 255, 0.05);
  border-radius: var(--r-md);
  transition: background 0.2s;
}

.welcome-link:hover .welcome {
  background: rgba(56, 189, 248, 0.15);
  color: var(--accent);
}

/* Specific small button sizing for header */
.btn-sm {
  padding: 8px 16px;
  font-size: 0.85rem;
}

/* Mobile responsive header */
@media (max-width: 620px) {
  .nav-wrapper {
    padding: 0 16px;
  }

  .brand {
    font-size: 1.4rem;
  }

  nav {
    gap: 12px;
  }

  .nav-link {
    font-size: 0.85rem;
  }

  .welcome {
    display: none; /* Hide greeting on very small screens to save space */
  }
}
</style>