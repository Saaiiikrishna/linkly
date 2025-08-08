import { Box, Typography } from '@mui/material'

export default function Results() {
  return (
    <Box>
      <Typography variant="h4" component="h1" gutterBottom>
        Scraping Results
      </Typography>
      <Typography variant="body1" color="text.secondary">
        Scraped data and export options will be displayed here.
      </Typography>
    </Box>
  )
}
