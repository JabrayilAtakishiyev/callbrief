# tests/test_schema.py
import pytest
from pydantic import ValidationError

from src.schema import Incident


def test_empty_incident_has_no_guesses():
    incident = Incident()
    assert incident.services == []
    assert incident.location.text is None
    assert incident.injured_count is None
    assert incident.priority == "unknown"
    assert "location" in incident.missing_fields


def test_values_are_cleaned():
    incident = Incident(
        services=["fire", "fire", "ambulance"],
        location={"text": "  ", "evidence": "unknown"},
        situation="House fire",
    )
    assert incident.services == ["fire", "ambulance"]
    assert incident.location.text is None
    assert "situation" not in incident.missing_fields


def test_invalid_values_are_rejected():
    with pytest.raises(ValidationError):
        Incident(injured_count=-1)
    with pytest.raises(ValidationError):
        Incident(services=["army"])