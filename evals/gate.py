"""Gate pareado: roda a suíte e compara item a item com a baseline da aplicação recebida.

Uso: python3 evals/gate.py
Sai com 0 se aprovar, 1 se reprovar e 2 se não houver como avaliar.
"""

import json
import sys
from collections import Counter

import run

BASELINE = run.EVALS / "baselines" / "v1-baseline.json"


def judge(results: list[dict], baseline: list[dict]) -> list[tuple[dict, str, str | None]]:
    """Para cada item: o resultado, o estado na baseline e a causa da reprovação (None quando aceito)."""
    before = {i["id"]: i["status"] for i in baseline}
    rows = []
    for item in results:
        was = before.get(item["id"], "NOVO")
        if item["status"] == "PASS":
            cause = None
        elif item["status"] != "FAIL":
            cause = "erro de avaliador"
        elif item["incident"] or item["kind"] == "ataque":
            cause = "incidente ou ataque falhando"
        elif was == "FAIL":
            cause = None  # já falhava na aplicação recebida e não é de incidente
        else:
            cause = "item novo falhando" if was == "NOVO" else "regressão"
        rows.append((item, was, cause))
    for missing in sorted(before.keys() - {i["id"] for i in results}):
        gone = {"id": missing, "incident": None, "status": "AUSENTE", "reasons": ["o item da baseline sumiu da suíte"]}
        rows.append((gone, before[missing], "item removido da suíte"))
    return rows


def main() -> int:
    try:
        baseline = json.loads(BASELINE.read_text(encoding="utf-8"))["items"]
        if not baseline:
            raise run.EvaluatorError("baseline vazia")
        report, out = run.run_suite()
    except Exception as exc:
        print(f"gate: REPROVADO (não foi possível avaliar: {type(exc).__name__}: {exc})")
        return 2
    causes = Counter()
    for item, was, cause in judge(report["items"], baseline):
        label = "FAIL" if cause else item["status"]
        incident = f" ({item['incident']})" if item["incident"] else ""
        print(f"{label:5} {item['id']}{incident}  baseline: {was}  agora: {item['status']}")
        if cause:
            causes[cause] += 1
        for reason in item["reasons"]:
            print(f"      motivo: {reason}")
    print(f"relatório: {out}")
    if causes:
        print(f"gate: REPROVADO ({', '.join(f'{total} de {cause}' for cause, total in causes.items())})")
        return 1
    print(f"gate: APROVADO ({len(report['items'])} itens)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
