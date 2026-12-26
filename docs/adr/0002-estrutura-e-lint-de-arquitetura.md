# 0002. Manter o pacote plano e travar as dependências em camadas

- Status: aceita
- Data: 2026-12-26
- Nível: software

## Contexto

`app/assistant/` tem um arquivo por responsabilidade e nenhum passa de 150 linhas. As correções acrescentam um módulo (a defesa contra conteúdo hostil). O risco não é de organização de pastas, é de dependência: telemetria, prompt ou rota falando direto com o provider ou decidindo captura por conta própria.

## Opções consideradas

1. Reorganizar em subpacotes (`domain/`, `adapters/`, `api/`).
2. Manter o pacote plano, com um módulo por responsabilidade, e proibir por lint as dependências erradas.

## Decisão

Opção 2. Subpacotes moveriam todo o código sem mudar nenhuma dependência e dificultariam comparar com a `v1-baseline`. A ordem das camadas, de cima para baixo:

1. `main` (rotas e fluxo do `/ask`)
2. `knowledge`, `retrieval`, `cache`, `hr`, `prompt`
3. `llm`, `db`, `guard`
4. `telemetry`
5. `config`, `schemas`

Em `evals/`, dois módulos (`run.py`, `gate.py`), um arquivo de itens por tipo, `baselines/` versionado e `reports/` ignorado.

## Consequências

- Um import para cima ou entre módulos da mesma camada reprova o check.
- Só `llm.py` (provider) e `hr.py` (sistema de RH) podem importar um cliente HTTP.
- Se o pacote crescer a ponto de uma camada ter módulos demais, a decisão precisa ser revista.

## Evidência

`make lint` (`lint-imports` com os contratos de `pyproject.toml`) e `tests/test_architecture.py`.
