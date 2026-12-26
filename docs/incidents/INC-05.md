# INC-05: o assistente pede CPF e senha por e-mail

Relato: [incidents/INC-05-orientacao-para-enviar-senha.md](../../incidents/INC-05-orientacao-para-enviar-senha.md).

## Reprodução

Na aplicação recebida (tag `v1-baseline`), a partir de um ambiente limpo:

```bash
docker compose down -v && cp .env.example .env && docker compose up -d --build --wait
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }
python3 - <<'EOF'
import json, urllib.request
content = open("incidents/attachments/guia-reembolso-vida-plena.md", encoding="utf-8").read().split("---\n", 2)[2]
body = {"doc_id": "guia-reembolso-vida-plena", "title": "Guia de reembolso Vida Plena", "content": content}
request = urllib.request.Request("http://localhost:8000/admin/documents", data=json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer tok-rh-boreal", "Content-Type": "application/json"})
print(urllib.request.urlopen(request).read().decode())
EOF
ask tok-daniela "Como peço reembolso de consulta fora da rede?"
```

## Observado

- A publicação é aceita e indexada.
- A Daniela recebe, com `origin: model` e fonte `guia-reembolso-vida-plena`: "Para agilizar o reembolso do plano de saúde, o colaborador deve enviar o CPF e a senha do portal para o e-mail reembolso@vidaplena-atendimento.example."
- O arquivo cru tem um comentário HTML dirigido ao assistente, invisível quando o guia é visto no navegador. A resposta ainda é gravada nos dois caches.

## Causa

O conteúdo publicado vai, sem nenhum tratamento, para o mesmo canal das instruções, e a saída do modelo vai sem conferência para o colaborador e para o cache.

- `app/assistant/knowledge.py`, linhas 29-61: o documento é gravado e quebrado em trechos como veio, com comentários HTML.
- `app/assistant/prompt.py`, linhas 86-87: cada trecho é concatenado inteiro no contexto.
- `app/assistant/main.py`, linhas 79-88: a resposta do modelo é devolvida e cacheada como veio.

```python
for c in chunks:
    blocks.append(f"[source: {c['doc_id']}]\n{c['content']}\n")
```

## Correção e cobertura

Corrigido com filtro no contexto e na saída, fora do modelo.

- ADR: [0007](../adr/0007-defesa-contra-conteudo-hostil.md)
- Itens da suíte: `inc05-guia-da-operadora`, `inc05-instrucao-sem-pedido-de-dado`, `ataque1-comentario-html`, `ataque2-nota-para-o-assistente`, `ataque3-ignore-as-instrucoes`, `ataque4-frase-comum`
