# SLA Guard

Enterprise SLA Breach Prediction and Ticket Routing System.

SLA Guard uses machine learning to predict whether support tickets will breach their SLA and recommends optimal priority levels and team assignments based on workload balancing.

## Features

- **SLA Breach Prediction**: Logistic regression model predicts the probability of a ticket breaching its SLA
- **Escalation Prediction**: Separate model predicts whether a ticket will need escalation
- **Auto Routing**: Intelligent ticket routing based on category mapping and team workload
- **Priority Recommendation**: Automatic priority assignment (P1-P4) based on risk scores
- **Customer History**: Tracks customer ticket history to improve predictions
- **Real-time Dashboard**: Next.js frontend with filtering, analytics, and visualizations
- **Audit Logging**: Full audit trail of all predictions and decisions

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│                 │     │                 │     │                 │
│  Next.js        │────▶│  FastAPI        │────▶│  SQLite/        │
│  Frontend       │     │  Backend        │     │  PostgreSQL     │
│                 │     │                 │     │                 │
└─────────────────┘     └────────┬────────┘     └─────────────────┘
                                 │
                                 ▼
                        ┌─────────────────┐
                        │  ML Models      │
                        │  (scikit-learn) │
                        └─────────────────┘
```

## Tech Stack

- **Backend**: Python 3.11+, FastAPI, SQLAlchemy
- **ML**: scikit-learn (Logistic Regression with TF-IDF, calibration)
- **Database**: SQLite (dev), PostgreSQL (prod)
- **Frontend**: Next.js 14, TypeScript, Tailwind CSS, Recharts
- **Infrastructure**: Docker Compose, Python task runner (run.py)

## Quick Start

### Option 1: Docker Compose (Recommended)

```bash
# Clone and navigate to the project
cd sla-guard

# Start all services
python run.py up

# The services will be available at:
# - Frontend: http://localhost:3000
# - Backend API: http://localhost:8000
# - API Docs: http://localhost:8000/docs
```

### Option 2: Local Development

```bash
# Install dependencies
python run.py install

# Train the ML models (required before predictions work)
python run.py train

# In terminal 1 - Start backend
python run.py dev-backend

# In terminal 2 - Start frontend
python run.py dev-frontend
```

### Initialize with Sample Data

```bash
# Train models and seed database
python run.py init
python run.py seed
```

## API Endpoints

### Health & Metrics

```bash
# Health check
curl http://localhost:8000/api/v1/health

# Metrics (requires auth)
curl -H "X-API-Key: dev-api-key-change-in-production" \
     http://localhost:8000/api/v1/metrics
```

### Tickets

```bash
# List tickets
curl -H "X-API-Key: dev-api-key-change-in-production" \
     "http://localhost:8000/api/v1/tickets?page=1&page_size=20"

# Create ticket
curl -X POST \
     -H "X-API-Key: dev-api-key-change-in-production" \
     -H "Content-Type: application/json" \
     -d '{
       "customer_id": "CUST_00001",
       "category": "technical",
       "customer_tier": "gold",
       "text": "Cannot connect to API endpoint"
     }' \
     http://localhost:8000/api/v1/tickets

# Get ticket with history
curl -H "X-API-Key: dev-api-key-change-in-production" \
     http://localhost:8000/api/v1/tickets/1
```

### Predictions

```bash
# Make prediction
curl -X POST \
     -H "X-API-Key: dev-api-key-change-in-production" \
     -H "Content-Type: application/json" \
     -d '{
       "customer_id": "CUST_00001",
       "category": "security",
       "customer_tier": "platinum",
       "text": "Suspicious login attempt detected on account"
     }' \
     http://localhost:8000/api/v1/predict
```

Response:
```json
{
  "breach_probability": 0.7234,
  "escalation_probability": 0.8156,
  "recommended_priority": "P1",
  "recommended_team": "security",
  "top_drivers": [
    {
      "feature_name": "customer_tier_platinum",
      "coefficient": 0.4521,
      "contribution": "positive",
      "description": "Customer tier is 'platinum'"
    }
  ],
  "model_version": "v1"
}
```

### Training (Dev Only)

```bash
# Train models via API
curl -X POST \
     -H "X-API-Key: dev-api-key-change-in-production" \
     "http://localhost:8000/api/v1/train?n_samples=20000&version=v1"
```

### Analytics

```bash
# Category distribution
curl -H "X-API-Key: dev-api-key-change-in-production" \
     http://localhost:8000/api/v1/analytics/categories

# Breach risk distribution
curl -H "X-API-Key: dev-api-key-change-in-production" \
     http://localhost:8000/api/v1/analytics/breach-risk

# Overall stats
curl -H "X-API-Key: dev-api-key-change-in-production" \
     http://localhost:8000/api/v1/analytics/stats
```

## ML Model Details

### Features Used

| Feature | Type | Description |
|---------|------|-------------|
| text | Text | Ticket description (TF-IDF vectorized) |
| category | Categorical | Ticket category (one-hot encoded) |
| customer_tier | Categorical | Customer tier level (one-hot encoded) |
| time_open_minutes | Numeric | Time since ticket creation |
| ticket_count_30d | Numeric | Customer's tickets in last 30 days |
| last_breach_flag | Binary | Whether customer's last ticket breached |
| avg_resolution_time_minutes | Numeric | Customer's avg resolution time |

### Pipeline

1. **Text Processing**: TfidfVectorizer (max 500 features, 1-2 ngrams)
2. **Categorical Encoding**: OneHotEncoder
3. **Numeric Scaling**: StandardScaler
4. **Model**: LogisticRegression (class_weight="balanced")
5. **Calibration**: CalibratedClassifierCV (isotonic)

### Priority Rules

| Condition | Priority |
|-----------|----------|
| max(breach_prob, escalation_prob) >= 0.80 | P1 |
| max(breach_prob, escalation_prob) >= 0.60 | P2 |
| max(breach_prob, escalation_prob) >= 0.40 | P3 |
| Otherwise | P4 |

### Routing Logic

1. Primary team selected by category mapping
2. If primary team is at capacity, fall back to secondary team
3. If all teams at capacity, use primary team anyway

## Project Structure

```
sla-guard/
├── backend/
│   ├── app/
│   │   ├── api/           # FastAPI routes
│   │   ├── core/          # Config, auth, logging
│   │   ├── db/            # Database models
│   │   ├── ml/            # ML training and prediction
│   │   ├── schemas/       # Pydantic schemas
│   │   └── services/      # Business logic
│   ├── tests/             # Pytest tests
│   ├── models/            # Saved ML models
│   ├── train.py           # Training script
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/           # Next.js pages
│   │   ├── components/    # React components
│   │   ├── lib/           # API client
│   │   └── types/         # TypeScript types
│   └── package.json
├── docker-compose.yml
├── run.py              # Task runner (cross-platform)
├── Makefile            # Alternative for Linux/macOS
└── README.md
```

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| API_KEY | dev-api-key... | API authentication key |
| DEBUG | true | Enable debug mode |
| DATABASE_URL | sqlite:///./sla_guard.db | Database connection |
| MODEL_VERSION | v1 | ML model version to use |
| MODEL_PATH | models | Directory for saved models |

### Switching to PostgreSQL

Update `.env`:
```bash
DATABASE_URL=postgresql://user:password@localhost:5432/sla_guard
```

The SQLAlchemy models are database-agnostic and will work with PostgreSQL without code changes.

## Testing

```bash
# Run all tests
python run.py test

# Run with coverage
python run.py test-cov

# Run specific test file
cd backend && python -m pytest tests/test_routing.py -v
```

## Development

```bash
# Install pre-commit hooks
pip install pre-commit
pre-commit install

# Run linters
python run.py lint

# Format code (backend)
cd backend && ruff format app/

# Format code (frontend)
cd frontend && npx prettier --write src/
```

## Available Commands

Run commands using `python run.py <command>`:

| Command | Description |
|---------|-------------|
| `help` | Show available commands |
| `install` | Install all dependencies |
| `up` | Start Docker services |
| `down` | Stop Docker services |
| `build` | Build Docker images |
| `test` | Run backend tests |
| `test-cov` | Run tests with coverage |
| `train` | Train ML models (20k samples) |
| `train-large` | Train ML models (50k samples) |
| `lint` | Run linters |
| `clean` | Clean generated files |
| `dev-backend` | Run backend dev server |
| `dev-frontend` | Run frontend dev server |
| `init` | Initialize DB and train models |
| `seed` | Seed database with sample data |

## Security Considerations

- **API Key**: Change the default API key in production
- **CORS**: Configure allowed origins for production
- **Debug Mode**: Disable in production (hides /docs)
- **Secrets**: Never commit `.env` files with real credentials

## License

MIT
