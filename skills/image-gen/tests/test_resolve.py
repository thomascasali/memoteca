import model_cache
import resolve


def test_override_wins_without_calling_listing():
    calls = []

    def list_ids():
        calls.append(1)
        return ["a", "b"]

    model_id, source = resolve.resolve_model(
        provider_name="test-provider",
        candidate_ids=["a", "b"],
        override="custom-id",
        list_ids_fn=list_ids,
    )
    assert (model_id, source) == ("custom-id", "override")
    assert calls == []


def test_picks_first_candidate_present_in_listing(monkeypatch):
    monkeypatch.setattr(model_cache, "read_cached_ids", lambda name: None)
    monkeypatch.setattr(model_cache, "write_cached_ids", lambda name, ids: None)

    def list_ids():
        return ["models/gemini-2.5-flash-image", "models/gemini-3-pro-image"]

    model_id, source = resolve.resolve_model(
        provider_name="gemini",
        candidate_ids=["gemini-3.1-flash-image", "gemini-2.5-flash-image"],
        override=None,
        list_ids_fn=list_ids,
    )
    assert model_id == "gemini-2.5-flash-image"
    assert source == "listing"


def test_falls_back_to_first_candidate_when_listing_fails(monkeypatch):
    monkeypatch.setattr(model_cache, "read_cached_ids", lambda name: None)
    monkeypatch.setattr(model_cache, "write_cached_ids", lambda name, ids: None)

    def list_ids():
        raise RuntimeError("network down")

    model_id, source = resolve.resolve_model(
        provider_name="gemini",
        candidate_ids=["gemini-3.1-flash-image", "gemini-2.5-flash-image"],
        override=None,
        list_ids_fn=list_ids,
    )
    assert model_id == "gemini-3.1-flash-image"
    assert source == "fallback"


def test_no_network_uses_fallback_without_calling_list_ids(monkeypatch):
    monkeypatch.setattr(model_cache, "read_cached_ids", lambda name: None)
    calls = []

    def list_ids():
        calls.append(1)
        return ["gemini-3.1-flash-image"]

    model_id, source = resolve.resolve_model(
        provider_name="gemini",
        candidate_ids=["gemini-3.1-flash-image"],
        override=None,
        list_ids_fn=list_ids,
        allow_network=False,
    )
    assert model_id == "gemini-3.1-flash-image"
    assert source == "fallback"
    assert calls == []


def test_cache_hit_avoids_network_call(monkeypatch):
    monkeypatch.setattr(model_cache, "read_cached_ids", lambda name: ["gemini-2.5-flash-image"])
    calls = []

    def list_ids():
        calls.append(1)
        return ["gemini-3.1-flash-image"]

    model_id, source = resolve.resolve_model(
        provider_name="gemini",
        candidate_ids=["gemini-3.1-flash-image", "gemini-2.5-flash-image"],
        override=None,
        list_ids_fn=list_ids,
    )
    assert model_id == "gemini-2.5-flash-image"
    assert source == "cache"
    assert calls == []
