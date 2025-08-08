/**
 * @param { import("knex").Knex } knex
 * @returns { Promise<void> }
 */
exports.up = function(knex) {
  return knex.schema.createTable('refresh_tokens', function(table) {
    table.uuid('id').primary().defaultTo(knex.raw('gen_random_uuid()'));
    table.uuid('user_id').references('id').inTable('users').onDelete('CASCADE');
    table.string('token_hash').notNullable().unique();
    table.timestamp('expires_at').notNullable();
    table.string('user_agent');
    table.string('ip_address');
    table.boolean('is_revoked').defaultTo(false);
    table.timestamp('revoked_at');
    table.timestamps(true, true);
    
    // Indexes
    table.index('user_id');
    table.index('token_hash');
    table.index('expires_at');
    table.index('is_revoked');
  });
};

/**
 * @param { import("knex").Knex } knex
 * @returns { Promise<void> }
 */
exports.down = function(knex) {
  return knex.schema.dropTable('refresh_tokens');
};
