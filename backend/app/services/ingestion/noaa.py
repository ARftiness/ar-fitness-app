"""
NOAA / National Weather Service Alerts API client for the RECON platform.

Fetches active weather alerts from the NWS public API and normalizes them
to the unified Event schema.
"""

import logging
from typing import Any

import httpx

from app.services.ingestion.normalizer import normalize_noaa_event

logger = logging.getLogger(__name__)

BASE_URL = "https://api.weather.gov/alerts/active"

# NWS API requires a descriptive User-Agent header
HEADERS: dict[str, str] = {
    "User-Agent": "RECON/1.0 (recon@example.com)",
    "Accept": "application/geo+json",
}

# HTTP request timeout (seconds)
REQUEST_TIMEOUT = 30.0

# Only ingest alerts whose event type we recognise
_RELEVANT_EVENTS: set[str] = {
    "Hurricane",
    "Typhoon",
    "Hurricane Warning",
    "Hurricane Watch",
    "Tropical Storm Warning",
    "Tropical Storm Watch",
    "Winter Storm",
    "Winter Storm Warning",
    "Winter Storm Watch",
    "Blizzard",
    "Blizzard Warning",
    "Ice Storm",
    "Ice Storm Warning",
    "Winter Weather Advisory",
    "Tornado",
    "Tornado Warning",
    "Tornado Watch",
    "Flash Flood",
    "Flash Flood Warning",
    "Flash Flood Watch",
    "Flood",
    "Flood Warning",
    "Flood Watch",
    "Flood Advisory",
    "River Flood Warning",
    "Coastal Flood Warning",
    "Coastal Flood Watch",
    "Fire Weather",
    "Fire Weather Watch",
    "Red Flag Warning",
}


async def fetch_active_alerts(
    status: str = "actual",
    severity: str | None = None,
) -> list[dict[str, Any]]:
    """
    Fetch currently active NWS weather alerts and return a list of
    normalized event dicts ready for insertion into the Event table.

    Parameters
    ----------
    status : str
        Alert status filter passed to the API. Defaults to "actual".
    severity : str, optional
        If provided, request only alerts at this severity level
        (Extreme, Severe, Moderate, Minor).

    Returns
    -------
    list[dict]
        Normalized event dicts. Empty list on any API/network failure.
    """
    params: dict[str, str] = {"status": status}
    if severity:
        params["severity"] = severity

    try:
        async with httpx.AsyncClient(
            timeout=REQUEST_TIMEOUT, headers=HEADERS
        ) as client:
            response = await client.get(BASE_URL, params=params)
            response.raise_for_status()
            data = response.json()
    except httpx.HTTPStatusError as exc:
        logger.warning(
            "NOAA API returned HTTP %s: %s",
            exc.response.status_code,
            exc.response.text[:500],
        )
        return []
    except httpx.RequestError as exc:
        logger.warning("NOAA API request failed: %s", exc)
        return []
    except Exception:
        logger.warning("Unexpected error fetching NOAA alerts", exc_info=True)
        return []

    features: list[dict[str, Any]] = data.get("features", [])
    if not features:
        logger.info("NOAA API returned 0 active alerts")
        return []

    logger.info("NOAA API returned %d raw alert features", len(features))

    # Filter to relevant event types and normalize
    normalized: list[dict[str, Any]] = []
    for feature in features:
        event_name = feature.get("properties", {}).get("event", "")
        if event_name not in _RELEVANT_EVENTS:
            continue

        event = normalize_noaa_event(feature)
        if event:
            # Use the NWS alert id as a dedup key stored in raw_data
            nws_id = feature.get("properties", {}).get("id") or feature.get("id")
            if nws_id:
                event.setdefault("raw_data", {})["_source_id"] = nws_id
            normalized.append(event)

    logger.info(
        "Normalized %d NOAA events from %d raw features",
        len(normalized),
        len(features),
    )
    return normalized
