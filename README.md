### 🚀 How to join the TuneQuest Repo

**Prerequisites:**
Ensure you have **Git**, **Python**, and **Node.js** installed already. 

#### Step 1: Install `uv` (Our Python Package Manager)
*We use `uv` instead of standard pip/venv because it is faster and manages lockfiles automatically.*

**🪟 For Windows (PowerShell):**
```powershell
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**🍎/🐧 For Mac or Linux (Terminal):**
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```
*> **Important:** Restart your terminal after installing `uv` so the command starts working.*

---

#### Step 2: Clone & Setup
Run these commands one by one to download the code and install dependencies for both Backend and Frontend.

**🪟 Windows Users (Run this once to fix line-ending issues):**
```bash
git config --global core.autocrlf true
```

**Everyone run this:**
```bash
# 1. Clone the repo
git clone https://git.soton.ac.uk/3207-group-s/3207-group-s.git
cd 3207-group-s

# 2. Setup Backend (Installs FastAPI, etc.)
cd backend
uv sync

# 3. Setup Frontend (Installs Vue, Pinia, etc.)
cd ../frontend
npm install
```

---

#### Step 3: Running the App
You need **two** terminal windows open at the same time.

**Terminal 1 (Backend):**
```bash
cd 3207-group-s/backend
uv run uvicorn app.main:app --reload
```
*You should see: `Application startup complete.`*

**Terminal 2 (Frontend):**
```bash
cd 3207-group-s/frontend
npm run dev
```
*Open the `http://localhost...` link it gives you.*

---

#### 💡 Troubleshooting
*   **"uv command not found":** You didn't restart your terminal after Step 1.
*   **"Script is disabled" (Windows):** Run `Set-ExecutionPolicy Unrestricted -Scope Process` in PowerShell.
*   **FFmpeg Error:** If working on audio splitting features locally, you need FFmpeg installed on your OS (`winget install Gyrn.FFmpeg` on Windows or `brew install ffmpeg` on Mac).