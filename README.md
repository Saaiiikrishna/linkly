# Linkly - Universal Web Scraping & Automation Platform

A comprehensive web scraping and automation platform with AI-powered analysis, real-time processing, and subscription management.

## 🏗️ Architecture Overview

```
┌─────────────────┬─────────────────┬─────────────────┬─────────────────┐
│   Frontend      │    Backend      │   AI Service    │    Database     │
│   (React TS)    │  (Node.js TS)   │  (Python API)   │ (PostgreSQL +   │
│                 │                 │                 │     Redis)      │
├─────────────────┼─────────────────┼─────────────────┼─────────────────┤
│ • Dashboard UI  │ • REST API      │ • Website       │ • User Data     │
│ • Real-time     │ • WebSocket     │   Analysis      │ • Scraping      │
│   Updates       │ • Auth System   │ • AI Processing │   Results       │
│ • Filter        │ • Queue Mgmt    │ • Content       │ • Sessions      │
│   Builder       │ • Playwright    │   Extraction    │ • Queue Jobs    │
│ • Export Tools  │   Integration   │ • Smart Filters │ • Subscriptions │
└─────────────────┴─────────────────┴─────────────────┴─────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Node.js 18+ and npm/yarn
- Python 3.9+
- PostgreSQL 14+
- Redis 6+
- Docker (optional, for containerized setup)

### Development Setup

1. **Clone and setup repository:**
   ```bash
   git clone <repository-url>
   cd linkly
   npm run setup:dev
   ```

2. **Environment configuration:**
   ```bash
   cp .env.example .env
   # Edit .env with your database and service configurations
   ```

3. **Start all services:**
   ```bash
   npm run dev
   ```

This will start:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- AI Service: http://localhost:8001
- Database: PostgreSQL on 5432, Redis on 6379

## 📁 Project Structure

```
linkly/
├── frontend/           # React TypeScript application
├── backend/           # Node.js Express API server
├── ai-service/        # Python FastAPI service
├── database/          # Database schemas and migrations
├── docs/             # Documentation
├── scripts/          # Development and deployment scripts
└── docker/           # Docker configurations
```

## 🛠️ Technology Stack

- **Frontend:** React 18, TypeScript, Material-UI, WebSocket Client
- **Backend:** Node.js, Express, TypeScript, Playwright, Bull Queue
- **AI Service:** Python, FastAPI, Selenium, BeautifulSoup, TensorFlow
- **Database:** PostgreSQL, Redis
- **Authentication:** JWT with refresh tokens
- **Payments:** Stripe integration
- **Deployment:** Docker, Kubernetes/Docker Compose

## 📋 Features

### Core Functionality
- ✅ Universal web scraping engine
- ✅ Real-time scraping progress
- ✅ AI-powered content analysis
- ✅ Dynamic filter creation
- ✅ Authentication handling
- ✅ Export capabilities (JSON, CSV, Excel)

### Platform Specializations
- 🔗 **LinkedIn:** Profile scraping, connection automation
- 📸 **Instagram:** Content extraction, influencer analysis
- 🌐 **Generic:** Any website with custom filters

### Enterprise Features
- 👥 Multi-user support with role-based access
- 💳 Subscription management (Free, Pro, Enterprise)
- 📊 Usage analytics and reporting
- 🔒 Advanced security and compliance
- ⚡ High-performance processing

## 🔧 Development

### Available Scripts

```bash
npm run setup:dev      # Initial development setup
npm run dev           # Start all services in development
npm run build         # Build all services for production
npm run test          # Run all tests
npm run lint          # Lint all code
npm run format        # Format all code
```

### Adding New Features

1. **New scraping platform:** Add to `ai-service/platforms/`
2. **New API endpoint:** Add to `backend/routes/`
3. **New UI component:** Add to `frontend/components/`
4. **Database changes:** Create migration in `database/migrations/`

## 📚 Documentation

- [API Documentation](./docs/api.md)
- [Database Schema](./docs/database.md)
- [Deployment Guide](./docs/deployment.md)
- [Contributing Guidelines](./docs/contributing.md)

## 🔒 Security

- JWT-based authentication with refresh tokens
- Rate limiting and request validation
- Encrypted data storage
- Secure credential management
- GDPR compliance features

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🤝 Contributing

Please read [CONTRIBUTING.md](docs/contributing.md) for details on our code of conduct and the process for submitting pull requests.

## 📞 Support

For support, email support@linkly.com or join our [Discord community](https://discord.gg/linkly).
