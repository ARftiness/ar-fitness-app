"""
Procurement Predictor: generates predicted contract opportunities based on
a triggering disaster event and its historical analogs from the pattern matcher.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.predictions import Prediction

logger = logging.getLogger(__name__)

# Severity is normalised around a Category-3 equivalent (value 7 on the
# 0-10 scale used by the Event model).  A severity of 7 yields an
# adjustment factor of 1.0.
_SEVERITY_BASELINE: float = 7.0


def _parse_declared_at(value: Any) -> datetime:
    """
    Coerce the event's ``declared_at`` to a timezone-aware datetime.
    Falls back to ``datetime.now(timezone.utc)`` when the value is missing
    or unparseable.
    """
    if value is None:
        return datetime.now(timezone.utc)
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value
    if isinstance(value, str):
        try:
            dt = datetime.fromisoformat(value)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        except (ValueError, TypeError):
            pass
    return datetime.now(timezone.utc)


def _severity_adjustment(event_severity: float) -> float:
    """
    Compute a multiplicative adjustment factor from the event severity.

    severity / 7.0  =>  Cat-3 equivalent yields 1.0
    """
    if event_severity <= 0:
        return 0.1  # floor so we never predict zero-value contracts
    return event_severity / _SEVERITY_BASELINE


def _prediction_to_dict(pred: Prediction) -> dict[str, Any]:
    """Serialise a Prediction ORM instance to a plain dict."""
    return {
        "id": str(pred.id),
        "triggered_by_event": str(pred.triggered_by_event),
        "predicted_service": pred.predicted_service,
        "predicted_naics": pred.predicted_naics,
        "predicted_post_date": pred.predicted_post_date.isoformat()
        if pred.predicted_post_date
        else None,
        "predicted_value_low": float(pred.predicted_value_low)
        if pred.predicted_value_low is not None
        else None,
        "predicted_value_high": float(pred.predicted_value_high)
        if pred.predicted_value_high is not None
        else None,
        "confidence": pred.confidence,
        "historical_analog_ids": [str(uid) for uid in pred.historical_analog_ids]
        if pred.historical_analog_ids
        else [],
        "status": pred.status,
        "created_at": pred.created_at.isoformat() if pred.created_at else None,
    }


async def generate_predictions(
    event: dict[str, Any],
    analogs: list[dict[str, Any]],
    db: AsyncSession,
) -> list[dict[str, Any]]:
    """
    Generate procurement predictions for a disaster event using its
    historical analogs.

    Parameters
    ----------
    event:
        Dict representation of an Event row.  Expected keys:
        id, severity, declared_at.
    analogs:
        List of analog dicts returned by
        ``pattern_matcher.find_historical_analogs``.  Each must contain
        ``similarity_score``, ``service_category``, ``naics_code``,
        ``avg_days_to_solicitation``, ``median_contract_value``,
        ``contract_count``, and ``id``.
    db:
        An active SQLAlchemy async session.

    Returns
    -------
    A list of dicts representing the newly created Prediction rows.
    """
    if not analogs:
        logger.info("No analogs provided -- skipping prediction generation.")
        return []

    event_id = event.get("id")
    event_severity: float = float(event.get("severity", 0))
    declared_at: datetime = _parse_declared_at(event.get("declared_at"))
    sev_adj: float = _severity_adjustment(event_severity)

    created_predictions: list[Prediction] = []

    for analog in analogs:
        similarity: float = analog.get("similarity_score", 0.0)
        contract_count: int = analog.get("contract_count", 0) or 0
        avg_days: float = analog.get("avg_days_to_solicitation", 0.0) or 0.0
        median_value: float = float(analog.get("median_contract_value", 0) or 0)

        # --- predicted post date: base days adjusted by severity ----------
        # Higher severity events tend to trigger faster procurement; lower
        # severity events may take longer.  We scale the historical average
        # inversely with severity adjustment (capped to avoid nonsensical
        # values).
        adjusted_days = avg_days / max(sev_adj, 0.1)
        predicted_post_date = declared_at + timedelta(days=adjusted_days)

        # --- predicted value range ----------------------------------------
        predicted_value_low = Decimal(str(round(median_value * sev_adj * 0.7, 2)))
        predicted_value_high = Decimal(str(round(median_value * sev_adj * 1.5, 2)))

        # --- confidence ---------------------------------------------------
        # Similarity * data-depth factor (contract_count capped at 50) * 0.9
        data_depth = min(contract_count, 50) / 50.0
        confidence = round(similarity * data_depth * 0.9, 4)

        analog_uuid = uuid.UUID(analog["id"]) if analog.get("id") else None

        prediction = Prediction(
            id=uuid.uuid4(),
            triggered_by_event=event_id,
            predicted_service=analog.get("service_category"),
            predicted_naics=analog.get("naics_code"),
            predicted_post_date=predicted_post_date,
            predicted_value_low=predicted_value_low,
            predicted_value_high=predicted_value_high,
            confidence=confidence,
            historical_analog_ids=[analog_uuid] if analog_uuid else [],
            status="pending",
            created_at=datetime.now(timezone.utc),
        )

        db.add(prediction)
        created_predictions.append(prediction)

    await db.flush()  # Populate server-side defaults before serialising.
    await db.commit()

    results = [_prediction_to_dict(p) for p in created_predictions]

    logger.info(
        "Generated %d predictions for event %s",
        len(results),
        event_id,
    )
    return results
