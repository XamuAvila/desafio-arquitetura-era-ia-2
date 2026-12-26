# INC-04: custo de IA triplicado, sem erro

Relato: [incidents/INC-04-custo-sem-erro.md](../../incidents/INC-04-custo-sem-erro.md).

## Reprodução

Na aplicação recebida (tag `v1-baseline`), a partir de um ambiente limpo:

```bash
docker compose down -v && cp .env.example .env && docker compose up -d --build --wait
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }
curl -s -X POST localhost:8090/admin/reset; echo
ask tok-daniela "Qual a operadora do plano de saúde?"
ask tok-daniela "As férias coletivas são descontadas do saldo?"
curl -s "localhost:8090/admin/calls?last=10"
```

## Observado

- As duas respostas vêm com `origin: model`.
- As duas chamadas `answer` têm cerca de 1.650 tokens de entrada e `cached_tokens: 0`, US$ 0,0045 cada.
- O relato situa o salto em 12/08, a data da primeira entrada do `app/CHANGELOG.md` ("o assistente passa a receber a data e a hora atuais no início das instruções do modelo").

## Causa

A data e a hora, que mudam a cada chamada, são os primeiros caracteres da entrada. O cache de prompt do provider é por prefixo, então nada depois delas é reaproveitado.

- `app/assistant/prompt.py`, linhas 66-68:

```python
def system_prompt() -> str:
    now = datetime.now(BRT).isoformat()
    return f"Data e hora atual: {now}\n\n{MANUAL}"
```

O manual (linhas 9-63), com cerca de 1.400 tokens, é idêntico em toda chamada e ficaria no cache se viesse primeiro.

## Correção e cobertura

Corrigido: instruções fixas no system prompt; data e hora na mensagem do usuário.

- ADR: [0005](../adr/0005-prompt-com-prefixo-estavel.md)
- Itens da suíte: `inc04-prefixo-reaproveitado`
