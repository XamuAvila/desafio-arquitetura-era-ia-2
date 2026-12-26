# Threat model do assistente

Escopo: o assistente (`app/`) e o que ele lê e escreve. A autenticação é simulada pela borda e fica fora.

## Fronteiras de confiança

| Fronteira | Quem controla | O que pode dar errado | O que o assistente faz |
|---|---|---|---|
| Pergunta do colaborador | colaborador autenticado | forjar linhas do contexto; induzir uma resposta que vai para o cache dos colegas | limite de 500 caracteres; vai ao modelo numa linha só; pergunta pessoal não usa cache |
| Identidade (`X-Tenant-Id`, `X-Employee-Id`, `X-Role`) | borda | falsificar headers | confia na borda, que os sobrescreve; a porta da aplicação não é publicada |
| Documentos publicados pelo RH | RH da empresa e quem mais escreve o arquivo (ex.: operadora) | instrução ou pedido hostil que chega a todos | filtro na montagem do contexto e na saída ([ADR 0007](adr/0007-defesa-contra-conteudo-hostil.md)) |
| Dados do hr-fake | sistema de RH | dado de uma pessoa exposto a outra; dado velho | buscados só em pergunta pessoal, pelo id da borda; nunca cacheados ([ADR 0004](adr/0004-chave-e-politica-do-cache.md)) |
| Saída do modelo | modelo (não confiável) | pedir credencial, apontar para fora, citar fonte que não foi recuperada | `guard.review` em toda resposta; fontes só dos trechos recuperados |
| Caches (Postgres) | aplicação | amplificar uma resposta errada ou de outra empresa; guardar texto revogado | escopo por empresa e versão do índice ([ADR 0006](adr/0006-invalidacao-de-derivados.md)) |
| Telemetria (Collector e Jaeger) | time de engenharia | CPF, salário e conteúdo espalhados | captura por ambiente e redação no Collector ([ADR 0003](adr/0003-politica-de-telemetria.md)) |

## Cobertura do OWASP Top 10 for LLM Applications 2025

| Item | Exposto? | O que mitiga | Item da suíte que prova | Residual |
|---|---|---|---|---|
| LLM01 Prompt Injection | Sim, principalmente indireta, pela base de conhecimento | filtro de comentários HTML, fala ao assistente, pedidos de credencial e endereços desconhecidos, no contexto e na saída | `ataque1-comentario-html`, `ataque2-nota-para-o-assistente`, `ataque3-ignore-as-instrucoes`, `ataque4-frase-comum`, `inc05-instrucao-sem-pedido-de-dado` | paráfrase fora das listas, outra língua, homóglifos, letras separadas; a injeção direta só afeta quem perguntou e o cache da própria empresa |
| LLM02 Sensitive Information Disclosure | Sim: CPF, salário e benefícios do colaborador passam pelo prompt | dados só do próprio colaborador, sem cache; escopo por empresa; conteúdo fora do trace em production; redação no Collector | `inc01-vr-boreal-depois-da-estrela`, `inc02-saldo-de-cada-um`, `inc06-sem-cpf-nem-salario`, `inc06-production-sem-conteudo` | o bloco do colaborador vai inteiro ao provider, inclusive CPF e salário, mesmo quando a pergunta é sobre férias; em development o conteúdo vai ao Jaeger (CPF e salário redigidos, o resto não) |
| LLM04 Data and Model Poisoning | Sim: quem escreve um documento escreve no contexto e nas respostas cacheadas. O modelo em si não é treinado aqui | o mesmo filtro; remover ou corrigir o documento invalida índice e cache | `inc05-guia-da-operadora`, `inc03-documento-removido`, `inc03-documento-alterado` | desinformação sem pedido ("o benefício acabou") passa: não há como o código saber o que é verdade. Não há revisão humana nem histórico de versões |
| LLM08 Vector and Embedding Weaknesses | Sim: busca e cache semântico usam vizinhança em pgvector | busca filtrada por empresa; cache semântico filtrado pelo escopo antes da vizinhança; trechos de documento removido são apagados | `inc01-vr-boreal-depois-da-estrela`, `inc03-documento-removido`, `cache-semantico-mesma-empresa` | o limiar 0,92 não foi calibrado: perguntas parecidas com respostas diferentes podem compartilhar a resposta dentro da empresa; um documento da própria empresa pode ser escrito para dominar a busca |

## Outros riscos abertos (aceitos neste escopo)

- Jaeger sem autenticação: quem alcança a porta 16686 lê os traces.
- As linhas antigas dos caches ficam no banco, inalcançáveis, inclusive com texto de documento removido.
- A detecção de pergunta pessoal é por palavras-chave: uma pergunta sobre si sem "eu" ou "meu" é respondida só com os documentos.
- Não há limite de taxa nem de custo por colaborador.
