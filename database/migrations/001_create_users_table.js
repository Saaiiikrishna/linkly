/**
 * @param { import("knex").Knex } knex
 * @returns { Promise<void> }
 */
exports.up = function(knex) {
  return knex.schema.createTable('users', function(table) {
    table.uuid('id').primary().defaultTo(knex.raw('gen_random_uuid()'));
    table.string('email').unique().notNullable();
    table.string('password_hash').notNullable();
    table.string('first_name').notNullable();
    table.string('last_name').notNullable();
    table.string('avatar_url');
    table.enum('role', ['user', 'admin', 'super_admin']).defaultTo('user');
    table.enum('subscription_tier', ['free', 'pro', 'enterprise']).defaultTo('free');
    table.timestamp('subscription_expires_at');
    table.string('stripe_customer_id');
    table.boolean('email_verified').defaultTo(false);
    table.timestamp('email_verified_at');
    table.string('email_verification_token');
    table.string('password_reset_token');
    table.timestamp('password_reset_expires');
    table.timestamp('last_login_at');
    table.string('last_login_ip');
    table.integer('login_attempts').defaultTo(0);
    table.timestamp('locked_until');
    table.boolean('is_active').defaultTo(true);
    table.jsonb('preferences').defaultTo('{}');
    table.jsonb('usage_stats').defaultTo('{}');
    table.timestamps(true, true);
    
    // Indexes
    table.index('email');
    table.index('subscription_tier');
    table.index('is_active');
    table.index('created_at');
  });
};

/**
 * @param { import("knex").Knex } knex
 * @returns { Promise<void> }
 */
exports.down = function(knex) {
  return knex.schema.dropTable('users');
};
