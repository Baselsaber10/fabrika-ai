"""Rule engine: from the damaged part, the damage and a few answers to a repair plan.

Each rule names its source: "panel_beater" for what panel beaters told us
(first interview 2026-12-11), "practice" for common bodywork practice still to
be confirmed with them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

SIZE_ORDER = {"small": 0, "medium": 1, "large": 2}
KEEPS_FACTORY_PAINT = {"polish", "pdr", "replace_glass", "replace_lamp"}
NEEDS_PAINT = {"panel_repair_and_paint", "repaint", "rust_repair_and_paint"}


@dataclass(frozen=True)
class Part:
    name: str
    zone: str
    bolt_on: bool
    door: bool = False


@dataclass
class DamageInput:
    family: str
    size_level: str


@dataclass
class Answers:
    door_open: bool | None = None
    visible_inside: bool | None = None
    paint_cracked: bool | None = None
    nail_catches: bool | None = None


@dataclass
class Cost:
    status: str  # "estimated" or "not_available"
    currency: str = "EGP"
    min: int | None = None
    max: int | None = None
    as_of: str | None = None
    note: str | None = None


@dataclass
class Advice:
    depth: str  # "outside" (khawareg), "inside" (dawakhel) or "unknown"
    method: str | None  # None while answers are missing
    alternatives: list[str] = field(default_factory=list)
    keeps_factory_paint: bool | None = None
    questions: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    cost: Cost | None = None


def load_parts(path: str | Path) -> dict[str, Part]:
    raw = yaml.safe_load(Path(path).read_text())["parts"]
    return {name: Part(name=name, **attrs) for name, attrs in raw.items()}


def load_pricing(path: str | Path) -> dict:
    return yaml.safe_load(Path(path).read_text())


def judge_depth(
    part: Part, families: set[str], answers: Answers, advice: Advice
) -> str:
    if answers.visible_inside is True:
        advice.sources.append("panel_beater: damage seen from inside is inside damage")
        return "inside"
    if part.door:
        if answers.door_open is True:
            advice.sources.append(
                "panel_beater: a door hit while open is usually inside damage"
            )
            return "inside"
        if answers.door_open is False and answers.visible_inside is False:
            advice.sources.append(
                "panel_beater: a closed door not marked inside is outside damage"
            )
            return "outside"
        if answers.door_open is None:
            advice.questions.append("door_open")
        if answers.visible_inside is None:
            advice.questions.append("visible_inside")
        return "unknown"
    if families & {"panel", "structural"}:
        if answers.visible_inside is False:
            return "outside"
        advice.questions.append("visible_inside")
    return "unknown"


def advise(
    part: Part,
    damages: list[DamageInput],
    answers: Answers,
    pricing: dict | None = None,
) -> Advice:
    advice = Advice(depth="unknown", method=None)
    families = {d.family for d in damages}
    if not damages:
        advice.notes.append("no_damage_confirmed")
        return advice
    largest = max((d.size_level for d in damages), key=SIZE_ORDER.__getitem__)
    advice.depth = judge_depth(part, families, answers, advice)

    if "glass" in families:
        advice.method = "replace_glass"
    elif "lamp" in families:
        advice.method = "replace_lamp"
    elif "structural" in families or advice.depth == "inside":
        if part.bolt_on:
            advice.method = "replace_part"
            advice.alternatives = ["panel_repair_and_paint"]
            advice.sources.append(
                "panel_beater: replace a part with inside damage when affordable"
            )
        else:
            advice.method = "panel_repair_and_paint"
            advice.notes.append("welded_part")
    elif "panel" in families:
        if answers.paint_cracked is None:
            advice.questions.append("paint_cracked")
        if (
            advice.depth == "outside"
            and answers.paint_cracked is False
            and largest != "large"
        ):
            advice.method = "pdr"
            advice.alternatives = ["panel_repair_and_paint"]
            advice.sources.append(
                "panel_beater: outside-only dents can usually be pulled (PDR)"
            )
        elif answers.paint_cracked is True or largest == "large":
            advice.method = "panel_repair_and_paint"
    elif "paint" in families:
        if answers.nail_catches is None:
            advice.questions.append("nail_catches")
        elif answers.nail_catches:
            advice.method = "repaint"
            advice.sources.append(
                "practice: a scratch that catches a fingernail is through the clear coat"
            )
        else:
            advice.method = "polish"
            advice.sources.append(
                "practice: a scratch the nail glides over is in the clear coat"
            )
    elif "corrosion" in families:
        advice.method = "rust_repair_and_paint"

    if advice.method:
        advice.keeps_factory_paint = advice.method in KEEPS_FACTORY_PAINT
        if advice.depth == "inside" and advice.method != "replace_part":
            advice.notes.append("inside_damage_lowers_resale_value")
        advice.cost = estimate_cost(advice.method, part, largest, pricing)
    return advice


def estimate_cost(method: str, part: Part, size: str, pricing: dict | None) -> Cost:
    if not pricing or pricing.get("status") != "collected":
        return Cost(status="not_available", note="prices_not_collected")
    try:
        low, high = pricing["labor"][method][part.zone][size]
        if method in NEEDS_PAINT:
            p_low, p_high = pricing["paint"][part.zone]
            low, high = low + p_low, high + p_high
    except KeyError:
        return Cost(status="not_available", note="no_price_for_this_case")
    note = "part_price_not_included" if method == "replace_part" else None
    return Cost(
        status="estimated",
        currency=pricing.get("currency", "EGP"),
        min=int(low),
        max=int(high),
        as_of=str(pricing.get("as_of")),
        note=note,
    )
