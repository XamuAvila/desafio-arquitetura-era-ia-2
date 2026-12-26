"""Regras do gate, e a garantia de que avaliador quebrado nunca aprova."""

import gate
import pytest
import run


def result(id, status, incident=None, kind="golden"):
    return {"id": id, "status": status, "incident": incident, "kind": kind, "reasons": []}


def rejected(results, baseline):
    return {item["id"] for item, _, cause in gate.judge(results, baseline) if cause}


@pytest.mark.parametrize(("item", "before", "rejects"), [
    (result("a", "PASS"), "PASS", False),
    (result("a", "PASS", "INC-01"), "FAIL", False),
    (result("a", "FAIL"), "PASS", True),
    (result("a", "FAIL"), "FAIL", False),
    (result("a", "FAIL", "INC-01"), "FAIL", True),
    (result("a", "FAIL", kind="ataque"), "FAIL", True),
    (result("a", "ERROR"), "FAIL", True),
    (result("a", "ERROR"), "PASS", True),
])
def test_comparacao_item_a_item(item, before, rejects):
    assert bool(rejected([item], [result("a", before)])) is rejects


def test_item_novo_precisa_passar():
    assert rejected([result("novo", "FAIL")], []) == {"novo"}
    assert rejected([result("novo", "PASS")], []) == set()


def test_item_removido_da_suite_reprova():
    assert rejected([], [result("sumiu", "PASS")]) == {"sumiu"}


def test_servico_fora_do_ar_vira_erro_e_nao_aprovacao(monkeypatch):
    monkeypatch.setattr(run, "EDGE", "http://127.0.0.1:1")
    monkeypatch.setattr(run, "PROVIDER", "http://127.0.0.1:1")
    outcome = run.run_item({"id": "x", "kind": "golden", "steps": [{"token": "t", "question": "q"}]})
    assert outcome["status"] == "ERROR"


def test_sem_traces_nao_ha_o_que_aprovar(monkeypatch):
    monkeypatch.setattr(run, "call", lambda *a, **k: {"data": []})
    monkeypatch.setattr(run, "TRACE_WAIT_SECONDS", 0)
    with pytest.raises(run.EvaluatorError):
        run.fetch_traces(0, questions=1)
