"""Request and response models."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from triage_api.classifier import Area, Priority


class TicketIn(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(default="", max_length=10_000)


class ClassificationOut(BaseModel):
    area: Area
    priority: Priority
    confidence: float
    matched_keywords: list[str]


class TicketOut(ClassificationOut):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    created_at: datetime

    @field_validator("matched_keywords", mode="before")
    @classmethod
    def split_keywords(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [kw for kw in value.split(",") if kw]
        return value


class StatsOut(BaseModel):
    total: int
    by_area: dict[str, int]
    by_priority: dict[str, int]
