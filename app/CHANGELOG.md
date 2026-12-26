# Changelog do assistente

## 2026-12-26
- As respostas em cache passam a valer só para a empresa que perguntou; perguntas sobre a própria situação não usam cache (INC-01, INC-02).
- A data e a hora atuais saíram do início das instruções e vão junto da pergunta, para o cache de prompt do provider voltar a valer (INC-04).
- Traces passam pelo OpenTelemetry Collector, com um span por etapa; conteúdo só em development e CPF e salário sempre redigidos (INC-06).
- Publicar, alterar ou remover um documento invalida as respostas em cache da empresa, e a reindexação apaga os trechos de documentos removidos (INC-03).
- Trechos que falam com o assistente, pedem credencial ou dado pessoal por fora do portal, ou apontam para endereço desconhecido não chegam ao modelo nem à resposta (INC-05).

## 2026-08-12
- O assistente passa a receber a data e a hora atuais no início das instruções do modelo. Pedido do produto: responder perguntas que dependem do dia, como prazos de solicitação de férias.

## 2026-07-20
- Cache semântico de respostas no pgvector: perguntas parecidas reaproveitam uma resposta já gerada (similaridade mínima de 0,92). Objetivo: reduzir custo e tempo de resposta.

## 2026-07-01
- Cache exato de respostas: a mesma pergunta não chama o modelo de novo.

## 2026-06-10
- O RH de cada empresa publica e revoga documentos pelo painel (`/admin/documents`), com reindexação automática.

## 2026-05-15
- Traces enviados ao Jaeger com a pergunta, o prompt e a resposta, para facilitar o atendimento do suporte.

## 2026-05-02
- Lançamento do assistente para as duas primeiras empresas clientes: Padaria Estrela e Metalúrgica Boreal.
