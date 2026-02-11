"""Tests for severity scoring and Mobilization Index calculations."""
import pytest


def test_hurricane_severity():
    """Test hurricane severity mapping."""
    from app.services.ingestion.normalizer import _hurricane_severity

    assert _hurricane_severity(1) == 4.0
    assert _hurricane_severity(2) == 5.5
    assert _hurricane_severity(3) == 7.0
    assert _hurricane_severity(4) == 8.5
    assert _hurricane_severity(5) == 10.0


def test_earthquake_severity():
    """Test earthquake magnitude to severity mapping."""
    from app.services.ingestion.normalizer import _earthquake_severity

    assert _earthquake_severity(3.5) == 2.0
    assert _earthquake_severity(4.5) == 4.0
    assert _earthquake_severity(5.5) == 6.0
    assert _earthquake_severity(6.5) == 8.0
    assert _earthquake_severity(7.5) == 10.0
    assert _earthquake_severity(8.0) == 10.0


def test_wildfire_severity():
    """Test wildfire acreage to severity mapping."""
    from app.services.ingestion.normalizer import _wildfire_severity

    assert _wildfire_severity(50) == 2.0
    assert _wildfire_severity(500) == 4.0
    assert _wildfire_severity(5000) == 6.0
    assert _wildfire_severity(25000) == 8.0
    assert _wildfire_severity(60000) == 10.0


def test_mobilization_label():
    """Test mobilization index label assignment."""
    from app.services.correlation.mobilization import _get_label

    assert _get_label(0.5) == "MINIMAL"
    assert _get_label(2.0) == "MINIMAL"
    assert _get_label(3.0) == "ELEVATED"
    assert _get_label(4.5) == "ELEVATED"
    assert _get_label(5.0) == "HIGH"
    assert _get_label(6.9) == "HIGH"
    assert _get_label(7.0) == "SEVERE"
    assert _get_label(8.5) == "SEVERE"
    assert _get_label(9.0) == "CRITICAL"
    assert _get_label(10.0) == "CRITICAL"


def test_severity_bounds():
    """Test that all severity scores stay within 0-10 bounds."""
    from app.services.ingestion.normalizer import (
        _earthquake_severity,
        _wildfire_severity,
    )

    # Edge cases for earthquake
    for mag in [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]:
        sev = _earthquake_severity(mag)
        assert 0 <= sev <= 10, f"Earthquake mag {mag} gave severity {sev}"

    # Edge cases for wildfire
    for acres in [0, 1, 50, 100, 500, 1000, 5000, 10000, 50000, 100000]:
        sev = _wildfire_severity(acres)
        assert 0 <= sev <= 10, f"Wildfire {acres} acres gave severity {sev}"
