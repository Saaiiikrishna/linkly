/**
 * @param { import("knex").Knex } knex
 * @returns { Promise<void> }
 */
exports.up = function(knex) {
  return knex.schema.createTable('scraped_data', function(table) {
    table.uuid('id').primary().defaultTo(knex.raw('gen_random_uuid()'));
    table.uuid('session_id').references('id').inTable('scraping_sessions').onDelete('CASCADE');
    table.string('source_url').notNullable();
    table.string('data_type').notNullable(); // 'profile', 'post', 'comment', etc.
    table.jsonb('raw_data').notNullable(); // Original scraped data
    table.jsonb('processed_data'); // AI-processed/cleaned data
    table.jsonb('extracted_fields'); // Specific extracted fields
    table.text('content_hash'); // Hash for deduplication
    table.float('confidence_score'); // AI confidence in data quality
    table.jsonb('ai_analysis'); // AI insights and analysis
    table.enum('status', ['raw', 'processing', 'processed', 'failed']).defaultTo('raw');
    table.text('processing_error');
    table.timestamp('scraped_at').notNullable();
    table.timestamp('processed_at');
    table.timestamps(true, true);
    
    // Indexes
    table.index('session_id');
    table.index('data_type');
    table.index('status');
    table.index('content_hash');
    table.index('scraped_at');
    table.index('confidence_score');
  });
};

/**
 * @param { import("knex").Knex } knex
 * @returns { Promise<void> }
 */
exports.down = function(knex) {
  return knex.schema.dropTable('scraped_data');
};
