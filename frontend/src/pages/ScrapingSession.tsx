import { Box, Typography } from '@mui/material'

export default function ScrapingSession() {
  return (
    <Box>
      <Typography variant="h4" component="h1" gutterBottom>
        Scraping Session
      </Typography>
      <Typography variant="body1" color="text.secondary">
        Session details and real-time progress will be displayed here.
      </Typography>
    </Box>
  )
}
