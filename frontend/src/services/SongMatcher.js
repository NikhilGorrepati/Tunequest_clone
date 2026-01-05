/**
 * SongMatcher - Fuzzy search service for song matching
 * Uses OOP to encapsulate fuzzy search logic
 */
import Fuse from 'fuse.js'

export class SongMatcher {
  constructor(songList = [], options = {}) {
    this.fuse = null
    this.songList = songList
    this.options = {
      keys: ['title', 'artist'],
      threshold: 0.4,
      distance: 100,
      ignoreLocation: true,
      ...options
    }
    this.initialize()
  }

  /**
   * Initialize or reinitialize Fuse.js with song list
   */
  initialize() {
    if (this.songList && this.songList.length > 0) {
      this.fuse = new Fuse(this.songList, this.options)
    }
  }

  /**
   * Update the song list and reinitialize
   * @param {Array} newSongList - Updated list of songs
   */
  updateSongList(newSongList) {
    this.songList = newSongList
    this.initialize()
  }

  /**
   * Search for songs matching query
   * @param {string} query - Search query
   * @param {number} maxResults - Maximum number of results to return
   * @returns {Array} - Array of matching songs
   */
  search(query, maxResults = 5) {
    if (!query || query.length < 2 || !this.fuse) {
      return []
    }
    const results = this.fuse.search(query)
    return results.map(r => r.item).slice(0, maxResults)
  }

  /**
   * Check if a song matches the correct answer
   * @param {Object} song - Song object to check
   * @param {string} correctId - Correct song ID
   * @returns {boolean} - True if match
   */
  isCorrectSong(song, correctId) {
    return song.id === correctId || song._id === correctId
  }

  /**
   * Normalize song title for comparison
   * @param {string} title - Song title
   * @returns {string} - Normalized title
   */
  static normalizeTitle(title) {
    return title.toLowerCase().trim().replace(/[^\w\s]/g, '')
  }
}
