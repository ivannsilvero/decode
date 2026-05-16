export type Platform = 'whatsapp' | 'instagram'

export interface ParticipantMetrics {
  messageCount: number
  avgWordsPerMessage: number
  questionCount: number
  initiations: number
  avgResponseTimeMinutes: number | null
  medianResponseTimeMinutes: number | null
}

export interface ToneParticipant {
  tone: string
  investmentLevel: string
  notableBehaviors: string[]
}

export interface ToneAnalysis {
  overallTone: string
  emotionalPolarity: string
  engagementBalance: string
  redFlags: string[]
  greenFlags: string[]
  patternSummary: string
  perParticipant: Record<string, ToneParticipant>
}

export interface AnalysisResult {
  platform: Platform
  participants: string[]
  totalMessages: number
  imbalanceRatio: number
  perParticipant: Record<string, ParticipantMetrics>
  logisticsDriftPoints: string[]
  toneAnalysis: ToneAnalysis
}

export interface MultiAnalysisResult {
  chatsAnalyzed: number
  recurringPatterns: string[]
  blindSpots: string[]
  whatWorks: string[]
  overallSummary: string
  perChat: Record<string, unknown>
}

export interface SavedChat {
  id: string
  label: string
  platform: Platform
  addedAt: number
  result: AnalysisResult
}
