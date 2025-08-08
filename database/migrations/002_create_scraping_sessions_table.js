/**
 * @param { import("knex").Knex } knex
 * @returns { Promise<void> }
 */
exports.up = function(knex) {
  return knex.schema.createTable('scraping_sessions', function(table) {
    table.uuid('id').primary().defaultTo(knex.raw('gen_random_uuid()'));
    table.uuid('user_id').references('id').inTable('users').onDelete('CASCADE');
    table.string('name').notNullable();
    table.text('description');
    table.string('target_url').notNullable();
    table.enum('platform', ['linkedin', 'instagram', 'generic']).notNullable();
    table.enum('status', ['pending', 'running', 'completed', 'failed', 'cancelled']).defaultTo('pending');
    table.jsonb('configuration').defaultTo('{}'); // Scraping filters and settings
    table.jsonb('authentication_config').defaultTo('{}'); // Auth settings (encrypted)
    table.integer('total_items').defaultTo(0);
    table.integer('processed_items').defaultTo(0);
    table.integer('successful_items').defaultTo(0);
    table.integer('failed_items').defaultTo(0);
    table.timestamp('started_at');
    table.timestamp('completed_at');
    table.integer('duration_seconds');
    table.text('error_message');
    table.jsonb('error_details');
    table.jsonb('metadata').defaultTo('{}'); // Additional session data
    table.boolean('is_scheduled').defaultTo(false);
    table.string('schedule_cron'); // Cron expression for scheduled runs
    table.timestamp('next_run_at');
    table.timestamps(true, true);
    
    // Indexes
    table.index('user_id');
    table.index('platform');
    table.index('status');
    table.index('created_at');
    table.index('next_run_at');
  });
};

/**
 * @param { import("knex").Knex } knex
 * @returns { Promise<void> }
 */
exports.down = function(knex) {
  return knex.schema.dropTable('scraping_sessions');
};
