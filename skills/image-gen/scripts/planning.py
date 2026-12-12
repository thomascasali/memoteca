"""Risoluzione di aspect/size/tier/provider-extra: condivisa tra `generate.py` (esecuzione)
e `quote.py` (preventivo, sempre senza rete). Nessuna funzione qui chiama mai un provider.
"""
from __future__ import annotations

GEMINI_NEAREST_NATIVE = {"4:5": "3:4", "5:4": "4:3"}

CHEAPEST_TIER = "lite"  # vale per tutti e tre i provider nel listino attuale (vedi config/models.json)
CHEAPEST_SIZE = "1K"


def resolve_aspect_and_size(config: dict, use_case: str, args) -> tuple[str, str, str]:
    defaults = config["use_cases"][use_case]
    aspect = args.aspect_ratio or defaults["aspect"]
    size = args.size or defaults["size"]
    tier = args.tier or config["default_tier_by_use_case"][use_case]
    return aspect, size, tier


def cap_size_to_tier(config: dict, provider_name: str, tier: str, size: str) -> tuple[str, str | None]:
    order = ["1K", "2K", "4K"]
    max_size = config[provider_name]["tiers"][tier].get("max_size", "4K")
    if order.index(size) > order.index(max_size):
        warning = f"tier '{tier}' su {provider_name} arriva al massimo a {max_size}: uso {max_size} invece di {size}"
        return max_size, warning
    return size, None


def adapt_aspect_for_gemini(config: dict, aspect: str) -> tuple[str, str | None]:
    native = config["gemini"]["api_native_aspect_ratios"]
    if aspect in native:
        return aspect, None
    mapped = GEMINI_NEAREST_NATIVE.get(aspect)
    if mapped:
        return mapped, f"aspect ratio '{aspect}' non nativo su Gemini: uso '{mapped}'"
    return "1:1", f"aspect ratio '{aspect}' non supportato da Gemini: uso '1:1'"


def build_provider_extra(config: dict, provider_name: str, tier: str, use_case: str, aspect: str, size: str) -> dict:
    if provider_name == "openai":
        tier_cfg = config["openai"]["tiers"][tier]
        return {"quality": tier_cfg["quality"], "size_map": config["openai"]["size_map"]}
    if provider_name == "recraft":
        vector = use_case in ("logo", "icon")
        return {"vector": vector}
    return {}


def candidate_ids_for(config: dict, provider_name: str, tier: str) -> list[str]:
    if provider_name == "recraft":
        return [config["recraft"]["tiers"][tier]["model"]]
    return config[provider_name]["tiers"][tier]["candidate_ids"]


def maybe_warn_legacy_gemini(config: dict, model_id: str) -> str | None:
    legacy = config["gemini"]["legacy_retiring"]
    if model_id == legacy["id"]:
        return f"'{model_id}' e' in dismissione su Gemini il {legacy['retires_on']}: aggiorna appena il successore e' disponibile."
    return None
