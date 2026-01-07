<script setup>
import { onMounted } from 'vue'
import { RouterView, RouterLink, useRouter } from 'vue-router'
import { useAuthStore } from './stores/auth'

const auth = useAuthStore()
const router = useRouter()

const handleLogout = () => {
  auth.logout()
  router.push('/login')
}

onMounted(() => {
  auth.fetchUser()
})
</script>

<style scoped>
.app-header {
  padding: 0.8rem 0;
  background: rgba(11, 16, 46, 0.7);
  backdrop-filter: blur(20px);
  border-bottom: 1px solid var(--border);
  position: sticky;
  top: 0;
  z-index: 1000;
}

.header-content {
  max-width: 1200px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
}

.brand-text {
  font-size: 1.6rem;
  font-weight: 950;
  letter-spacing: -1px;
  background: linear-gradient(135deg, #fff 30%, var(--accent) 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

/* Tab Navigation */
.nav-tabs {
  background: rgba(255, 255, 255, 0.04);
  padding: 4px;
  border-radius: 14px;
  display: flex;
  gap: 2px;
  border: 1px solid rgba(255, 255, 255, 0.05);
}

.tab-link {
  padding: 8px 18px;
  border-radius: 10px;
  color: var(--muted);
  font-size: 0.85rem;
  font-weight: 800;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  display: flex;
  align-items: center;
  gap: 8px;
}

.tab-link.router-link-active {
  background: rgba(124, 108, 255, 0.15);
  color: var(--accent);
}

/* User Side Styling */
.user-side {
  display: flex;
  align-items: center;
  gap: 8px;
}

@media (max-width: 850px) {
  .tab-link .icon { display: none; }
  .nav-tabs { gap: 0; }
  .tab-link { padding: 8px 12px; font-size: 0.8rem; }
}

@media (max-width: 650px) {
  .header-content {
    flex-wrap: wrap;
    gap: 12px;
    padding: 0 16px;
  }
  .brand-text { font-size: 1.3rem; }
  .nav-tabs {
    order: 3;
    width: 100%;
    justify-content: space-between;
  }
  .tab-link {
    flex: 1;
    justify-content: center;
    padding: 10px 6px;
    font-size: 0.7rem;
  }
  .user-side {
    gap: 4px;
  }
  .btn-sm {
    padding: 6px 10px;
    font-size: 0.75rem;
  }
}
</style>

<template>
  <div class="app-shell">
    <header class="app-header">
      <div class="header-content">
        <!-- Logo Left -->
        <div class="logo-side">
          <RouterLink to="/" class="brand-link">
            <span class="brand-text">TuneQuest</span>
          </RouterLink>
        </div>

        <!-- Tabbed Navigation Center -->
        <nav class="nav-tabs">
          <RouterLink to="/" class="tab-link">
            <span class="icon"></span> Daily
          </RouterLink>
          <RouterLink to="/archive" class="tab-link">
            <span class="icon"></span> Archive
          </RouterLink>
          <RouterLink to="/profile" class="tab-link">
            <span class="icon"></span> History
          </RouterLink>
          <RouterLink to="/multiplayer" class="tab-link">
            <span class="icon"></span> Multiplayer
          </RouterLink>
        </nav>

        <!-- User Side - Logout Button -->
        <div class="user-side">
          <button v-if="auth.user" @click="handleLogout" class="btn btn-ghost btn-sm">
            Logout
          </button>
          <template v-else>
            <RouterLink to="/login" class="btn btn-ghost btn-sm">Login</RouterLink>
            <RouterLink to="/register" class="btn btn-primary btn-sm">Sign Up</RouterLink>
          </template>
        </div>
      </div>
    </header>

    <RouterView />
  </div>
</template>