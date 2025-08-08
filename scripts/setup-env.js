#!/usr/bin/env node

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

console.log('🔧 Setting up environment configuration...');

// Generate secure random secrets
function generateSecret(length = 64) {
  return crypto.randomBytes(length).toString('hex');
}

// Check if .env file exists
const envPath = path.join(process.cwd(), '.env');
const envExamplePath = path.join(process.cwd(), '.env.example');

if (fs.existsSync(envPath)) {
  console.log('✅ .env file already exists. Skipping creation.');
  console.log('💡 If you need to reset, delete .env and run this script again.');
  process.exit(0);
}

if (!fs.existsSync(envExamplePath)) {
  console.error('❌ .env.example file not found!');
  process.exit(1);
}

// Read the example file
let envContent = fs.readFileSync(envExamplePath, 'utf8');

// Replace placeholder secrets with generated ones
const replacements = {
  'your-super-secret-jwt-key-change-this-in-production': generateSecret(32),
  'your-super-secret-refresh-key-change-this-in-production': generateSecret(32),
  'your-session-secret-change-this-in-production': generateSecret(32),
};

Object.entries(replacements).forEach(([placeholder, secret]) => {
  envContent = envContent.replace(placeholder, secret);
});

// Write the .env file
fs.writeFileSync(envPath, envContent);

console.log('✅ Created .env file with generated secrets');
console.log('');
console.log('🔑 Next steps:');
console.log('1. Edit .env file with your actual database credentials');
console.log('2. Add your API keys for external services (Stripe, OpenAI, etc.)');
console.log('3. Configure your database connection');
console.log('');
console.log('📝 Important: Never commit .env to version control!');

// Create .gitignore if it doesn't exist
const gitignorePath = path.join(process.cwd(), '.gitignore');
const gitignoreContent = `
# Environment variables
.env
.env.local
.env.production

# Dependencies
node_modules/
*/node_modules/

# Build outputs
dist/
build/
*/dist/
*/build/

# Logs
logs/
*.log
npm-debug.log*
yarn-debug.log*
yarn-error.log*

# Runtime data
pids/
*.pid
*.seed
*.pid.lock

# Coverage directory used by tools like istanbul
coverage/
*.lcov

# nyc test coverage
.nyc_output

# Dependency directories
jspm_packages/

# Optional npm cache directory
.npm

# Optional eslint cache
.eslintcache

# Microbundle cache
.rpt2_cache/
.rts2_cache_cjs/
.rts2_cache_es/
.rts2_cache_umd/

# Optional REPL history
.node_repl_history

# Output of 'npm pack'
*.tgz

# Yarn Integrity file
.yarn-integrity

# parcel-bundler cache (https://parceljs.org/)
.cache
.parcel-cache

# Next.js build output
.next

# Nuxt.js build / generate output
.nuxt

# Gatsby files
.cache/
public

# Storybook build outputs
.out
.storybook-out

# Temporary folders
tmp/
temp/

# Editor directories and files
.vscode/
.idea/
*.swp
*.swo
*~

# OS generated files
.DS_Store
.DS_Store?
._*
.Spotlight-V100
.Trashes
ehthumbs.db
Thumbs.db

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
env/
venv/
ENV/
env.bak/
venv.bak/
.pytest_cache/

# Database
*.db
*.sqlite
*.sqlite3

# Uploads
uploads/
temp-uploads/

# Docker
.dockerignore
`;

if (!fs.existsSync(gitignorePath)) {
  fs.writeFileSync(gitignorePath, gitignoreContent.trim());
  console.log('✅ Created .gitignore file');
} else {
  console.log('✅ .gitignore file already exists');
}

console.log('');
console.log('🎉 Environment setup complete!');
