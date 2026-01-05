/**
 * AudioProgressionController - Manages progressive reveal of audio stems
 * Uses OOP to encapsulate stem unlocking logic
 */

export class AudioProgressionController {
  constructor(tracks = ['drums', 'bass', 'other', 'vocals']) {
    this.tracks = tracks
    this.trackOrder = tracks // Progression order
    this.currentLevel = 1 // Start with 1 track unlocked
    this.unlockedTracks = [this.trackOrder[0]] // Start with first track
  }

  /**
   * Get currently unlocked tracks
   * @returns {Array} - Array of unlocked track names
   */
  getUnlockedTracks() {
    return [...this.unlockedTracks]
  }

  /**
   * Get current information level (1-4)
   * @returns {number} - Current level
   */
  getLevel() {
    return this.currentLevel
  }

  /**
   * Unlock the next track in progression
   * @returns {Object} - { unlocked: boolean, track: string|null, level: number }
   */
  unlockNext() {
    if (this.currentLevel < this.trackOrder.length) {
      this.currentLevel++
      const nextTrack = this.trackOrder[this.currentLevel - 1]
      this.unlockedTracks.push(nextTrack)
      return {
        unlocked: true,
        track: nextTrack,
        level: this.currentLevel
      }
    }
    return {
      unlocked: false,
      track: null,
      level: this.currentLevel
    }
  }

  /**
   * Check if a track is unlocked
   * @param {string} track - Track name
   * @returns {boolean} - True if unlocked
   */
  isUnlocked(track) {
    return this.unlockedTracks.includes(track)
  }

  /**
   * Get effective volume for a track (0 if locked)
   * @param {string} track - Track name
   * @param {number} userVolume - User-set volume (0-1)
   * @returns {number} - Effective volume
   */
  getEffectiveVolume(track, userVolume) {
    return this.isUnlocked(track) ? userVolume : 0
  }

  /**
   * Calculate information multiplier for scoring (1.0 -> 0.4)
   * @returns {number} - Multiplier based on information level
   */
  getInformationMultiplier() {
    // Level 1 (drums only) = 1.0x
    // Level 2 (drums + bass) = 0.8x
    // Level 3 (drums + bass + other) = 0.6x
    // Level 4 (all tracks) = 0.4x
    const multipliers = [1.0, 0.8, 0.6, 0.4]
    return multipliers[this.currentLevel - 1] || 0.4
  }

  /**
   * Reset progression to initial state
   */
  reset() {
    this.currentLevel = 1
    this.unlockedTracks = [this.trackOrder[0]]
  }

  /**
   * Set progression state from external data (for syncing with server)
   * @param {number} level - Information level
   * @param {Array} unlockedTracks - Array of unlocked track names
   */
  setState(level, unlockedTracks) {
    this.currentLevel = level
    this.unlockedTracks = [...unlockedTracks]
  }
}
