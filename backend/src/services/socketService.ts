import { Server } from 'socket.io'
import jwt from 'jsonwebtoken'
import { logger } from '../utils/logger'

export function setupSocketHandlers(io: Server) {
  // Authentication middleware for socket connections
  io.use((socket, next) => {
    try {
      const token = socket.handshake.auth.token
      if (!token) {
        return next(new Error('Authentication error'))
      }

      const decoded = jwt.verify(token, process.env.JWT_SECRET!) as any
      socket.data.userId = decoded.userId
      next()
    } catch (error) {
      next(new Error('Authentication error'))
    }
  })

  io.on('connection', (socket) => {
    const userId = socket.data.userId
    logger.info(`User ${userId} connected via WebSocket`)

    // Join user-specific room
    socket.join(`user:${userId}`)

    // Handle session subscription
    socket.on('subscribe:session', (sessionId: string) => {
      socket.join(`session:${sessionId}`)
      logger.info(`User ${userId} subscribed to session ${sessionId}`)
    })

    // Handle session unsubscription
    socket.on('unsubscribe:session', (sessionId: string) => {
      socket.leave(`session:${sessionId}`)
      logger.info(`User ${userId} unsubscribed from session ${sessionId}`)
    })

    socket.on('disconnect', () => {
      logger.info(`User ${userId} disconnected from WebSocket`)
    })
  })

  return io
}

// Helper functions to emit events
export function emitToUser(io: Server, userId: string, event: string, data: any) {
  io.to(`user:${userId}`).emit(event, data)
}

export function emitToSession(io: Server, sessionId: string, event: string, data: any) {
  io.to(`session:${sessionId}`).emit(event, data)
}
