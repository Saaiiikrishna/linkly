import { Router } from 'express'
import { body } from 'express-validator'
import { AuthController } from '../controllers/AuthController'
import { validateRequest } from '../middleware/validateRequest'

const router = Router()
const authController = new AuthController()

// Register
router.post(
  '/register',
  [
    body('email').isEmail().normalizeEmail(),
    body('password').isLength({ min: 8 }),
    body('firstName').trim().isLength({ min: 1 }),
    body('lastName').trim().isLength({ min: 1 }),
  ],
  validateRequest,
  authController.register
)

// Login
router.post(
  '/login',
  [
    body('email').isEmail().normalizeEmail(),
    body('password').exists(),
  ],
  validateRequest,
  authController.login
)

// Logout
router.post('/logout', authController.logout)

// Refresh token
router.post('/refresh', authController.refreshToken)

// Verify email
router.post('/verify-email', authController.verifyEmail)

// Forgot password
router.post(
  '/forgot-password',
  [body('email').isEmail().normalizeEmail()],
  validateRequest,
  authController.forgotPassword
)

// Reset password
router.post(
  '/reset-password',
  [
    body('token').exists(),
    body('password').isLength({ min: 8 }),
  ],
  validateRequest,
  authController.resetPassword
)

export { router as authRoutes }
