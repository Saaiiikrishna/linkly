import { Router } from 'express'
import { body, param, query } from 'express-validator'
import { SessionController } from '../controllers/SessionController'
import { validateRequest } from '../middleware/validateRequest'
import { authenticateToken } from '../middleware/auth'

const router = Router()
const sessionController = new SessionController()

// Apply authentication to all routes
router.use(authenticateToken)

// Get all sessions for user
router.get(
  '/',
  [
    query('page').optional().isInt({ min: 1 }),
    query('limit').optional().isInt({ min: 1, max: 100 }),
    query('status').optional().isIn(['pending', 'running', 'completed', 'failed', 'cancelled']),
    query('platform').optional().isIn(['linkedin', 'instagram', 'generic']),
  ],
  validateRequest,
  sessionController.getSessions
)

// Get session by ID
router.get(
  '/:id',
  [param('id').isUUID()],
  validateRequest,
  sessionController.getSession
)

// Create new session
router.post(
  '/',
  [
    body('name').trim().isLength({ min: 1, max: 255 }),
    body('targetUrl').isURL(),
    body('platform').isIn(['linkedin', 'instagram', 'generic']),
    body('configuration').isObject(),
    body('description').optional().trim().isLength({ max: 1000 }),
  ],
  validateRequest,
  sessionController.createSession
)

// Update session
router.put(
  '/:id',
  [
    param('id').isUUID(),
    body('name').optional().trim().isLength({ min: 1, max: 255 }),
    body('description').optional().trim().isLength({ max: 1000 }),
    body('configuration').optional().isObject(),
  ],
  validateRequest,
  sessionController.updateSession
)

// Start session
router.post(
  '/:id/start',
  [param('id').isUUID()],
  validateRequest,
  sessionController.startSession
)

// Stop session
router.post(
  '/:id/stop',
  [param('id').isUUID()],
  validateRequest,
  sessionController.stopSession
)

// Delete session
router.delete(
  '/:id',
  [param('id').isUUID()],
  validateRequest,
  sessionController.deleteSession
)

export { router as sessionRoutes }
