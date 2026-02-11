from celery import Celery
from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "recon",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    beat_schedule={
        "poll-fema": {
            "task": "app.tasks.celery_tasks.poll_fema",
            "schedule": settings.fema_poll_interval,
        },
        "poll-noaa": {
            "task": "app.tasks.celery_tasks.poll_noaa",
            "schedule": settings.noaa_poll_interval,
        },
        "poll-usgs": {
            "task": "app.tasks.celery_tasks.poll_usgs",
            "schedule": settings.usgs_poll_interval,
        },
        "poll-sam-gov": {
            "task": "app.tasks.celery_tasks.poll_sam_gov",
            "schedule": settings.sam_poll_interval,
        },
        "update-mobilization-index": {
            "task": "app.tasks.celery_tasks.update_mobilization_index",
            "schedule": 21600,  # 6 hours
        },
    },
)

# Import tasks to register them
import app.tasks.celery_tasks  # noqa: F401, E402
