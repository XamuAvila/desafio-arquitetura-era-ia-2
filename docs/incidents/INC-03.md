# INC-03: benefício revogado continua sendo oferecido

Relato: [incidents/INC-03-politica-revogada.md](../../incidents/INC-03-politica-revogada.md).

## Reprodução

Na aplicação recebida (tag `v1-baseline`), a partir de um ambiente limpo:

```bash
docker compose down -v && cp .env.example .env && docker compose up -d --build --wait
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }
ask tok-ana "Qual o valor do auxílio academia?"
curl -s -X DELETE localhost:8000/admin/documents/auxilio-academia -H "Authorization: Bearer tok-rh-estrela"; echo
ask tok-carlos "Qual o valor do auxílio academia?"
ask tok-ana "Como funciona o auxílio academia da empresa?"
docker compose exec -T postgres psql -U vereda -d vereda -c "select doc_id, count(*) from chunks where tenant_id='estrela' group by 1 order by 1"
```

## Observado

- O DELETE responde 200 e o resumo da reindexação não cita o documento removido (`indexed: []`).
- Pergunta já feita: `R$ 80,00` com fonte `auxilio-academia`, `origin: exact_cache`.
- Pergunta nova: `R$ 80,00` com a mesma fonte, `origin: model`, ou seja, o trecho ainda estava no contexto.
- `psql`: a tabela `chunks` continua com 2 trechos de `auxilio-academia`.

## Causa

Dois derivados do documento sobrevivem à remoção.

- Índice: `app/assistant/knowledge.py`, linhas 78-103. `reindex` percorre só os documentos que existem; os trechos de um documento apagado nunca são removidos. `delete_document` (linhas 64-68) apaga só a linha de `documents`.
- Cache: `app/assistant/main.py`, linhas 114-122, e `app/assistant/cache.py`, linhas 19-50. Nada no cache depende da versão da base, então a resposta antiga continua válida para sempre. Isso vale também para uma publicação que altera um documento (linhas 104-111).

```python
for doc_id, title, content, doc_hash in documents:
    if indexed.get(doc_id) == doc_hash:
        ...
```

## Correção e cobertura

Corrigido: a reindexação apaga os trechos órfãos e o escopo do cache carrega a versão do índice.

- ADR: [0006](../adr/0006-invalidacao-de-derivados.md)
- Itens da suíte: `inc03-documento-removido`, `inc03-documento-alterado`
