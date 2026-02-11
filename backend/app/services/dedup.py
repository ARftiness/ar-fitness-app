"""
Event deduplication logic for the RECON platform.

Prevents the same real-world disaster event from being inserted into the
database multiple times across polling cycles.
"""

import logging
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from typing import Any, Optional

from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.events import Event

logger = logging.getLogger(__name__)

# Two titles with similarity >= this threshold are considered "similar"
TITLE_SIMILARITY_THRESHOLD = 0.75

# Events within this window of each other may be duplicates
DUPLICATE_TIME_WINDOW = timedelta(hours=24)


def _title_similarity(a: str, b: str) -> float:
    """
    Return a similarity ratio (0.0 - 1.0) between two title strings.
    Uses SequenceMatcher for a quick comparison without external deps.
    """
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def _extract_source_id(event_dict: dict[str, Any]) -> Optional[str]:
    """
    Extract a source-specific unique identifier from an event dict.

    - FEMA: fema_declaration_id  (e.g. "DR-4891-FL")
    - NOAA: raw_data._source_id  (NWS alert ID)
    - USGS: raw_data._source_id  (USGS event ID)
    """
    source = event_dict.get("source", "")

    # FEMA events have a declaration string as their natural key
    if source == "fema":
        fdi = event_dict.get("fema_declaration_id")
        if fdi:
            return fdi

    # NOAA and USGS clients store the upstream id in raw_data._source_id
    raw_data = event_dict.get("raw_data") or {}
    source_id = raw_data.get("_source_id")
    if source_id:
        return str(source_id)

    return None


async def is_duplicate(
    event_dict: dict[str, Any],
    db: AsyncSession,
) -> bool:
    """
    Determine whether *event_dict* duplicates an event already in the database.

    Checks are performed in order of specificity:

    1. **Exact source match** -- same ``source`` + same source-specific ID
       (FEMA declaration string, NWS alert ID, or USGS event ID).
    2. **Fuzzy match** -- same ``event_type`` + same ``state`` + similar
       ``title`` (>= 75 % similarity) + ``declared_at`` within 24 hours.

    Parameters
    ----------
    event_dict : dict
        A normalised event dict as produced by the normalizer functions.
    db : AsyncSession
        An active async SQLAlchemy session.

    Returns
    -------
    bool
        ``True`` if a duplicate is found, ``False`` otherwise.
    """
    source = event_dict.get("source", "")
    source_id = _extract_source_id(event_dict)

    # -----------------------------------------------------------------
    # Check 1: exact source + source_id match
    # -----------------------------------------------------------------
    if source_id:
        try:
            if source == "fema":
                stmt = select(Event.id).where(
                    and_(
                        Event.source == source,
                        Event.fema_declaration_id == source_id,
                    )
                ).limit(1)
            else:
                # For NOAA / USGS the source_id lives in raw_data._source_id
                # PostgreSQL JSONB supports the ->> operator
                stmt = select(Event.id).where(
                    and_(
                        Event.source == source,
                        Event.raw_data["_source_id"].as_string() == source_id,
                    )
                ).limit(1)

            result = await db.execute(stmt)
            if result.scalar_one_or_none() is not None:
                logger.debug(
                    "Duplicate detected (exact match): source=%s source_id=%s",
                    source,
                    source_id,
                )
                return True
        except Exception:
            logger.warning(
                "Error during exact-match dedup check for source=%s source_id=%s",
                source,
                source_id,
                exc_info=True,
            )
            # Fall through to fuzzy check rather than crashing

    # -----------------------------------------------------------------
    # Check 2: fuzzy match on event_type + state + title + time window
    # -----------------------------------------------------------------
    event_type = event_dict.get("event_type")
    state = event_dict.get("state")
    title = event_dict.get("title", "")
    declared_at = event_dict.get("declared_at")

    if not (event_type and state and title):
        # Not enough information for a fuzzy match; treat as non-duplicate
        return False

    try:
        # Build time window filter
        filters = [
            Event.event_type == event_type,
            Event.state == state,
        ]

        if declared_at is not None:
            if isinstance(declared_at, str):
                try:
                    declared_at = datetime.fromisoformat(declared_at.replace("Z", "+00:00"))
                except (ValueError, TypeError):
                    declared_at = None

            if declared_at is not None:
                window_start = declared_at - DUPLICATE_TIME_WINDOW
                window_end = declared_at + DUPLICATE_TIME_WINDOW
                filters.append(
                    or_(
                        Event.declared_at.is_(None),
                        and_(
                            Event.declared_at >= window_start,
                            Event.declared_at <= window_end,
                        ),
                    )
                )

        stmt = select(Event.id, Event.title).where(and_(*filters)).limit(50)
        result = await db.execute(stmt)
        candidates = result.all()

        for row in candidates:
            existing_title = row.title or ""
            if _title_similarity(title, existing_title) >= TITLE_SIMILARITY_THRESHOLD:
                logger.debug(
                    "Duplicate detected (fuzzy match): type=%s state=%s title='%s' ~= '%s'",
                    event_type,
                    state,
                    title[:60],
                    existing_title[:60],
                )
                return True

    except Exception:
        logger.warning(
            "Error during fuzzy dedup check for event_type=%s state=%s",
            event_type,
            state,
            exc_info=True,
        )
        # Err on the side of allowing insertion rather than crashing
        return False

    return False
