import knex from 'knex'
import { logger } from '../utils/logger'

const knexConfig = {
  client: 'postgresql',
  connection: {
    host: process.env.DB_HOST || 'localhost',
    port: parseInt(process.env.DB_PORT || '5432'),
    database: process.env.DB_NAME || 'linkly_db',
    user: process.env.DB_USER || 'linkly_user',
    password: process.env.DB_PASSWORD || 'linkly_password',
  },
  pool: {
    min: 2,
    max: 10,
  },
  migrations: {
    tableName: 'knex_migrations',
    directory: '../../../database/migrations',
  },
  seeds: {
    directory: '../../../database/seeds',
  },
}

export const db = knex(knexConfig)

export async function initializeDatabase() {
  try {
    // Test the connection
    await db.raw('SELECT 1')
    logger.info('Database connection established')
    
    // Run migrations
    const [batchNo, log] = await db.migrate.latest()
    if (log.length === 0) {
      logger.info('Database is up to date')
    } else {
      logger.info(`Batch ${batchNo} run: ${log.length} migrations`)
      log.forEach((migration: string) => logger.info(`Migration: ${migration}`))
    }
  } catch (error) {
    logger.error('Database initialization failed:', error)
    throw error
  }
}

export async function closeDatabase() {
  await db.destroy()
  logger.info('Database connection closed')
}
