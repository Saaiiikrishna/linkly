export interface User {
  id: string
  email: string
  firstName: string
  lastName: string
  avatarUrl?: string
  role: 'user' | 'admin' | 'super_admin'
  subscriptionTier: 'free' | 'pro' | 'enterprise'
  subscriptionExpiresAt?: string
  emailVerified: boolean
  isActive: boolean
  preferences: UserPreferences
  usageStats: UsageStats
  createdAt: string
  updatedAt: string
}

export interface UserPreferences {
  theme: 'light' | 'dark'
  notifications: {
    email: boolean
    browser: boolean
  }
}

export interface UsageStats {
  sessionsCreated: number
  dataScraped: number
  lastActivity: string
}

export interface ScrapingSession {
  id: string
  userId: string
  name: string
  description?: string
  targetUrl: string
  platform: 'linkedin' | 'instagram' | 'generic'
  status: 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'
  configuration: ScrapingConfiguration
  authenticationConfig?: AuthenticationConfig
  totalItems: number
  processedItems: number
  successfulItems: number
  failedItems: number
  startedAt?: string
  completedAt?: string
  durationSeconds?: number
  errorMessage?: string
  errorDetails?: any
  metadata: Record<string, any>
  isScheduled: boolean
  scheduleCron?: string
  nextRunAt?: string
  createdAt: string
  updatedAt: string
}

export interface ScrapingConfiguration {
  filters: ScrapingFilter[]
  maxItems?: number
  delay?: number
  retryAttempts?: number
  outputFormat: 'json' | 'csv' | 'xlsx'
  includeImages?: boolean
  followPagination?: boolean
  customSelectors?: Record<string, string>
}

export interface ScrapingFilter {
  id: string
  name: string
  selector: string
  type: 'text' | 'link' | 'image' | 'number' | 'date'
  required: boolean
  transform?: string
}

export interface AuthenticationConfig {
  type: 'none' | 'basic' | 'oauth' | 'session'
  credentials?: {
    username?: string
    password?: string
    token?: string
    cookies?: Record<string, string>
  }
}

export interface ScrapedData {
  id: string
  sessionId: string
  sourceUrl: string
  dataType: string
  rawData: Record<string, any>
  processedData?: Record<string, any>
  extractedFields?: Record<string, any>
  contentHash: string
  confidenceScore?: number
  aiAnalysis?: Record<string, any>
  status: 'raw' | 'processing' | 'processed' | 'failed'
  processingError?: string
  scrapedAt: string
  processedAt?: string
  createdAt: string
  updatedAt: string
}

export interface ApiResponse<T> {
  success: boolean
  data?: T
  error?: string
  message?: string
}

export interface PaginatedResponse<T> {
  data: T[]
  pagination: {
    page: number
    limit: number
    total: number
    totalPages: number
  }
}

export interface WebSocketMessage {
  type: 'session_update' | 'data_scraped' | 'error' | 'progress'
  sessionId: string
  data: any
  timestamp: string
}
