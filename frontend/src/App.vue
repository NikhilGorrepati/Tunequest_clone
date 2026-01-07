<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { RouterView, RouterLink, useRouter } from 'vue-router'
import { useAuthStore } from './stores/auth'

const auth = useAuthStore()
const router = useRouter()
const isDropdownOpen = ref(false)

const handleLogout = () => {
  isDropdownOpen.value = false
  auth.logout()
  router.push('/login')
}

// Close dropdown when clicking outside
const closeDropdown = () => {
  isDropdownOpen.value = false
}

onMounted(() => {
  auth.fetchUser()
  window.addEventListener('click', closeDropdown)
})

onUnmounted(() => {
  window.removeEventListener('click', closeDropdown)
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

/* Profile Dropdown Logic */
.profile-dropdown-container {
  position: relative;
}

.avatar-circle {
  width: 38px;
  height: 38px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--primary), var(--accent));
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 900;
  color: #0b102e;
  cursor: pointer;
  border: 2px solid rgba(255, 255, 255, 0.1);
  transition: transform 0.2s, border-color 0.2s;
}

.avatar-circle:hover, .avatar-circle.active {
  transform: scale(1.05);
  border-color: white;
}

.dropdown-menu {
  position: absolute;
  top: calc(100% + 12px);
  right: 0;
  width: 200px;
  background: #161b3d; /* Dark space blue */
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 8px;
  box-shadow: 0 15px 40px rgba(0,0,0,0.5);
  z-index: 1001;
}

.dropdown-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  border-radius: 8px;
  color: white;
  font-size: 0.9rem;
  font-weight: 700;
  width: 100%;
  text-align: left;
  border: none;
  background: transparent;
  cursor: pointer;
  transition: background 0.2s;
}

.dropdown-item:hover {
  background: rgba(255, 255, 255, 0.08);
}

.item-icon { font-size: 1.1rem; }

.divider {
  height: 1px;
  background: var(--border);
  margin: 6px 0;
}

.logout-btn {
  color: var(--danger);
}

/* Transition Animation */
.dropdown-enter-active, .dropdown-leave-active {
  transition: all 0.2s ease-out;
}
.dropdown-enter-from, .dropdown-leave-to {
  opacity: 0;
  transform: translateY(-10px);
}

@media (max-width: 850px) {
  .tab-link .icon { display: none; }
  .nav-tabs { gap: 0; }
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
            <span class="icon">🏠</span> Daily
          </RouterLink>
          <RouterLink to="/archive" class="tab-link">
            <span class="icon">📁</span> Archive
          </RouterLink>
          <RouterLink to="/profile" class="tab-link">
            <span class="icon">🕒</span> History
          </RouterLink>
          <RouterLink to="/multiplayer" class="tab-link">
            <span class="icon">👥</span> Multiplayer
          </RouterLink>
        </nav>

        <!-- User Profile Right with Dropdown -->
        <div class="user-side">
          <template v-if="auth.user">
            <div class="profile-dropdown-container">
              <!-- Avatar Circle (Click to toggle) -->
              <div 
                class="avatar-circle" 
                @click.stop="isDropdownOpen = !isDropdownOpen"
                :class="{ active: isDropdownOpen }"
              >
                {{ auth.user.username.charAt(0).toUpperCase() }}
              </div>

              <!-- Dropdown Menu -->
              <Transition name="dropdown">
                <div v-if="isDropdownOpen" class="dropdown-menu card">
                  <RouterLink to="/profile" class="dropdown-item" @click="isDropdownOpen = false">
                    <span class="item-icon">👤</span> My Profile
                  </RouterLink>
                  <RouterLink to="/settings" class="dropdown-item" @click="isDropdownOpen = false">
                    <span class="item-icon">⚙️</span> Settings
                  </RouterLink>
                  <div class="divider"></div>
                  <button class="dropdown-item logout-btn" @click="handleLogout">
                    <span class="item-icon">🚪</span> Logout
                  </button>
                </div>
              </Transition>
            </div>
          </template>
          
          <RouterLink v-else to="/login" class="btn btn-primary btn-sm">Login</RouterLink>
        </div>
      </div>
    </header>

    <RouterView />
  </div>
</template>

