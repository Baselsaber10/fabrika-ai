"""Request and response bodies of the public API."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Family = Literal["paint", "panel", "structural", "glass", "lamp", "corrosion"]
SizeLevel = Literal["small", "medium", "large"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DamageOut(Strict):
    id: int
    damage_class: str
    family: Family
    confidence: float
    tier: Literal["auto", "suggested"]
    area_fraction: float
    size_level: SizeLevel
    polygons: list[list[list[float]]] = Field(
        description="Outlines as [x, y] points, normalized to the photo width and height"
    )


class AnalyzeResponse(Strict):
    model_version: str
    width: int
    height: int
    damages: list[DamageOut]


class Car(Strict):
    make: str = Field(min_length=1, max_length=40)
    model: str = Field(min_length=1, max_length=40)
    year: int = Field(ge=1950, le=2100)


class DamageIn(Strict):
    family: Family
    size_level: SizeLevel


class AnswersIn(Strict):
    door_open: bool | None = None
    visible_inside: bool | None = None
    paint_cracked: bool | None = None
    nail_catches: bool | None = None


class AdviseRequest(Strict):
    car: Car
    part: str = Field(max_length=40, description="A part name from GET /v1/parts")
    side: Literal["left", "right", "center"] = "center"
    damages: list[DamageIn] = Field(max_length=20)
    answers: AnswersIn = AnswersIn()


class CostOut(Strict):
    status: Literal["estimated", "not_available"]
    currency: str
    min: int | None
    max: int | None
    as_of: str | None
    note: str | None


class AdviseResponse(Strict):
    depth: Literal["outside", "inside", "unknown"]
    method: str | None
    alternatives: list[str]
    keeps_factory_paint: bool | None
    questions: list[str]
    notes: list[str]
    sources: list[str]
    cost: CostOut | None


class PartOut(Strict):
    name: str
    zone: str
    bolt_on: bool
    door: bool


class Health(Strict):
    status: Literal["ok"]
    model_loaded: bool
    model_version: str
