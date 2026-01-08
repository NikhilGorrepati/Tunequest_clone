Here is a comprehensive `README.md` tailored for your university coursework submission. It covers the architecture, local development steps, and detailed instructions on how to replicate the deployment on a fresh Azure cloud setup.

***

# TuneQuest - Multiplayer Music Guessing Game

**Coursework Submission**  
**Module:** [Insert Module Name]  
**Group:** [Insert Group Name/Number]

## 📖 Project Overview

TuneQuest is an interactive, daily music guessing game inspired by Wordle and Heardle. Players listen to isolated audio stems (drums, bass, vocals, etc.) to guess the song. The application features a persistent daily challenge, an archive of past songs, and a real-time multiplayer mode supporting both competitive and cooperative gameplay.

### Key Features
*   **Daily Challenge:** A synchronized global puzzle reset every 24 hours.
*   **Stem Player:** Interactive audio player allowing users to isolate or mix specific tracks (Drums, Bass, Vocals, Other).
*   **Multiplayer:** Real-time WebSocket-based lobbies for Competitive (race to solve) and Cooperative (team solve) modes.
*   **Progressive Difficulty:** Wrong guesses unlock more audio stems (information penalty).
*   **Statistics:** Tracks user streaks, win rates, and XP levels.

---

## 🏗 Architecture & Tech Stack

### Frontend
*   **Framework:** Vue 3 (Composition API)
*   **Build Tool:** Vite (Optimized bundling and HMR)
*   **State Management:** Pinia
*   **Styling:** Custom CSS with a cosmic/space theme
*   **Deployment:** Azure Blob Storage (Static Website)

### Backend
*   **Framework:** Python FastAPI
*   **Package Management:** `uv` (for fast virtual environment management)
*   **Database:** Azure Cosmos DB (MongoDB API) via `Beanie` ODM
*   **Real-time:** Python `websockets`
*   **Deployment:** Dockerized container on Azure Web App Service

### Infrastructure (Azure)
*   **Azure Web App for Containers:** Hosts the backend API.
*   **Azure Cosmos DB (MongoDB):** Stores user profiles, game history, song metadata, and schedules.
*   **Azure Blob Storage:**
    *   **Container `$web`:** Hosts the frontend static assets.
    *   **Media Container:** Stores the audio stem files (`.mp3`).
*   **Azure Container Registry (ACR):** Stores the backend Docker images.

---

## ⚙️ Prerequisites

To run or deploy this project, you need:

*   **Node.js** (v20+)
*   **Python** (v3.11+)
*   **Docker Desktop**
*   **Azure CLI**
*   **uv** (Python package manager): `pip install uv`

---

## 🚀 Local Development Setup

### 1. Database & Storage Setup
Since the game relies on audio files and database records, you must either:
1.  Connect to the existing cloud resources (using the `.env` keys provided in the submission notes).
2.  Or, run a local MongoDB instance and place dummy audio files in a local folder (requires modifying `StemPlayer.js` to point to local paths).

*The instructions below assume connecting to a remote dev database or a local MongoDB instance.*

### 2. Backend Setup

1.  Navigate to the backend directory:
    ```bash
    cd backend
    ```
2.  Create a virtual environment and install dependencies using `uv`:
    ```bash
    uv venv
    # On Windows: .venv\Scripts\activate
    # On Mac/Linux: source .venv/bin/activate
    uv pip install -r requirements.txt
    ```
3.  Create a `.env` file in the `backend/` folder:
    ```ini
    MONGODB_CONNECTION_STRING=mongodb://localhost:27017 # Or your Azure Cosmos Connection String
    DATABASE_NAME=tunequest
    SECRET_KEY=dev_secret_key
    ```
4.  Run the server:
    ```bash
    uvicorn app.main:app --reload
    ```
    The API will be available at `http://localhost:8000`.

### 3. Frontend Setup

1.  Navigate to the frontend directory:
    ```bash
    cd frontend
    ```
2.  Install dependencies:
    ```bash
    npm install
    ```
3.  Create a `.env` file (or rename `.env.production` for testing):
    ```ini
    VITE_API_URL=http://localhost:8000
    VITE_BACKEND_WS_BASE=ws://localhost:8000
    ```
4.  Run the development server:
    ```bash
    npm run dev
    ```
    The app will be available at `http://localhost:5173`.

---

## ☁️ Deployment Guide (Fresh Cloud Setup)

This project is designed to be deployed to Azure using the included GitHub Actions workflows.

### Step 1: Create Azure Resources

1.  **Resource Group:** Create a new Resource Group (e.g., `rg-tunequest`).
2.  **Container Registry:** Create an Azure Container Registry (ACR).
    *   *Note the Login Server, Username, and Password.*
3.  **Cosmos DB:** Create an Azure Cosmos DB for MongoDB account.
    *   Create a database named `tunequest`.
4.  **Storage Account:** Create a standard Storage Account.
    *   Enable "Static Website" hosting (index document: `index.html`).
    *   Create a container named `songs` and upload your `.mp3` stem files here.
    *   *CORS:* Enable CORS on the Blob service to allow GET requests from your frontend domain.
5.  **App Service Plan:** Create a Linux App Service Plan.
6.  **Web App:** Create a Web App for Containers.

### Step 2: Configure Environment Variables

**In GitHub Repository Secrets:**
Set the following secrets to allow the CI/CD pipelines to run:

*   `REGISTRY_LOGIN_SERVER`: (e.g., `tunequestregistry.azurecr.io`)
*   `REGISTRY_USERNAME`: (ACR Username)
*   `REGISTRY_PASSWORD`: (ACR Password)
*   `AZURE_WEBAPP_PUBLISH_PROFILE`: (Download this from the Web App "Overview" blade)
*   `AZURE_STORAGE_CONNECTION_STRING`: (From Storage Account Access Keys)

**In Azure Web App Configuration (Application Settings):**
Navigate to your Web App > Settings > Environment Variables and add:

*   `MONGODB_CONNECTION_STRING`: (Your Cosmos DB connection string)
*   `DATABASE_NAME`: `tunequest`
*   `SECRET_KEY`: (A strong random string)

### Step 3: Deploy via GitHub Actions

1.  **Backend Deploy:** Push changes to `backend/` to trigger `.github/workflows/backend-deploy.yml`. This builds the Docker container, pushes it to ACR, and deploys it to the Web App.
2.  **Frontend Deploy:** Push changes to `frontend/` to trigger `.github/workflows/frontend-deploy.yml`. This builds the Vue app and uploads it to the Azure Storage `$web` container.

### Step 4: Final Configuration

1.  **CORS on Web App:** Go to the Azure Web App > CORS. Add the URL of your Static Website (e.g., `https://tunequeststorage.z1.web.core.windows.net`).
2.  **Frontend Env Vars:** Ensure `frontend/.env.production` reflects your deployed URLs:
    *   `VITE_API_URL`: `https://<your-web-app-name>.azurewebsites.net`
    *   `VITE_BACKEND_WS_BASE`: `wss://<your-web-app-name>.azurewebsites.net`

---

## 📂 Project Structure

```text
├── .github/workflows   # CI/CD Pipelines for Azure
├── backend/            # FastAPI Application
│   ├── app/            # Source code (Auth, Game Logic, Models)
│   ├── Dockerfile      # Backend container definition
│   └── requirements.txt
└── frontend/           # Vue 3 Application
    ├── src/
    │   ├── components/ # Reusable UI components (StemPlayer, GameControls)
    │   ├── services/   # Logic for scoring, multiplayer, audio
    │   ├── stores/     # Pinia state stores
    │   └── views/      # Main application pages
    └── vite.config.js
```

## ⚠️ Note on Audio Assets

This repository does **not** contain the copyrighted audio stem files (`.mp3`, `.stems`) due to size and copyright restrictions.
*   **To play:** You must populate the `songs` collection in the database with metadata that points to valid URLs of audio files hosted in your Blob Storage container.
*   **Data Format:** See `backend/app/models.py` (Class `Song`) for the required database schema structure.