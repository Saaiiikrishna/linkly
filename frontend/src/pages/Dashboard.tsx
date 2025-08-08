import { useState, useEffect } from 'react'
import {
  Box,
  Button,
  Card,
  CardContent,
  Grid,
  Typography,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Chip,
  Alert,
  CircularProgress,
  Snackbar,
} from '@mui/material'
import { Add, LinkedIn, Instagram, Language, Analytics, PlayArrow } from '@mui/icons-material'
import { aiService, utils, type AnalysisResponse, type ScrapingResponse } from '../services/api'

export default function Dashboard() {
  const [url, setUrl] = useState('')
  const [platform, setPlatform] = useState<'linkedin' | 'instagram' | 'generic'>('generic')
  const [sessionName, setSessionName] = useState('')
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [isScraping, setIsScraping] = useState(false)
  const [analysisResult, setAnalysisResult] = useState<AnalysisResponse | null>(null)
  const [scrapingResult, setScrapingResult] = useState<ScrapingResponse | null>(null)
  const [aiServiceStatus, setAiServiceStatus] = useState<'checking' | 'online' | 'offline'>('checking')
  const [notification, setNotification] = useState<{ open: boolean; message: string; severity: 'success' | 'error' | 'info' }>({
    open: false,
    message: '',
    severity: 'info'
  })

  // Check AI service status on component mount
  useEffect(() => {
    checkAiServiceStatus()
  }, [])

  const checkAiServiceStatus = async () => {
    try {
      await aiService.healthCheck()
      setAiServiceStatus('online')
      showNotification('AI Service is online and ready!', 'success')
    } catch (error) {
      setAiServiceStatus('offline')
      showNotification('AI Service is offline. Please check if it\'s running on port 8001.', 'error')
    }
  }

  const showNotification = (message: string, severity: 'success' | 'error' | 'info') => {
    setNotification({ open: true, message, severity })
  }

  const handleAnalyzeWebsite = async () => {
    if (!url) {
      showNotification('Please enter a URL to analyze', 'error')
      return
    }

    if (!utils.isValidUrl(utils.formatUrl(url))) {
      showNotification('Please enter a valid URL', 'error')
      return
    }

    setIsAnalyzing(true)
    try {
      const formattedUrl = utils.formatUrl(url)
      const detectedPlatform = await aiService.detectPlatform(formattedUrl)
      setPlatform(detectedPlatform as 'linkedin' | 'instagram' | 'generic')

      const result = await aiService.analyzeWebsite({
        url: formattedUrl,
        platform: detectedPlatform
      })

      setAnalysisResult(result)
      showNotification(`Successfully analyzed ${detectedPlatform} website!`, 'success')
    } catch (error) {
      console.error('Analysis failed:', error)
      showNotification('Website analysis failed. Please try again.', 'error')
    } finally {
      setIsAnalyzing(false)
    }
  }

  const handleScrapeWebsite = async () => {
    if (!url) {
      showNotification('Please enter a URL to scrape', 'error')
      return
    }

    if (!utils.isValidUrl(utils.formatUrl(url))) {
      showNotification('Please enter a valid URL', 'error')
      return
    }

    setIsScraping(true)
    try {
      const formattedUrl = utils.formatUrl(url)
      const result = await aiService.scrapeWebsite({
        url: formattedUrl,
        platform,
        max_items: 5,
        test_mode: true
      })

      setScrapingResult(result)
      showNotification(`Successfully scraped ${result.data?.total_items || 0} items!`, 'success')
    } catch (error) {
      console.error('Scraping failed:', error)
      showNotification('Website scraping failed. Please try again.', 'error')
    } finally {
      setIsScraping(false)
    }
  }

  const handleCreateSession = () => {
    // TODO: Implement session creation with backend
    console.log('Creating session:', { url, platform, sessionName })
    showNotification('Session creation will be available when backend is connected', 'info')
  }

  const getPlatformIcon = (platform: string) => {
    switch (platform) {
      case 'linkedin':
        return <LinkedIn />
      case 'instagram':
        return <Instagram />
      default:
        return <Language />
    }
  }

  const getPlatformColor = (platform: string) => {
    switch (platform) {
      case 'linkedin':
        return '#0077B5'
      case 'instagram':
        return '#E4405F'
      default:
        return '#1976d2'
    }
  }

  return (
    <Box>
      <Typography variant="h4" component="h1" gutterBottom>
        Dashboard
      </Typography>
      <Typography variant="body1" color="text.secondary" sx={{ mb: 4 }}>
        Create a new scraping session or manage existing ones
      </Typography>

      <Grid container spacing={3}>
        {/* Create New Session */}
        <Grid item xs={12} md={8}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Create New Scraping Session
              </Typography>
              
              <Box sx={{ mt: 2 }}>
                <TextField
                  fullWidth
                  label="Session Name"
                  value={sessionName}
                  onChange={(e) => setSessionName(e.target.value)}
                  margin="normal"
                  placeholder="e.g., LinkedIn Startup Founders"
                />
                
                <TextField
                  fullWidth
                  label="Target URL"
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                  margin="normal"
                  placeholder="https://www.linkedin.com/search/people/"
                />

                <FormControl fullWidth margin="normal">
                  <InputLabel>Platform</InputLabel>
                  <Select
                    value={platform}
                    label="Platform"
                    onChange={(e) => setPlatform(e.target.value as any)}
                  >
                    <MenuItem value="generic">
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <Language />
                        Generic Website
                      </Box>
                    </MenuItem>
                    <MenuItem value="linkedin">
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <LinkedIn />
                        LinkedIn
                      </Box>
                    </MenuItem>
                    <MenuItem value="instagram">
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <Instagram />
                        Instagram
                      </Box>
                    </MenuItem>
                  </Select>
                </FormControl>

                <Box sx={{ mt: 2, display: 'flex', gap: 2, flexWrap: 'wrap' }}>
                  <Button
                    variant="outlined"
                    startIcon={isAnalyzing ? <CircularProgress size={20} /> : <Analytics />}
                    onClick={handleAnalyzeWebsite}
                    disabled={isAnalyzing || aiServiceStatus === 'offline'}
                    sx={{ flex: 1, minWidth: '200px' }}
                  >
                    {isAnalyzing ? 'Analyzing...' : 'Analyze Website'}
                  </Button>

                  <Button
                    variant="outlined"
                    startIcon={isScraping ? <CircularProgress size={20} /> : <PlayArrow />}
                    onClick={handleScrapeWebsite}
                    disabled={isScraping || aiServiceStatus === 'offline'}
                    sx={{ flex: 1, minWidth: '200px' }}
                  >
                    {isScraping ? 'Scraping...' : 'Test Scrape'}
                  </Button>

                  <Button
                    variant="contained"
                    startIcon={<Add />}
                    onClick={handleCreateSession}
                    disabled={!url || !sessionName}
                    sx={{ flex: 1, minWidth: '200px' }}
                  >
                    Create Session
                  </Button>
                </Box>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        {/* Quick Stats */}
        <Grid item xs={12} md={4}>
          <Grid container spacing={2}>
            <Grid item xs={12}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Quick Stats
                  </Typography>
                  <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                    <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                      <Typography variant="body2">Total Sessions:</Typography>
                      <Typography variant="body2" fontWeight="bold">0</Typography>
                    </Box>
                    <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                      <Typography variant="body2">Data Scraped:</Typography>
                      <Typography variant="body2" fontWeight="bold">0</Typography>
                    </Box>
                    <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                      <Typography variant="body2">Active Sessions:</Typography>
                      <Typography variant="body2" fontWeight="bold">0</Typography>
                    </Box>
                  </Box>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Supported Platforms
                  </Typography>
                  <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                    {[
                      { name: 'LinkedIn', platform: 'linkedin' },
                      { name: 'Instagram', platform: 'instagram' },
                      { name: 'Generic', platform: 'generic' },
                    ].map((item) => (
                      <Chip
                        key={item.platform}
                        icon={getPlatformIcon(item.platform)}
                        label={item.name}
                        variant="outlined"
                        sx={{
                          justifyContent: 'flex-start',
                          '& .MuiChip-icon': {
                            color: getPlatformColor(item.platform),
                          },
                        }}
                      />
                    ))}
                  </Box>
                </CardContent>
              </Card>
            </Grid>
          </Grid>
        </Grid>

        {/* AI Service Status */}
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                AI Service Status
              </Typography>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, mb: 2 }}>
                <Chip
                  label={aiServiceStatus === 'checking' ? 'Checking...' : aiServiceStatus === 'online' ? 'Online' : 'Offline'}
                  color={aiServiceStatus === 'online' ? 'success' : aiServiceStatus === 'offline' ? 'error' : 'default'}
                />
                <Button
                  size="small"
                  onClick={checkAiServiceStatus}
                  disabled={aiServiceStatus === 'checking'}
                >
                  Refresh Status
                </Button>
              </Box>

              {analysisResult && (
                <Box sx={{ mt: 2 }}>
                  <Typography variant="subtitle2" gutterBottom>
                    Last Analysis Result:
                  </Typography>
                  <Alert severity={analysisResult.success ? 'success' : 'error'}>
                    {analysisResult.success
                      ? `Analyzed ${analysisResult.data?.platform} website - ${analysisResult.data?.structure.estimated_items} items detected`
                      : `Analysis failed: ${analysisResult.error}`
                    }
                  </Alert>
                </Box>
              )}
            </CardContent>
          </Card>
        </Grid>

        {/* Scraping Results */}
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Latest Scraping Results
              </Typography>

              {scrapingResult ? (
                <Box>
                  <Alert severity={scrapingResult.success ? 'success' : 'error'} sx={{ mb: 2 }}>
                    {scrapingResult.success
                      ? `Successfully scraped ${scrapingResult.data?.total_items} items from ${scrapingResult.data?.platform}`
                      : `Scraping failed: ${scrapingResult.error}`
                    }
                  </Alert>

                  {scrapingResult.success && scrapingResult.data && (
                    <Box sx={{ mt: 2 }}>
                      <Typography variant="subtitle2" gutterBottom>
                        Sample Data:
                      </Typography>
                      <Box sx={{
                        maxHeight: 200,
                        overflow: 'auto',
                        backgroundColor: 'grey.50',
                        p: 1,
                        borderRadius: 1,
                        fontSize: '0.875rem',
                        fontFamily: 'monospace'
                      }}>
                        {JSON.stringify(scrapingResult.data.data.slice(0, 2), null, 2)}
                      </Box>
                    </Box>
                  )}
                </Box>
              ) : (
                <Alert severity="info">
                  No scraping results yet. Try the "Test Scrape" button above!
                </Alert>
              )}
            </CardContent>
          </Card>
        </Grid>

        {/* Recent Sessions */}
        <Grid item xs={12}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Recent Sessions
              </Typography>
              <Alert severity="info">
                No sessions created yet. Create your first scraping session above!
              </Alert>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Notification Snackbar */}
      <Snackbar
        open={notification.open}
        autoHideDuration={6000}
        onClose={() => setNotification({ ...notification, open: false })}
      >
        <Alert
          onClose={() => setNotification({ ...notification, open: false })}
          severity={notification.severity}
          sx={{ width: '100%' }}
        >
          {notification.message}
        </Alert>
      </Snackbar>
    </Box>
  )
}
