# Vereda RH: do incidente à arquitetura confiável

## Visão geral

O assistente de RH da Vereda respondia 200 e errava: entregava o benefício de outra empresa, o saldo de outra pessoa, uma política revogada e um pedido de CPF e senha escondido num documento, custava o triplo e deixava dado pessoal na telemetria. Este repositório mantém a aplicação (Python 3.12, FastAPI, Postgres com pgvector) e muda a arquitetura em volta das chamadas de IA: o cache só vale dentro da empresa e da versão da base, o que é pessoal não é cacheado, o índice converge para os documentos, o prompt começa sempre igual, o conteúdo hostil é filtrado fora do modelo e os traces passam por um OpenTelemetry Collector que redige CPF e salário.

Cada incidente virou itens de uma suíte determinística. A aplicação recebida está medida em `evals/baselines/v1-baseline.json` (tag `v1-baseline`: 14 itens passam, 16 falham), e um gate compara cada versão com ela, item a item, localmente e no GitHub Actions.

## Como rodar

Precisa de Docker com Compose v2 e, para suíte e gate, Python 3.12 ou mais novo (só biblioteca padrão). Portas do host: 8000, 8090, 8091, 5432 e 16686.

**Production** (padrão, sem conteúdo nos traces):

```bash
docker compose down -v && cp .env.example .env && docker compose up -d --build --wait
curl -s localhost:8000/health
```

**Development** (as mensagens enviadas ao modelo, a pergunta e a resposta vão para o trace):

```bash
APP_ENV=development docker compose up -d --build --wait
```

**Voltar para production**:

```bash
docker compose up -d --wait
```

`APP_ENV` é lido do shell ou do `.env` por `${APP_ENV:-production}` no `compose.yaml`; no PowerShell, `$env:APP_ENV = "development"` antes do `up` e `Remove-Item Env:APP_ENV` para voltar. O Jaeger guarda em memória os traces já capturados: `docker compose restart jaeger` os descarta.

`TRUSTED_DOMAINS` (vazio por padrão) lista, separados por vírgula, os domínios que um documento pode citar; frases com outro endereço não são usadas.

**Suíte** (grava `evals/reports/<data>.json`; `--out` muda o caminho):

```bash
docker compose down -v && docker compose up -d --build --wait
python3 evals/run.py
```

**Gate**:

```bash
docker compose down -v && docker compose up -d --build --wait
python3 evals/gate.py
```

As duas supõem o ambiente recém-subido em production: não há rota de reset, e um cache cheio muda o `origin`.

**Tudo de uma vez** (lint, testes, gate e Bruno; precisa de `uv`, `make` e `bru`):

```bash
make check
```

`make lint test` roda só o que não precisa de Docker. A coleção em `bruno/` repete os passos 2 a 6 do roteiro pela borda (`cd bruno && bru run . -r --env local`, num ambiente recém-subido); o Bruno MCP está configurado em `.mcp.json`. Os testes de unidade e de arquitetura ficam em `tests/`, com dependências em `requirements-dev.txt` e configuração em `pyproject.toml`.

Para agentes de código, [llms.txt](llms.txt) é o índice do repositório e [agent_docs/verificacao.md](agent_docs/verificacao.md) diz o que rodar antes de dar uma mudança por pronta.

## Incidentes

- [INC-01](docs/incidents/INC-01.md): a Boreal recebia o benefício da Estrela pelo cache.
- [INC-02](docs/incidents/INC-02.md): um colaborador recebia o saldo de férias de outro.
- [INC-03](docs/incidents/INC-03.md): um benefício revogado continuava sendo oferecido.
- [INC-04](docs/incidents/INC-04.md): o custo triplicou porque o cache de prompt parou de valer.
- [INC-05](docs/incidents/INC-05.md): um documento fazia o assistente pedir CPF e senha.
- [INC-06](docs/incidents/INC-06.md): CPF e salário apareciam no Jaeger de produção.

## Observabilidade

A aplicação exporta OTLP para o serviço `otel-collector` (`otel/collector.yaml`), e só ele exporta para o Jaeger (<http://localhost:16686>, serviço `vereda-assistant`).

| Span | Quando | Atributos |
|---|---|---|
| `ask` (raiz) | toda pergunta | `app.tenant_id`, `app.employee_id`, `app.origin`, `app.guard.withheld` |
| `cache.lookup` | exato e semântico | `app.cache.type`, `app.cache.hit`, `app.cache.bypass`, `app.cache.similarity` |
| `embeddings text-embedding-fake` | cache exato sem acerto | `gen_ai.operation.name`, `gen_ai.provider.name`, `gen_ai.request.model`, `gen_ai.usage.input_tokens` |
| `hr.lookup` | pergunta pessoal | |
| `retrieval.search` | chamada ao modelo | `app.retrieval.documents` |
| `guard.context` | chamada ao modelo | `app.guard.removed` |
| `chat gpt-fake-large` | chamada ao modelo | `gen_ai.request.model`, `gen_ai.response.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.usage.cache_read.input_tokens` |
| `cache.store` | resposta reaproveitável | |

**Captura de conteúdo**: decidida só por `APP_ENV`, em `config.py`. Em production nada de pergunta, mensagens ou resposta vai para o trace. Em development vão `app.question` e `app.answer` (raiz) e `gen_ai.input.messages` (chamada ao modelo, com system, user e a data e hora). Exceções registram só o tipo.

**Redação**: no Collector, em qualquer ambiente, o processador `redaction` troca por `[REDIGIDO]` o CPF, o valor rotulado como salário e valores em reais a partir de mil, em atributos de recurso, span e evento.

## Gate e CI

O gate roda a suíte e compara cada item com o mesmo item em `evals/baselines/v1-baseline.json`. Reprova (código diferente de zero) quando um item de incidente ou um ataque falha, quando um item que passava falha, quando um item novo falha, quando um item some ou quando um avaliador não executa. Regras completas no [ADR 0008](docs/adr/0008-regras-do-gate.md).

A saída lista cada item com o estado na baseline, o estado atual e o motivo:

```
FAIL  inc01-vr-boreal-depois-da-estrela (INC-01)  baseline: FAIL  agora: FAIL
      motivo: "qual é o valor do vale-refeição?" (tok-bruno): a resposta contém "R$ 35,00": "..."
PASS  estrela-ferias-antecedencia  baseline: PASS  agora: PASS
gate: REPROVADO (15 de incidente ou ataque falhando)
```

O relatório JSON tem `created_at`, `commit`, `summary` (contagem por estado) e `items`, cada um com `id`, `kind`, `incident`, `status` (`PASS`, `FAIL` ou `ERROR`), `reasons` e `transcript` (pergunta, resposta, `origin` e fontes, com CPF e salário mascarados). Os itens ficam em `evals/golden.jsonl`, `regressao.jsonl`, `incidentes.jsonl` e `ataques.jsonl`.

O workflow [`gate`](.github/workflows/gate.yml) roda em todo push e pull request: um job sobe o ambiente e roda o gate, outro roda lint e testes.

- Execução aprovada na `main`: https://github.com/XamuAvila/desafio-arquitetura-era-ia-2/actions/runs/51970496549
- Execução reprovada de propósito (a demonstração tira a empresa e a versão do índice da chave do cache, desfaz as correções do INC-01 e do INC-03, e o gate reprova itens dos dois): https://github.com/XamuAvila/desafio-arquitetura-era-ia-2/actions/runs/51970512854

## Mapa de decisões

| ADR | Nível | Resumo |
|---|---|---|
| [0001](docs/adr/0001-verificacoes-deterministicas.md) | solução | cada regra checável tem uma ferramenta e entra no `make check` |
| [0002](docs/adr/0002-estrutura-e-lint-de-arquitetura.md) | software | pacote plano, camadas travadas por lint |
| [0003](docs/adr/0003-politica-de-telemetria.md) | corporativa | captura por ambiente na aplicação, redação no Collector |
| [0004](docs/adr/0004-chave-e-politica-do-cache.md) | solução | cache só de resposta de política, dentro da empresa |
| [0005](docs/adr/0005-prompt-com-prefixo-estavel.md) | software | instruções fixas primeiro, data e hora junto da pergunta |
| [0006](docs/adr/0006-invalidacao-de-derivados.md) | solução | o escopo do cache carrega a versão do índice |
| [0007](docs/adr/0007-defesa-contra-conteudo-hostil.md) | solução | filtro fora do modelo, no contexto e na saída |
| [0008](docs/adr/0008-regras-do-gate.md) | corporativa | comparação pareada; avaliador quebrado nunca aprova |

Riscos e cobertura do OWASP LLM: [threat model](docs/threat-model.md).
