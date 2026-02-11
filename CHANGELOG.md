# RECON Changelog

## [0.1.0] - 2026-02-11

### Phase 1: Foundation
- Docker Compose setup with PostgreSQL 16 + PostGIS, Redis 7, FastAPI backend, React+Vite frontend
- Database schema: events, contracts, predictions, historical_correlations, mobilization_index, alert_rules
- PostGIS spatial indexes on event geometries
- `.env.example` with all configuration variables
- Health check (`/health`) and readiness (`/ready`) endpoints with DB and Redis checks
- React 18 + Vite + Tailwind CSS application shell with dark navy/charcoal theme

### Phase 2: Data Ingestion
- FEMA Disaster Declarations API client (v2 endpoint, polling every 5 min)
- NOAA/NWS Weather Alerts API client (active alerts endpoint, polling every 5 min)
- USGS Earthquake API client (FDSNWS, M3.0+ events, polling every 5 min)
- SAM.gov Opportunities API client (with realistic mock data fallback when no API key)
- Event normalizer converting all sources to unified event schema
- State-to-FEMA-Region mapping for all 50 states + territories
- Celery + Redis task scheduling with configurable poll intervals
- Celery Beat for periodic task execution
- Event deduplication logic (source ID matching + fuzzy title/time matching)

### Phase 3: Correlation Engine
- Pattern Matcher with weighted similarity scoring algorithm:
  - Type match (40%): exact=1.0, related=0.5
  - Geographic proximity (30%): same state=1.0, same FEMA region=0.7
  - Severity range (20%): within 1.0=1.0, within 2.0=0.5
  - Seasonal match (10%): same quarter=1.0, adjacent=0.7
  - Threshold: similarity >= 0.65
- Procurement Predictor pipeline generating predictions from historical analogs
- Mobilization Index calculator (composite 0-10 score from 4 weighted inputs)
- Seeded 32 historical correlations across all disaster types
- 15 passing tests covering scoring algorithms and API normalization

### Phase 4: Dashboard
- Main dashboard with Leaflet map showing color-coded disaster events
- Mobilization Index gauge (SVG semi-circular meter with color ranges)
- Event feed with type/severity badges and filter chips
- Event detail page with per-event predictions and map
- Contract feed with NAICS code filters, search, and deadline countdowns
- Mobilization Index page with historical trend chart (Recharts)
- Score range reference table
- Mobile-responsive layout with collapsible sidebar navigation

### Phase 5: Polish
- Dark theme: navy-900 background, #CC0000 red accent throughout
- Loading skeleton states on all pages
- Error handling with user-friendly messages
- Demo seed data: 10 events, 8 contracts, 12 predictions
- CartoDB dark map tiles for consistent dark theme
- Complete REST API: events, contracts, predictions, intelligence, alerts
- Full-text contract search endpoint
- Competitor tracking endpoint
- Aggregated dashboard endpoint

### Data
- 32 seeded historical correlations across 6 disaster types
- 10 demo events (hurricanes, winter storms, earthquakes, wildfires, floods, tornadoes)
- 8 demo contracts from FEMA, USACE, USFS
- 12 demo procurement predictions with confidence scores
- Initial Mobilization Index snapshot at ELEVATED (3.2)
