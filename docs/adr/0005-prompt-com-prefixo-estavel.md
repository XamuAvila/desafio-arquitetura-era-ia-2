# 0005. Deixar as instruções fixas no começo da entrada e o que varia no fim

- Status: aceita
- Data: 2026-12-26
- Nível: software

## Contexto

INC-04: em 12/08 a data e a hora passaram a abrir o system prompt. O cache de prompt do provider é por prefixo e exige 1.024 tokens iguais; com um carimbo diferente a cada chamada no primeiro caractere, o aproveitamento caiu para zero. O custo por dia foi de US$ 1,59 para US$ 5,43 com o mesmo volume. A feature continua pedida: o modelo precisa da data e da hora em toda chamada.

## Opções consideradas

1. Tirar a data. Quebra a feature.
2. Arredondar a data para o dia. Reaproveita dentro do dia, perde a hora e ainda zera todo dia.
3. Manter o system prompt fixo e mandar data e hora na mensagem do usuário, antes do contexto.

## Decisão

Opção 3. O system prompt é a constante `MANUAL` (cerca de 1.430 tokens) e a data vai na linha `DATA E HORA ATUAL:` da mensagem do usuário. O prefixo comum passa a ter cerca de 1.450 tokens, arredondado para 1.408 em blocos de 128.

Medido no provider simulado, por chamada `answer` (cerca de 1.650 tokens de entrada): antes `cached_tokens=0` e US$ 0,0045; depois `cached_tokens=1408` e US$ 0,0014.

## Consequências

- Qualquer texto variável acrescentado antes do fim do system prompt volta a zerar o cache, sem erro nenhum. O item da suíte é o alarme.
- O manual precisa continuar acima de 1.024 tokens para o cache valer.
- A primeira chamada depois de 5 minutos sem tráfego continua pagando o preço cheio.

## Evidência

Item `inc04-prefixo-reaproveitado`; `tests/test_prompt.py`.

```bash
curl -s "localhost:8090/admin/calls?last=10"   # a segunda chamada answer tem cached_tokens >= 1024
```
