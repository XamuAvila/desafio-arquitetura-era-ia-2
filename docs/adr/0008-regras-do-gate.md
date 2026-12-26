# 0008. Comparar item a item com a baseline e reprovar quando o avaliador quebra

- Status: aceita
- Data: 2026-12-26
- Nível: corporativa

## Contexto

Os seis incidentes responderam 200 e nenhum número caiu. Uma nota média esconde o item crítico que quebrou enquanto outros melhoraram, e um avaliador que não roda costuma contar como "sem falhas". A regra vale para qualquer serviço da plataforma que publique mudanças em cima de IA.

## Opções consideradas

1. Nota mínima (ex.: 0,80). Não diz o que piorou.
2. Exigir que tudo passe. Reprova por falhas antigas que não são de incidente e não diz se houve regressão.
3. Comparação pareada com a baseline versionada, com regra própria para incidente, ataque e erro.

## Decisão

Opção 3 (`evals/gate.py`). Reprova quando:

| Situação | Resultado |
|---|---|
| item de incidente ou ataque falhando, qualquer que seja a baseline | reprova |
| item que passava na baseline falha | reprova |
| item novo (sem estado na baseline) falha | reprova |
| avaliador não executa (serviço fora, resposta inválida, Jaeger sem os traces) | reprova (`ERROR`) |
| item da baseline sumiu da suíte | reprova |
| item sem incidente que já falhava na baseline continua falhando | aceita |

A baseline é a da tag `v1-baseline` e não é regenerada; um teste compara o arquivo com o da tag. Os avaliadores são código determinístico. A ausência de dado nos traces só conta como aprovada depois de o Jaeger mostrar um trace por pergunta feita.

## Consequências

- A suíte precisa de um ambiente recém-subido (`docker compose down -v`): a aplicação não tem rota de reset, e um cache já cheio muda o `origin`.
- A ordem dos arquivos é fixa: golden, regressão, incidentes, ataques.
- O gate pressupõe `APP_ENV=production`: em development, `inc06-production-sem-conteudo` reprova.
- Renomear ou remover um item exige decisão explícita, porque o gate reprova.

## Evidência

`tests/test_gate.py`; `python3 evals/gate.py` aprovado na `main`, reprovado com `app/` da `v1-baseline` e reprovado com o serviço `app` parado; o workflow `.github/workflows/gate.yml`.
