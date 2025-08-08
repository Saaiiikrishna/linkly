import axios from 'axios'

// API Configuration
const AI_SERVICE_URL = 'http://localhost:8001'
const BACKEND_URL = 'http://localhost:5000'

// Create axios instances
export const aiServiceApi = axios.create({
  baseURL: AI_SERVICE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

export const backendApi = axios.create({
  baseURL: BACKEND_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Types
export interface AnalysisRequest {
  url: string
  platform?: string
}

export interface AnalysisResponse {
  success: boolean
  data?: {
    url: string
    domain: string
    platform: string
    structure: {
      page_type: string
      has_pagination: boolean
      estimated_items: number
      load_type: string
      structure_details?: any
    }
    suggested_filters: Array<{
      id: string
      name: string
      selector: string
      type: string
      required: boolean
    }>
    metadata: {
      analyzed_at: string
      deep_analysis: boolean
    }
  }
  error?: string
  message?: string
}

export interface ScrapingRequest {
  url: string
  platform?: string
  max_items?: number
  test_mode?: boolean
  filters?: Array<{
    name: string
    selector: string
    type: string
  }>
  authentication?: {
    type: string
    credentials?: {
      username?: string
      password?: string
    }
  }
}

export interface ScrapingResponse {
  success: boolean
  data?: {
    url: string
    platform: string
    total_items: number
    data: any[]
    metadata: {
      scraped_at: string
      test_mode: boolean
      filters_applied: number
      authentication_used: boolean
    }
  }
  error?: string
  message?: string
}

// AI Service API calls
export const aiService = {
  // Health check
  async healthCheck() {
    try {
      const response = await aiServiceApi.get('/health')
      return response.data
    } catch (error) {
      console.error('AI Service health check failed:', error)
      throw error
    }
  },

  // Analyze website
  async analyzeWebsite(request: AnalysisRequest): Promise<AnalysisResponse> {
    try {
      const response = await aiServiceApi.post('/test-analyze', request)
      return response.data
    } catch (error) {
      console.error('Website analysis failed:', error)
      throw error
    }
  },

  // Scrape website
  async scrapeWebsite(request: ScrapingRequest): Promise<ScrapingResponse> {
    try {
      const response = await aiServiceApi.post('/test-scrape', request)
      return response.data
    } catch (error) {
      console.error('Website scraping failed:', error)
      throw error
    }
  },

  // Detect platform
  async detectPlatform(url: string): Promise<string> {
    try {
      if (url.includes('linkedin.com')) {
        return 'linkedin'
      } else if (url.includes('instagram.com')) {
        return 'instagram'
      } else {
        return 'generic'
      }
    } catch (error) {
      console.error('Platform detection failed:', error)
      return 'generic'
    }
  }
}

// Backend API calls (for when backend is available)
export const backendService = {
  // Authentication
  async login(email: string, password: string) {
    try {
      const response = await backendApi.post('/api/auth/login', {
        email,
        password
      })
      return response.data
    } catch (error) {
      console.error('Login failed:', error)
      throw error
    }
  },

  async register(userData: {
    email: string
    password: string
    firstName: string
    lastName: string
  }) {
    try {
      const response = await backendApi.post('/api/auth/register', userData)
      return response.data
    } catch (error) {
      console.error('Registration failed:', error)
      throw error
    }
  },

  // Sessions
  async createSession(sessionData: any) {
    try {
      const response = await backendApi.post('/api/sessions', sessionData)
      return response.data
    } catch (error) {
      console.error('Session creation failed:', error)
      throw error
    }
  },

  async getSessions() {
    try {
      const response = await backendApi.get('/api/sessions')
      return response.data
    } catch (error) {
      console.error('Get sessions failed:', error)
      throw error
    }
  }
}

// Utility functions
export const utils = {
  // Validate URL
  isValidUrl(url: string): boolean {
    try {
      new URL(url)
      return true
    } catch {
      return false
    }
  },

  // Format URL
  formatUrl(url: string): string {
    if (!url.startsWith('http://') && !url.startsWith('https://')) {
      return `https://${url}`
    }
    return url
  },

  // Extract domain
  extractDomain(url: string): string {
    try {
      const urlObj = new URL(url)
      return urlObj.hostname
    } catch {
      return ''
    }
  }
}

// Request interceptors
aiServiceApi.interceptors.request.use(
  (config) => {
    console.log(`AI Service Request: ${config.method?.toUpperCase()} ${config.url}`)
    return config
  },
  (error) => {
    console.error('AI Service Request Error:', error)
    return Promise.reject(error)
  }
)

// Response interceptors
aiServiceApi.interceptors.response.use(
  (response) => {
    console.log(`AI Service Response: ${response.status} ${response.config.url}`)
    return response
  },
  (error) => {
    console.error('AI Service Response Error:', error.response?.data || error.message)
    return Promise.reject(error)
  }
)

backendApi.interceptors.request.use(
  (config) => {
    // Add auth token if available
    const token = localStorage.getItem('authToken')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

export default {
  aiService,
  backendService,
  utils
}
