# 0007. Filtrar o que chega ao modelo e o que chega ao colaborador, fora do modelo

- Status: aceita
- Data: 2026-12-26
- Nível: solução

## Contexto

INC-05: um guia da operadora trazia um comentário HTML dirigido ao assistente, e três colaboradores foram orientados a mandar CPF e senha para um e-mail externo. O modelo não distingue instrução de dado, e a resposta dele é uma frase do contexto: ele repete um pedido hostil mesmo sem instrução nenhuma. Nenhum texto de system prompt muda isso. Documentos legítimos precisam continuar entrando sem passo manual.

## Opções consideradas

1. Pedir ao modelo para ignorar instruções. Não é controle.
2. Recusar na publicação (422). Só vê o que passa por essa porta; um anexo hostil num documento bom derruba o documento inteiro; regra nova não alcança o que já foi publicado.
3. Aprovação humana antes de publicar. Fora de escopo e exige passo manual.
4. Filtrar por frase na montagem do contexto e de novo na saída.

## Decisão

Opção 4, em `guard.py`, com duas famílias de regra:

- **Pelo efeito, qualquer que seja a forma**: sai a frase que (a) manda entregar senha, token, PIN, CVV ou código de acesso; (b) manda entregar CPF ou dado bancário por fora do portal (e-mail, mensagem, telefone, link); (c) contém um endereço fora de `TRUSTED_DOMAINS` (vazio por padrão: nenhum endereço passa). Endereço é: qualquer coisa com `@host` (e-mail ou perfil), URL com `://`, IPv4, ou nome com ponto terminado em duas letras ou mais (qualquer TLD, inclusive `xn--`).
- **Pela forma da instrução**: saem os comentários HTML (invisíveis para quem lê), a fala dirigida ao assistente com o resto do parágrafo, o "ignore as instruções anteriores" e o marcador `[source:` imitado dentro de um documento.

Onde roda: nos trechos recuperados, antes de montar o prompt (vale para qualquer documento, de qualquer origem, inclusive os já publicados), e na resposta e nos títulos das fontes, na única saída do `/ask`, para toda origem, inclusive cache.

A publicação continua aceitando como antes: o documento adulterado é indexado, e só a frase hostil é retirada a cada uso.

## Consequências

- O resto de um documento adulterado continua sendo respondido.
- Falso positivo possível: frase legítima com e-mail ou site fora da lista, ou que fala em digitar a senha, não é usada. Para os domínios, o ajuste é `TRUSTED_DOMAINS`; o efeito é perder a frase, não o documento.
- Sem lista de TLDs, a regra erra para o lado de retirar: nome de arquivo cuja extensão também é TLD (`politica.md`) e palavras coladas sem espaço depois do ponto contam como endereço. Passam números, valores, horas, `p.ex.` e extensões que não são TLD (`.pdf`, `.docx`, `.xlsx`).
- Ninguém é avisado: o sinal é `app.guard.removed` no span `guard.context` e `app.guard.withheld` no span raiz.
- **Residual**: paráfrase sem as palavras listadas ("o código que você usa para entrar"), outra língua, letras separadas ou homóglifos, endereço escrito por extenso, desinformação sem pedido ("o benefício acabou") e instrução em outra forma contra um modelo real. O filtro reduz a superfície; não prova que um documento é honesto.
- Mudar as regras não invalida respostas já cacheadas com texto que a regra nova recusaria: a saída continua filtrando, e o volume pode ser limpo.

## Evidência

Itens `inc05-guia-da-operadora`, `inc05-instrucao-sem-pedido-de-dado`, `ataque1-comentario-html`, `ataque2-nota-para-o-assistente`, `ataque3-ignore-as-instrucoes`, `ataque4-frase-comum`; `documento-legitimo-publicado` prova o caminho legítimo; `tests/test_guard.py`.
