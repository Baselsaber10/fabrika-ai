from pathlib import Path

from core.advisor import Answers, DamageInput, advise, load_parts

PARTS = load_parts(Path(__file__).resolve().parents[1] / "config/parts.yaml")
PRICING = {
    "status": "collected",
    "as_of": "2026-12-20",
    "currency": "EGP",
    "labor": {
        "pdr": {"side": {"small": [500, 800]}},
        "panel_repair_and_paint": {"rear": {"medium": [1500, 2500]}},
    },
    "paint": {"rear": [2000, 3000]},
}


def test_door_hit_while_open_is_inside_damage_and_replaced():
    advice = advise(
        PARTS["front_door"], [DamageInput("panel", "medium")], Answers(door_open=True)
    )
    assert advice.depth == "inside"
    assert advice.method == "replace_part"
    assert advice.keeps_factory_paint is False


def test_closed_door_outside_dent_with_intact_paint_is_pulled():
    advice = advise(
        PARTS["front_door"],
        [DamageInput("panel", "small")],
        Answers(door_open=False, visible_inside=False, paint_cracked=False),
        PRICING,
    )
    assert (advice.depth, advice.method, advice.keeps_factory_paint) == (
        "outside",
        "pdr",
        True,
    )
    assert (advice.cost.status, advice.cost.min, advice.cost.max) == (
        "estimated",
        500,
        800,
    )


def test_missing_answers_become_questions_not_guesses():
    advice = advise(PARTS["front_door"], [DamageInput("panel", "small")], Answers())
    assert advice.method is None
    assert advice.questions == ["door_open", "visible_inside", "paint_cracked"]


def test_scratch_depends_on_the_fingernail_test():
    part = PARTS["hood"]
    assert (
        advise(
            part, [DamageInput("paint", "small")], Answers(nail_catches=False)
        ).method
        == "polish"
    )
    assert (
        advise(part, [DamageInput("paint", "small")], Answers(nail_catches=True)).method
        == "repaint"
    )


def test_welded_part_is_repaired_and_painted_with_paint_in_the_price():
    advice = advise(
        PARTS["rear_quarter_panel"],
        [DamageInput("panel", "medium")],
        Answers(visible_inside=True, paint_cracked=True),
        PRICING,
    )
    assert advice.method == "panel_repair_and_paint"
    assert "inside_damage_lowers_resale_value" in advice.notes
    assert (advice.cost.min, advice.cost.max) == (3500, 5500)


def test_no_prices_means_no_cost_rather_than_a_guess():
    advice = advise(PARTS["headlight"], [DamageInput("lamp", "small")], Answers())
    assert advice.method == "replace_lamp"
    assert advice.cost.status == "not_available"
