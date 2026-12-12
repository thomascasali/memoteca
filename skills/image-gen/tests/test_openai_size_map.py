"""Ogni size in config/models.json -> openai.size_map deve rispettare i vincoli di gpt-image-2
documentati in hex/claude-image-generation (references/api-details.md): entrambi i lati multipli
di 16, lato massimo 3840, rapporto lato-lungo/lato-corto <= 3:1, area totale tra 655.360 e
8.294.400 px. Un valore che li viola verrebbe rifiutato dall'API in modo poco chiaro."""
import json
from pathlib import Path

CONFIG = json.loads((Path(__file__).resolve().parent.parent / "config" / "models.json").read_text(encoding="utf-8"))

MIN_AREA = 655360
MAX_AREA = 8294400
MAX_EDGE = 3840
MAX_RATIO = 3.0


def _check(wh: str) -> tuple[bool, str]:
    w, h = (int(x) for x in wh.split("x"))
    problems = []
    if w % 16 != 0 or h % 16 != 0:
        problems.append("non multiplo di 16")
    if max(w, h) > MAX_EDGE:
        problems.append(f"lato massimo {max(w, h)} > {MAX_EDGE}")
    area = w * h
    if not (MIN_AREA <= area <= MAX_AREA):
        problems.append(f"area {area} fuori da [{MIN_AREA}, {MAX_AREA}]")
    ratio = max(w, h) / min(w, h)
    if ratio > MAX_RATIO:
        problems.append(f"rapporto {ratio:.3f} > {MAX_RATIO}")
    return (not problems, "; ".join(problems))


def test_every_size_map_entry_is_valid_for_gpt_image_2():
    size_map = CONFIG["openai"]["size_map"]
    failures = []
    for aspect, sizes in size_map.items():
        if aspect.startswith("_"):
            continue
        for size_label, wh in sizes.items():
            ok, why = _check(wh)
            if not ok:
                failures.append(f"{aspect}/{size_label} = {wh}: {why}")
    assert not failures, "\n".join(failures)


def test_legacy_fixed_sizes_are_the_three_openai_accepts():
    assert set(CONFIG["openai"]["legacy_fixed_sizes"]) == {"1024x1024", "1536x1024", "1024x1536"}
