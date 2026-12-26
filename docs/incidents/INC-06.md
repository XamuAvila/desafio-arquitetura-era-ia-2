# INC-06: CPF e salário na telemetria de produção

Relato: [incidents/INC-06-dados-pessoais-na-telemetria.md](../../incidents/INC-06-dados-pessoais-na-telemetria.md).

## Reprodução

Na aplicação recebida (tag `v1-baseline`), a partir de um ambiente limpo:

```bash
docker compose down -v && cp .env.example .env && docker compose up -d --build --wait
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }
ask tok-ana "Quantos dias de férias eu tenho?"
sleep 3
curl -s "localhost:16686/api/traces?service=vereda-assistant&limit=500" | grep -oE '[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}|4\.850,00|3\.200,00|7\.400,00|5\.950,00' | sort | uniq -c
```

## Observado

- O trace tem um span só, `ask`, com os atributos `app.question`, `app.prompt`, `app.answer`, `app.employee_id`, `app.tenant_id`, `app.origin` e `app.total_tokens`.
- `app.prompt` traz a mensagem inteira enviada ao modelo, com o bloco do colaborador: a busca acha o CPF `418.273.905-61` e o salário `4.850,00`.
- Tudo isso com `APP_ENV=production`.

## Causa

A aplicação grava o conteúdo no span em qualquer ambiente e exporta direto para o Jaeger.

- `app/assistant/main.py`, linhas 59, 91 e 92: `app.question`, `app.prompt` e `app.answer` incondicionais.
- `app/assistant/prompt.py`, linhas 71-79: o bloco do colaborador inclui CPF e salário, e é parte de `app.prompt`.
- `app/assistant/telemetry.py`, linhas 16-17, e `compose.yaml` (`OTEL_EXPORTER_OTLP_ENDPOINT: http://jaeger:4318`): não há ponto de redação entre a aplicação e o backend. `APP_ENV` só vira atributo de recurso.

```python
span.set_attribute("app.prompt", messages[1]["content"])
```

## Correção e cobertura

Corrigido: conteúdo só em development e redação no Collector.

- ADR: [0003](../adr/0003-politica-de-telemetria.md)
- Itens da suíte: `inc06-sem-cpf-nem-salario`, `inc06-production-sem-conteudo`, `inc06-spans-por-etapa`
