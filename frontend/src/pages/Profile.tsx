import { Box, Typography } from '@mui/material'

export default function Profile() {
  return (
    <Box>
      <Typography variant="h4" component="h1" gutterBottom>
        Profile
      </Typography>
      <Typography variant="body1" color="text.secondary">
        User profile and account settings will be displayed here.
      </Typography>
    </Box>
  )
}
