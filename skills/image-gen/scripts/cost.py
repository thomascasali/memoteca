"""Stima costo e guardrail di spesa. Nessuna dipendenza esterna: solo dict."""
from __future__ import annotations


def _shape_bucket(aspect_ratio: str) -> str:
    try:
        w, h = (float(x) for x in aspect_ratio.split(":"))
    except (ValueError, ZeroDivisionError):
        return "1024x1024"
    if abs(w / h - 1.0) < 0.15:
        return "1024x1024"
    return "1536x1024" if w > h else "1024x1536"


def estimate_unit_cost(config: dict, provider: str, tier: str, aspect_ratio: str, size: str, vector: bool = False) -> float | None:
    """Prezzo stimato per una singola immagine, in USD. None se non stimabile."""
    provider_cfg = config[provider]
    tier_cfg = provider_cfg["tiers"][tier]

    if provider == "gemini":
        return tier_cfg["prices_usd"].get(size)

    if provider == "openai":
        bucket = _shape_bucket(aspect_ratio)
        base = tier_cfg["prices_usd_estimate"].get(bucket)
        if base is None:
            return None
        multiplier = provider_cfg.get("size_cost_multiplier", {}).get(size, 1.0)
        return round(base * multiplier, 4)

    if provider == "recraft":
        key = "vector" if vector else "raster"
        return tier_cfg["prices_usd_estimate"].get(key)

    return None


def _candidate_ids_of(tier_cfg: dict) -> list[str]:
    if "candidate_ids" in tier_cfg:
        return tier_cfg["candidate_ids"]
    if "model" in tier_cfg:  # recraft: un solo modello fisso per tier
        return [tier_cfg["model"]]
    return []


def _max_price_in_tier(tier_cfg: dict) -> float | None:
    prices = tier_cfg.get("prices_usd") or tier_cfg.get("prices_usd_estimate") or {}
    values = [v for v in prices.values() if v is not None]
    return max(values) if values else None


def _max_price_in_provider(config: dict, provider: str, size: str) -> float | None:
    """Prezzo piu' alto fra TUTTI i tier del provider (con il moltiplicatore di size per
    OpenAI): un --model fuori listino puo' essere un modello di un tier piu' caro."""
    provider_cfg = config[provider]
    values = [p for t in provider_cfg["tiers"].values() if (p := _max_price_in_tier(t)) is not None]
    if not values:
        return None
    top = max(values)
    if provider == "openai":
        multiplier = provider_cfg.get("size_cost_multiplier", {}).get(size, 1.0)
        top = round(top * max(multiplier, 1.0), 4)
    return top


def estimate_unit_cost_for_model(
    config: dict, provider: str, tier: str, model_id: str, aspect_ratio: str, size: str, vector: bool = False
) -> tuple[float | None, bool]:
    """Come `estimate_unit_cost`, ma tiene conto di un `--model`/ID risolto fuori dal listino
    del tier nominale (capita con un override esplicito a un modello di un altro tier).

    Ritorna (prezzo, conosciuto). Se il modello non compare tra i candidate_ids del tier
    (o non e' il modello fisso, per Recraft), il prezzo e' il piu' alto fra tutti i tier del
    provider (es. --tier lite --model gemini-3-pro-image non va prezzato come lite): il
    guardrail di spesa non deve mai sottostimare per un modello che non riconosce.
    """
    tier_cfg = config[provider]["tiers"][tier]
    known = model_id in _candidate_ids_of(tier_cfg)
    if known:
        return estimate_unit_cost(config, provider, tier, aspect_ratio, size, vector=vector), True
    return _max_price_in_provider(config, provider, size), False


def estimate_total_cost(config: dict, provider: str, tier: str, aspect_ratio: str, size: str, n: int, vector: bool = False) -> float | None:
    unit = estimate_unit_cost(config, provider, tier, aspect_ratio, size, vector=vector)
    return None if unit is None else round(unit * n, 4)


def exceeds_guardrail(config: dict, n: int, total_cost: float | None) -> tuple[bool, str]:
    """Ritorna (bloccare, motivo). Un costo non stimabile blocca per prudenza."""
    guard = config["cost_guardrail"]
    if n > guard["max_n_without_confirm"]:
        return True, f"n={n} supera il limite di {guard['max_n_without_confirm']} senza --yes"
    if total_cost is None:
        return True, "costo non stimabile per questa combinazione provider/tier/size: richiesto --yes"
    if total_cost > guard["max_total_usd_without_confirm"]:
        return True, f"costo stimato ${total_cost:.2f} supera il limite di ${guard['max_total_usd_without_confirm']:.2f} senza --yes"
    return False, ""
