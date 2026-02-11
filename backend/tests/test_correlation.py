"""Tests for the correlation engine: pattern matching and similarity scoring."""
import pytest
from datetime import datetime, timezone


def test_type_match_score():
    """Test that type matching produces correct scores."""
    from app.services.correlation.pattern_matcher import _type_match_score

    # Exact match
    assert _type_match_score("hurricane", "hurricane") == 1.0

    # Related types
    assert _type_match_score("hurricane", "flood") == 0.5
    assert _type_match_score("flood", "hurricane") == 0.5
    assert _type_match_score("winter_storm", "flood") == 0.5

    # Unrelated types
    assert _type_match_score("hurricane", "earthquake") == 0.0
    assert _type_match_score("wildfire", "tornado") == 0.0


def test_geo_proximity_score():
    """Test geographic proximity scoring."""
    from app.services.correlation.pattern_matcher import _geo_proximity_score

    # Same state
    assert _geo_proximity_score("FL", 4, "FL", 4) == 1.0

    # Same FEMA region, different state
    assert _geo_proximity_score("FL", 4, "GA", 4) == 0.7

    # Different region
    assert _geo_proximity_score("FL", 4, "CA", 9) == 0.0


def test_severity_range_score():
    """Test severity range scoring."""
    from app.services.correlation.pattern_matcher import _severity_range_score

    # Exact match
    assert _severity_range_score(7.0, 7.0, 7.0) == 1.0

    # Within 1.0 range
    assert _severity_range_score(7.5, 7.0, 8.0) == 1.0
    assert _severity_range_score(7.0, 6.5, 7.5) == 1.0

    # Within 1.0 of range edge (distance=1.0 from max 7.0)
    assert _severity_range_score(8.0, 6.0, 7.0) == 1.0

    # Within 2.0 of range edge (distance=1.5 from max 7.0)
    assert _severity_range_score(8.5, 6.0, 7.0) == 0.5

    # Out of range (distance > 2.0)
    assert _severity_range_score(3.0, 7.0, 9.0) == 0.0


def test_seasonal_match_score():
    """Test seasonal matching."""
    from app.services.correlation.pattern_matcher import _seasonal_match_score

    # Same quarter
    assert _seasonal_match_score(3, 3) == 1.0
    assert _seasonal_match_score(1, 1) == 1.0

    # Adjacent quarters
    assert _seasonal_match_score(1, 2) == 0.7
    assert _seasonal_match_score(4, 1) == 0.7  # Q4 -> Q1 wraps

    # Non-adjacent
    assert _seasonal_match_score(1, 3) == 0.0
    assert _seasonal_match_score(2, 4) == 0.0


def test_full_similarity_calculation():
    """Test the complete similarity score calculation."""
    from app.services.correlation.pattern_matcher import calculate_similarity

    # Perfect match: same type, same state, same severity range, same quarter
    score = calculate_similarity(
        event_type="hurricane",
        event_severity=8.0,
        event_state="FL",
        event_fema_region=4,
        event_quarter=3,
        analog_type="hurricane",
        analog_severity_min=7.0,
        analog_severity_max=10.0,
        analog_state="FL",
        analog_fema_region=4,
        analog_quarter=3,
    )
    assert score >= 0.95  # Should be very high

    # Partial match: same type, different state same region, different severity
    score = calculate_similarity(
        event_type="hurricane",
        event_severity=5.0,
        event_state="GA",
        event_fema_region=4,
        event_quarter=3,
        analog_type="hurricane",
        analog_severity_min=7.0,
        analog_severity_max=10.0,
        analog_state="FL",
        analog_fema_region=4,
        analog_quarter=3,
    )
    assert 0.5 < score < 0.9

    # Poor match: different type, different region
    score = calculate_similarity(
        event_type="earthquake",
        event_severity=6.0,
        event_state="CA",
        event_fema_region=9,
        event_quarter=2,
        analog_type="hurricane",
        analog_severity_min=7.0,
        analog_severity_max=10.0,
        analog_state="FL",
        analog_fema_region=4,
        analog_quarter=3,
    )
    assert score < 0.65  # Should not pass threshold
