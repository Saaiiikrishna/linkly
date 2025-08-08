import { Request, Response, NextFunction } from 'express'
import jwt from 'jsonwebtoken'
import { db } from '../config/database'
import { logger } from '../utils/logger'

export interface AuthenticatedRequest extends Request {
  user?: {
    id: string
    email: string
    role: string
  }
}

export async function authenticateToken(
  req: AuthenticatedRequest,
  res: Response,
  next: NextFunction
) {
  try {
    const authHeader = req.headers.authorization
    const token = authHeader && authHeader.split(' ')[1] // Bearer TOKEN

    if (!token) {
      return res.status(401).json({
        success: false,
        error: { message: 'Access token required' },
      })
    }

    const decoded = jwt.verify(token, process.env.JWT_SECRET!) as any
    
    // Check if user still exists and is active
    const user = await db('users')
      .where({ id: decoded.userId, is_active: true })
      .first()

    if (!user) {
      return res.status(401).json({
        success: false,
        error: { message: 'Invalid token' },
      })
    }

    req.user = {
      id: user.id,
      email: user.email,
      role: user.role,
    }

    next()
  } catch (error) {
    logger.error('Authentication error:', error)
    return res.status(401).json({
      success: false,
      error: { message: 'Invalid token' },
    })
  }
}

export function requireRole(roles: string[]) {
  return (req: AuthenticatedRequest, res: Response, next: NextFunction) => {
    if (!req.user || !roles.includes(req.user.role)) {
      return res.status(403).json({
        success: false,
        error: { message: 'Insufficient permissions' },
      })
    }
    next()
  }
}
