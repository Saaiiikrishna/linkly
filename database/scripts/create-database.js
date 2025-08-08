#!/usr/bin/env node

const { Client } = require('pg');
require('dotenv').config({ path: '../../.env' });

async function createDatabase() {
  const dbName = process.env.DB_NAME || 'linkly_db';
  const dbUser = process.env.DB_USER || 'linkly_user';
  const dbPassword = process.env.DB_PASSWORD || 'linkly_password';
  const dbHost = process.env.DB_HOST || 'localhost';
  const dbPort = process.env.DB_PORT || 5432;

  // Connect to PostgreSQL server (not to specific database)
  const client = new Client({
    host: dbHost,
    port: dbPort,
    user: 'postgres', // Default superuser
    password: process.env.POSTGRES_PASSWORD || 'postgres',
    database: 'postgres' // Default database
  });

  try {
    await client.connect();
    console.log('🔌 Connected to PostgreSQL server');

    // Check if user exists, create if not
    const userResult = await client.query(
      'SELECT 1 FROM pg_roles WHERE rolname = $1',
      [dbUser]
    );

    if (userResult.rows.length === 0) {
      await client.query(`CREATE USER ${dbUser} WITH PASSWORD '${dbPassword}'`);
      console.log(`✅ Created user: ${dbUser}`);
    } else {
      console.log(`✅ User ${dbUser} already exists`);
    }

    // Check if database exists, create if not
    const dbResult = await client.query(
      'SELECT 1 FROM pg_database WHERE datname = $1',
      [dbName]
    );

    if (dbResult.rows.length === 0) {
      await client.query(`CREATE DATABASE ${dbName} OWNER ${dbUser}`);
      console.log(`✅ Created database: ${dbName}`);
    } else {
      console.log(`✅ Database ${dbName} already exists`);
    }

    // Grant privileges
    await client.query(`GRANT ALL PRIVILEGES ON DATABASE ${dbName} TO ${dbUser}`);
    console.log(`✅ Granted privileges to ${dbUser} on ${dbName}`);

  } catch (error) {
    console.error('❌ Error setting up database:', error.message);
    
    if (error.code === 'ECONNREFUSED') {
      console.log('');
      console.log('💡 Make sure PostgreSQL is running:');
      console.log('   - Windows: Start PostgreSQL service');
      console.log('   - macOS: brew services start postgresql');
      console.log('   - Linux: sudo systemctl start postgresql');
    }
    
    process.exit(1);
  } finally {
    await client.end();
  }
}

if (require.main === module) {
  createDatabase();
}

module.exports = createDatabase;
