# PUBLUS AI Reader WebAPI

AI-Enhanced EPUB Reader WebAPI with Google Gemini Integration

## 🚀 Features

- **Core PUBLUS WebAPI**: Full implementation of PUBLUS Reader specification
- **AI-Enhanced Search**: Semantic search powered by Google Gemini
- **Smart Bookmarks**: AI-generated bookmark descriptions and recommendations
- **Marker Synchronization**: Cross-device highlighting and annotations
- **CFI Support**: EPUB Canonical Fragment Identifier functions
- **Social Integration**: Twitter and Facebook sharing capabilities

## 🏗️ Architecture

- **Backend**: FastAPI with async/await support
- **Database**: PostgreSQL with SQLAlchemy ORM
- **Cache**: Redis for session and data caching
- **AI/ML**: Google Vertex AI and Gemini Pro
- **Cloud**: Google Cloud Platform deployment ready
- **Containerization**: Docker and docker-compose

## �� Project Status

**✅ Completed:**
- Project structure and dependencies
- Database models and schema (User, Content, Bookmark, Marker)
- FastAPI foundation with configuration
- GCP and Gemini SDK integration
- Core PUBLUS API endpoints implementation
- Authentication and security middleware
- AI/ML features integration
- Production deployment setup with Terraform
- Monitoring and observability
- Rate limiting and security features

**🚀 Production Ready:**
- Complete API implementation
- Docker containerization
- GCP deployment configuration
- Health checks and monitoring
- Comprehensive testing suite

## 🛠️ Setup

### Prerequisites
- Python 3.11+
- Docker and docker-compose
- Google Cloud Platform account
- PostgreSQL and Redis (or use Docker)

### Installation

1. **Clone and setup environment:**
   ```bash
   git clone https://github.com/michaelpautov/tz-webapi.git
   cd tz-webapi
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your GCP credentials and settings
   ```

3. **Setup GCP credentials:**
   ```bash
   # Place your service account JSON in config/
   # Update GOOGLE_APPLICATION_CREDENTIALS in .env
   ```

4. **Start services:**
   ```bash
   # Start database and cache
   docker-compose up -d postgres redis
   
   # Start API
   uvicorn src.main:app --reload
   ```

## 📚 API Documentation

Once running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/monitoring/health
- **Metrics**: http://localhost:8000/monitoring/metrics

## 🔧 Configuration

Key environment variables:

```bash
# GCP Settings
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_APPLICATION_CREDENTIALS=./config/service-account.json

# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/publus_db

# AI Features
GEMINI_MODEL_NAME=gemini-pro
ENABLE_AI_SEARCH=true
```

## 🧪 Testing

```bash
# Run tests
pytest

# Check code quality
black src/
isort src/
```

## 🚀 Deployment

### Local Development
```bash
docker-compose up
```

### Google Cloud Platform
```bash
# Deploy using Terraform
cd terraform
terraform init
terraform plan
terraform apply
```

## 📖 PUBLUS WebAPI Specification

This project implements the complete PUBLUS Reader WebAPI specification including:

- Content authorization and access control (`/c` endpoint)
- Bookmark and reading position synchronization (`/pb`, `/gb` endpoints)
- Marker (highlight) management with conflict resolution (`/pm`, `/gm` endpoints)
- CFI (Canonical Fragment Identifier) operations (`/pfc`, `/ric`, `/cri` endpoints)
- Content search and navigation (`/s` endpoint)
- Social sharing integration (Twitter, Facebook)
- Trial reading mode support
- End page functionality (`/lpi` endpoint)

## 🤖 AI Features

### Semantic Search
- Context-aware content search using Gemini
- Search result summarization and related topics
- Multi-language support
- Fallback to traditional search when AI is unavailable

### Smart Recommendations
- Reading pattern analysis
- Personalized content suggestions
- AI-generated bookmark descriptions

### Advanced Analytics
- User behavior insights
- Reading progress tracking
- Performance optimization recommendations

## 🔒 Security

- JWT-based authentication
- Rate limiting and request validation
- Secure cookie handling for cross-domain scenarios
- GCP IAM integration
- CORS configuration for browser security

## 📊 Monitoring & Observability

- Real-time health checks
- Performance metrics collection
- Request/response logging
- Error tracking and alerting
- System resource monitoring

## 📄 License

This project is developed for portfolio and demonstration purposes.

## 🤝 Contributing

This is a portfolio project showcasing:
- Modern Python/FastAPI development
- Google Cloud Platform integration
- AI/ML model deployment and optimization
- Production-ready API design and implementation
- Complete WebAPI specification compliance
- Enterprise-grade security and monitoring

---

**Built with ❤️ for AI/ML Engineer interviews**

**Repository**: https://github.com/michaelpautov/tz-webapi
