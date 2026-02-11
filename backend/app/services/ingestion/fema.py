"""
FEMA Disaster Declarations API client for the RECON platform.

Fetches recent disaster declarations from the FEMA Open Data API and
normalizes them to the unified Event schema.
"""

import logging
from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from app.services.ingestion.normalizer import normalize_fema_event

logger = logging.getLogger(__name__)

BASE_URL = "https://www.fema.gov/api/open/v2/DisasterDeclarations"

# Default lookback window for first fetch
DEFAULT_LOOKBACK_DAYS = 30

# HTTP request timeout (seconds)
REQUEST_TIMEOUT = 30.0


async def fetch_recent_declarations(
    since: datetime | None = None,
    top: int = 100,
) -> list[dict[str, Any]]:
    """
    Fetch recent FEMA disaster declarations and return a list of
    normalized event dicts ready for insertion into the Event table.

    Parameters
    ----------
    since : datetime, optional
        Only fetch declarations after this date. Defaults to 30 days ago.
    top : int
        Maximum number of records to return from the API (max 1000).

    Returns
    -------
    list[dict]
        Normalized event dicts. Empty list on any API/network failure.
    """
    if since is None:
        since = datetime.now(timezone.utc) - timedelta(days=DEFAULT_LOOKBACK_DAYS)

    # Format date for OData $filter
    filter_date = since.strftime("%Y-%m-%dT%H:%M:%S.000Z")

    params: dict[str, str] = {
        "$filter": f"declarationDate gt '{filter_date}'",
        "$orderby": "declarationDate desc",
        "$top": str(min(top, 1000)),
    }

    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
            response = await client.get(BASE_URL, params=params)
            response.raise_for_status()
            data = response.json()
    except httpx.HTTPStatusError as exc:
        logger.warning(
            "FEMA API returned HTTP %s: %s",
            exc.response.status_code,
            exc.response.text[:500],
        )
        return []
    except httpx.RequestError as exc:
        logger.warning("FEMA API request failed: %s", exc)
        return []
    except Exception:
        logger.warning("Unexpected error fetching FEMA declarations", exc_info=True)
        return []

    records: list[dict[str, Any]] = data.get("DisasterDeclarations", [])
    if not records:
        logger.info("FEMA API returned 0 declarations")
        return []

    logger.info("FEMA API returned %d raw declarations", len(records))

    # Count designated areas per disaster number so we can estimate severity.
    disaster_area_counts: Counter[str] = Counter()
    for rec in records:
        disaster_num = rec.get("disasterNumber")
        if disaster_num is not None:
            disaster_area_counts[str(disaster_num)] += 1

    # Normalize each record
    normalized: list[dict[str, Any]] = []
    for rec in records:
        disaster_num = str(rec.get("disasterNumber", ""))
        rec["_area_count"] = disaster_area_counts.get(disaster_num, 1)

        event = normalize_fema_event(rec)
        if event:
            normalized.append(event)

    logger.info(
        "Normalized %d FEMA events from %d raw records",
        len(normalized),
        len(records),
    )
    return normalized
