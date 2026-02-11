# RECON - Disaster Response Procurement Intelligence

> "Know what contracts are coming before they post."

RECON correlates real-time disaster events (FEMA declarations, NOAA alerts, wildfires, hurricanes, earthquakes) with government procurement opportunities. It tells emergency response contractors what contracts are coming before they post, based on historical patterns.

## Quick Start

```bash
# 1. Clone and configure
cp .env.example .env
# Edit .env with your API keys (optional - mock data works without them)

# 2. Launch everything
docker-compose up --build

# 3. Open the dashboard
# Frontend: http://localhost:5173
# API docs: http://localhost:8000/docs
# Health:   http://localhost:8000/health
```

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│              DATA INGESTION LAYER                        │
│  FEMA API │ NOAA API │ USGS │ SAM.gov │ USASpending     │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│              EVENT PROCESSOR                             │
│  Normalize │ Deduplicate │ Geocode │ Classify │ Score   │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│           CORRELATION ENGINE (CORE)                      │
│  Pattern Matcher │ Procurement Predictor │ Mob. Index    │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│            DASHBOARD + ALERT SYSTEM                      │
│  Event Map │ Contract Feed │ Predictions │ Mob. Index    │
└─────────────────────────────────────────────────────────┘
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18 + Vite + Tailwind CSS |
| Backend API | Python FastAPI (async) |
| Database | PostgreSQL 16 + PostGIS |
| Cache / Queue | Redis 7 |
| Task Scheduling | Celery + Redis |
| Maps | Leaflet with CartoDB dark tiles |
| Deployment | Docker Compose |

## Dashboard Pages

- **Main Dashboard** - Interactive map, Mobilization Index gauge, event feed, predictions
- **Event Detail** - Per-event info, historical analogs, predicted procurements
- **Contract Feed** - SAM.gov opportunities with NAICS filters and search
- **Mobilization Index** - Score breakdown, historical trends, component analysis

## API Endpoints

```
GET  /api/v1/events                    # Active events (filterable)
GET  /api/v1/events/{id}               # Event detail
GET  /api/v1/events/{id}/predictions   # Predictions for event
GET  /api/v1/contracts                 # Contract opportunities
GET  /api/v1/contracts/search?q=       # Full-text search
GET  /api/v1/predictions               # All active predictions
GET  /api/v1/mobilization-index        # Current index + history
GET  /api/v1/competitors               # Competitor tracking
GET  /api/v1/dashboard                 # Aggregated dashboard data
GET  /api/v1/alerts                    # Alert rules
POST /api/v1/alerts                    # Create alert rule
GET  /health                           # Health check
GET  /ready                            # Readiness check
```

## Correlation Engine

The Pattern Matcher scores incoming events against historical data:

```
similarity = (
    type_match     * 0.40 +   # Same type=1.0, related=0.5
    geo_proximity  * 0.30 +   # Same state=1.0, same region=0.7
    severity_range * 0.20 +   # Within 1.0=1.0, within 2.0=0.5
    seasonal_match * 0.10     # Same quarter=1.0, adjacent=0.7
)
```

Events with similarity >= 0.65 trigger procurement predictions.

## Mobilization Index

Composite 0-10 score updated every 6 hours:

| Score | Label | Meaning |
|-------|-------|---------|
| 0-2 | MINIMAL | Routine operations |
| 3-4 | ELEVATED | Regional activity increasing |
| 5-6 | HIGH | Multiple active events |
| 7-8 | SEVERE | Major mobilization underway |
| 9-10 | CRITICAL | National-scale emergency |

## Running Tests

```bash
cd backend
pip install -r requirements.txt
pytest tests/ -v
```

## Environment Variables

See `.env.example` for all configuration options. Key variables:

- `SAM_GOV_API_KEY` - SAM.gov API key (optional, mock data used without it)
- `MAPBOX_TOKEN` - Mapbox token (optional, Leaflet used without it)
- `DATABASE_URL` - PostgreSQL connection string
- `REDIS_URL` - Redis connection string
- `CELERY_BROKER_URL` - Celery broker URL

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── api/           # FastAPI route handlers
│   │   ├── models/        # SQLAlchemy ORM models
│   │   ├── services/
│   │   │   ├── ingestion/ # API clients (FEMA, NOAA, USGS, SAM.gov)
│   │   │   └── correlation/ # Pattern matcher, predictor, mobilization
│   │   └── tasks/         # Celery tasks
│   └── tests/             # pytest test suite
├── frontend/
│   └── src/
│       ├── components/    # Reusable UI components
│       └── pages/         # Page-level components
├── db/
│   └── init.sql          # Schema + seed data
├── docker-compose.yml
├── CHANGELOG.md
└── BLOCKERS.md
```
