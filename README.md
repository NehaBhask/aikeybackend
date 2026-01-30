# AI Keyboard Backend

🚀 **Production-ready AI-powered keyboard suggestion engine**

## Features

✅ **Multi-Device Authentication** - JWT-based session management  
✅ **Encrypted STM** - AES-256-GCM short-term memory  
✅ **Dual Suggestion Engine** - Fast N-gram + Powerful LLM  
✅ **Context Intelligence** - Mood, clipboard, workflow detection  
✅ **Self-Learning** - Improves from user feedback  
✅ **Voice Input** - Whisper transcription  
✅ **Real-Time Analytics** - Performance monitoring dashboard

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your API keys

# Run server
python main.py
```

**API Documentation:** http://localhost:8000/docs

## Docker Deployment

```bash
# Start all services
docker-compose up -d

# Check health
python health_check.py
```

## Architecture

```
Backend API (FastAPI)
├── Auth & Sessions (JWT)
├── STM Management (Encrypted)
├── LLM Integration (OpenRouter + Ollama)
├── N-gram Engine (<10ms)
├── Intelligence Modules
├── Feedback & Learning
├── Voice Input (Whisper)
└── Analytics Dashboard
```

## API Endpoints

- **Auth:** `/auth/*` - Register, login, sessions
- **STM:** `/stm/*` - Memory management
- **Suggestions:** `/suggestions/*`, `/ngram/*` - Generate suggestions
- **Intelligence:** `/intelligence/*` - Context analysis
- **Feedback:** `/feedback/*` - Learning system
- **Voice:** `/voice/*` - Audio transcription
- **Analytics:** `/analytics/*` - Metrics dashboard

## Tech Stack

- **Framework:** FastAPI + Uvicorn
- **Database:** MongoDB (Motor async driver)
- **Auth:** JWT + bcrypt
- **Encryption:** AES-256-GCM
- **NLP:** NLTK (N-gram)
- **LLM:** OpenRouter (Gemini Flash 1.5) + Ollama (Phi-3 Mini)
- **Voice:** OpenAI Whisper
- **Monitoring:** Custom analytics

## Configuration

See `.env.example` for all configuration options.

**Required:**

- `SECRET_KEY`
- `STM_ENCRYPTION_KEY`
- `MONGODB_URI`

**Optional:**

- `OPENROUTER_API_KEY` (for LLM)
- `OPENAI_API_KEY` (for voice)

## Testing

```bash
# Health check
python health_check.py

# Individual modules
python tests/test_*.py
```

## Production Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for complete deployment guide.

## Performance

- **N-gram latency:** <10ms (typical: 3-5ms)
- **LLM latency:** ~1-2s (with caching)
- **Hybrid mode:** Returns N-gram immediately, LLM when ready
- **Analytics overhead:** <1ms per request

## Security

- ✅ JWT authentication
- ✅ AES-256-GCM encryption for STM
- ✅ bcrypt password hashing
- ✅ Environment-based secrets
- ✅ Rate limiting (via middleware)
- ✅ CORS configuration

## License

MIT

## Support

For issues or questions:

- Check API docs: `/docs`
- Run health check: `python health_check.py`
- View logs: `logs/aikey.log`

---

**Total Lines:** ~9,300 production code across 90+ files  
**Status:** ✅ Production Ready
