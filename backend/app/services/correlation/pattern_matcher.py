"""
Pattern Matcher: finds historical analogs for incoming disaster events
by querying the historical_correlations table and scoring similarity
across event type, geography, severity, and seasonality.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.correlations import HistoricalCorrelation

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Related-type mapping (bidirectional).  If two types appear together in a
# tuple the similarity is 0.5 instead of the full 1.0 for an exact match.
# ---------------------------------------------------------------------------
_RELATED_TYPE_PAIRS: list[tuple[str, str]] = [
    ("hurricane", "flood"),
    ("winter_storm", "flood"),
    ("wildfire", "earthquake"),
]

_RELATED_TYPES: dict[str, set[str]] = {}
for _a, _b in _RELATED_TYPE_PAIRS:
    _RELATED_TYPES.setdefault(_a, set()).add(_b)
    _RELATED_TYPES.setdefault(_b, set()).add(_a)

# Minimum similarity threshold to include an analog in the results.
_MIN_SIMILARITY: float = 0.65


def _type_match_score(event_type: str, correlation_type: str) -> float:
    """Return 1.0 for exact type match, 0.5 for related type, 0.0 otherwise."""
    if event_type == correlation_type:
        return 1.0
    if correlation_type in _RELATED_TYPES.get(event_type, set()):
        return 0.5
    return 0.0


def _geo_proximity_score(
    event_state: str | None,
    event_fema_region: int | None,
    corr_state: str | None,
    corr_fema_region: int | None,
) -> float:
    """Return 1.0 for same state, 0.7 for same FEMA region, 0.0 otherwise."""
    if event_state and corr_state and event_state == corr_state:
        return 1.0
    if (
        event_fema_region is not None
        and corr_fema_region is not None
        and event_fema_region == corr_fema_region
    ):
        return 0.7
    return 0.0


def _severity_range_score(
    event_severity: float,
    sev_min: float | None,
    sev_max: float | None,
) -> float:
    """
    Score based on how close the event severity is to the correlation's
    severity band.  Within 1.0 of either bound => 1.0; within 2.0 => 0.5.
    """
    if sev_min is None or sev_max is None:
        return 0.0

    if sev_min <= event_severity <= sev_max:
        return 1.0

    # Distance from the nearest edge of the range
    distance = min(abs(event_severity - sev_min), abs(event_severity - sev_max))
    if distance <= 1.0:
        return 1.0
    if distance <= 2.0:
        return 0.5
    return 0.0


def _seasonal_match_score(
    event_quarter: int | None,
    corr_quarter: int | None,
) -> float:
    """
    Return 1.0 for the same calendar quarter, 0.7 for an adjacent quarter,
    0.0 otherwise.  Quarters wrap around (Q1 is adjacent to Q4).
    """
    if event_quarter is None or corr_quarter is None:
        return 0.0
    if event_quarter == corr_quarter:
        return 1.0
    # Circular distance between quarters (1-4)
    diff = abs(event_quarter - corr_quarter)
    if diff == 3:
        diff = 1  # wrap-around: Q1 <-> Q4
    if diff == 1:
        return 0.7
    return 0.0


def calculate_similarity(
    event_type: str,
    event_severity: float,
    event_state: str | None,
    event_fema_region: int | None,
    event_quarter: int | None,
    analog_type: str,
    analog_severity_min: float | None,
    analog_severity_max: float | None,
    analog_state: str | None,
    analog_fema_region: int | None,
    analog_quarter: int | None,
) -> float:
    """
    Calculate a composite similarity score between an event and a historical
    analog.  Useful for testing and direct invocation outside the DB path.
    """
    type_score = _type_match_score(event_type, analog_type)
    geo_score = _geo_proximity_score(event_state, event_fema_region, analog_state, analog_fema_region)
    sev_score = _severity_range_score(event_severity, analog_severity_min, analog_severity_max)
    season_score = _seasonal_match_score(event_quarter, analog_quarter)

    return (
        type_score * 0.40
        + geo_score * 0.30
        + sev_score * 0.20
        + season_score * 0.10
    )


def _event_quarter(event: dict[str, Any]) -> int | None:
    """Derive the calendar quarter from the event's declared_at field."""
    declared_at = event.get("declared_at")
    if declared_at is None:
        return None
    if isinstance(declared_at, str):
        try:
            declared_at = datetime.fromisoformat(declared_at)
        except (ValueError, TypeError):
            return None
    if isinstance(declared_at, datetime):
        return (declared_at.month - 1) // 3 + 1
    return None


def _correlation_to_dict(corr: HistoricalCorrelation) -> dict[str, Any]:
    """Serialise a HistoricalCorrelation ORM instance to a plain dict."""
    return {
        "id": str(corr.id),
        "event_type": corr.event_type,
        "event_severity_min": corr.event_severity_min,
        "event_severity_max": corr.event_severity_max,
        "state": corr.state,
        "fema_region": corr.fema_region,
        "naics_code": corr.naics_code,
        "service_category": corr.service_category,
        "avg_days_to_solicitation": corr.avg_days_to_solicitation,
        "median_contract_value": float(corr.median_contract_value)
        if corr.median_contract_value is not None
        else None,
        "contract_count": corr.contract_count,
        "quarter": corr.quarter,
    }


async def find_historical_analogs(
    event: dict[str, Any],
    db: AsyncSession,
) -> list[dict[str, Any]]:
    """
    Query the historical_correlations table and return all analogs whose
    computed similarity to *event* is >= 0.65.

    Parameters
    ----------
    event:
        Dict representation of an Event row.  Expected keys:
        event_type, state, fema_region, severity, declared_at.
    db:
        An active SQLAlchemy async session.

    Returns
    -------
    A list of dicts, each containing the correlation data plus a
    ``similarity_score`` key, sorted descending by similarity.
    """
    event_type: str = event.get("event_type", "")
    event_state: str | None = event.get("state")
    event_fema_region: int | None = event.get("fema_region")
    event_severity: float = float(event.get("severity", 0))
    quarter = _event_quarter(event)

    # ----- build a pre-filter to narrow the candidate set ----------------
    # Include rows whose event_type matches exactly OR is a related type.
    candidate_types: set[str] = {event_type}
    candidate_types.update(_RELATED_TYPES.get(event_type, set()))

    stmt = select(HistoricalCorrelation).where(
        HistoricalCorrelation.event_type.in_(candidate_types)
    )

    result = await db.execute(stmt)
    correlations: list[HistoricalCorrelation] = list(result.scalars().all())

    analogs: list[dict[str, Any]] = []
    for corr in correlations:
        type_score = _type_match_score(event_type, corr.event_type)
        geo_score = _geo_proximity_score(
            event_state, event_fema_region, corr.state, corr.fema_region
        )
        sev_score = _severity_range_score(
            event_severity, corr.event_severity_min, corr.event_severity_max
        )
        season_score = _seasonal_match_score(quarter, corr.quarter)

        similarity = (
            type_score * 0.40
            + geo_score * 0.30
            + sev_score * 0.20
            + season_score * 0.10
        )

        if similarity >= _MIN_SIMILARITY:
            analog = _correlation_to_dict(corr)
            analog["similarity_score"] = round(similarity, 4)
            analogs.append(analog)

    # Sort best matches first.
    analogs.sort(key=lambda a: a["similarity_score"], reverse=True)

    logger.info(
        "Found %d historical analogs (of %d candidates) for event_type=%s",
        len(analogs),
        len(correlations),
        event_type,
    )
    return analogs
