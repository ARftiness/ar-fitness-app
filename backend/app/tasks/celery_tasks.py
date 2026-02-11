import asyncio
import logging
from datetime import datetime

from app.tasks import celery_app
from app.database import async_session
from app.models.events import Event
from app.services.ingestion.fema import FEMAClient
from app.services.ingestion.noaa import NOAAClient
from app.services.ingestion.usgs import USGSClient
from app.services.ingestion.sam_gov import SAMGovClient
from app.services.ingestion.normalizer import normalize_fema_event, normalize_noaa_event, normalize_usgs_event
from app.services.dedup import is_duplicate
from app.services.correlation.pattern_matcher import find_historical_analogs
from app.services.correlation.predictor import generate_predictions
from app.services.correlation.mobilization import calculate_mobilization_index

logger = logging.getLogger(__name__)


def run_async(coro):
    """Run an async function from sync Celery task."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


async def _ingest_events(events: list[dict]):
    """Ingest normalized events into DB, dedup, and run correlation."""
    async with async_session() as db:
        ingested = 0
        for event_dict in events:
            try:
                if await is_duplicate(event_dict, db):
                    continue

                event = Event(**event_dict)
                db.add(event)
                await db.flush()

                # Run correlation engine on new event
                event_data = {
                    "id": str(event.id),
                    "event_type": event.event_type,
                    "severity": event.severity,
                    "state": event.state,
                    "fema_region": event.fema_region,
                    "declared_at": event.declared_at,
                }
                analogs = await find_historical_analogs(event_data, db)
                if analogs:
                    await generate_predictions(event_data, analogs, db)

                ingested += 1
            except Exception as e:
                logger.error(f"Error ingesting event: {e}")
                continue

        await db.commit()
        return ingested


@celery_app.task(name="app.tasks.celery_tasks.poll_fema")
def poll_fema():
    """Poll FEMA API for new disaster declarations."""
    logger.info("Polling FEMA API...")
    try:
        client = FEMAClient()
        raw_events = run_async(client.fetch_recent_declarations())
        normalized = [normalize_fema_event(e) for e in raw_events]
        count = run_async(_ingest_events(normalized))
        logger.info(f"FEMA: ingested {count} new events from {len(raw_events)} fetched")
        return {"source": "fema", "fetched": len(raw_events), "ingested": count}
    except Exception as e:
        logger.error(f"FEMA poll failed: {e}")
        return {"source": "fema", "error": str(e)}


@celery_app.task(name="app.tasks.celery_tasks.poll_noaa")
def poll_noaa():
    """Poll NOAA/NWS API for active weather alerts."""
    logger.info("Polling NOAA API...")
    try:
        client = NOAAClient()
        raw_events = run_async(client.fetch_active_alerts())
        normalized = [normalize_noaa_event(e) for e in raw_events]
        count = run_async(_ingest_events(normalized))
        logger.info(f"NOAA: ingested {count} new events from {len(raw_events)} fetched")
        return {"source": "noaa", "fetched": len(raw_events), "ingested": count}
    except Exception as e:
        logger.error(f"NOAA poll failed: {e}")
        return {"source": "noaa", "error": str(e)}


@celery_app.task(name="app.tasks.celery_tasks.poll_usgs")
def poll_usgs():
    """Poll USGS API for recent earthquakes."""
    logger.info("Polling USGS API...")
    try:
        client = USGSClient()
        raw_events = run_async(client.fetch_recent_earthquakes())
        normalized = [normalize_usgs_event(e) for e in raw_events]
        count = run_async(_ingest_events(normalized))
        logger.info(f"USGS: ingested {count} new events from {len(raw_events)} fetched")
        return {"source": "usgs", "fetched": len(raw_events), "ingested": count}
    except Exception as e:
        logger.error(f"USGS poll failed: {e}")
        return {"source": "usgs", "error": str(e)}


@celery_app.task(name="app.tasks.celery_tasks.poll_sam_gov")
def poll_sam_gov():
    """Poll SAM.gov API for contract opportunities."""
    logger.info("Polling SAM.gov API...")
    try:
        client = SAMGovClient()
        contracts = run_async(client.fetch_opportunities())
        logger.info(f"SAM.gov: fetched {len(contracts)} opportunities")
        return {"source": "sam_gov", "fetched": len(contracts)}
    except Exception as e:
        logger.error(f"SAM.gov poll failed: {e}")
        return {"source": "sam_gov", "error": str(e)}


@celery_app.task(name="app.tasks.celery_tasks.update_mobilization_index")
def update_mobilization_index():
    """Recalculate the Mobilization Index."""
    logger.info("Updating Mobilization Index...")
    try:
        result = run_async(_update_mob_index())
        logger.info(f"Mobilization Index updated: {result['score']:.1f} ({result['label']})")
        return result
    except Exception as e:
        logger.error(f"Mobilization Index update failed: {e}")
        return {"error": str(e)}


async def _update_mob_index():
    async with async_session() as db:
        return await calculate_mobilization_index(db)
