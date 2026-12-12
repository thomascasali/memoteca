import json
from pathlib import Path

import cost

CONFIG = json.loads((Path(__file__).resolve().parent.parent / "config" / "models.json").read_text(encoding="utf-8"))


def test_gemini_unit_cost_matches_table():
    assert cost.estimate_unit_cost(CONFIG, "gemini", "fast", "1:1", "1K") == 0.067
    assert cost.estimate_unit_cost(CONFIG, "gemini", "pro", "16:9", "4K") == 0.24


def test_gemini_lite_4k_unavailable():
    assert cost.estimate_unit_cost(CONFIG, "gemini", "lite", "1:1", "4K") is None


def test_recraft_vector_costs_more_than_raster():
    raster = cost.estimate_unit_cost(CONFIG, "recraft", "fast", "1:1", "1K", vector=False)
    vector = cost.estimate_unit_cost(CONFIG, "recraft", "fast", "1:1", "1K", vector=True)
    assert raster == 0.04
    assert vector == 0.08
    assert vector > raster


def test_openai_cost_scales_with_size_multiplier():
    at_1k = cost.estimate_unit_cost(CONFIG, "openai", "fast", "1:1", "1K")
    at_2k = cost.estimate_unit_cost(CONFIG, "openai", "fast", "1:1", "2K")
    assert at_1k == 0.034
    assert at_2k == round(0.034 * 1.5, 4)


def test_total_cost_multiplies_by_n():
    total = cost.estimate_total_cost(CONFIG, "gemini", "fast", "1:1", "1K", n=3)
    assert total == round(0.067 * 3, 4)


def test_guardrail_blocks_when_n_too_high():
    blocked, reason = cost.exceeds_guardrail(CONFIG, n=5, total_cost=0.10)
    assert blocked and "n=5" in reason


def test_guardrail_blocks_when_total_cost_too_high():
    blocked, reason = cost.exceeds_guardrail(CONFIG, n=2, total_cost=1.50)
    assert blocked and "1.50" in reason


def test_guardrail_blocks_when_cost_unknown():
    blocked, reason = cost.exceeds_guardrail(CONFIG, n=1, total_cost=None)
    assert blocked and "non stimabile" in reason


def test_guardrail_allows_small_request():
    blocked, _ = cost.exceeds_guardrail(CONFIG, n=1, total_cost=0.10)
    assert not blocked


def test_cost_for_model_known_in_tier_matches_normal_estimate():
    unit, known = cost.estimate_unit_cost_for_model(CONFIG, "gemini", "pro", "gemini-3-pro-image", "1:1", "2K")
    assert known is True
    assert unit == cost.estimate_unit_cost(CONFIG, "gemini", "pro", "1:1", "2K")


def test_cost_for_unknown_override_model_uses_max_price_of_provider():
    # "gemini-nonexistent" non compare tra i candidate_ids del tier 'fast': il guardrail non
    # deve mai sottostimare, quindi usa il prezzo piu' alto fra tutti i tier del provider.
    unit, known = cost.estimate_unit_cost_for_model(CONFIG, "gemini", "fast", "gemini-nonexistent", "1:1", "1K")
    assert known is False
    expected_max = max(
        v for t in CONFIG["gemini"]["tiers"].values() for v in t["prices_usd"].values() if v is not None
    )
    assert unit == expected_max


def test_cost_for_unknown_openai_model_uses_max_price_of_provider_with_size_multiplier():
    unit, known = cost.estimate_unit_cost_for_model(CONFIG, "openai", "fast", "some-future-model", "1:1", "2K")
    assert known is False
    expected_max = max(v for t in CONFIG["openai"]["tiers"].values() for v in t["prices_usd_estimate"].values())
    assert unit == round(expected_max * CONFIG["openai"]["size_cost_multiplier"]["2K"], 4)


def test_override_to_pricier_model_is_not_priced_as_cheap_tier():
    # --tier lite --model gemini-3-pro-image: non deve essere prezzato come lite
    unit, known = cost.estimate_unit_cost_for_model(CONFIG, "gemini", "lite", "gemini-3-pro-image", "1:1", "1K")
    assert known is False
    assert unit >= CONFIG["gemini"]["tiers"]["pro"]["prices_usd"]["4K"]


def test_cost_for_recraft_fixed_model_is_always_known():
    unit, known = cost.estimate_unit_cost_for_model(CONFIG, "recraft", "fast", "recraftv3", "1:1", "1K", vector=True)
    assert known is True
    assert unit == 0.08
