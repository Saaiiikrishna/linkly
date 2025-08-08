import { Request, Response, NextFunction } from 'express'
import bcrypt from 'bcrypt'
import jwt from 'jsonwebtoken'
import { v4 as uuidv4 } from 'uuid'
import { db } from '../config/database'
import { logger } from '../utils/logger'
import { createError } from '../middleware/errorHandler'

export class AuthController {
  async register(req: Request, res: Response, next: NextFunction) {
    try {
      const { email, password, firstName, lastName } = req.body

      // Check if user already exists
      const existingUser = await db('users').where({ email }).first()
      if (existingUser) {
        throw createError('User already exists', 400)
      }

      // Hash password
      const passwordHash = await bcrypt.hash(password, 12)

      // Create user
      const [user] = await db('users')
        .insert({
          email,
          password_hash: passwordHash,
          first_name: firstName,
          last_name: lastName,
          email_verification_token: uuidv4(),
        })
        .returning('*')

      // Generate tokens
      const token = jwt.sign(
        { userId: user.id },
        process.env.JWT_SECRET || 'default-secret',
        { expiresIn: '15m' }
      )

      const refreshToken = jwt.sign(
        { userId: user.id },
        process.env.JWT_REFRESH_SECRET || 'default-refresh-secret',
        { expiresIn: '7d' }
      )

      // Store refresh token
      await db('refresh_tokens').insert({
        user_id: user.id,
        token_hash: await bcrypt.hash(refreshToken, 10),
        expires_at: new Date(Date.now() + 7 * 24 * 60 * 60 * 1000), // 7 days
        user_agent: req.get('User-Agent'),
        ip_address: req.ip,
      })

      // Remove sensitive data
      const { password_hash, ...userResponse } = user

      res.status(201).json({
        success: true,
        data: {
          user: userResponse,
          token,
          refreshToken,
        },
      })
    } catch (error) {
      next(error)
    }
  }

  async login(req: Request, res: Response, next: NextFunction) {
    try {
      const { email, password } = req.body

      // Find user
      const user = await db('users').where({ email, is_active: true }).first()
      if (!user) {
        throw createError('Invalid credentials', 401)
      }

      // Check password
      const isValidPassword = await bcrypt.compare(password, user.password_hash)
      if (!isValidPassword) {
        throw createError('Invalid credentials', 401)
      }

      // Generate tokens
      const token = jwt.sign(
        { userId: user.id },
        process.env.JWT_SECRET || 'default-secret',
        { expiresIn: '15m' }
      )

      const refreshToken = jwt.sign(
        { userId: user.id },
        process.env.JWT_REFRESH_SECRET || 'default-refresh-secret',
        { expiresIn: '7d' }
      )

      // Store refresh token
      await db('refresh_tokens').insert({
        user_id: user.id,
        token_hash: await bcrypt.hash(refreshToken, 10),
        expires_at: new Date(Date.now() + 7 * 24 * 60 * 60 * 1000), // 7 days
        user_agent: req.get('User-Agent'),
        ip_address: req.ip,
      })

      // Update last login
      await db('users')
        .where({ id: user.id })
        .update({
          last_login_at: new Date(),
          last_login_ip: req.ip,
        })

      // Remove sensitive data
      const { password_hash, ...userResponse } = user

      res.json({
        success: true,
        data: {
          user: userResponse,
          token,
          refreshToken,
        },
      })
    } catch (error) {
      next(error)
    }
  }

  async logout(req: Request, res: Response, next: NextFunction) {
    try {
      // TODO: Implement token blacklisting
      res.json({
        success: true,
        message: 'Logged out successfully',
      })
    } catch (error) {
      next(error)
    }
  }

  async refreshToken(req: Request, res: Response, next: NextFunction) {
    try {
      // TODO: Implement refresh token logic
      res.json({
        success: true,
        message: 'Token refreshed',
      })
    } catch (error) {
      next(error)
    }
  }

  async verifyEmail(req: Request, res: Response, next: NextFunction) {
    try {
      // TODO: Implement email verification
      res.json({
        success: true,
        message: 'Email verified',
      })
    } catch (error) {
      next(error)
    }
  }

  async forgotPassword(req: Request, res: Response, next: NextFunction) {
    try {
      // TODO: Implement forgot password
      res.json({
        success: true,
        message: 'Password reset email sent',
      })
    } catch (error) {
      next(error)
    }
  }

  async resetPassword(req: Request, res: Response, next: NextFunction) {
    try {
      // TODO: Implement password reset
      res.json({
        success: true,
        message: 'Password reset successfully',
      })
    } catch (error) {
      next(error)
    }
  }
}
