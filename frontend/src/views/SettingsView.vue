<template>
  <main class="page container settings-page">
    <header class="settings-header">
      <h1 class="main-title">Settings</h1>
      <p class="subtitle">Customize your TuneQuest experience</p>
    </header>

    <div class="settings-stack">
      <!-- Section: Appearance -->
      <section class="settings-card card">
        <div class="card-pad">
          <h3 class="section-title"><span class="icon">✨</span> Appearance</h3>
          
          <div class="setting-row">
            <div class="info">
              <span class="label">Theme</span>
              <p class="description">Dark mode</p>
            </div>
            <label class="switch">
              <input type="checkbox" v-model="settings.darkMode" checked>
              <span class="slider round"></span>
            </label>
          </div>

          <div class="setting-group">
            <span class="label mb-2 block">Stem Order Preference</span>
            <select v-model="settings.stemOrder" class="input styled-select">
              <option>All, Vocals, Drums, Bass, Melody</option>
              <option>Vocals, Drums, Bass, Melody, All</option>
            </select>
          </div>
        </div>
      </section>

      <!-- Section: Audio -->
      <section class="settings-card card">
        <div class="card-pad">
          <h3 class="section-title"><span class="icon">🔊</span> Audio</h3>
          
          <div class="setting-row">
            <div class="info">
              <span class="label">Sound Effects</span>
              <p class="description">Play sounds for correct/incorrect guesses</p>
            </div>
            <label class="switch">
              <input type="checkbox" v-model="settings.soundEffects">
              <span class="slider round"></span>
            </label>
          </div>

          <div class="setting-group">
            <div class="flex-between mb-2">
              <span class="label">Master Volume</span>
              <span class="val-text">{{ settings.volume }}%</span>
            </div>
            <input type="range" min="0" max="100" v-model="settings.volume" class="giant-range" />
          </div>

          <div class="setting-row mt-6">
            <div class="info">
              <span class="label">Auto-play Next Stem</span>
              <p class="description">Automatically play the next stem after the current one ends</p>
            </div>
            <label class="switch">
              <input type="checkbox" v-model="settings.autoPlay">
              <span class="slider round"></span>
            </label>
          </div>

          <div class="setting-group mt-4">
            <span class="label mb-2 block">Audio Quality</span>
            <select v-model="settings.audioQuality" class="input styled-select">
              <option>High (recommended)</option>
              <option>Standard</option>
              <option>Low (Data Saver)</option>
            </select>
          </div>
        </div>
      </section>

      <!-- Section: Gameplay -->
      <section class="settings-card card">
        <div class="card-pad">
          <h3 class="section-title"><span class="icon">🎮</span> Gameplay</h3>
          
          <div class="setting-row">
            <div class="info">
              <span class="label">Enable Hints</span>
              <p class="description">Show the "Need a hint?" option during gameplay</p>
            </div>
            <label class="switch">
              <input type="checkbox" v-model="settings.enableHints">
              <span class="slider round"></span>
            </label>
          </div>

          <div class="setting-group mt-4">
            <span class="label mb-2 block">Difficulty Level</span>
            <select v-model="settings.difficulty" class="input styled-select">
              <option>Medium - Mixed eras</option>
              <option>Easy - Modern Hits</option>
              <option>Hard - Deep Cuts</option>
            </select>
          </div>

          <div class="shortcuts-box mt-6">
            <h4 class="label mb-4">Keyboard Shortcuts</h4>
            <div class="shortcut-row"><span>Play/Pause</span><kbd>Space</kbd></div>
            <div class="shortcut-row"><span>Next Stem</span><kbd>→</kbd></div>
            <div class="shortcut-row"><span>Previous Stem</span><kbd>←</kbd></div>
            <div class="shortcut-row"><span>Submit Guess</span><kbd>Enter</kbd></div>
          </div>
        </div>
      </section>

      <!-- Section: Notifications -->
      <section class="settings-card card">
        <div class="card-pad">
          <h3 class="section-title"><span class="icon">🔔</span> Notifications</h3>
          
          <div class="setting-row">
            <div class="info">
              <span class="label">Push Notifications</span>
              <p class="description">Get notified about new daily challenges</p>
            </div>
            <label class="switch">
              <input type="checkbox" v-model="settings.notifications">
              <span class="slider round"></span>
            </label>
          </div>

          <div class="setting-group mt-4">
            <span class="label mb-2 block">Daily Reminder Time</span>
            <select v-model="settings.reminderTime" class="input styled-select">
              <option>9:00 AM</option>
              <option>12:00 PM</option>
              <option>8:00 PM</option>
            </select>
          </div>
        </div>
      </section>

      <!-- Section: Privacy & Data -->
      <section class="settings-card card">
        <div class="card-pad">
          <h3 class="section-title"><span class="icon">🛡️</span> Privacy & Data</h3>
          <div class="links-stack">
            <button class="link-btn">View Privacy Policy</button>
            <button class="link-btn">Manage Data & Permissions</button>
            <button class="link-btn danger">Delete Account</button>
          </div>
        </div>
      </section>
    </div>
  </main>
</template>

<script setup>
import { reactive } from 'vue'

const settings = reactive({
  darkMode: true,
  stemOrder: 'All, Vocals, Drums, Bass, Melody',
  soundEffects: true,
  volume: 75,
  autoPlay: false,
  audioQuality: 'High (recommended)',
  enableHints: true,
  difficulty: 'Medium - Mixed eras',
  notifications: true,
  reminderTime: '9:00 AM'
})
</script>

<style scoped>
.settings-page { max-width: 800px; padding-bottom: 80px; }
.settings-header { text-align: center; margin-bottom: 40px; }
.main-title { font-size: 3rem; font-weight: 950; margin-bottom: 8px; }
.subtitle { color: var(--muted); font-size: 1.1rem; }

.settings-stack { display: flex; flex-direction: column; gap: 24px; }
.section-title { font-size: 1.1rem; font-weight: 700; margin-bottom: 24px; display: flex; align-items: center; gap: 10px; }

.setting-row { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
.label { font-weight: 700; font-size: 1rem; color: var(--text); }
.description { font-size: 0.85rem; color: var(--muted); margin: 2px 0 0 0; }

.styled-select { 
  background-color: rgba(255,255,255,0.05); 
  border: 1px solid var(--border);
  cursor: pointer;
  appearance: none;
  background-image: url("data:image/svg+xml;charset=UTF-8,%3csvg xmlns='http://www.w3.org/2000/svg' viewbox='0 0 24 24' fill='none' stroke='white' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3e%3cpolyline points='6 9 12 15 18 9'%3e%3c/polyline%3e%3c/svg%3e");
  background-repeat: no-repeat;
  background-position: right 1rem center;
  background-size: 1em;
}

/* Custom Switch Styling */
.switch { position: relative; display: inline-block; width: 44px; height: 22px; }
.switch input { opacity: 0; width: 0; height: 0; }
.slider {
  position: absolute; cursor: pointer; top: 0; left: 0; right: 0; bottom: 0;
  background-color: rgba(255,255,255,0.1); transition: .4s; border-radius: 34px;
}
.slider:before {
  position: absolute; content: ""; height: 16px; width: 16px; left: 3px; bottom: 3px;
  background-color: white; transition: .4s; border-radius: 50%;
}
input:checked + .slider { background-color: var(--primary); }
input:checked + .slider:before { transform: translateX(22px); }

/* Range Styling */
.giant-range {
  width: 100%; height: 8px; border-radius: 5px; background: #000; outline: none;
  appearance: none; margin: 15px 0;
}
.giant-range::-webkit-slider-thumb {
  appearance: none; width: 18px; height: 18px; border-radius: 50%;
  background: var(--primary); cursor: pointer; border: 2px solid white;
}

/* Keyboard Shortcuts */
.shortcuts-box { background: rgba(0,0,0,0.2); border-radius: 12px; padding: 16px; }
.shortcut-row { display: flex; justify-content: space-between; margin-bottom: 12px; font-size: 0.9rem; color: var(--muted); }
.shortcut-row:last-child { margin-bottom: 0; }
kbd {
  background: rgba(255,255,255,0.1); padding: 2px 8px; border-radius: 4px;
  color: var(--text); font-family: sans-serif; font-weight: 700;
}

/* Links Stack */
.links-stack { display: flex; flex-direction: column; align-items: flex-start; gap: 15px; }
.link-btn { 
  background: none; border: none; color: var(--primary); font-weight: 700; 
  cursor: pointer; font-size: 1rem; padding: 0; 
}
.link-btn:hover { text-decoration: underline; }
.link-btn.danger { color: var(--danger); }

.flex-between { display: flex; justify-content: space-between; align-items: center; }
.val-text { color: var(--muted); font-size: 0.9rem; font-weight: 700; }
.block { display: block; }
.mt-6 { margin-top: 1.5rem; }
.mb-2 { margin-bottom: 0.5rem; }
.mb-4 { margin-bottom: 1rem; }
</style>