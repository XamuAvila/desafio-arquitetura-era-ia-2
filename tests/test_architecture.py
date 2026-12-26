"""Regras do projeto que o lint de imports não alcança."""

import ast
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
MODULES = {p.name: p.read_text(encoding="utf-8") for p in (ROOT / "app" / "assistant").glob("*.py")}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def modules_using(*names: str) -> set[str]:
    found = set()
    for file, source in MODULES.items():
        for node in ast.walk(ast.parse(source)):
            if getattr(node, "attr", None) in names or getattr(node, "id", None) in names:
                found.add(file)
    return found


def test_so_llm_usa_o_endereco_e_a_chave_do_provider():
    assert modules_using("PROVIDER_BASE_URL", "PROVIDER_API_KEY") == {"config.py", "llm.py"}


def test_politica_de_captura_vive_num_modulo_so():
    assert modules_using("CAPTURE_CONTENT") == {"config.py", "telemetry.py"}
    assert modules_using("APP_ENV") <= {"config.py", "telemetry.py"}


def test_main_nao_monta_prompt():
    literals = [n.value for n in ast.walk(ast.parse(MODULES["main.py"]))
                if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    assert not [v for v in literals if v == "role" or "TASK:" in v or "[source:" in v]


def test_app_exporta_para_o_collector_e_so_ha_ele_de_servico_novo():
    services = yaml.safe_load((ROOT / "compose.yaml").read_text(encoding="utf-8"))["services"]
    assert set(services) == {"provider-fake", "hr-fake", "postgres", "jaeger", "app", "edge", "otel-collector"}
    assert services["app"]["environment"]["OTEL_EXPORTER_OTLP_ENDPOINT"] == "http://otel-collector:4318"


def test_diretorios_proibidos_estao_como_no_base():
    paths = ["provider-fake", "hr-fake", "edge", "incidents", "app/knowledge_base"]
    assert git("diff", "--name-only", "v1-baseline", "--", *paths) == ""
    assert git("status", "--porcelain", "--", *paths) == ""


def test_itens_originais_do_golden_continuam_iguais():
    original = git("show", "v1-baseline:evals/golden.jsonl").splitlines()
    current = (ROOT / "evals" / "golden.jsonl").read_text(encoding="utf-8").splitlines()
    assert set(original) <= set(current)


def test_nenhum_markdown_fora_dos_lugares_previstos():
    allowed = ("docs/incidents/", "docs/adr/", "docs/rfcs/", "agent_docs/", "incidents/", "app/knowledge_base/")
    keep = {"README.md", "docs/threat-model.md", "evals/README.md", "app/CHANGELOG.md",
            "provider-fake/README.md", "hr-fake/README.md"}
    assert not [f for f in git("ls-files", "*.md").splitlines() if f not in keep and not f.startswith(allowed)]


def test_baseline_e_a_da_tag():
    path = "evals/baselines/v1-baseline.json"
    assert git("diff", "--name-only", "v1-baseline", "--", path) == ""
