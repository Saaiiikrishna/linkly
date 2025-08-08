import { Router } from 'express'
import { body, param } from 'express-validator'
import { UserController } from '../controllers/UserController'
import { validateRequest } from '../middleware/validateRequest'
import { authenticateToken } from '../middleware/auth'

const router = Router()
const userController = new UserController()

// Apply authentication to all routes
router.use(authenticateToken)

// Get current user profile
router.get('/me', userController.getCurrentUser)

// Update current user profile
router.put(
  '/me',
  [
    body('firstName').optional().trim().isLength({ min: 1 }),
    body('lastName').optional().trim().isLength({ min: 1 }),
    body('preferences').optional().isObject(),
  ],
  validateRequest,
  userController.updateCurrentUser
)

// Change password
router.put(
  '/me/password',
  [
    body('currentPassword').exists(),
    body('newPassword').isLength({ min: 8 }),
  ],
  validateRequest,
  userController.changePassword
)

// Upload avatar
router.post('/me/avatar', userController.uploadAvatar)

// Get user usage stats
router.get('/me/usage', userController.getUsageStats)

export { router as userRoutes }
