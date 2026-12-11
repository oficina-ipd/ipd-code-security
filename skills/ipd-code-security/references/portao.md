# Portão de prova

Todo achado **alto** ou **crítico** passa por aqui antes de entrar no relatório. Achado médio passa quando a dúvida é grande. O objetivo é simples: o dono vai parar o que está fazendo para corrigir o que você chamar de crítico. Então tem que ser verdade.

## As cinco perguntas (segurança)

Responda no código, com arquivo e linha. Cada resposta vai para o campo `prova` do achado.

1. **Quem consegue disparar?** (`quem_dispara`)
   Visitante sem login, cliente logado, funcionário ou só admin. Seja específico: "qualquer visitante, com um POST para `/api/checkout`".
2. **Qual é o caminho?** (`caminho`)
   Da entrada até o efeito: `app/api/checkout/route.ts:14` lê `preco` do corpo → `lib/pedido.ts:31` grava sem conferir → cobrança com o valor enviado. Se você não consegue escrever o caminho inteiro, o achado ainda não está provado.
3. **Que travas existem no caminho?** (`travas_verificadas`)
   Liste o que você **conferiu**: middleware e o `matcher` dele, checagem de login e de papel, RLS e policies (siga as migrations até a última), validação de esquema, configuração do framework, a ordem das camadas. Achou uma trava que segura? Não é achado (ou é de severidade menor).
4. **O que o negócio perde?** (`impacto_negocio`)
   Em palavras de dono: "qualquer pessoa compra qualquer produto por R$ 0,01", "qualquer cliente vê CPF e endereço de todos os outros". Nada de "comprometimento da integridade".
5. **Depende de algo fora do código?** (`depende_de`)
   RLS aplicada direto no painel, variável de ambiente, regra do provedor, proteção da hospedagem. Se a resposta muda o veredito e você não tem como ver, use `depende-de-configuracao` e escreva a pergunta exata que o dono precisa checar ("No painel do Supabase, a tabela `clientes` está com RLS ligado?").

`reproducao` é opcional: um roteiro de como provar no ambiente de teste do próprio dono (por exemplo, um teste automatizado ou um `curl` contra `localhost`). Nunca contra produção, nunca contra sistema de terceiros.

## Engenharia: exemplo concreto

Achado de engenharia alto ou crítico precisa de um caso:

- **Entrada:** "cupom com validade `2026-12-31`, usado às 22h do dia 31 em Brasília".
- **Esperado:** aceitar.
- **O código faz:** recusa, porque `new Date('2026-12-31')` é 21h do dia 30 em Brasília (`lib/cupom.ts:22`).

Escreva isso em `prova.caminho` e o efeito no negócio em `prova.impacto_negocio`. `quem_dispara` pode ser "uso normal" e `travas_verificadas` diz o que você conferiu (um teste que cobre o caso, uma checagem em outra camada).

## Vereditos

| Veredito | Quando usar |
|---|---|
| `confirmado` | o caminho fecha no código, as travas foram conferidas e nenhuma segura |
| `provavel` | o caminho fecha, mas falta ver um pedaço (arquivo gerado, biblioteca, comportamento do framework) |
| `depende-de-configuracao` | o resultado depende de algo fora do código; preencha `depende_de` com a pergunta para o dono |
| `aceito` | é real, mas o projeto escolheu assim de propósito e está documentado (comentário, README, decisão); fica no relatório como informação |
| `duplicado` | mesma causa de outro achado; preencha `duplicado_de` |
| `falso-positivo` | olhou de novo e não é problema; diga em `explicacao` o que segura |

Achados `duplicado` e `falso-positivo` continuam no JSON (a conferência conta), mas saem da lista principal do relatório.

**`provavel` ou `depende-de-configuracao`?** O que está escrito no repositório decide.

- O problema aparece no código ou numa migration (tabela criada sem RLS, variável pública com nome de segredo, versão vulnerável no `package.json`): `confirmado` ou `provavel`, mesmo que alguém possa ter corrigido depois no painel. Escreva essa dúvida em `prova.depende_de`.
- O código sozinho não mostra problema e a resposta está toda fora dele (tabela criada só no painel, rota que só fica segura com proteção de senha na hospedagem): `depende-de-configuracao`.

Toda pergunta em `depende_de`, de qualquer veredito, aparece na seção "Checar no painel" do relatório. Não precisa repetir no resumo.

## Calibrando a severidade

Comece pela tabela de `seguranca.md` ou `engenharia.md` e ajuste:

- **Desça um nível** quando: precisa de conta de funcionário ou admin; precisa de outra falha que não existe; o dano é limitado a quem disparou; há trava parcial (limite de taxa, valor máximo).
- **Desça para `info`** quando: o código está morto (nada chama); é só ambiente de desenvolvimento; é exemplo ou teste.
- **Suba um nível** quando: dois achados se somam (rota de admin aberta + cupom de 100% = produtos de graça); o dado é sensível (CPF, saúde, cartão); atinge todos os clientes de uma vez.
- **Nunca** chame de crítico: falta de cabeçalho de segurança, dependência velha sem o recurso afetado em uso, chave pública por desenho, "poderia ser melhor".

## Juntando achados

- **Mesma causa, vários lugares:** um achado só, com os outros arquivos em `tambem_em` (`"arquivo:linha"`). Cinco rotas sem checagem de papel pelo mesmo motivo viram um achado com quatro itens em `tambem_em`.
- **Causas diferentes que se somam:** achados separados, cada um com o id do outro em `encadeia_com`, e a soma explicada no `impacto_negocio` do mais grave.
- **Mesmo problema achado em dois lotes:** mantenha o mais completo, marque o outro como `duplicado`.

## Exemplos

**Sobe para crítico, confirmado.** `app/api/admin/cupons/route.ts` cria cupom sem checar papel. O `middleware.ts` tem `matcher: ['/admin/:path*']`, que não cobre `/api/admin/...`. Quem dispara: qualquer visitante. Impacto: cria cupom de 100% e compra tudo de graça.

**Cai para falso-positivo.** `lib/supabase-admin.ts` usa a service role, mas só é importado por arquivos com `import 'server-only'` e por rotas de API que conferem o papel antes. A chave fica em variável sem prefixo público. Nada vaza.

**Vira depende-de-configuracao.** A migration cria `pedidos` sem RLS, mas uma migration posterior com nome de "ajustes" não existe no repositório e o projeto usa o painel do Supabase para mudanças. Pergunta para o dono: "a tabela `pedidos` está com RLS ligado no painel?".

**Cai de alto para médio.** Redirecionamento aberto em `/auth/callback?next=` que só funciona depois de login válido: serve para phishing, mas não dá acesso a nada.

---

Inspirado no portão de sete perguntas da skill triage-validation do Claude-BugHunter, de Sachin Sharma (CC BY 4.0). Reescrito do zero para revisão de código do próprio dono.
