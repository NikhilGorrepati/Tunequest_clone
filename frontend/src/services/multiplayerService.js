/**
 * Multiplayer WebSocket Service for TuneQuest Competitive Mode
 * Handles real-time communication between players
 */

class MultiplayerService {
  constructor() {
    this.ws = null
    this.playerId = null
    this.listeners = new Map()
    this.reconnectAttempts = 0
    this.maxReconnectAttempts = 5
    this.reconnectTimeout = null
  }

  /**
   * Connect to the WebSocket server
   */
  connect(playerId) {
    return new Promise((resolve, reject) => {
      this.playerId = playerId

      // Determine WebSocket URL - use backend port 8000
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
      const wsUrl = `${protocol}//localhost:8000/ws/multiplayer/${playerId}`

      console.log('🔌 Connecting to WebSocket:', wsUrl)

      try {
        this.ws = new WebSocket(wsUrl)

        // Add connection timeout
        const connectionTimeout = setTimeout(() => {
          if (this.ws.readyState !== WebSocket.OPEN) {
            console.error('❌ WebSocket connection timeout')
            this.ws.close()
            reject(new Error('WebSocket connection timeout'))
          }
        }, 5000) // 5 second timeout

        this.ws.onopen = () => {
          clearTimeout(connectionTimeout)
          console.log('✅ WebSocket connected')
          this.reconnectAttempts = 0
          resolve()
        }

        this.ws.onopen = () => {
          console.log('✅ WebSocket connected')
          this.reconnectAttempts = 0
          resolve()
        }

        this.ws.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data)
            this.handleMessage(data)
          } catch (error) {
            console.error('Failed to parse WebSocket message:', error)
          }
        }

        this.ws.onerror = (error) => {
          console.error('❌ WebSocket error:', error)
          reject(error)
        }

        this.ws.onclose = () => {
          console.log('🔌 WebSocket disconnected')
          this.attemptReconnect()
        }
      } catch (error) {
        reject(error)
      }
    })
  }

  /**
   * Handle incoming WebSocket messages
   */
  handleMessage(data) {
    const { type, payload } = data

    // Emit event to all registered listeners
    this.emit(type, payload)
  }

  /**
   * Attempt to reconnect on disconnect
   */
  attemptReconnect() {
    if (this.reconnectAttempts < this.maxReconnectAttempts && this.playerId) {
      this.reconnectAttempts++
      const delay = Math.min(1000 * Math.pow(2, this.reconnectAttempts - 1), 10000)

      console.log(`🔄 Reconnecting attempt ${this.reconnectAttempts}/${this.maxReconnectAttempts} in ${delay}ms`)

      this.reconnectTimeout = setTimeout(() => {
        this.connect(this.playerId).catch((error) => {
          console.error('Reconnection failed:', error)
        })
      }, delay)
    } else {
      console.error('❌ Max reconnection attempts reached')
      this.emit('CONNECTION_LOST', { message: 'Connection lost' })
    }
  }

  /**
   * Send a message to the server
   */
  send(type, payload = {}) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      const message = JSON.stringify({ type, payload })
      this.ws.send(message)
    } else {
      console.error('WebSocket not connected')
    }
  }

  /**
   * Create a new game room
   */
  createRoom(username, songId) {
    this.send('CREATE_ROOM', {
      username,
      song_id: songId
    })
  }

  /**
   * Join an existing room
   */
  joinRoom(roomCode, username) {
    this.send('JOIN_ROOM', {
      room_code: roomCode,
      username
    })
  }

  /**
   * Leave current room
   */
  leaveRoom() {
    this.send('LEAVE_ROOM')
  }

  /**
   * Start the game (host only)
   */
  startGame() {
    this.send('START_GAME')
  }

  /**
   * Submit a guess
   */
  submitGuess(guess, isCorrect, timeTaken) {
    this.send('GUESS_SUBMIT', {
      guess,
      is_correct: isCorrect,
      time_taken: timeTaken
    })
  }

  /**
   * Mute/unmute a track (broadcasts to all players)
   */
  muteTrack(track, volume) {
    this.send('MUTE_TRACK', {
      track,
      volume
    })
  }

  /**
   * Request state update
   */
  updateState() {
    this.send('UPDATE_STATE')
  }

  /**
   * Register an event listener
   */
  on(event, callback) {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, new Set())
    }
    this.listeners.get(event).add(callback)
  }

  /**
   * Unregister an event listener
   */
  off(event, callback) {
    const callbacks = this.listeners.get(event)
    if (callbacks) {
      callbacks.delete(callback)
    }
  }

  /**
   * Emit an event to all registered listeners
   */
  emit(event, data) {
    const callbacks = this.listeners.get(event)
    if (callbacks) {
      callbacks.forEach((callback) => {
        try {
          callback(data)
        } catch (error) {
          console.error(`Error in ${event} listener:`, error)
        }
      })
    }
  }

  /**
   * Disconnect from WebSocket
   */
  disconnect() {
    if (this.reconnectTimeout) {
      clearTimeout(this.reconnectTimeout)
    }

    if (this.ws) {
      this.ws.close()
      this.ws = null
    }

    this.listeners.clear()
    this.playerId = null
    this.reconnectAttempts = 0
  }

  /**
   * Check if connected
   */
  isConnected() {
    return this.ws && this.ws.readyState === WebSocket.OPEN
  }

  /**
   * Get current player ID
   */
  getPlayerId() {
    return this.playerId
  }
}

// Export singleton instance
export default new MultiplayerService()
