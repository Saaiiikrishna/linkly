const bcrypt = require('bcrypt');

/**
 * @param { import("knex").Knex } knex
 * @returns { Promise<void> } 
 */
exports.seed = async function(knex) {
  // Deletes ALL existing entries
  await knex('users').del();
  
  // Hash the default password
  const passwordHash = await bcrypt.hash('admin123!', 12);
  
  // Inserts seed entries
  await knex('users').insert([
    {
      email: 'admin@linkly.com',
      password_hash: passwordHash,
      first_name: 'Admin',
      last_name: 'User',
      role: 'super_admin',
      subscription_tier: 'enterprise',
      email_verified: true,
      email_verified_at: new Date(),
      is_active: true,
      preferences: JSON.stringify({
        theme: 'light',
        notifications: {
          email: true,
          browser: true
        }
      }),
      usage_stats: JSON.stringify({
        sessions_created: 0,
        data_scraped: 0,
        last_activity: new Date()
      })
    },
    {
      email: 'demo@linkly.com',
      password_hash: await bcrypt.hash('demo123!', 12),
      first_name: 'Demo',
      last_name: 'User',
      role: 'user',
      subscription_tier: 'pro',
      email_verified: true,
      email_verified_at: new Date(),
      is_active: true,
      preferences: JSON.stringify({
        theme: 'light',
        notifications: {
          email: true,
          browser: false
        }
      }),
      usage_stats: JSON.stringify({
        sessions_created: 0,
        data_scraped: 0,
        last_activity: new Date()
      })
    }
  ]);
};
