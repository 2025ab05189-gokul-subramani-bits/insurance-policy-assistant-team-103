"""Functional tests: run every use case / negative test through the real
application (real embeddings, real Chroma index) and assert intent + citation.
Also covers failure paths: empty index and an unreachable LLM endpoint."""
import pytest

from insurebot import ingest
from insurebot.dialogue import InsuranceAssistant
from insurebot.scenarios import USE_CASES, NEGATIVE_TESTS


@pytest.fixture(scope="session", autouse=True)
def index():
    ingest.build_index()


@pytest.fixture
def bot():
    return InsuranceAssistant(log=False)


@pytest.mark.parametrize("case", USE_CASES + NEGATIVE_TESTS, ids=lambda c: c["id"])
def test_scenario(case, bot):
    for turn in case["turns"]:
        r = bot.respond(turn["user"])
        assert r.intent == turn["intent"], (turn["user"], r.text)
        if "cite" in turn:
            assert r.citations and r.citations[0] == turn["cite"], (turn["user"], r.citations)


def test_context_is_retained_across_turns(bot):
    bot.respond("Is maternity covered under the health plan?")
    assert bot.state.active_policy == "HEALTH" and bot.state.last_topic == "Maternity Benefit"
    r = bot.respond("Is there a waiting period for that?")
    assert "Maternity Benefit" in r.trace["retrieval_query"]       # coreference resolved
    assert "36 months" in r.text


def test_reset_clears_state(bot):
    bot.respond("Is maternity covered under the health plan?")
    bot.respond("reset")
    assert bot.state.active_policy is None and bot.state.last_citations == []


def test_llm_failure_falls_back_to_extractive(monkeypatch, bot):
    from insurebot import generator as gen
    monkeypatch.setattr(gen.SETTINGS, "llm_base_url", "http://127.0.0.1:9/v1")
    monkeypatch.setattr(gen.SETTINGS, "llm_timeout_s", 2.0)
    bot.generator = gen.LLMGenerator()
    r = bot.respond("Does the health policy cover maternity expenses?")
    assert r.intent == "answer" and r.citations[0] == "HEALTH-2.6"
    assert r.trace["backend"] == "extractive"
    assert "LLM call failed" in r.trace["generator_notes"][0]


def test_empty_index_raises_clear_error(monkeypatch, tmp_path):
    from insurebot import retriever
    monkeypatch.setattr(retriever.SETTINGS, "chroma_dir", tmp_path)
    with pytest.raises(retriever.RetrievalError, match="Run `python -m insurebot.ingest`"):
        retriever.Retriever()
