# RECON Blockers

## Active Blockers

### 1. SAM.gov API Key Required
- **Status**: Working around with mock data
- **Details**: The SAM.gov Opportunities API requires an API key for production use. Without a key, the system falls back to realistic mock contract data. To get a key, register at https://sam.gov/content/entity-registration
- **Impact**: Low - mock data provides a convincing demo. Real data flows when key is provided via `SAM_GOV_API_KEY` in `.env`

### 2. Mapbox Token Optional
- **Status**: Using Leaflet with CartoDB tiles instead
- **Details**: Mapbox GL JS was the preferred map library but requires a token. Using Leaflet with CartoDB dark tiles as the alternative, which works well with the dark theme and requires no API key.
- **Impact**: None - Leaflet integration is complete and functional

### 3. USASpending Historical Data Not Yet Integrated
- **Status**: Using seeded historical correlations instead
- **Details**: The USASpending API (api.usaspending.gov/v2) would provide real historical contract award data for building the correlation engine's training data. Currently using manually curated seed data based on realistic patterns.
- **Impact**: Medium - the correlation engine works but predictions would improve with real historical data. The API client and Celery task are stubbed and ready for implementation.

### 4. No Real-Time WebSocket Updates
- **Status**: Deferred (nice-to-have)
- **Details**: The dashboard currently refreshes data via polling (60-second intervals on the frontend). WebSocket support for real-time push updates is architecturally planned but not implemented.
- **Impact**: Low - polling provides adequate update frequency for the use case

### 5. Geocoding for FEMA Events
- **Status**: Partial
- **Details**: FEMA disaster declarations don't include lat/lon coordinates directly. Events from FEMA currently show on the map only if geocoded through a separate service. NOAA and USGS events include coordinates natively.
- **Impact**: Medium - some FEMA events may not appear on the map. Could be resolved by integrating a geocoding service (Census Bureau, Nominatim) to convert state/county to coordinates.

## Resolved

_None yet_
