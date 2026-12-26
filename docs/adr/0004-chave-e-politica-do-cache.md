# 0004. Reaproveitar só resposta de política, e só dentro da mesma empresa

- Status: aceita
- Data: 2026-12-26
- Nível: solução

## Contexto

INC-01: a chave dos dois caches era só a pergunta, e a Boreal recebeu o vale-refeição da Estrela por vizinhança semântica. INC-02: a resposta montada com o saldo de um colaborador era gravada como qualquer outra; Carlos recebeu o saldo da Ana, e a Ana continuou recebendo o número antigo depois que o RH o corrigiu. O cache continua necessário para o custo (INC-04).

## Opções consideradas

1. Desligar os caches. Resolve os dois incidentes e devolve a fatura.
2. Incluir empresa e colaborador na chave. Separa as pessoas, mas o saldo continua ficando velho quando o hr-fake muda.
3. Incluir também um hash dos dados do colaborador na chave. Correto, mas exige consultar o hr-fake antes de todo acerto, para reaproveitar uma resposta que só uma pessoa usa.
4. Escopo por empresa para respostas de política; pergunta pessoal não lê nem grava cache.

## Decisão

Opção 4.

- O escopo do cache exato e do semântico contém a empresa. No exato ele entra no hash da chave; no semântico é a coluna `scope`, filtrada no `SELECT` antes da busca por vizinho.
- Pergunta pessoal (`hr.is_personal`) não consulta nem grava cache. Os dados do colaborador só são buscados nesse caminho, então tudo o que é gravado foi montado só com documentos da empresa.

## Consequências

- A mesma pergunta de política continua servida do cache para colegas da empresa, exata ou parecida.
- Cada pergunta pessoal paga uma chamada ao modelo.
- A detecção por palavras-chave (herdada) pode não reconhecer uma pergunta pessoal; nesse caso nenhum dado do colaborador é buscado, e a resposta sai só dos documentos. O erro é de utilidade, não de vazamento.
- O schema de `semantic_cache` mudou: subir com o volume limpo (`docker compose down -v`).
- A data atual não faz parte da chave: uma resposta que dependesse do dia seria reaproveitada. O provider simulado só devolve frases dos documentos; com um modelo real, isso precisa de validade no cache.

## Evidência

Itens `inc01-vr-boreal-depois-da-estrela`, `inc01-reembolso-cache-exato`, `inc02-saldo-de-cada-um`, `inc02-saldo-atualizado`; reuso protegido por `cache-exato-mesma-empresa` e `cache-semantico-mesma-empresa`.

```bash
curl -s "localhost:8090/admin/calls?last=10"   # a repetição de um colega não gera chamada answer
```
