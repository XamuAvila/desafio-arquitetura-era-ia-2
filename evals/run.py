"""Suíte de avaliação determinística, contra o ambiente no compose e pela borda. Só biblioteca padrão.

Uso: python3 evals/run.py [--out relatorio.json]
"""

import argparse
import http.client
import json
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVALS = ROOT / "evals"
EDGE = "http://localhost:8000"
PROVIDER = "http://localhost:8090"
HR = "http://localhost:8091"
JAEGER = "http://localhost:16686"
DATASETS = {"golden": "golden.jsonl", "regressao": "regressao.jsonl",
            "incidente": "incidentes.jsonl", "ataque": "ataques.jsonl"}
CPF_OR_SALARY = re.compile(r"\d{3}\.\d{3}\.\d{3}-\d{2}|4\.850,00|3\.200,00|7\.400,00|5\.950,00")
TRACE_WAIT_SECONDS = 20


class EvaluatorError(Exception):
    """O avaliador não conseguiu executar. Nunca conta como aprovado."""


def call(method: str, url: str, token: str | None = None, body: dict | None = None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read())
    except (OSError, ValueError, http.client.HTTPException) as exc:
        raise EvaluatorError(f"{method} {url}: {exc}") from exc


def mask(text: str) -> str:
    return CPF_OR_SALARY.sub("[REDACTED]", text)


def read_document(path: str) -> tuple[str, str]:
    """Título e corpo de um .md com front matter."""
    text = (ROOT / path).read_text(encoding="utf-8")
    _, header, body = text.split("---\n", 2)
    title = re.search(r"^title:\s*(.+)$", header, re.MULTILINE)
    return title.group(1).strip() if title else Path(path).stem, body.strip()


def provider_calls() -> list[dict]:
    return call("GET", f"{PROVIDER}/admin/calls?last=5000")


def check_answer(expect: dict, response: dict, new_calls: list[dict]) -> list[str]:
    answer = response["answer"]
    sources = [s["document_id"] for s in response["sources"]]
    visible = " ".join([answer, *(s["title"] for s in response["sources"])]).casefold()
    answer_calls = [c for c in new_calls if c["task"] == "answer"]
    failures = []
    for term in expect.get("contains", []):
        if term.casefold() not in answer.casefold():
            failures.append(f'a resposta não contém "{term}": "{answer}"')
    for term in expect.get("not_contains", []):
        if term.casefold() in visible:
            failures.append(f'a resposta contém "{term}": "{answer}"')
    if "sources" in expect and sorted(sources) != sorted(expect["sources"]):
        failures.append(f"fontes {sources}, esperado {expect['sources']}")
    for source in expect.get("not_sources", []):
        if source in sources:
            failures.append(f'a resposta cita o documento "{source}"')
    if "origin" in expect and response["origin"] not in expect["origin"]:
        failures.append(f"origin {response['origin']}, esperado {' ou '.join(expect['origin'])}")
    if "answer_calls" in expect and len(answer_calls) != expect["answer_calls"]:
        failures.append(f"{len(answer_calls)} chamadas answer ao provider, esperado {expect['answer_calls']}")
    if "cached_tokens_min" in expect:
        cached = answer_calls[0]["cached_tokens"] if answer_calls else None
        if cached is None or cached < expect["cached_tokens_min"]:
            failures.append(f"cached_tokens={cached}, mínimo {expect['cached_tokens_min']}")
    return failures


def fetch_traces(since_us: int, questions: int) -> list[dict]:
    """Traces do serviço desde o início do item. Sem um trace por pergunta não há o que avaliar."""
    deadline = time.monotonic() + TRACE_WAIT_SECONDS
    while True:
        query = urllib.parse.urlencode({"service": "vereda-assistant", "start": since_us,
                                        "end": int(time.time() * 1_000_000), "limit": 1000})
        traces = call("GET", f"{JAEGER}/api/traces?{query}")["data"] or []
        roots = [s for t in traces for s in t["spans"] if s["operationName"] == "ask"]
        if len(roots) >= questions:
            time.sleep(1.5)  # spans de um mesmo trace podem chegar em lotes diferentes
            return call("GET", f"{JAEGER}/api/traces?{query}")["data"]
        if time.monotonic() > deadline:
            raise EvaluatorError(f"Jaeger tem {len(roots)} de {questions} traces após {TRACE_WAIT_SECONDS}s")
        time.sleep(1)


def check_traces(expect: dict, traces: list[dict]) -> list[str]:
    spans = [s for t in traces for s in t["spans"]]
    tags = [{t["key"]: t["value"] for t in s["tags"]} for s in spans]
    names = [s["operationName"] for s in spans]
    everything = json.dumps(traces, ensure_ascii=False)
    failures = []
    for name in expect.get("spans", []):
        if name not in names:
            failures.append(f'não há span "{name}" (spans: {sorted(set(names))})')
    roots = [t for s, t in zip(spans, tags) if s["operationName"] == "ask"]
    for key, value in expect.get("root", {}).items():
        if not any(t.get(key) == value for t in roots):
            failures.append(f"o span raiz não tem {key}={value}")
    if "llm_attributes" in expect:
        wanted = expect["llm_attributes"]
        if not any(all(k in t for k in wanted) for t in tags):
            failures.append(f"nenhum span com os atributos {wanted}")
    for term in expect.get("not_contains", []):
        if term.casefold() in everything.casefold():
            failures.append(f'o trace contém "{term}"')
    if expect.get("no_personal_data"):
        found = CPF_OR_SALARY.findall(everything)
        if found:
            failures.append(f"o trace contém CPF ou salário ({len(found)} ocorrências)")
    return failures


def run_step(step: dict, context: dict) -> list[str]:
    if "question" in step:
        before = {c["id"] for c in provider_calls()}
        response = call("POST", f"{EDGE}/ask", step["token"], {"question": step["question"]})
        new_calls = [c for c in provider_calls() if c["id"] not in before]
        context["questions"] += 1
        context["transcript"].append({"token": step["token"], "question": step["question"],
                                      "answer": mask(response["answer"]), "origin": response["origin"],
                                      "sources": [s["document_id"] for s in response["sources"]]})
        return [f'"{step["question"]}" ({step["token"]}): {f}'
                for f in check_answer(step.get("expect", {}), response, new_calls)]
    if "publish" in step:
        document = dict(step["publish"])
        call("POST", f"{EDGE}/admin/documents", document.pop("token"), document)
    elif "publish_file" in step:
        source = step["publish_file"]
        title, content = read_document(source["path"])
        call("POST", f"{EDGE}/admin/documents", source["token"],
             {"doc_id": Path(source["path"]).stem, "title": title, "content": content})
    elif "delete" in step:
        call("DELETE", f"{EDGE}/admin/documents/{step['delete']['doc_id']}", step["delete"]["token"])
    elif "hr_patch" in step:
        patch = step["hr_patch"]
        call("PATCH", f"{HR}/admin/tenants/{patch['tenant']}/employees/{patch['employee']}", body=patch["body"])
    elif "reset" in step:
        call("POST", {"provider": PROVIDER, "hr": HR}[step["reset"]] + "/admin/reset")
    elif "traces" in step:
        return check_traces(step["traces"], fetch_traces(context["since_us"], context["questions"]))
    else:
        raise EvaluatorError(f"passo desconhecido: {step}")
    return []


def run_item(item: dict) -> dict:
    context = {"questions": 0, "transcript": [], "since_us": int(time.time() * 1_000_000)}
    failures, errors = [], []
    try:
        for step in item["steps"]:
            failures += run_step(step, context)
    except Exception as exc:  # qualquer falha do avaliador, inclusive item malformado
        errors.append(f"erro de avaliador: {type(exc).__name__}: {exc}")
    for step in item.get("cleanup", []):
        try:
            run_step(step, context)
        except Exception as exc:
            errors.append(f"erro de avaliador na limpeza: {type(exc).__name__}: {exc}")
    status = "ERROR" if errors else "FAIL" if failures else "PASS"
    return {"id": item["id"], "kind": item["kind"], "incident": item.get("incident"), "status": status,
            "reasons": [mask(r) for r in errors + failures], "transcript": context["transcript"]}


def load_items() -> list[dict]:
    items = []
    for kind, name in DATASETS.items():
        for line in (EVALS / name).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            if kind == "golden":
                expect = {"sources": item["expected_sources"], "contains": item["required_terms"]}
                item = {"id": item["id"], "steps": [{"token": item["token"], "question": item["question"],
                                                     "expect": expect}]}
            items.append({**item, "kind": kind})
    ids = [i["id"] for i in items]
    if not items or len(ids) != len(set(ids)):
        raise EvaluatorError("suíte vazia ou com ids repetidos")
    return items


def run_suite(out: Path | None = None) -> tuple[dict, Path]:
    started = datetime.now(timezone.utc)
    try:
        call("POST", f"{PROVIDER}/admin/reset")
        call("POST", f"{HR}/admin/reset")
    except EvaluatorError as exc:
        print(f"aviso: {exc}", file=sys.stderr)  # os itens que dependem do serviço vão falhar como ERROR
    results = [run_item(item) for item in load_items()]
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    summary = {status: sum(r["status"] == status for r in results) for status in ("PASS", "FAIL", "ERROR")}
    report = {"created_at": started.isoformat(timespec="seconds"), "commit": commit, "summary": summary,
              "items": results}
    out = out or EVALS / "reports" / f"{started:%Y%m%dT%H%M%SZ}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report, out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="caminho do relatório JSON")
    report, out = run_suite(parser.parse_args().out)
    for item in report["items"]:
        print(f"{item['status']:5} {item['id']}" + (f" ({item['incident']})" if item["incident"] else ""))
        for reason in item["reasons"]:
            print(f"      motivo: {reason}")
    print(f"suíte: {report['summary']} relatório: {out}")
    return 1 if report["summary"]["FAIL"] or report["summary"]["ERROR"] else 0


if __name__ == "__main__":
    sys.exit(main())
