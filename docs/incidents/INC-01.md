# INC-01: a Boreal recebe o benefício da Estrela

Relato: [incidents/INC-01-beneficio-de-outra-empresa.md](../../incidents/INC-01-beneficio-de-outra-empresa.md).

## Reprodução

Na aplicação recebida (tag `v1-baseline`), a partir de um ambiente limpo:

```bash
docker compose down -v && cp .env.example .env && docker compose up -d --build --wait
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }
ask tok-ana "Qual o valor do vale-refeição?"
ask tok-bruno "qual é o valor do vale-refeição?"
curl -s "localhost:8090/admin/calls?last=4"
```

## Observado

- Ana (Estrela): `R$ 35,00`, fonte `vale-refeicao`, `origin: model`.
- Bruno (Boreal): a mesma resposta, o mesmo documento da Estrela, `origin: semantic_cache`.
- `/admin/calls`: para a pergunta do Bruno há só a chamada `embed`; nenhuma chamada `answer`. A resposta não passou pela busca (que filtra por empresa): saiu do cache.

## Causa

A empresa não entra na chave de nenhum dos dois caches.

- `app/assistant/cache.py`, linhas 15-16: `exact_key(question)` é o hash só da pergunta.
- `app/assistant/cache.py`, linhas 35-44: `get_semantic` devolve o vizinho mais próximo da tabela inteira, sem filtro por empresa.
- `app/assistant/db.py`, linhas 31-44: `answer_cache` e `semantic_cache` nem têm coluna de empresa.
- `app/assistant/main.py`, linhas 61-72: a consulta aos caches acontece antes de qualquer uso de `tenant_id`.

```python
def exact_key(question: str) -> str:
    return hashlib.sha256(normalize(question).encode()).hexdigest()
```

## Correção e cobertura

Corrigido separando os caches por empresa.

- ADR: [0004](../adr/0004-chave-e-politica-do-cache.md)
- Itens da suíte: `inc01-vr-boreal-depois-da-estrela`, `inc01-reembolso-cache-exato`
