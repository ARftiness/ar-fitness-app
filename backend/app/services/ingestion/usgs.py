"""
USGS Earthquake Hazards Program API client for the RECON platform.

Fetches recent earthquake events from the USGS FDSNWS event service
and normalizes them to the unified Event schema.
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from app.services.ingestion.normalizer import normalize_usgs_event

logger = logging.getLogger(__name__)

BASE_URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"

# Default lookback window
DEFAULT_LOOKBACK_DAYS = 7

# Minimum magnitude to fetch
DEFAULT_MIN_MAGNITUDE = 3.0

# HTTP request timeout (seconds)
REQUEST_TIMEOUT = 30.0


async def fetch_recent_earthquakes(
    since: datetime | None = None,
    min_magnitude: float = DEFAULT_MIN_MAGNITUDE,
) -> list[dict[str, Any]]:
    """
    Fetch recent earthquakes from the USGS API and return a list of
    normalized event dicts ready for insertion into the Event table.

    Parameters
    ----------
    since : datetime, optional
        Only fetch earthquakes after this date. Defaults to 7 days ago.
    min_magnitude : float
        Minimum earthquake magnitude. Defaults to 3.0.

    Returns
    -------
    list[dict]
        Normalized event dicts. Empty list on any API/network failure.
    """
    if since is None:
        since = datetime.now(timezone.utc) - timedelta(days=DEFAULT_LOOKBACK_DAYS)

    start_time = since.strftime("%Y-%m-%dT%H:%M:%S")

    params: dict[str, str] = {
        "format": "geojson",
        "starttime": start_time,
        "minmagnitude": str(min_magnitude),
        "orderby": "time",
    }

    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
            response = await client.get(BASE_URL, params=params)
            response.raise_for_status()
            data = response.json()
    except httpx.HTTPStatusError as exc:
        logger.warning(
            "USGS API returned HTTP %s: %s",
            exc.response.status_code,
            exc.response.text[:500],
        )
        return []
    except httpx.RequestError as exc:
        logger.warning("USGS API request failed: %s", exc)
        return []
    except Exception:
        logger.warning("Unexpected error fetching USGS earthquakes", exc_info=True)
        return []

    features: list[dict[str, Any]] = data.get("features", [])
    if not features:
        logger.info("USGS API returned 0 earthquake features")
        return []

    logger.info("USGS API returned %d raw earthquake features", len(features))

    normalized: list[dict[str, Any]] = []
    for feature in features:
        event = normalize_usgs_event(feature)
        if event:
            # Preserve the USGS event id for dedup
            usgs_id = feature.get("id") or feature.get("properties", {}).get("ids", "")
            if usgs_id:
                event.setdefault("raw_data", {})["_source_id"] = usgs_id
            normalized.append(event)

    logger.info(
        "Normalized %d USGS events from %d raw features",
        len(normalized),
        len(features),
    )
    return normalized
