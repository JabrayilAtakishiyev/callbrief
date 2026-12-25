# src/schema.py
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

Service = Literal["police", "ambulance", "fire"]
Priority = Literal["critical", "high", "normal", "unknown"]


def empty_to_none(value):
    if isinstance(value, str):
        value = value.strip()
        if value.lower() in {"", "unknown", "none", "null", "n/a"}:
            return None
    return value


class Location(BaseModel):
    text: str | None = None
    evidence: str | None = None

    @field_validator("text", "evidence", mode="before")
    @classmethod
    def clean(cls, value):
        return empty_to_none(value)


class Incident(BaseModel):
    services: list[Service] = Field(default_factory=list)
    location: Location = Field(default_factory=Location)
    floor: str | None = None
    incident_time: str | None = None
    call_received_at: datetime | None = None
    situation: str | None = None
    injured_count: int | None = Field(default=None, ge=0)
    weapon_or_hazard: str | None = None
    priority: Priority = "unknown"
    caller_phone: str | None = None
    summary: str | None = None
    handoff_required: bool = False
    missing_fields: list[str] = Field(default_factory=list)

    @field_validator("floor", "incident_time", "situation", "weapon_or_hazard",
                     "caller_phone", "summary", mode="before")
    @classmethod
    def clean(cls, value):
        return empty_to_none(value)

    @field_validator("services")
    @classmethod
    def unique_services(cls, value):
        return list(dict.fromkeys(value))

    @model_validator(mode="after")
    def find_missing(self):
        checks = {
            "services": not self.services,
            "location": self.location.text is None,
            "incident_time": self.incident_time is None,
            "situation": self.situation is None,
            "injured_count": self.injured_count is None,
        }
        self.missing_fields = [name for name, missing in checks.items() if missing]
        return self