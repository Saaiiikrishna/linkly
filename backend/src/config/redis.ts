import Redis from 'ioredis'
import { logger } from '../utils/logger'

export let redis: Redis

export async function initializeRedis() {
  try {
    redis = new Redis(process.env.REDIS_URL || 'redis://localhost:6379', {
      retryDelayOnFailover: 100,
      enableReadyCheck: false,
      maxRetriesPerRequest: null,
    })

    redis.on('connect', () => {
      logger.info('Redis connected')
    })

    redis.on('error', (error) => {
      logger.error('Redis error:', error)
    })

    redis.on('close', () => {
      logger.info('Redis connection closed')
    })

    // Test the connection
    await redis.ping()
    logger.info('Redis connection established')
  } catch (error) {
    logger.error('Redis initialization failed:', error)
    throw error
  }
}

export async function closeRedis() {
  if (redis) {
    await redis.quit()
    logger.info('Redis connection closed')
  }
}
