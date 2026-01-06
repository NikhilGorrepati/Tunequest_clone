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
  <div class="app-shell">
    <header class="app-header">
      <div class="nav-wrapper">
        <RouterLink to="/" class="logo-link">
          <h1 class="brand">TuneQuest</h1>
        </RouterLink>

        <nav class="nav">
          <template v-if="auth.user">
            <RouterLink to="/multiplayer" class="nav-link">Multiplayer</RouterLink>
            <RouterLink to="/profile" class="welcome-link">
              <span class="welcome">Hi, {{ auth.user.username }}</span>
            </RouterLink>

            <!-- ADD class: btn btn-ghost -->
            <button @click="auth.logout()" class="btn btn-ghost">Logout</button>

          </template>

          <template v-else>
            <RouterLink to="/login" class="nav-link">Login</RouterLink>

            <!-- ADD class: btn btn-primary -->
            <RouterLink to="/register" class="btn btn-primary">Sign Up</RouterLink>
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
  padding: 1rem 0;
  border-bottom: 1px solid var(--border);
  margin-bottom: 1.5rem;
}

/* Full-width row: title left, auth links right */
.nav-wrapper {
  width: 100%;
  max-width: var(--container);
  margin: 0 auto;
  padding: 0 24px;

  display: flex;
  align-items: center;
  justify-content: space-between; /* ✅ pushes ends apart */
  gap: 16px;
}

.logo-link {
  text-decoration: none;
  display: inline-flex;
  align-items: center;
}

/* Bigger title + left aligned */
.brand {
  margin: 0;
  font-weight: 900;
  letter-spacing: 0.3px;
  font-size: 2rem; /* ✅ bigger */
  color: var(--sky-300);
}

/* Right side nav */
nav {
  display: flex;
  align-items: center;
  gap: 12px;
}

/* links */
.nav-link {
  color: var(--muted);
  text-decoration: none;
  font-weight: 700;
  font-size: 1rem;
}

.nav-link:hover {
  color: var(--sky-300);
}

/* buttons */
.nav-btn {
  padding: 10px 14px;
  border-radius: var(--r-md);
  border: 1px solid var(--border);
  background: rgba(214, 222, 230, 0.06);
  color: var(--text);
  cursor: pointer;
  font-weight: 800;
  font-size: 1rem;
}

.nav-btn.primary {
  border: none;
  background: linear-gradient(135deg, var(--sky-300), var(--steel-600));
  color: #071521;
}

.nav-btn:hover {
  filter: brightness(1.05);
}

/* welcome */
.welcome-link {
  text-decoration: none;
  display: inline-flex;
  align-items: center;
}

.welcome {
  color: var(--muted);
  font-size: 1rem;
  font-weight: 700;
}

.welcome-link:hover .welcome {
  color: var(--sky-300);
}

/* ✅ Mobile responsive header */
@media (max-width: 620px) {
  .nav-wrapper {
    padding: 0 16px;
  }

  .brand {
    font-size: 1.5rem;
  }

  nav {
    gap: 8px;
  }

  .nav-link {
    display: none; /* hides plain "Login" link on tiny screens */
  }

  .nav-btn {
    padding: 9px 12px;
    font-size: 0.95rem;
  }
}

</style>
