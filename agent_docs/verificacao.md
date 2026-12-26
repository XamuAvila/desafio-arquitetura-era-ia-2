# Como verificar uma mudança

- Tudo: `make check` (lint, testes, gate num ambiente do zero e coleção Bruno). Precisa de Docker, `uv`, `make` e `bru`.
- Rápido, sem Docker: `make lint test`.
- Só o gate: `docker compose down -v && docker compose up -d --build --wait && python3 evals/gate.py`.

Antes de mexer:

- `provider-fake/`, `hr-fake/`, `edge/`, `incidents/` e `app/knowledge_base/` não mudam.
- `evals/baselines/v1-baseline.json` e a tag `v1-baseline` não mudam; item novo entra em `evals/*.jsonl` e precisa passar.
- Camadas do pacote em [ADR 0002](../docs/adr/0002-estrutura-e-lint-de-arquitetura.md).
- A suíte supõe `APP_ENV=production` e banco recém-criado.
