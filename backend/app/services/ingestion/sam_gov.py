"""
SAM.gov Opportunities API client for the RECON platform.

Fetches emergency response / disaster-related contract opportunities
from the SAM.gov public API and normalizes them to the Contract model schema.
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)

BASE_URL = "https://api.sam.gov/opportunities/v2/search"

# Emergency-response-related NAICS codes
EMERGENCY_NAICS_CODES: list[str] = [
    "561210",  # Facilities Support Services
    "722310",  # Food Service Contractors
    "562991",  # Septic Tank & Related Services
    "238210",  # Electrical Contractors
    "532490",  # Other Commercial Equipment Rental/Leasing
    "561720",  # Janitorial Services
    "562119",  # Other Waste Collection
    "236220",  # Commercial Building Construction
    "488490",  # Other Support Activities for Road Transportation
]

# HTTP request timeout (seconds)
REQUEST_TIMEOUT = 30.0

# Default lookback for posted-date filter
DEFAULT_LOOKBACK_DAYS = 30


def _parse_sam_datetime(value: Optional[str]) -> Optional[datetime]:
    """Parse SAM.gov date strings into timezone-aware datetimes."""
    if not value:
        return None
    for fmt in (
        "%m/%d/%Y %I:%M %p",
        "%m/%d/%Y",
        "%Y-%m-%dT%H:%M:%S.%f%z",
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%d",
    ):
        try:
            dt = datetime.strptime(value, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        except (ValueError, TypeError):
            continue
    return None


def _extract_state(opportunity: dict[str, Any]) -> Optional[str]:
    """Extract a 2-letter state abbreviation from an opportunity record."""
    pop = opportunity.get("placeOfPerformance", {}) or {}

    # Try state code first
    state_code = pop.get("state", {}).get("code") if isinstance(pop.get("state"), dict) else pop.get("state")
    if isinstance(state_code, str) and len(state_code) == 2:
        return state_code.upper()

    # Fallback: parse from the city/state string
    city = pop.get("city", {})
    if isinstance(city, dict):
        city = city.get("name", "")
    if isinstance(city, str) and "," in city:
        candidate = city.rsplit(",", 1)[-1].strip().upper()[:2]
        if len(candidate) == 2:
            return candidate

    return None


def _normalize_opportunity(opp: dict[str, Any]) -> dict[str, Any]:
    """Map a single SAM.gov opportunity to the Contract model fields."""
    try:
        state = _extract_state(opp)

        # Attempt to extract estimated value from the award object
        award = opp.get("award", {}) or {}
        estimated_value: Optional[float] = None
        award_amount: Optional[float] = None

        if award.get("amount"):
            try:
                award_amount = float(award["amount"])
            except (ValueError, TypeError):
                pass

        # Some opportunities carry an estimated value in description metadata
        if opp.get("estimatedValue"):
            try:
                estimated_value = float(opp["estimatedValue"])
            except (ValueError, TypeError):
                pass

        return {
            "source_id": opp.get("noticeId") or opp.get("solicitationNumber"),
            "title": opp.get("title", "Untitled Opportunity"),
            "description": opp.get("description", ""),
            "agency": opp.get("fullParentPathName") or opp.get("department"),
            "office": opp.get("office") or opp.get("subtier"),
            "naics_code": opp.get("naicsCode"),
            "solicitation_number": opp.get("solicitationNumber"),
            "response_deadline": _parse_sam_datetime(opp.get("responseDeadLine")),
            "place_of_performance": (opp.get("placeOfPerformance", {}) or {}).get("streetAddress"),
            "state": state,
            "set_aside_type": opp.get("typeOfSetAside"),
            "estimated_value": estimated_value,
            "award_amount": award_amount,
            "awardee": award.get("awardee", {}).get("name") if isinstance(award.get("awardee"), dict) else None,
            "status": opp.get("active", "Yes"),
            "posted_at": _parse_sam_datetime(opp.get("postedDate")),
            "raw_data": opp,
        }
    except Exception:
        logger.warning("Failed to normalize SAM.gov opportunity: %s", opp, exc_info=True)
        return {}


def _generate_mock_data() -> list[dict[str, Any]]:
    """
    Return a list of realistic mock emergency-response contract opportunities.
    Used when no SAM.gov API key is configured.
    """
    now = datetime.now(timezone.utc)
    mock_opportunities: list[dict[str, Any]] = [
        {
            "source_id": "MOCK-FEMA-2025-001",
            "title": "Emergency Debris Removal Services - Hurricane Recovery",
            "description": "Debris removal and disposal services for hurricane-affected areas including vegetative debris, construction/demolition debris, and hazardous materials.",
            "agency": "Federal Emergency Management Agency (FEMA)",
            "office": "Logistics Management Directorate",
            "naics_code": "562119",
            "solicitation_number": "70FBR025Q00001",
            "response_deadline": now + timedelta(days=14),
            "place_of_performance": "Multiple locations",
            "state": "FL",
            "set_aside_type": "Total Small Business Set-Aside",
            "estimated_value": 5_000_000.0,
            "award_amount": None,
            "awardee": None,
            "status": "active",
            "posted_at": now - timedelta(days=2),
            "raw_data": {"_mock": True},
        },
        {
            "source_id": "MOCK-USACE-2025-002",
            "title": "Temporary Emergency Power Installation",
            "description": "Installation, operation, and maintenance of temporary emergency generators for critical facilities affected by severe weather.",
            "agency": "US Army Corps of Engineers",
            "office": "Emergency Management",
            "naics_code": "238210",
            "solicitation_number": "W912DY25B0001",
            "response_deadline": now + timedelta(days=7),
            "place_of_performance": "Gulf Coast Region",
            "state": "TX",
            "set_aside_type": "Service-Disabled Veteran-Owned Small Business",
            "estimated_value": 2_500_000.0,
            "award_amount": None,
            "awardee": None,
            "status": "active",
            "posted_at": now - timedelta(days=1),
            "raw_data": {"_mock": True},
        },
        {
            "source_id": "MOCK-FEMA-2025-003",
            "title": "Mass Feeding and Sheltering Services",
            "description": "Provision of mass feeding operations including prepared meals, shelf-stable meals, and snacks for disaster survivors and emergency workers.",
            "agency": "Federal Emergency Management Agency (FEMA)",
            "office": "Individual Assistance Division",
            "naics_code": "722310",
            "solicitation_number": "70FBR025Q00002",
            "response_deadline": now + timedelta(days=10),
            "place_of_performance": "Southeastern United States",
            "state": "NC",
            "set_aside_type": "Total Small Business Set-Aside",
            "estimated_value": 8_000_000.0,
            "award_amount": None,
            "awardee": None,
            "status": "active",
            "posted_at": now - timedelta(days=3),
            "raw_data": {"_mock": True},
        },
        {
            "source_id": "MOCK-GSA-2025-004",
            "title": "Temporary Housing Units - Disaster Recovery",
            "description": "Manufactured housing units and modular structures for temporary housing of disaster-displaced individuals and families.",
            "agency": "General Services Administration",
            "office": "Federal Acquisition Service",
            "naics_code": "236220",
            "solicitation_number": "47QMCA25R0001",
            "response_deadline": now + timedelta(days=21),
            "place_of_performance": "Continental United States",
            "state": "LA",
            "set_aside_type": None,
            "estimated_value": 15_000_000.0,
            "award_amount": None,
            "awardee": None,
            "status": "active",
            "posted_at": now - timedelta(days=5),
            "raw_data": {"_mock": True},
        },
        {
            "source_id": "MOCK-FEMA-2025-005",
            "title": "Emergency Road Clearing and Transportation Support",
            "description": "Road clearing, emergency vehicle support, and transportation logistics for disaster-affected regions.",
            "agency": "Federal Emergency Management Agency (FEMA)",
            "office": "Logistics Management Directorate",
            "naics_code": "488490",
            "solicitation_number": "70FBR025Q00003",
            "response_deadline": now + timedelta(days=5),
            "place_of_performance": "Disaster-affected areas",
            "state": "CA",
            "set_aside_type": "8(a) Set-Aside",
            "estimated_value": 3_200_000.0,
            "award_amount": None,
            "awardee": None,
            "status": "active",
            "posted_at": now - timedelta(hours=18),
            "raw_data": {"_mock": True},
        },
    ]
    return mock_opportunities


async def fetch_opportunities(
    naics_codes: list[str] | None = None,
    posted_from: datetime | None = None,
) -> list[dict[str, Any]]:
    """
    Fetch disaster-related contract opportunities from SAM.gov.

    If no API key is configured in settings, returns realistic mock data
    so the rest of the pipeline can be developed/tested without credentials.

    Parameters
    ----------
    naics_codes : list[str], optional
        NAICS codes to search. Defaults to EMERGENCY_NAICS_CODES.
    posted_from : datetime, optional
        Only fetch opportunities posted after this date.

    Returns
    -------
    list[dict]
        Contract dicts matching the Contract model fields.
    """
    settings = get_settings()
    api_key = settings.sam_gov_api_key

    if not api_key:
        logger.info(
            "No SAM.gov API key configured; returning mock contract data"
        )
        return _generate_mock_data()

    if naics_codes is None:
        naics_codes = EMERGENCY_NAICS_CODES

    if posted_from is None:
        posted_from = datetime.now(timezone.utc) - timedelta(days=DEFAULT_LOOKBACK_DAYS)

    posted_from_str = posted_from.strftime("%m/%d/%Y")

    all_opportunities: list[dict[str, Any]] = []

    for naics in naics_codes:
        params: dict[str, str] = {
            "api_key": api_key,
            "ncode": naics,
            "postedFrom": posted_from_str,
            "limit": "100",
            "ptype": "o",  # opportunities
        }

        try:
            async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
                response = await client.get(BASE_URL, params=params)
                response.raise_for_status()
                data = response.json()
        except httpx.HTTPStatusError as exc:
            logger.warning(
                "SAM.gov API returned HTTP %s for NAICS %s: %s",
                exc.response.status_code,
                naics,
                exc.response.text[:500],
            )
            continue
        except httpx.RequestError as exc:
            logger.warning(
                "SAM.gov API request failed for NAICS %s: %s", naics, exc
            )
            continue
        except Exception:
            logger.warning(
                "Unexpected error fetching SAM.gov NAICS %s", naics, exc_info=True
            )
            continue

        opps = data.get("opportunitiesData", [])
        logger.info(
            "SAM.gov returned %d opportunities for NAICS %s", len(opps), naics
        )

        for opp in opps:
            opp["naicsCode"] = opp.get("naicsCode") or naics
            normalized = _normalize_opportunity(opp)
            if normalized:
                all_opportunities.append(normalized)

    logger.info(
        "Fetched and normalized %d total SAM.gov opportunities",
        len(all_opportunities),
    )
    return all_opportunities
