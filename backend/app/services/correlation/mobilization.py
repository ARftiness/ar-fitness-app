"""
Mobilization Index Calculator: produces a composite readiness score that
summarises the current national disaster landscape for procurement teams.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.events import Event
from app.models.mobilization import MobilizationIndex

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Label thresholds (inclusive lower bound).
# ---------------------------------------------------------------------------
_LABELS: list[tuple[float, str]] = [
    (9.0, "CRITICAL"),
    (7.0, "SEVERE"),
    (5.0, "HIGH"),
    (3.0, "ELEVATED"),
    (0.0, "MINIMAL"),
]


def _score_to_label(score: float) -> str:
    """Map a 0-10 composite score to a human-readable label."""
    for threshold, label in _LABELS:
        if score >= threshold:
            return label
    return "MINIMAL"


# Alias for backwards compatibility / tests
_get_label = _score_to_label


def _clamp(value: float, low: float = 0.0, high: float = 10.0) -> float:
    """Clamp *value* into the [low, high] range."""
    return max(low, min(value, high))


async def calculate_mobilization_index(
    db: AsyncSession,
) -> dict[str, Any]:
    """
    Calculate the current mobilization index from all active disaster events.

    The index is a weighted composite of four sub-scores (each scaled 0-10):

    * **active_event_count** -- ``count / 5``, capped at 10
    * **cumulative_severity** -- ``sum(severity) / 30``, capped at 10
    * **geographic_spread** -- ``unique_fema_regions / 10``
    * **declaration_velocity** -- ``declarations_last_7_days / 5``, capped at 10

    Final score = event_count * 0.30 + severity * 0.30
                  + spread * 0.20 + velocity * 0.20

    A snapshot is persisted to the ``mobilization_index`` table.

    Returns
    -------
    Dict with ``score``, ``label``, and full ``breakdown``.
    """

    now = datetime.now(timezone.utc)
    seven_days_ago = now - timedelta(days=7)

    # ------------------------------------------------------------------
    # 1. Aggregate stats from active events
    # ------------------------------------------------------------------
    active_filter = Event.status == "active"

    # active count + cumulative severity
    agg_stmt = select(
        func.count(Event.id).label("active_count"),
        func.coalesce(func.sum(Event.severity), 0.0).label("total_severity"),
    ).where(active_filter)

    agg_result = await db.execute(agg_stmt)
    agg_row = agg_result.one()
    active_count: int = int(agg_row.active_count)
    total_severity: float = float(agg_row.total_severity)

    # unique FEMA regions among active events
    region_stmt = select(
        func.count(func.distinct(Event.fema_region)).label("region_count")
    ).where(active_filter)
    region_result = await db.execute(region_stmt)
    region_count: int = int(region_result.scalar_one())

    # declarations in the last 7 days (regardless of current status)
    velocity_stmt = select(
        func.count(Event.id).label("recent_count")
    ).where(Event.declared_at >= seven_days_ago)
    velocity_result = await db.execute(velocity_stmt)
    recent_count: int = int(velocity_result.scalar_one())

    # ------------------------------------------------------------------
    # 2. Compute sub-scores (each on a 0-10 scale)
    # ------------------------------------------------------------------
    event_count_score = _clamp(active_count / 5.0)
    severity_score = _clamp(total_severity / 30.0)
    spread_score = _clamp(region_count / 10.0)
    velocity_score = _clamp(recent_count / 5.0)

    # ------------------------------------------------------------------
    # 3. Weighted composite
    # ------------------------------------------------------------------
    composite = (
        event_count_score * 0.30
        + severity_score * 0.30
        + spread_score * 0.20
        + velocity_score * 0.20
    )
    composite = round(_clamp(composite), 2)
    label = _score_to_label(composite)

    # ------------------------------------------------------------------
    # 4. Persist snapshot
    # ------------------------------------------------------------------
    breakdown = {
        "active_event_count": round(event_count_score, 4),
        "cumulative_severity": round(severity_score, 4),
        "geographic_spread": round(spread_score, 4),
        "declaration_velocity": round(velocity_score, 4),
    }

    snapshot = MobilizationIndex(
        score=composite,
        label=label,
        active_events=active_count,
        cumulative_severity=total_severity,
        geographic_spread=float(region_count),
        computed_at=now,
        inputs=breakdown,
    )
    db.add(snapshot)
    await db.flush()
    await db.commit()

    logger.info(
        "Mobilization index computed: score=%.2f label=%s (events=%d, "
        "severity=%.1f, regions=%d, recent=%d)",
        composite,
        label,
        active_count,
        total_severity,
        region_count,
        recent_count,
    )

    return {
        "score": composite,
        "label": label,
        "active_events": active_count,
        "cumulative_severity": total_severity,
        "geographic_spread": region_count,
        "declaration_velocity": recent_count,
        "computed_at": now.isoformat(),
        "breakdown": breakdown,
    }
