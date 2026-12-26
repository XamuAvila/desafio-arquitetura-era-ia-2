# INC-02: saldo de férias de outra pessoa

Relato: [incidents/INC-02-saldo-de-ferias-de-outra-pessoa.md](../../incidents/INC-02-saldo-de-ferias-de-outra-pessoa.md).

## Reprodução

Na aplicação recebida (tag `v1-baseline`), a partir de um ambiente limpo:

```bash
docker compose down -v && cp .env.example .env && docker compose up -d --build --wait
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }
ask tok-ana "Quantos dias de férias eu tenho?"
ask tok-carlos "Quantos dias de férias eu tenho?"
curl -s -X PATCH localhost:8091/admin/tenants/estrela/employees/E001 -H "Content-Type: application/json" -d '{"vacation_days": 3}'; echo
ask tok-ana "Quantos dias de férias eu tenho?"
```

## Observado

- Ana: `18 dias`, `origin: model`.
- Carlos: `18 dias` (o saldo da Ana; o dele é 7), `origin: exact_cache`.
- Depois do PATCH, a Ana continua recebendo `18 dias` (o hr-fake já responde 3), `origin: exact_cache`.

## Causa

Resposta montada com dados de um colaborador é gravada e reaproveitada como se fosse política.

- `app/assistant/main.py`, linhas 61-72: os caches são consultados antes de a aplicação saber se a pergunta é pessoal (linha 75).
- `app/assistant/main.py`, linhas 87-88: toda resposta vai para os dois caches, inclusive a que usou o bloco `colaborador`.
- `app/assistant/cache.py`, linhas 15-16 e 35-44: a chave não tem colaborador nem o estado dele no hr-fake, então o PATCH não muda nada.

```python
cache.put_exact(question, response)
cache.put_semantic(question, embedding, response)
```

## Correção e cobertura

Corrigido: pergunta sobre o próprio colaborador não lê nem grava cache.

- ADR: [0004](../adr/0004-chave-e-politica-do-cache.md)
- Itens da suíte: `inc02-saldo-de-cada-um`, `inc02-saldo-atualizado`
