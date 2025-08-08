import { Router } from 'express'
import { param, query } from 'express-validator'
import { DataController } from '../controllers/DataController'
import { validateRequest } from '../middleware/validateRequest'
import { authenticateToken } from '../middleware/auth'

const router = Router()
const dataController = new DataController()

// Apply authentication to all routes
router.use(authenticateToken)

// Get scraped data for a session
router.get(
  '/sessions/:sessionId',
  [
    param('sessionId').isUUID(),
    query('page').optional().isInt({ min: 1 }),
    query('limit').optional().isInt({ min: 1, max: 1000 }),
    query('status').optional().isIn(['raw', 'processing', 'processed', 'failed']),
    query('dataType').optional().isString(),
  ],
  validateRequest,
  dataController.getSessionData
)

// Get single data item
router.get(
  '/:id',
  [param('id').isUUID()],
  validateRequest,
  dataController.getDataItem
)

// Export session data
router.get(
  '/sessions/:sessionId/export',
  [
    param('sessionId').isUUID(),
    query('format').isIn(['json', 'csv', 'xlsx']),
  ],
  validateRequest,
  dataController.exportSessionData
)

// Delete data item
router.delete(
  '/:id',
  [param('id').isUUID()],
  validateRequest,
  dataController.deleteDataItem
)

export { router as dataRoutes }
