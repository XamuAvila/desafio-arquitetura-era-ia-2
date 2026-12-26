# 0001. Verificar cada regra checável por máquina num único comando

- Status: aceita
- Data: 2026-12-26
- Nível: solução

## Contexto

Os seis incidentes passaram porque nada reprovava quando a aplicação respondia 200 com a resposta errada. As regras do enunciado que uma máquina consegue conferir precisam de dono: se ficarem em revisão humana, voltam.

## Opções consideradas

1. Só a suíte pela borda.
2. Suíte pela borda, mais lint e testes de arquitetura para as regras que a borda não enxerga.
3. Um framework de avaliação (promptfoo, Ragas).

## Decisão

Opção 2. O modelo é simulado e os avaliadores são código, então um framework de avaliação só acrescentaria dependência. Ferramenta por regra:

| Regra | Verificação |
|---|---|
| Os seis incidentes não voltam; golden e cache continuam valendo | suíte e gate (`evals/`) |
| Passos 2 a 6 do roteiro pela borda | coleção Bruno (`bruno/`) |
| Só `llm.py` fala com o provider | import-linter (contrato `forbidden`) e teste de arquitetura |
| Dependências entre módulos em um sentido só | import-linter (contrato `layers`) |
| Ambiente lido só em `config.py` | Ruff `TID251` (`banned-api`) |
| Política de captura de conteúdo num único módulo | teste de arquitetura |
| `main.py` não monta prompt | teste de arquitetura |
| Aplicação exporta para o Collector; nenhum serviço extra além dele | teste sobre `compose.yaml` |
| Itens originais do golden intactos | teste contra a tag `v1-baseline` |
| `provider-fake/`, `hr-fake/`, `edge/`, `incidents/`, `app/knowledge_base/` intactos | teste contra a tag `v1-baseline` |
| Nenhum `.md` fora dos lugares previstos | teste sobre `git ls-files` |
| Regras do próprio gate (erro nunca aprova) | testes de unidade de `evals/gate.py` |

Ferramentas de JavaScript (Biome, ESLint, tsc, knip) não se aplicam: o repositório é Python.

## Consequências

- `make check` roda lint, testes, gate e Bruno; precisa de Docker, `uv`, `make` e `bru`.
- O gate sozinho usa só a biblioteca padrão do Python, para rodar em qualquer máquina com Docker.
- As regras de arquitetura olham nomes e imports: um desvio deliberado (um `__import__` dinâmico) escapa.

## Evidência

`make check`; configuração em `pyproject.toml`, `tests/` e `Makefile`.
