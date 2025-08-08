# Development Guide

## Prerequisites

Before you begin, ensure you have the following installed:

- **Node.js 18+** and npm/yarn
- **Python 3.9+**
- **PostgreSQL 14+**
- **Redis 6+**
- **Docker** (optional, for containerized setup)

## Quick Start

### 1. Clone and Setup

```bash
git clone <repository-url>
cd linkly
```

### 2. Environment Setup

```bash
# Install root dependencies
npm install

# Setup environment variables
npm run setup:env

# Edit .env file with your configurations
```

### 3. Database Setup

```bash
# Install PostgreSQL and create database
# Update .env with your database credentials

# Run database migrations
npm run db:migrate

# Seed initial data
npm run db:seed
```

### 4. Install Dependencies

```bash
# Install all service dependencies
npm run install:all
```

### 5. Start Development

```bash
# Start all services
npm run dev
```

This will start:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- AI Service: http://localhost:8001

## Development Workflow

### Frontend Development

```bash
cd frontend
npm run dev          # Start development server
npm run build        # Build for production
npm run lint         # Lint code
npm run format       # Format code
npm run test         # Run tests
```

### Backend Development

```bash
cd backend
npm run dev          # Start development server
npm run build        # Build TypeScript
npm run lint         # Lint code
npm run format       # Format code
npm run test         # Run tests
```

### AI Service Development

```bash
cd ai-service
python -m uvicorn main:app --reload --port 8001  # Start development server
black .              # Format code
flake8 .             # Lint code
pytest               # Run tests
```

## Docker Development

```bash
# Start all services with Docker
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

## Testing

### Run All Tests

```bash
npm run test
```

### Run Individual Service Tests

```bash
npm run test:frontend
npm run test:backend
npm run test:ai
```

## Code Quality

### Linting

```bash
npm run lint         # Lint all services
npm run lint:frontend
npm run lint:backend
npm run lint:ai
```

### Formatting

```bash
npm run format       # Format all services
npm run format:frontend
npm run format:backend
npm run format:ai
```

## Database Management

```bash
# Run migrations
npm run db:migrate

# Rollback migrations
cd database && npm run migrate:rollback

# Create new migration
cd database && npm run migrate:make migration_name

# Seed database
npm run db:seed

# Reset database
cd database && npm run reset
```

## Debugging

### Backend Debugging

1. Set breakpoints in your IDE
2. Start backend with debug flag:
   ```bash
   cd backend
   npm run dev:debug
   ```

### AI Service Debugging

1. Add debug prints with `logger.debug()`
2. Set LOG_LEVEL=DEBUG in .env
3. Start service:
   ```bash
   cd ai-service
   python main.py
   ```

## Common Issues

### Port Already in Use

```bash
# Kill processes on specific ports
npx kill-port 3000 8000 8001
```

### Database Connection Issues

1. Ensure PostgreSQL is running
2. Check database credentials in .env
3. Verify database exists

### Redis Connection Issues

1. Ensure Redis is running
2. Check Redis URL in .env

### Playwright/Selenium Issues

```bash
# Install browsers
cd ai-service
playwright install
```

## Project Structure

```
linkly/
├── frontend/           # React TypeScript app
├── backend/           # Node.js Express API
├── ai-service/        # Python FastAPI service
├── database/          # Database migrations & seeds
├── docs/             # Documentation
├── scripts/          # Development scripts
├── docker/           # Docker configurations
└── logs/             # Application logs
```

## Contributing

1. Create a feature branch
2. Make your changes
3. Run tests and linting
4. Submit a pull request

## Environment Variables

Key environment variables to configure:

- `DATABASE_URL` - PostgreSQL connection string
- `REDIS_URL` - Redis connection string
- `JWT_SECRET` - JWT signing secret
- `OPENAI_API_KEY` - OpenAI API key (optional)
- `STRIPE_SECRET_KEY` - Stripe secret key (for payments)

See `.env.example` for complete list.
