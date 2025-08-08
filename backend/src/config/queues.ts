import Queue from 'bull'
import { redis } from '@/config/redis'
import { logger } from '../utils/logger'

export let scrapingQueue: Queue.Queue

export async function initializeQueues() {
  try {
    scrapingQueue = new Queue('scraping', {
      redis: {
        host: process.env.REDIS_HOST || 'localhost',
        port: parseInt(process.env.REDIS_PORT || '6379'),
      },
    })

    // Process scraping jobs
    scrapingQueue.process('scrape-session', async (job) => {
      logger.info(`Processing scraping job: ${job.id}`)
      // TODO: Implement scraping job processor
      return { success: true }
    })

    scrapingQueue.on('completed', (job, result) => {
      logger.info(`Job ${job.id} completed with result:`, result)
    })

    scrapingQueue.on('failed', (job, err) => {
      logger.error(`Job ${job.id} failed:`, err)
    })

    logger.info('Queues initialized successfully')
  } catch (error) {
    logger.error('Failed to initialize queues:', error)
    throw error
  }
}
