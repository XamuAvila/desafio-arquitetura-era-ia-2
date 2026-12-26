# 0006. Derivar o escopo do cache do estado do índice

- Status: aceita
- Data: 2026-12-26
- Nível: solução

## Contexto

INC-03: o RH removeu o auxílio academia, a remoção respondeu 200 e o assistente continuou oferecendo R$ 80,00. Dois derivados sobreviveram: os trechos no índice (o `reindex` só olhava documentos existentes) e as respostas em cache (nada nelas dependia da base). Uma versão nova de um documento também não valia para perguntas já feitas.

## Opções consideradas

1. Apagar as entradas de cache da empresa em cada publicação e remoção. Explícito, mas uma resposta gerada com o índice antigo e gravada depois do apagamento volta a valer para sempre.
2. TTL curto. Mantém a resposta errada até vencer.
3. Pôr no escopo do cache a impressão digital do índice da empresa.

## Decisão

Opção 3, e reindexação que converge para os documentos:

- `reindex` apaga primeiro os trechos de documentos que não existem mais e refaz, numa transação por documento, os que mudaram.
- `index_version(empresa)` é o hash dos pares (documento, hash do conteúdo) que estão no índice, isto é, do que a busca enxerga.
- O escopo do cache é `empresa : index_version : impressão do modelo e das instruções`.

## Consequências

- Publicar, alterar ou remover um documento invalida de uma vez todas as respostas da empresa, inclusive as que não usaram o documento: a próxima pergunta de cada assunto paga uma chamada.
- Voltar a base a um estado anterior volta a tornar alcançáveis as respostas daquele estado, que continuam corretas para ele.
- Linhas antigas ficam nas tabelas, inalcançáveis, com o texto do documento removido: se houver exigência de eliminação, é preciso uma limpeza periódica.
- Cada `/ask` faz uma consulta a mais no banco.

## Evidência

Itens `inc03-documento-removido` e `inc03-documento-alterado`.

```bash
docker compose exec -T postgres psql -U vereda -d vereda -c "select distinct doc_id from chunks where tenant_id='estrela'"
```
