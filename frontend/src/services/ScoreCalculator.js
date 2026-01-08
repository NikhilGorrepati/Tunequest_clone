/**
 * ScoreCalculator - Handles game scoring calculations
 * Uses OOP to encapsulate scoring logic
 */

export class ScoreCalculator {
  constructor(config = {}) {
    this.basePotential = config.basePotential || 100
    this.maxGuesses = config.maxGuesses || 6
    this.timePenaltyRate = config.timePenaltyRate || 0.1 // points per second
    this.guessPenalty = config.guessPenalty || 5 // points per wrong guess
  }

  /**
   * Calculate final score for competitive mode
   * Score = (BasePotential - TimePenalty - GuessPenalty) * InformationMultiplier
   * @param {Object} params - Scoring parameters
   * @returns {number} - Final score
   */
  calculateCompetitiveScore({ timeTaken, guessCount, informationMultiplier = 1.0, won = true }) {
    if (!won) return 0

    const timePenalty = Math.floor(timeTaken * this.timePenaltyRate)
    const guessPenalty = (guessCount - 1) * this.guessPenalty // First guess is free
    
    const baseScore = this.basePotential - timePenalty - guessPenalty
    const finalScore = Math.floor(baseScore * informationMultiplier)
    
    return Math.max(finalScore, 0) // No negative scores
  }

  /**
   * Calculate score for single player mode
   * Score = (BasePotential * AccuracyMultiplier) - TimePenalty
   * @param {Object} params - Scoring parameters
   * @returns {number} - Final score
   */
  calculateSinglePlayerScore({ timeTaken, guessCount, won = true }) {
    if (!won) return 0

    const basePotential = 100
    const accuracyBonus = (this.maxGuesses - guessCount) * 10 // 0-50 bonus points for fewer guesses
    const timePenalty = Math.min(Math.round(timeTaken * 0.5), 50) // max 50 point penalty
    
    const finalScore = basePotential + accuracyBonus - timePenalty
    return Math.max(finalScore, 10) // Minimum 10 points
  }

  /**
   * Calculate time penalty
   * @param {number} seconds - Time taken in seconds
   * @returns {number} - Penalty points
   */
  getTimePenalty(seconds) {
    return Math.floor(seconds * this.timePenaltyRate)
  }

  /**
   * Calculate guess penalty
   * @param {number} guessCount - Number of guesses made
   * @returns {number} - Penalty points
   */
  getGuessPenalty(guessCount) {
    return Math.max(0, (guessCount - 1) * this.guessPenalty)
  }

  /**
   * Get score breakdown for display
   * @param {Object} params - Scoring parameters
   * @returns {Object} - Detailed score breakdown
   */
  getScoreBreakdown({ timeTaken, guessCount, informationMultiplier = 1.0 }) {
    const timePenalty = this.getTimePenalty(timeTaken)
    const guessPenalty = this.getGuessPenalty(guessCount)
    const baseScore = this.basePotential - timePenalty - guessPenalty
    const finalScore = Math.floor(baseScore * informationMultiplier)

    return {
      basePotential: this.basePotential,
      timePenalty,
      guessPenalty,
      informationMultiplier,
      baseScore,
      finalScore: Math.max(finalScore, 0)
    }
  }
}
