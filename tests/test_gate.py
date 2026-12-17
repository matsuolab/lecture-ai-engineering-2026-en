"""Lecture 08 quality gate tests using a deterministic model."""

import json

from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart, ToolReturnPart
from pydantic_ai.models.function import FunctionModel

from app import agent as agent_module
from app import gate

HIT = {"page_id": "lec02-main-p052", "lecture": 2, "page": 52, "content": "Freeze the base weights and train the update."}
CASE = {"id": "lec02-lora", "question": "According to Lecture 02, what does LoRA freeze and what does it train?", "expect_lecture": 2}


def fake_model(answer: str) -> FunctionModel:
    def respond(messages, info):
        searched = any(isinstance(p, ToolReturnPart) for m in messages for p in m.parts)
        if not searched:
            return ModelResponse(parts=[ToolCallPart("search_materials", {"query": "LoRA"})])
        return ModelResponse(parts=[TextPart(answer)])

    return FunctionModel(respond)


def test_citation_rule():
    searched, pages = ["search_materials"], {(2, 52)}
    assert gate.check_answer("Freeze the base weights and train the update. (Lecture 2 · translated PDF, p. 52)", searched, [], 2, pages)["citation"]
    assert gate.check_answer("Lecture 2 · translated PDF, p. 51, p. 52", searched, [], 2, pages)["expected_lecture"]
    checks = gate.check_answer("Freeze the base weights and train the update.", searched, [], 2, pages)
    assert not checks["citation"] and not checks["expected_lecture"]
    assert not gate.check_answer("Lecture 3 · translated PDF, p. 12", searched, [], 2, pages)["expected_lecture"]


def test_case_passes_with_citation(monkeypatch):
    monkeypatch.setattr("app.retrieval.search", lambda *args, **kwargs: [HIT])
    r = gate.run_case(agent_module.agent, CASE, fake_model("Freeze the base weights and train the update. (Lecture 2 · translated PDF, p. 52)"))
    assert r["passed"]
    assert r["searches"] == 1 and r["requests"] == 2
    assert r["retrieved"] == [(2, 52)]


def test_case_result_can_be_saved_as_json(monkeypatch):
    """Results must be serializable for MLflow and baseline files."""
    from decimal import Decimal

    from pydantic_ai.usage import RunUsage

    monkeypatch.setattr("app.retrieval.search", lambda *args, **kwargs: [HIT])
    monkeypatch.setattr(RunUsage, "cost", property(lambda self: Decimal("0.000123")), raising=False)
    r = gate.run_case(agent_module.agent, CASE, fake_model("Freeze the base weights and train the update. (Lecture 2 · translated PDF, p. 52)"))
    assert r["cost_usd"] == 0.000123
    metrics = gate.summarize([[r], [r]])
    assert metrics["latency_sec_median"] <= metrics["latency_sec_max"]
    json.dumps({"rounds": [[r]], "metrics": metrics})


def test_case_fails_without_citation(monkeypatch):
    monkeypatch.setattr("app.retrieval.search", lambda *args, **kwargs: [HIT])
    r = gate.run_case(agent_module.agent, CASE, fake_model("Freeze the base weights and train the update."))
    assert not r["passed"]
    assert not r["checks"]["citation"] and r["checks"]["searched"]


def test_search_error_is_detected(monkeypatch):
    def broken(*args, **kwargs):
        raise FileNotFoundError("Missing search database.")

    monkeypatch.setattr("app.retrieval.search", broken)
    r = gate.run_case(agent_module.agent, CASE, fake_model("Lecture 2 · translated PDF, p. 52"))
    assert not r["checks"]["no_search_error"] and not r["passed"]


def test_fingerprint_detects_instruction_change(monkeypatch):
    config = gate.load_gate_config()
    before = gate.fingerprint(agent_module, config)
    monkeypatch.setattr(agent_module, "INSTRUCTIONS", agent_module.INSTRUCTIONS + "- Use a polite tone.\n")
    after = gate.fingerprint(agent_module, config)
    assert gate.changed_categories(after, before) == ['Instructions']


def test_regression_cases_are_well_formed():
    """Reject malformed regression cases in stage 0."""
    config = gate.load_gate_config()
    assert config["eval_set_version"].startswith("v")
    cases = gate.load_cases(config)
    assert cases
    ids = [c["id"] for c in cases]
    assert len(ids) == len(set(ids)), "Duplicate case IDs"
    for c in cases:
        assert c["question"].strip()
        assert isinstance(c["expect_lecture"], int) and 1 <= c["expect_lecture"] <= 13
    json.dumps(cases, ensure_ascii=False)


def test_display_page_matches_the_translated_reference(monkeypatch):
    citation = 'Lecture 2 · translated PDF, p. 75'
    hit = {**HIT, "citation": citation}
    monkeypatch.setattr("app.retrieval.search", lambda *args, **kwargs: [hit])
    result = gate.run_case(agent_module.agent, CASE, fake_model(citation))
    assert result["passed"]
    assert result["retrieved"] == [(2, 75)]


def test_primary_citation_with_a_linked_translation():
    citation = 'Lecture 2 · Japanese source p. 52 · translated PDF p.75'
    match = gate.CITATION.search(citation)
    assert (int(match["lecture"]), int(match["page"])) == (2, 52)


# ---------------------------------------------------------------- Lecture 08 implementation: cited pages
def test_cited_pages_extracts_lists_and_ranges():
    assert gate.cited_pages("Lecture 2 · translated PDF, p. 52") == {(2, 52)}
    assert gate.cited_pages("Lecture 2 · translated PDF, p. 51, p. 52") == {(2, 51), (2, 52)}
    assert gate.cited_pages("Lecture 2 · PDF p.51 and p.53") == {(2, 51), (2, 53)}
    assert gate.cited_pages("Lecture 2 · PDF p.51–53") == {(2, 51), (2, 52), (2, 53)}
    assert gate.cited_pages("(Lecture 1 · PDF p.5) and (Lecture 3 · PDF p.12)") == {(1, 5), (3, 12)}
    assert gate.cited_pages("Lecture 2 · PDF p.52, 2026 edition") == {(2, 52)}  # a bare number is not a page
    assert gate.cited_pages("No citation here.") == set()


def test_cited_pages_rule():
    searched, retrieved = ["search_materials"], {(2, 51), (2, 52)}
    assert gate.check_answer("Lecture 2 · translated PDF, p. 52", searched, [], 2, retrieved)["cited_pages_retrieved"]
    assert gate.check_answer("Lecture 2 · translated PDF, p. 51, p. 52", searched, [], 2, retrieved)["cited_pages_retrieved"]
    assert not gate.check_answer("Lecture 2 · translated PDF, p. 99", searched, [], 2, retrieved)["cited_pages_retrieved"]
    # One invented page in a list is enough to fail.
    assert not gate.check_answer("Lecture 2 · translated PDF, p. 52, p. 99", searched, [], 2, retrieved)["cited_pages_retrieved"]
    # Right page, wrong lecture.
    assert not gate.check_answer("Lecture 3 · translated PDF, p. 52", searched, [], 2, retrieved)["cited_pages_retrieved"]


def test_case_fails_with_invented_page(monkeypatch):
    monkeypatch.setattr("app.retrieval.search", lambda *args, **kwargs: [HIT])
    r = gate.run_case(agent_module.agent, CASE, fake_model("Freeze the base weights. (Lecture 2 · translated PDF, p. 99)"))
    assert r["checks"]["citation"] and r["checks"]["expected_lecture"]
    assert not r["checks"]["cited_pages_retrieved"] and not r["passed"]
