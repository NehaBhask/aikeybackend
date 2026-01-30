# AI Keyboard Backend - Deployment Guide

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- MongoDB (local or Atlas)
- OpenAI API key (for Whisper)
- OpenRouter API key (for LLM)

### Installation

1. **Clone Repository**

   ```bash
   cd backend
   ```

2. **Install Dependencies**

   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment**

   ```bash
   cp .env.example .env
   # Edit .env with your actual values
   ```

4. **Download NLTK Data**

   ```bash
   python -c "import nltk; nltk.download('punkt')"
   ```

5. **Run Server**

   ```bash
   python main.py
   ```

   Or with uvicorn:

   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8000
   ```

6. **Verify Health**
   ```bash
   python health_check.py
   ```

---

## 🐳 Docker Deployment

### Build and Run

```bash
# Build image
docker build -t aikey-backend .

# Run container
docker run -d \
  -p 8000:8000 \
  --env-file .env \
  -v $(pwd)/data:/app/data \
  --name aikey-backend \
  aikey-backend
```

### Docker Compose (Recommended)

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f backend

# Stop services
docker-compose down
```

**Services:**

- Backend API: http://localhost:8000
- MongoDB: localhost:27017
- Mongo Express: http://localhost:8081 (admin/admin123)

---

## 🔧 Configuration

### Required Environment Variables

```env
SECRET_KEY=<generate-with-openssl-rand-hex-32>
STM_ENCRYPTION_KEY=<generate-with-openssl-rand-hex-32>
MONGODB_URI=mongodb://localhost:27017/aikey
```

### API Keys

```env
OPENROUTER_API_KEY=<your-key>
OPENAI_API_KEY=<your-key>
```

### Optional Settings

```env
USE_CLOUD_LLM=true
ENABLE_VOICE_INPUT=true
ENABLE_ANALYTICS=true
LOG_LEVEL=INFO
```

---

## 📊 System Architecture

### Components

1. **Authentication** - JWT-based multi-device auth
2. **STM** - Encrypted short-term memory
3. **LLM** - Dual provider (OpenRouter + Ollama)
4. **N-gram** - Local trigram suggestion engine
5. **Intelligence** - Mood, clipboard, workflow detection
6. **Feedback** - Learning from user interactions
7. **Voice** - Whisper transcription
8. **Analytics** - Real-time metrics dashboard

### Database Collections

- `users` - User accounts
- `sessions` - Active sessions
- `feedback_events` - User feedback
- `analytics_metrics` - Request metrics
- `user_feedback_stats` - Aggregated stats

---

## 🧪 Testing

### Health Check

```bash
python health_check.py
```

### Individual Module Tests

```bash
# STM
python tests/test_stm.py

# LLM
python tests/test_llm.py

# N-gram
python tests/test_ngram.py

# Intelligence
python tests/test_intelligence.py

# Feedback
python tests/test_feedback.py

# Voice
python tests/test_voice.py

# Analytics
python tests/test_analytics.py
```

### API Documentation

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

---

## 📈 Production Deployment

### 1. Cloud Deployment (e.g., AWS, Azure, GCP)

**Using Docker:**

```bash
# Build for production
docker build -t aikey-backend:latest .

# Push to container registry
docker tag aikey-backend:latest <registry>/aikey-backend:latest
docker push <registry>/aikey-backend:latest

# Deploy to cloud
# Use your cloud provider's container service
```

### 2. MongoDB Atlas Setup

1. Create cluster at https://cloud.mongodb.com
2. Get connection string
3. Update `.env`:
   ```env
   MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/aikey
   ```

### 3. Environment Variables

Set in your deployment platform:

- All required keys from `.env.example`
- Set `ENVIRONMENT=production`
- Set `LOG_LEVEL=WARNING` (reduce noise)

### 4. Security Checklist

- ✅ Change default `SECRET_KEY` and `STM_ENCRYPTION_KEY`
- ✅ Use environment variables for all secrets
- ✅ Enable HTTPS in production
- ✅ Configure CORS properly
- ✅ Set up MongoDB authentication
- ✅ Use rate limiting (via reverse proxy)
- ✅ Regular backups

### 5. Scaling

**Horizontal Scaling:**

```bash
# Run multiple workers
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

**With Gunicorn:**

```bash
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

---

## 🔍 Monitoring

### Health Endpoints

- `/health` - Overall system health
- `/analytics/health` - Analytics service
- `/voice/health` - Voice service

### Metrics

Access analytics dashboard:

- `/analytics/overview` - System-wide metrics
- `/analytics/top-endpoints` - Popular endpoints
- `/analytics/hourly` - Traffic patterns

### Logs

```bash
# Docker logs
docker-compose logs -f backend

# File logs
tail -f logs/aikey.log
```

---

## 🐛 Troubleshooting

### MongoDB Connection Issues

```bash
# Check MongoDB is running
docker-compose ps mongo

# Test connection
python -c "from motor.motor_asyncio import AsyncIOMotorClient; print('OK')"
```

### NLTK Data Missing

```bash
python -c "import nltk; nltk.download('punkt')"
```

### Import Errors

```bash
pip install -r requirements.txt --upgrade
```

### Port Already in Use

```bash
# Find process on port 8000
lsof -i :8000  # macOS/Linux
netstat -ano | findstr :8000  # Windows

# Kill process or change port
PORT=8001 python main.py
```

---

## 📞 API Endpoints Summary

### Authentication

- `POST /auth/register` - Register user
- `POST /auth/login` - Login
- `GET /auth/me` - Get current user
- `POST /auth/logout` - Logout

### STM

- `POST /stm/update` - Update STM
- `GET /stm/get` - Get STM
- `POST /stm/clear` - Clear STM

### Suggestions

- `POST /suggestions/generate` - Generate suggestions
- `POST /ngram/suggest` - N-gram only
- `POST /ngram/hybrid` - N-gram + LLM

### Intelligence

- `POST /intelligence/analyze` - Full context analysis
- `GET /intelligence/mood` - Mood estimation
- `GET /intelligence/clipboard` - Clipboard ranking

### Feedback

- `POST /feedback/log` - Log feedback
- `GET /feedback/stats` - User statistics
- `POST /feedback/learn` - Trigger learning

### Voice

- `POST /voice/transcribe` - Transcribe audio
- `POST /voice/detect-language` - Detect language

### Analytics

- `GET /analytics/overview` - System overview
- `GET /analytics/top-endpoints` - Top endpoints
- `GET /analytics/user-activity` - User activity

---

## 🎉 Success!

Your AI Keyboard backend is now deployed and ready to serve intelligent suggestions!

For issues or questions, check:

- API docs: http://localhost:8000/docs
- Health check: `python health_check.py`
- Logs: `logs/aikey.log`
