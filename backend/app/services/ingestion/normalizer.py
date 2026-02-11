"""
Event normalizer for RECON disaster response platform.

Takes raw data from FEMA, NOAA, and USGS sources and normalizes
to the unified Event model schema.
"""

import logging
from datetime import datetime, timezone
from typing import Any, Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# State -> FEMA Region mapping
# https://www.fema.gov/about/organization/regions
# ---------------------------------------------------------------------------
STATE_TO_FEMA_REGION: dict[str, int] = {
    # Region I
    "CT": 1, "ME": 1, "MA": 1, "NH": 1, "RI": 1, "VT": 1,
    # Region II
    "NJ": 2, "NY": 2, "PR": 2, "VI": 2,
    # Region III
    "DC": 3, "DE": 3, "MD": 3, "PA": 3, "VA": 3, "WV": 3,
    # Region IV
    "AL": 4, "FL": 4, "GA": 4, "KY": 4, "MS": 4,
    "NC": 4, "SC": 4, "TN": 4,
    # Region V
    "IL": 5, "IN": 5, "MI": 5, "MN": 5, "OH": 5, "WI": 5,
    # Region VI
    "AR": 6, "LA": 6, "NM": 6, "OK": 6, "TX": 6,
    # Region VII
    "IA": 7, "KS": 7, "MO": 7, "NE": 7,
    # Region VIII
    "CO": 8, "MT": 8, "ND": 8, "SD": 8, "UT": 8, "WY": 8,
    # Region IX
    "AZ": 9, "CA": 9, "HI": 9, "NV": 9,
    "GU": 9, "AS": 9, "MP": 9, "MH": 9, "FM": 9, "PW": 9,
    # Region X
    "AK": 10, "ID": 10, "OR": 10, "WA": 10,
}

# ---------------------------------------------------------------------------
# FEMA incidentType -> unified event_type mapping
# ---------------------------------------------------------------------------
FEMA_INCIDENT_TYPE_MAP: dict[str, str] = {
    "Hurricane": "hurricane",
    "Typhoon": "hurricane",
    "Fire": "wildfire",
    "Wildfire": "wildfire",
    "Severe Storm(s)": "winter_storm",
    "Severe Storm": "winter_storm",
    "Severe Ice Storm": "winter_storm",
    "Snow": "winter_storm",
    "Freezing": "winter_storm",
    "Earthquake": "earthquake",
    "Flood": "flood",
    "Coastal Storm": "flood",
    "Tornado": "tornado",
    "Mud/Landslide": "earthquake",
    "Tsunami": "earthquake",
    "Volcanic Eruption": "earthquake",
    "Dam/Levee Break": "flood",
}

# ---------------------------------------------------------------------------
# NOAA alert event -> unified event_type mapping
# ---------------------------------------------------------------------------
NOAA_EVENT_TYPE_MAP: dict[str, str] = {
    "Hurricane": "hurricane",
    "Typhoon": "hurricane",
    "Hurricane Warning": "hurricane",
    "Hurricane Watch": "hurricane",
    "Tropical Storm Warning": "hurricane",
    "Tropical Storm Watch": "hurricane",
    "Winter Storm": "winter_storm",
    "Winter Storm Warning": "winter_storm",
    "Winter Storm Watch": "winter_storm",
    "Blizzard": "winter_storm",
    "Blizzard Warning": "winter_storm",
    "Ice Storm": "winter_storm",
    "Ice Storm Warning": "winter_storm",
    "Winter Weather Advisory": "winter_storm",
    "Tornado": "tornado",
    "Tornado Warning": "tornado",
    "Tornado Watch": "tornado",
    "Flash Flood": "flood",
    "Flash Flood Warning": "flood",
    "Flash Flood Watch": "flood",
    "Flood": "flood",
    "Flood Warning": "flood",
    "Flood Watch": "flood",
    "Flood Advisory": "flood",
    "River Flood Warning": "flood",
    "Coastal Flood Warning": "flood",
    "Coastal Flood Watch": "flood",
    "Fire Weather": "wildfire",
    "Fire Weather Watch": "wildfire",
    "Red Flag Warning": "wildfire",
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

US_STATE_ABBREVIATIONS: set[str] = set(STATE_TO_FEMA_REGION.keys())


# ---------------------------------------------------------------------------
# Severity helper functions (used by normalizers and referenced in tests)
# ---------------------------------------------------------------------------

def _hurricane_severity(category: int) -> float:
    """Map Saffir-Simpson category (1-5) to severity (0-10)."""
    mapping = {1: 4.0, 2: 5.5, 3: 7.0, 4: 8.5, 5: 10.0}
    return mapping.get(category, 4.0)


def _earthquake_severity(magnitude: float) -> float:
    """Map earthquake magnitude to severity (0-10)."""
    if magnitude >= 7.0:
        return 10.0
    elif magnitude >= 6.0:
        return 8.0
    elif magnitude >= 5.0:
        return 6.0
    elif magnitude >= 4.0:
        return 4.0
    elif magnitude >= 3.0:
        return 2.0
    else:
        return 1.0


def _wildfire_severity(acres: float) -> float:
    """Map wildfire acreage to severity (0-10)."""
    if acres > 50000:
        return 10.0
    elif acres > 10000:
        return 8.0
    elif acres > 1000:
        return 6.0
    elif acres > 100:
        return 4.0
    else:
        return 2.0


def _map_fema_incident_type(incident_type: str) -> str:
    """Map FEMA incident type string to unified event type."""
    return FEMA_INCIDENT_TYPE_MAP.get(incident_type, "other")


def _parse_datetime(value: Any) -> Optional[datetime]:
    """Best-effort datetime parsing from various string formats."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        # Strip trailing 'Z' and handle ISO formats
        cleaned = value.replace("Z", "+00:00")
        try:
            return datetime.fromisoformat(cleaned)
        except (ValueError, TypeError):
            pass
        # Try common FEMA format: '2024-01-15T00:00:00.000'
        for fmt in (
            "%Y-%m-%dT%H:%M:%S.%f",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%d",
        ):
            try:
                return datetime.strptime(value.rstrip("Z"), fmt).replace(
                    tzinfo=timezone.utc
                )
            except (ValueError, TypeError):
                continue
    return None


def _clamp_severity(value: float) -> float:
    """Clamp severity to the valid [0, 10] range."""
    return max(0.0, min(10.0, round(value, 1)))


def _extract_state_abbrev(raw_state: Optional[str]) -> Optional[str]:
    """Return a 2-letter state abbreviation or None."""
    if not raw_state:
        return None
    candidate = raw_state.strip().upper()[:2]
    if candidate in US_STATE_ABBREVIATIONS:
        return candidate
    return None


def _fema_region_for_state(state: Optional[str]) -> Optional[int]:
    """Look up FEMA region by state abbreviation."""
    if state and state in STATE_TO_FEMA_REGION:
        return STATE_TO_FEMA_REGION[state]
    return None


# ---------------------------------------------------------------------------
# Public normalizer functions
# ---------------------------------------------------------------------------


def normalize_fema_event(raw: dict[str, Any]) -> dict[str, Any]:
    """
    Normalize a single FEMA DisasterDeclarations record to the
    unified Event model schema.
    """
    try:
        incident_type = raw.get("incidentType", "")
        event_type = FEMA_INCIDENT_TYPE_MAP.get(incident_type, "other")

        state = _extract_state_abbrev(raw.get("state"))
        fema_region = _fema_region_for_state(state)

        # Derive severity from incident type + designated area count
        designated_area = raw.get("designatedArea", "")
        area_count = raw.get("_area_count", 1)  # injected by the FEMA client

        base_severity: float = {
            "hurricane": 8.0,
            "earthquake": 7.0,
            "wildfire": 6.5,
            "tornado": 7.0,
            "flood": 5.5,
            "winter_storm": 5.0,
        }.get(event_type, 4.0)

        # Boost severity for wider-impact events (many designated areas)
        if area_count >= 20:
            base_severity += 1.5
        elif area_count >= 10:
            base_severity += 1.0
        elif area_count >= 5:
            base_severity += 0.5

        severity = _clamp_severity(base_severity)

        fema_declaration_string = raw.get("femaDeclarationString", "")
        title_parts = [incident_type]
        if state:
            title_parts.append(state)
        if designated_area and designated_area != "Statewide":
            title_parts.append(designated_area)
        title = raw.get("declarationTitle", " - ".join(title_parts))

        return {
            "source": "fema",
            "event_type": event_type,
            "title": title or f"FEMA Disaster: {fema_declaration_string}",
            "severity": severity,
            "lat": None,
            "lon": None,
            "state": state,
            "county": raw.get("designatedArea") if raw.get("designatedArea") != "Statewide" else None,
            "fema_region": fema_region,
            "declared_at": _parse_datetime(raw.get("declarationDate")),
            "status": "active",
            "estimated_affected": None,
            "fema_declaration_id": fema_declaration_string,
            "raw_data": raw,
        }
    except Exception:
        logger.warning("Failed to normalize FEMA event: %s", raw, exc_info=True)
        return {}


def normalize_noaa_event(raw: dict[str, Any]) -> dict[str, Any]:
    """
    Normalize a single NOAA/NWS alert feature to the unified Event
    model schema.
    """
    try:
        props = raw.get("properties", raw)
        event_name = props.get("event", "")
        event_type = NOAA_EVENT_TYPE_MAP.get(event_name, "other")

        # Severity mapping
        nws_severity = (props.get("severity") or "").capitalize()
        severity_map: dict[str, float] = {
            "Extreme": 9.0,
            "Severe": 7.0,
            "Moderate": 5.0,
            "Minor": 3.0,
        }
        severity = _clamp_severity(severity_map.get(nws_severity, 4.0))

        # Extract state from areaDesc or geocode UGC
        area_desc = props.get("areaDesc", "")
        state: Optional[str] = None

        # Try geocode UGC first (e.g. "TXC001")
        geocode = props.get("geocode", {})
        ugc_codes = geocode.get("UGC", [])
        if ugc_codes and len(ugc_codes) > 0:
            candidate = ugc_codes[0][:2]
            state = _extract_state_abbrev(candidate)

        # Fallback: last two-letter token in areaDesc (e.g. "Harris County, TX")
        if not state and area_desc:
            parts = [p.strip() for p in area_desc.replace(";", ",").split(",")]
            for part in reversed(parts):
                candidate = part.strip().upper()
                if len(candidate) == 2 and candidate in US_STATE_ABBREVIATIONS:
                    state = candidate
                    break

        fema_region = _fema_region_for_state(state)

        title = props.get("headline") or props.get("event") or "NOAA Alert"

        return {
            "source": "noaa",
            "event_type": event_type,
            "title": title,
            "severity": severity,
            "lat": None,
            "lon": None,
            "state": state,
            "county": area_desc.split(",")[0].strip() if area_desc else None,
            "fema_region": fema_region,
            "declared_at": _parse_datetime(props.get("onset") or props.get("effective")),
            "status": "active",
            "estimated_affected": None,
            "fema_declaration_id": None,
            "raw_data": raw,
        }
    except Exception:
        logger.warning("Failed to normalize NOAA event: %s", raw, exc_info=True)
        return {}


def normalize_usgs_event(raw: dict[str, Any]) -> dict[str, Any]:
    """
    Normalize a single USGS GeoJSON earthquake feature to the unified
    Event model schema.
    """
    try:
        props = raw.get("properties", {})
        geometry = raw.get("geometry", {})
        coords = geometry.get("coordinates", [])

        magnitude = props.get("mag", 0.0) or 0.0

        # Magnitude -> severity mapping
        if magnitude >= 7.0:
            severity = 10.0
        elif magnitude >= 6.0:
            severity = 8.0
        elif magnitude >= 5.0:
            severity = 6.0
        elif magnitude >= 4.0:
            severity = 4.0
        else:
            severity = 2.0
        severity = _clamp_severity(severity)

        lon = coords[0] if len(coords) > 0 else None
        lat = coords[1] if len(coords) > 1 else None

        # Extract state from place string (e.g. "15 km NW of Ridgecrest, CA")
        place = props.get("place", "") or ""
        state: Optional[str] = None
        if "," in place:
            candidate = place.rsplit(",", 1)[-1].strip().upper()[:2]
            state = _extract_state_abbrev(candidate)

        fema_region = _fema_region_for_state(state)

        title = props.get("title") or f"M{magnitude:.1f} Earthquake - {place}"

        # Parse epoch millis to datetime
        time_ms = props.get("time")
        declared_at: Optional[datetime] = None
        if time_ms is not None:
            try:
                declared_at = datetime.fromtimestamp(time_ms / 1000.0, tz=timezone.utc)
            except (OSError, ValueError, OverflowError):
                declared_at = None

        return {
            "source": "usgs",
            "event_type": "earthquake",
            "title": title,
            "severity": severity,
            "lat": lat,
            "lon": lon,
            "state": state,
            "county": None,
            "fema_region": fema_region,
            "declared_at": declared_at,
            "status": "active",
            "estimated_affected": None,
            "fema_declaration_id": None,
            "raw_data": raw,
        }
    except Exception:
        logger.warning("Failed to normalize USGS event: %s", raw, exc_info=True)
        return {}
