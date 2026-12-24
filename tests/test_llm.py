import pytest

from oppcheck.llm import LLM, MockBackend, OfflineCacheMiss


def make_config(tmp_path, offline=False):
    return {
        "llm": {
            "provider": "mock",
            "models": {"mock": {"fast": "mock-fast", "strong": "mock-strong"}},
            "temperature": 0,
            "requests_per_minute": 60,
            "max_retries": 0,
            "cache_dir": str(tmp_path / "cache"),
            "offline": offline,
        }
    }


def test_mock_response_and_cache(tmp_path):
    backend = MockBackend(responder=lambda s, p: '{"ok": true}')
    llm = LLM(make_config(tmp_path), backend=backend)

    first = llm.complete("hello", tag="t1")
    second = llm.complete("hello", tag="t1")

    assert first.json() == {"ok": True}
    assert not first.cached and second.cached
    assert len(backend.calls) == 1  # second call served from cache


def test_tiers_use_different_models(tmp_path):
    backend = MockBackend()
    llm = LLM(make_config(tmp_path), backend=backend)
    llm.complete("a", tier="fast")
    llm.complete("b", tier="strong")
    assert [c["model"] for c in backend.calls] == ["mock-fast", "mock-strong"]


def test_offline_mode_refuses_cache_miss(tmp_path):
    llm = LLM(make_config(tmp_path, offline=True), backend=MockBackend())
    with pytest.raises(OfflineCacheMiss):
        llm.complete("never seen")


def test_json_fences_are_tolerated(tmp_path):
    backend = MockBackend(responder=lambda s, p: '```json\n{"x": 1}\n```')
    llm = LLM(make_config(tmp_path), backend=backend)
    assert llm.complete("q").json() == {"x": 1}


def test_call_log_written(tmp_path):
    log = tmp_path / "calls.jsonl"
    llm = LLM(make_config(tmp_path), backend=MockBackend(), call_log=log)
    llm.complete("q", tag="extractor")
    assert '"tag": "extractor"' in log.read_text()
