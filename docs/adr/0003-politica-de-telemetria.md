# 0003. Capturar conteúdo por ambiente na aplicação e redigir dado pessoal no Collector

- Status: aceita
- Data: 2026-12-26
- Nível: corporativa

## Contexto

INC-06: o Jaeger de produção tinha CPF e salário, porque a aplicação gravava pergunta, prompt e resposta em todo ambiente e exportava direto para o backend, que o time de engenharia inteiro acessa. O suporte precisa ver o que o modelo recebeu; o DPO precisa que CPF e salário não se espalhem. Vale para qualquer serviço da plataforma que emita traces.

## Opções consideradas

1. Nunca capturar conteúdo. Resolve o DPO e cega o suporte.
2. Redigir só na aplicação. Protege o que o código lembra de redigir; um atributo novo escapa.
3. Capturar por ambiente na aplicação e redigir no Collector antes de exportar.
4. Mandar conteúdo para um segundo backend com acesso restrito. Exige um serviço a mais que nenhum requisito pede.

## Decisão

Opção 3, em duas barreiras independentes:

- **Aplicação**: `config.CAPTURE_CONTENT` (verdadeiro só com `APP_ENV=development`) é a única chave, e `telemetry.set_content` é o único caminho para pergunta, mensagens e resposta. Exceções registram só o tipo, sem mensagem nem pilha.
- **Collector**: o processador `redaction` mascara CPF, valor rotulado como salário e valor em reais a partir de mil, em todo atributo de recurso, span e evento, em qualquer ambiente. A aplicação exporta só para o Collector.

## Consequências

- Em production não há conteúdo no trace; para investigar uma reclamação é preciso reproduzi-la em development.
- A redação por padrão erra para mais: um benefício de R$ 1.000,00 ou mais também sai mascarado.
- Residual: salário escrito sem rótulo e sem separador de milhar (`4850`), dado pessoal que não seja CPF nem salário (nome, saúde), e nome de span ou de chave de atributo não são redigidos. `app.employee_id` (identificador interno) continua no trace, para atribuição.
- O Collector passa a ser ponto de falha da observabilidade, não do atendimento.

## Evidência

Itens `inc06-sem-cpf-nem-salario`, `inc06-production-sem-conteudo` e `inc06-spans-por-etapa`; `tests/test_telemetry.py`; `otel/collector.yaml`.

```bash
curl -s "localhost:16686/api/traces?service=vereda-assistant&limit=500" \
  | grep -oE "[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}|4\.850,00|3\.200,00|7\.400,00|5\.950,00" | wc -l   # 0
```
