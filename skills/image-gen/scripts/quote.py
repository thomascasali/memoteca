"""Preventivo (modalita' 'quote'): mai una chiamata di rete, mai una chiamata a pagamento.

La risoluzione del modello usa sempre `allow_network=False`: al massimo legge la cache locale
dei modelli disponibili (se presente e non scaduta), mai un `models.list()`/`GET /v1/models` dal
vivo. Un preventivo deve poter girare senza chiave API e senza connessione.
"""
from __future__ import annotations

import cost
import planning
from providers import get_provider


def pricing_row(
    config: dict,
    label: str,
    provider_name: str,
    tier: str,
    aspect: str,
    size: str,
    use_case: str,
    n: int,
    model_override: str | None = None,
) -> dict:
    extra = planning.build_provider_extra(config, provider_name, tier, use_case, aspect, size)
    vector = bool(extra.get("vector"))
    candidate_ids = planning.candidate_ids_for(config, provider_name, tier)
    provider = get_provider(provider_name)
    model_id, source = provider.resolve_model(candidate_ids, override=model_override, allow_network=False)
    unit_cost, known = cost.estimate_unit_cost_for_model(config, provider_name, tier, model_id, aspect, size, vector=vector)
    total = None if unit_cost is None else round(unit_cost * n, 4)
    return {
        "label": label,
        "provider": provider_name,
        "tier": tier,
        "model": model_id,
        "model_source": source,
        "aspect": aspect,
        "size": size,
        "n": n,
        "unit_cost": unit_cost,
        "total_cost": total,
        "known": known,
        "extra": extra,
        "vector": vector,
    }


def draft_row(config: dict, provider_name: str, aspect: str, use_case: str) -> dict:
    return pricing_row(
        config, "bozza", provider_name, planning.CHEAPEST_TIER, aspect, planning.CHEAPEST_SIZE, use_case, n=1
    )


def final_row(config: dict, provider_name: str, tier: str, aspect: str, size: str, use_case: str, n: int) -> dict:
    return pricing_row(config, "finale", provider_name, tier, aspect, size, use_case, n=n)


def _fmt_cost(value: float | None) -> str:
    return f"${value:.4f}" if value is not None else "n/d"


def format_table(use_case: str, rows: list[dict]) -> str:
    lines = [f"Preventivo — {use_case}"]
    for row in rows:
        known_note = "" if row["known"] else " [modello fuori listino: stima prudente]"
        lines.append(
            f"  {row['label']:<8} {row['provider']}/{row['model']} "
            f"(tier={row['tier']}, {row['aspect']}, {row['size']}, n={row['n']}) "
            f"-> unitario {_fmt_cost(row['unit_cost'])}  totale {_fmt_cost(row['total_cost'])}{known_note}"
        )
    lines.append(
        "  manuale  ChatGPT app o Gemini app, copia-incolla (nessuna API) -> totale $0.0000"
    )
    return "\n".join(lines)
