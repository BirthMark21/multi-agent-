# AI-Powered Content Creation Platform

Transform research into multi-format content using 100% open-source local AI models. No API keys, no rate limits, complete privacy.

## Features

### Content Generation
- 10+ content formats: blogs, social posts, videos, newsletters, landing pages, presentations
- SEO-optimized articles with keyword extraction and readability scoring
- Multi-platform social media content (Twitter, LinkedIn, Instagram)
- Video scripts with timestamps and B-roll notes
- Podcast scripts with show notes and chapters
- Email newsletters and drip campaigns
- Landing page copy and ad variations

### Media Generation
- Featured images and thumbnails via Stable Diffusion XL
- Data visualizations and charts from research
- Infographic layouts (timeline, comparison, stats, hierarchy)
- Brand-themed visual assets

### Brand Voice & Themes
- Custom brand voice training with RAG or LoRA fine-tuning
- Brand theme management (colors, fonts, logos)
- Consistent styling across all content formats
- PPT, video, and podcast theme support

### Content Management
- Visual content calendar with drag-and-drop scheduling
- Multi-format export (Markdown, DOCX, PPTX, HTML, PDF, JSON)
- Version history and rollback
- Content repurposing (blog → thread, video → article)

### Publishing & Analytics
- Direct publishing to WordPress, Medium, Ghost, Dev.to
- Performance tracking (views, clicks, shares, conversions)
- SEO analysis and optimization suggestions
- A/B testing for headlines

### Collaboration
- Multi-user workspaces with role-based access
- Comment system and approval workflows
- Activity logs per content piece
- Team collaboration features

## Quick Start

```bash
# 1. Copy environment file
cp .env.example .env

# 2. Start all services
docker compose up -d

# 3. Pull AI models
docker exec -it multi-agent-research-ollama-1 ollama pull llama3.1:70b
docker exec -it multi-agent-research-ollama-1 ollama pull mistral:7b

# 4. Open the app
open http://localhost:3000
```

## Services

| Service           | URL                          | Purpose                    |
|-------------------|------------------------------|----------------------------|
| Frontend          | http://localhost:3000        | Next.js web interface      |
| API               | http://localhost:8000        | FastAPI backend            |
| API Docs          | http://localhost:8000/docs   | Interactive API docs       |
| Ollama            | http://localhost:11434       | Local LLM inference        |
| PostgreSQL        | localhost:5432               | Database                   |
| Redis             | localhost:6379               | Cache & queue              |
| Grafana           | http://localhost:3001        | Metrics dashboard          |
| Prometheus        | http://localhost:9090        | Metrics collection         | 


## Architecture

### Tech Stack (100% Open Source)

**Backend:**
- FastAPI - High-performance Python API framework
- PostgreSQL - Relational database
- Redis - Caching and task queue
- Celery - Distributed task processing
- SQLAlchemy - ORM with async support
- Alembic - Database migrations

**AI/ML:**
- Ollama - Local LLM inference (Llama 3.1, Mistral, Qwen)
- Stable Diffusion XL - Image generation
- LangGraph - Multi-agent orchestration
- Unsloth + LoRA - Model fine-tuning
- ChromaDB - Vector database for RAG

**Frontend:**
- Next.js 14 - React framework with App Router
- TypeScript - Type-safe development
- Tailwind CSS - Utility-first styling
- Axios - HTTP client

**Infrastructure:**
- Docker Compose - Container orchestration
- Prometheus - Metrics collection
- Grafana - Monitoring dashboards
- Nginx - Reverse proxy (production)

### Agent Architecture

The system uses a multi-agent approach with specialized agents:

**Research Agents:**
- Planner - Breaks down research queries
- Search - Web search via DuckDuckGo/Tavily
- Scraper - Content extraction
- Analyst - Data analysis and synthesis
- Writer - Report generation
- Critic - Quality review

**Content Agents:**
- Blog Writer - SEO-optimized articles
- Social Media - Platform-specific posts
- Video Script - YouTube scripts with timestamps
- Newsletter - Email campaigns
- Presentation - Slide deck outlines
- Landing Page - Marketing copy
- Ad Copy - Google/Facebook/LinkedIn ads

**Media Agents:**
- Image Generator - Stable Diffusion integration
- Chart Generator - Data visualizations
- Infographic - Visual summaries
- Video Agent - Full video production packages
- Podcast Agent - Audio episode generation

**Optimization Agents:**
- SEO Agent - Keywords, meta descriptions, alt text
- Readability Agent - Flesch-Kincaid scoring
- Tone Adjuster - Brand voice adaptation
- Theme Agent - Brand theme generation

**Repurposing Agents:**
- Blog-to-Thread - Twitter thread conversion
- Research-to-Carousel - LinkedIn/Instagram carousels
- Video-to-Article - Transcript to blog
- Long-to-Short - Summaries and excerpts

## API Endpoints

### Research
- `POST /api/v1/research/start` - Start research task
- `GET /api/v1/research/{task_id}` - Get task status
- `POST /api/v1/research/{task_id}/cancel` - Cancel task
- `GET /api/v1/reports/{task_id}` - Get research report

### Content Generation
- `POST /api/v1/content` - Generate content from research
- `GET /api/v1/content` - List content pieces
- `GET /api/v1/content/{id}` - Get content piece
- `PUT /api/v1/content/{id}` - Update content
- `DELETE /api/v1/content/{id}` - Delete content
- `POST /api/v1/content/{id}/repurpose` - Repurpose to different format
- `POST /api/v1/content/{id}/schedule` - Schedule for publishing
- `POST /api/v1/content/{id}/publish` - Publish immediately
- `GET /api/v1/content/{id}/export` - Export (DOCX, PDF, HTML, JSON)

### Media Generation
- `POST /api/v1/media/generate-image` - Generate featured image
- `POST /api/v1/media/generate-chart` - Generate chart from data
- `POST /api/v1/media/generate-infographic` - Generate infographic layout
- `GET /api/v1/media/{content_id}` - List media assets

### Video & Podcast
- `POST /api/v1/video/generate` - Generate video production package
- `POST /api/v1/video/script` - Generate video script
- `GET /api/v1/video/assets/{content_id}` - List video assets
- `POST /api/v1/podcast/episode` - Generate podcast episode
- `POST /api/v1/podcast/script` - Generate podcast script
- `GET /api/v1/podcast/assets/{content_id}` - List audio assets

### Brand Management
- `GET /api/v1/themes` - List brand themes
- `POST /api/v1/themes` - Create theme
- `GET /api/v1/themes/{id}` - Get theme
- `PUT /api/v1/themes/{id}` - Update theme
- `DELETE /api/v1/themes/{id}` - Delete theme
- `POST /api/v1/themes/{id}/activate` - Set as active
- `POST /api/v1/themes/generate` - AI-generate theme

### Brand Voice
- `GET /api/v1/brand` - List brand voices
- `POST /api/v1/brand/upload-samples` - Upload voice samples
- `POST /api/v1/brand/{id}/fine-tune` - Trigger fine-tuning
- `GET /api/v1/brand/status` - Fine-tuning status
- `POST /api/v1/brand/{id}/activate` - Set as active

### Calendar & Scheduling
- `GET /api/v1/calendar` - Get content calendar
- `POST /api/v1/calendar/schedule` - Schedule content
- `POST /api/v1/calendar/bulk-schedule` - Bulk schedule
- `PUT /api/v1/calendar/{id}/reschedule` - Reschedule
- `DELETE /api/v1/calendar/{id}/unschedule` - Unschedule

### Templates
- `GET /api/v1/templates` - List templates
- `POST /api/v1/templates` - Create custom template
- `GET /api/v1/templates/{id}` - Get template

### SEO
- `POST /api/v1/seo/analyze` - Analyze content SEO
- `POST /api/v1/seo/analyze/{content_id}` - Analyze & save
- `POST /api/v1/seo/keywords` - Extract keywords
- `POST /api/v1/seo/alt-text` - Generate alt text
- `GET /api/v1/seo/{content_id}` - Get SEO analysis

### Publishing
- `POST /api/v1/publish/wordpress` - Publish to WordPress
- `POST /api/v1/publish/medium` - Publish to Medium
- `POST /api/v1/publish/ghost` - Publish to Ghost
- `POST /api/v1/publish/devto` - Publish to Dev.to

### Analytics
- `GET /api/v1/analytics/overview` - Analytics dashboard
- `GET /api/v1/analytics/content/{id}` - Content-specific analytics
- `POST /api/v1/analytics/content/{id}/event` - Record event

### Collaboration
- `GET /api/v1/collaboration/{content_id}/collaborators` - List collaborators
- `POST /api/v1/collaboration/{content_id}/collaborators` - Add collaborator
- `GET /api/v1/collaboration/{content_id}/comments` - List comments
- `POST /api/v1/collaboration/{content_id}/comments` - Add comment
- `POST /api/v1/collaboration/{content_id}/approve` - Approve/reject
- `GET /api/v1/collaboration/{content_id}/activity` - Activity log

## Configuration

### Environment Variables

Create a `.env` file in the backend directory:

```bash
# Database
DATABASE_URL=postgresql+asyncpg://postgres:postgres@postgres:5432/research_db

# Redis
REDIS_URL=redis://redis:6379/0

# Ollama
OLLAMA_BASE_URL=http://ollama:11434
CONTENT_LLM_MODEL=llama3.1:70b
FAST_LLM_MODEL=mistral:7b

# Search (optional)
TAVILY_API_KEY=your_key_here

# Publishing (optional)
WORDPRESS_URL=https://your-site.com
WORDPRESS_USERNAME=admin
WORDPRESS_PASSWORD=your_app_password
MEDIUM_TOKEN=your_medium_token
GHOST_URL=https://your-ghost-site.com
GHOST_ADMIN_API_KEY=your_ghost_key
DEVTO_API_KEY=your_devto_key

# Security
SECRET_KEY=your-secret-key-here
JWT_SECRET_KEY=your-jwt-secret-here
```

### Hardware Requirements

**Minimum (Sequential Processing):**
- 8GB VRAM GPU (RTX 3060, RTX 4060)
- 16GB RAM
- 50GB storage
- Models: Llama 3.1 8B + Mistral 7B

**Recommended (Parallel Processing):**
- 24GB VRAM GPU (RTX 3090, RTX 4090, A5000)
- 32GB RAM
- 100GB storage
- Models: Llama 3.1 70B + Mistral 7B + SDXL

**Optimal (Production):**
- 2x 24GB VRAM GPUs
- 64GB RAM
- 200GB SSD storage
- Models: Llama 3.1 70B + Qwen 2.5 72B + Flux.1

### Model Selection

**Content Generation:**
- Llama 3.1 70B - Best quality, slower
- Qwen 2.5 72B - Excellent multilingual
- Llama 3.1 8B - Fast, good quality

**Fast Tasks (social media, summaries):**
- Mistral 7B - Very fast, good quality
- Llama 3.1 8B - Balanced

**Image Generation:**
- Stable Diffusion XL - High quality, slower
- Flux.1 - Best quality, requires more VRAM

## Usage Examples

### 1. Research to Blog Post

```bash
# Start research
curl -X POST http://localhost:8000/api/v1/research/start \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query": "Latest trends in AI for 2025", "depth": "comprehensive"}'

# Generate blog from research
curl -X POST http://localhost:8000/api/v1/content \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "research_task_id": "task-uuid",
    "format": "blog",
    "tone": "professional",
    "target_length": 2000,
    "keywords": ["AI", "2025", "trends"]
  }'
```

### 2. Generate Social Media Thread

```bash
# Repurpose blog to Twitter thread
curl -X POST http://localhost:8000/api/v1/content/{content_id}/repurpose \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"target_format": "social_twitter"}'
```

### 3. Create Video Production Package

```bash
# Generate video with brand theme
curl -X POST http://localhost:8000/api/v1/video/generate \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "research_task_id": "task-uuid",
    "video_type": "explainer",
    "duration_min": 5,
    "tone": "engaging",
    "target_platform": "youtube",
    "theme_id": "theme-uuid"
  }'
```

### 4. Schedule Content Calendar

```bash
# Bulk schedule posts
curl -X POST http://localhost:8000/api/v1/calendar/bulk-schedule \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "content_ids": ["id1", "id2", "id3"],
    "start_date": "2025-04-01T09:00:00Z",
    "interval_hours": 24,
    "platform": "wordpress"
  }'
```

### 5. Train Brand Voice

```bash
# Upload brand samples
curl -X POST http://localhost:8000/api/v1/brand/upload-samples \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Tech Startup Voice",
    "tone": "friendly",
    "sample_texts": [
      "Sample blog post 1...",
      "Sample blog post 2...",
      "Sample blog post 3..."
    ]
  }'

# Trigger fine-tuning (optional)
curl -X POST http://localhost:8000/api/v1/brand/{brand_id}/fine-tune \
  -H "Authorization: Bearer $TOKEN"
```

## Development

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows

# Install dependencies
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Start dev server
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

### Run Tests

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

### Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

## Deployment

### Production Docker Compose

```yaml
version: '3.8'

services:
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/nginx/ssl
    depends_on:
      - frontend
      - backend

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile.prod
    environment:
      - NEXT_PUBLIC_API_URL=https://api.yourdomain.com

  backend:
    build: ./backend
    environment:
      - DATABASE_URL=postgresql+asyncpg://user:pass@postgres:5432/db
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - postgres
      - redis
      - ollama

  # ... other services
```

### Scaling

**Horizontal Scaling:**
- Run multiple backend instances behind load balancer
- Use Redis for shared cache and session storage
- Celery workers can scale independently

**GPU Scaling:**
- Run Ollama on separate GPU servers
- Use multiple Ollama instances for parallel inference
- Load balance LLM requests across instances

## Troubleshooting

### Ollama Connection Issues

```bash
# Check Ollama is running
docker ps | grep ollama

# Test Ollama API
curl http://localhost:11434/api/tags

# Pull model manually
docker exec -it multi-agent-research-ollama-1 ollama pull llama3.1:70b
```

### Database Issues

```bash
# Reset database
docker compose down -v
docker compose up -d postgres
cd backend && alembic upgrade head
```

### Memory Issues

```bash
# Reduce model size
# Use quantized models (Q4_K_M, Q5_K_M)
docker exec -it multi-agent-research-ollama-1 ollama pull llama3.1:8b-q4_K_M

# Limit concurrent tasks
# Edit docker-compose.yml:
# CELERY_WORKER_CONCURRENCY=2
```

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

MIT License - see LICENSE file for details

## Acknowledgments

- Ollama for local LLM inference
- LangGraph for agent orchestration
- Stability AI for Stable Diffusion
- Meta for Llama models
- Mistral AI for Mistral models
- All open-source contributors

## Support

- Documentation: [docs/](./docs/)
- Issues: [GitHub Issues](https://github.com/yourusername/multi-agent-research/issues)
- Discussions: [GitHub Discussions](https://github.com/yourusername/multi-agent-research/discussions)
