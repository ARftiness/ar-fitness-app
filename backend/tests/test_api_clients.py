"""Tests for API client functionality and normalization."""
import pytest
from datetime import datetime, timezone


def test_fema_event_normalization():
    """Test FEMA raw event normalization."""
    from app.services.ingestion.normalizer import normalize_fema_event

    raw = {
        "disasterNumber": 4800,
        "declarationTitle": "HURRICANE IAN",
        "incidentType": "Hurricane",
        "state": "FL",
        "declarationDate": "2022-09-29T00:00:00.000Z",
        "designatedArea": "Collier County",
        "femaDeclarationString": "DR-4673-FL",
    }

    result = normalize_fema_event(raw)
    assert result["source"] == "fema"
    assert result["event_type"] == "hurricane"
    assert result["state"] == "FL"
    assert result["title"] == "HURRICANE IAN"
    assert 0 <= result["severity"] <= 10
    assert result["fema_declaration_id"] == "DR-4673-FL"


def test_noaa_event_normalization():
    """Test NOAA alert normalization."""
    from app.services.ingestion.normalizer import normalize_noaa_event

    raw = {
        "id": "urn:oid:2.49.0.1.840.0.abc123",
        "properties": {
            "event": "Hurricane Warning",
            "headline": "Hurricane Warning for Coastal Counties",
            "severity": "Extreme",
            "areaDesc": "Miami-Dade, FL",
            "onset": "2024-10-01T00:00:00-04:00",
            "geocode": {
                "SAME": ["012086"],
                "UGC": ["FLZ172"],
            },
        },
    }

    result = normalize_noaa_event(raw)
    assert result["source"] == "noaa"
    assert result["event_type"] == "hurricane"
    assert result["severity"] == 9.0  # Extreme
    assert "Hurricane Warning" in result["title"]


def test_usgs_event_normalization():
    """Test USGS earthquake normalization."""
    from app.services.ingestion.normalizer import normalize_usgs_event

    raw = {
        "id": "us7000abc1",
        "properties": {
            "mag": 6.2,
            "place": "15 km NE of Los Angeles, CA",
            "time": 1700000000000,
            "title": "M 6.2 - 15 km NE of Los Angeles, CA",
        },
        "geometry": {
            "coordinates": [-118.2, 34.1, 10.0],
        },
    }

    result = normalize_usgs_event(raw)
    assert result["source"] == "usgs"
    assert result["event_type"] == "earthquake"
    assert result["severity"] == 8.0  # M6-7 = 8.0
    assert result["lat"] == 34.1
    assert result["lon"] == -118.2
    assert result["state"] == "CA"


def test_state_to_fema_region():
    """Test state to FEMA region mapping."""
    from app.services.ingestion.normalizer import STATE_TO_FEMA_REGION

    assert STATE_TO_FEMA_REGION["FL"] == 4
    assert STATE_TO_FEMA_REGION["CA"] == 9
    assert STATE_TO_FEMA_REGION["NY"] == 2
    assert STATE_TO_FEMA_REGION["TX"] == 6
    assert STATE_TO_FEMA_REGION["WA"] == 10


def test_event_type_mapping():
    """Test incident type to event type mapping."""
    from app.services.ingestion.normalizer import _map_fema_incident_type

    assert _map_fema_incident_type("Hurricane") == "hurricane"
    assert _map_fema_incident_type("Fire") == "wildfire"
    assert _map_fema_incident_type("Earthquake") == "earthquake"
    assert _map_fema_incident_type("Flood") == "flood"
    assert _map_fema_incident_type("Tornado") == "tornado"
    assert _map_fema_incident_type("Severe Storm(s)") == "winter_storm"
