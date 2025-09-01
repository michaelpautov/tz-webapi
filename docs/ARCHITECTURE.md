# PUBLUS AI Reader - Architecture Documentation

## 🏗️ System Architecture

### High-Level Overview

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   PUBLUS        │    │   FastAPI        │    │   Google Cloud  │
│   Reader        │◄──►│   WebAPI         │◄──►│   Platform      │
│   (Frontend)    │    │   (Backend)      │    │   (AI/Storage)  │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                              │
                              ▼
                    ┌──────────────────┐
                    │   PostgreSQL     │
                    │   + Redis Cache  │
                    └──────────────────┘
```

### Component Architecture

#### 1. **API Layer (FastAPI)**
- **Endpoints**: Complete PUBLUS WebAPI specification (14 endpoints)
- **Middleware Stack**: Security, CORS, Rate Limiting, Monitoring
- **Authentication**: JWT + Cookie-based (PUBLUS u1/u2 spec)
- **Validation**: Pydantic models with automatic OpenAPI docs

#### 2. **AI/ML Layer (Gemini Integration)**
- **Semantic Search**: Context-aware content search
- **Smart Recommendations**: Personalized content suggestions
- **Text Analysis**: Reading pattern analysis and insights
- **Auto-Enhancement**: AI-generated bookmark descriptions

#### 3. **Data Layer**
- **PostgreSQL**: Primary data store with JSONB for complex data
- **Redis**: Caching and session management
- **Cloud Storage**: EPUB content and static files

#### 4. **Infrastructure Layer (GCP)**
- **Cloud Run**: Serverless container deployment
- **Vertex AI**: Gemini Pro model hosting
- **Cloud SQL**: Managed PostgreSQL
- **Secret Manager**: Secure credential storage

## 🔧 Technical Stack

### Backend Framework
- **FastAPI 0.104+**: Modern async Python web framework
- **SQLAlchemy 2.0**: Async ORM with type hints
- **Alembic**: Database migrations
- **Pydantic**: Data validation and serialization

### AI/ML Stack
- **Google Gemini Pro**: Large Language Model
- **Vertex AI**: ML platform and model deployment
- **Text Processing**: Custom EPUB parsing and analysis
- **Semantic Search**: Context-aware search algorithms

### Database & Caching
- **PostgreSQL 15**: Primary database with JSONB support
- **Redis 7**: Caching, sessions, rate limiting
- **Connection Pooling**: Async connection management

### Security & Monitoring
- **JWT Authentication**: Secure token-based auth
- **Rate Limiting**: Per-user and per-endpoint limits
- **Structured Logging**: JSON logs with correlation IDs
- **Health Checks**: Comprehensive system monitoring

### Deployment & DevOps
- **Docker**: Containerization with multi-stage builds
- **Terraform**: Infrastructure as Code
- **GitHub Actions**: CI/CD pipeline
- **Cloud Run**: Serverless deployment

## 📊 Data Models

### Core Entities

```python
# Content Model
class Content:
    cid: str              # Content identifier
    title: str            # Content title
    content_type: int     # 0=EPUB, 1=Fixed, 2=OMF
    url: str              # Content URL
    is_trial: bool        # Trial reading mode
    auth_info: dict       # Authentication data

# Bookmark Model  
class Bookmark:
    cid: str              # Content reference
    u1, u2: str          # User identifiers
    position: str         # Reading position
    progress_percentage: int  # 0-100% progress
    sync_timestamp: str   # Conflict resolution

# Marker Model
class Marker:
    cid: str              # Content reference
    epubcfi: str         # EPUB CFI position
    text: str            # Highlighted text
    memo: str            # User annotation
    color: str           # Highlight color
    appendix: dict       # Browser-specific data
```

## 🔄 API Flow Patterns

### 1. Content Authorization Flow
```
Client → /c?cid=X&lin=1 → Auth Check → Content URL + Metadata
```

### 2. Bookmark Synchronization
```
Client → /gb?timestamp=T → Conflict Check → Bookmarks + New Timestamp
Client → /pb (POST data) → Conflict Resolution → Success/Conflict Response
```

### 3. AI-Enhanced Search
```
Client → /search/ai → Gemini Analysis → Semantic Results + Insights
```

## 🚀 Deployment Architecture

### Development Environment
```yaml
services:
  api:          # FastAPI application
  postgres:     # Local database
  redis:        # Local cache
```

### Production Environment (GCP)
```yaml
Cloud Run:      # Serverless API hosting
Cloud SQL:      # Managed PostgreSQL
Memorystore:    # Managed Redis  
Cloud Storage:  # EPUB content storage
Vertex AI:      # Gemini model hosting
Secret Manager: # Credential storage
```

## 🔒 Security Architecture

### Authentication Layers
1. **Cookie-based**: PUBLUS u1/u2 identifiers
2. **JWT Tokens**: Secure API access
3. **GCP IAM**: Service-to-service auth

### Data Protection
- **Encryption at Rest**: Database and storage encryption
- **Encryption in Transit**: HTTPS/TLS everywhere
- **Input Sanitization**: XSS and injection prevention
- **Rate Limiting**: DDoS and abuse protection

### Compliance Features
- **Audit Logging**: All user actions logged
- **Data Privacy**: GDPR/CCPA compliance ready
- **Access Controls**: Fine-grained permissions

## 📈 Performance Characteristics

### Response Time Targets
- **Content Authorization**: < 200ms
- **Bookmark Sync**: < 300ms
- **AI Search**: < 2000ms
- **Regular Search**: < 500ms

### Scalability Design
- **Horizontal Scaling**: Cloud Run auto-scaling
- **Database Optimization**: Connection pooling, query optimization
- **Caching Strategy**: Multi-layer caching (Redis, CDN)
- **AI Rate Limiting**: Gemini quota management

### Monitoring & Observability
- **Structured Logging**: JSON logs with correlation
- **Metrics Collection**: Performance and usage metrics
- **Health Checks**: Component-level health monitoring
- **Error Tracking**: Comprehensive error handling

## 🤖 AI/ML Architecture

### Model Integration
- **Primary Model**: Gemini Pro via Vertex AI
- **Fallback Strategy**: Graceful degradation to non-AI features
- **Context Management**: Efficient prompt engineering
- **Cost Optimization**: Smart caching and rate limiting

### AI Features Implementation
1. **Semantic Search**: Intent understanding + context matching
2. **Recommendations**: Reading pattern analysis + content similarity
3. **Auto-Enhancement**: Smart bookmark/marker descriptions
4. **Analytics**: User behavior insights and optimization

### Performance Optimization
- **Async Processing**: Non-blocking AI calls
- **Result Caching**: Cache AI responses for repeated queries
- **Batch Processing**: Optimize multiple AI requests
- **Error Recovery**: Robust fallback mechanisms

## 🔧 Development Workflow

### Local Development
```bash
1. docker-compose up -d postgres redis
2. source venv/bin/activate
3. uvicorn src.main:app --reload
4. Access demo at http://localhost:8000/static/index.html
```

### Testing Strategy
- **Unit Tests**: Individual component testing
- **Integration Tests**: API endpoint testing
- **Load Testing**: Performance under stress
- **AI Testing**: Model response validation

### Deployment Process
1. **Code Push**: GitHub repository
2. **CI Pipeline**: Automated testing and quality checks
3. **Build**: Docker image creation
4. **Deploy**: Terraform + Cloud Run deployment
5. **Monitor**: Real-time metrics and alerting

---

**This architecture demonstrates production-ready AI/ML engineering capabilities suitable for senior-level positions.**
