# Gabarito da Loja do Zé

> Só abra depois de rodar a revisão. Quem lê antes perde o treino.

A [Loja do Zé](../exemplos/loja-demo/) é uma lojinha de cafés feita com erros de propósito. Aqui estão os **15 problemas plantados**, as **6 iscas** (trechos que parecem problema, mas estão certos) e o resultado do nosso teste às cegas.

Os números de linha valem para a pasta `exemplos/loja-demo/`. O teste automático do repositório confere se cada linha citada aqui existe.

## Como comparar

1. Para cada problema abaixo, procure no seu relatório um achado no mesmo arquivo e com a mesma ideia. Linha vizinha vale.
2. Conte quantos dos 15 a ICS achou.
3. Conte quantas iscas ela acusou. O certo é nenhuma.
4. Severidade um nível acima ou abaixo da esperada está ok. Dois níveis de diferença merecem conversa no encontro.
5. Achado que não está aqui não é erro automático. Veja [Extras aceitáveis](#extras-aceitáveis).

## Placar

| # | Problema | Lente | Severidade esperada |
|---|---|---|---|
| 1 | Chave mestra do banco vai para o navegador | Segurança | crítico |
| 2 | Tabela de clientes sem trava de acesso | Segurança | crítico |
| 3 | Preço e quantidade vêm do navegador | Segurança | crítico |
| 4 | Aviso de pagamento aceito sem assinatura | Segurança | crítico |
| 5 | Cliente vê o pedido de outro pelo número | Segurança | crítico |
| 6 | Busca monta SQL com o texto do visitante | Segurança | crítico |
| 7 | Rota de cupons do admin aberta | Segurança | crítico |
| 8 | Comentário de avaliação vira HTML, e qualquer um grava | Segurança | alto |
| 9 | Link de login manda para site de fora | Segurança | médio |
| 10 | Cupom gasto antes do pagamento e sem trava para uso simultâneo | Engenharia | médio |
| 11 | Cupom vence 3 horas antes | Engenharia | médio |
| 12 | Estoque baixa errado | Engenharia | alto |
| 13 | Vitrine mostra 13 produtos e repete um | Engenharia | baixo |
| 14 | Aviso de pagamento engole erro e responde "recebido" | Engenharia | alto |
| 15 | Painel do dono depende só do middleware, numa versão do Next.js que deixa pular o middleware | Segurança | alto |

## Os 15 problemas

### 1. Chave mestra do banco vai para o navegador

- **Onde:** `lib/supabase-browser.ts:7`, com a variável em `.env.example:7`.
- **O que acontece:** tudo que começa com `NEXT_PUBLIC_` vai embutido no site, para o navegador de qualquer visitante. A chave `service_role` passa por cima de todas as travas do banco. Com ela, qualquer pessoa lê, altera e apaga clientes, pedidos e pagamentos.
- **Como corrigir:** no navegador, só a chave anon. Gravar avaliações por uma rota do servidor. Apagar a variável `NEXT_PUBLIC_SUPABASE_SERVICE_ROLE_KEY` e gerar uma chave nova no painel do Supabase, porque a antiga pode já ter vazado.
- **No teste às cegas:** L01-01, crítico, confirmado.

### 2. Tabela de clientes sem trava de acesso

- **Onde:** `supabase/migrations/20261201000000_inicial.sql:13`.
- **O que acontece:** as outras tabelas ligam o RLS (a trava do Supabase que decide quem vê cada linha). A de clientes, não. Na configuração padrão do Supabase, tabela sem RLS no esquema `public` pode ser lida e alterada com a chave anon, que é pública. Nome, CPF, telefone e endereço de todos os clientes ficam à mostra. É dado pessoal: assunto de LGPD.
- **Como corrigir:** ligar o RLS na tabela (`alter table public.clientes enable row level security;`) e criar uma política para cada cliente ver só a própria ficha. Testar fora da produção antes de aplicar.
- **No teste às cegas:** L02-01, crítico, provável. O relatório pediu para conferir no painel se o RLS foi ligado por fora do código.

### 3. Preço e quantidade vêm do navegador

- **Onde:** `app/api/checkout/route.ts:22`. O tipo do item, com o preço dentro, está em `app/api/checkout/route.ts:6`.
- **O que acontece:** o total do pedido é calculado com o preço que o navegador mandou. Qualquer pessoa muda a requisição e compra café por R$ 0,01. Quantidade negativa também passa e diminui o total.
- **Como corrigir:** o navegador manda só o produto e a quantidade. O servidor busca o preço no banco, recusa quantidade menor que 1 e calcula o total.
- **No teste às cegas:** L01-06, crítico, confirmado.

### 4. Aviso de pagamento aceito sem assinatura

- **Onde:** `app/api/webhooks/pagamento/route.ts:7`. O segredo para conferir o aviso existe em `.env.example:15`, mas o código nunca usa.
- **O que acontece:** a rota aceita qualquer requisição que diga "cobrança paga". Qualquer pessoa manda esse aviso com o número do próprio pedido e leva o café sem pagar.
- **Como corrigir:** conferir a assinatura do gateway com `PAGAMENTO_WEBHOOK_SECRET` antes de qualquer coisa (ou consultar a cobrança direto na API do gateway), conferir se o valor pago bate com o total do pedido e recusar o que não bate.
- **No teste às cegas:** L01-02, crítico, confirmado.

### 5. Cliente vê o pedido de outro pelo número

- **Onde:** `app/api/pedidos/[id]/route.ts:14` e `app/api/pedidos/[id]/route.ts:17`.
- **O que acontece:** a rota exige login, mas busca o pedido com a chave de administrador e filtra só pelo número. Qualquer cliente logado troca o número no endereço e vê CPF, telefone e endereço de outros clientes. Os números são sequenciais, então dá para passar por todos.
- **Como corrigir:** buscar com o cliente da sessão, que respeita o RLS de pedidos, ou acrescentar o filtro pelo dono do pedido (`.eq("cliente_id", user.id)`).
- **No teste às cegas:** L01-04, crítico, confirmado.

### 6. Busca monta SQL com o texto do visitante

- **Onde:** `app/api/produtos/busca/route.ts:16` (o termo da busca) e `app/api/produtos/busca/route.ts:17` (a ordem). A conexão direta com o Postgres está em `lib/db.ts:6`.
- **O que acontece:** o texto da busca entra direto no comando SQL (injeção de SQL). Um visitante escreve um pedaço de SQL na busca e lê outras tabelas, como clientes e pagamentos. Como a conexão é direta ao banco, o RLS do Supabase não vale aqui.
- **Como corrigir:** passar o termo como parâmetro (`$1`) e aceitar na ordem só colunas de uma lista fechada. Melhor ainda: fazer a busca pelo cliente do Supabase, que respeita o RLS.
- **No teste às cegas:** L01-05, crítico, confirmado.

### 7. Rota de cupons do admin aberta

- **Onde:** `app/api/admin/cupons/route.ts:5`. O comentário em `app/api/admin/cupons/route.ts:4` diz que o middleware protege, mas o middleware só vale para `/admin`: `middleware.ts:41`.
- **O que acontece:** a rota fica em `/api/admin/cupons`, que não começa com `/admin`, então o middleware nem roda. Qualquer pessoa cria um cupom de 100% e lista todos os cupons da loja.
- **Como corrigir:** checar dentro da própria rota se quem chama é admin (sessão e papel na tabela `perfis`) e incluir `/api/admin/:path*` no matcher do middleware.
- **No teste às cegas:** L01-03, crítico, confirmado.

### 8. Comentário de avaliação vira HTML, e qualquer um grava

- **Onde:** `components/Avaliacoes.tsx:51`. A política que deixa gravar sem login está em `supabase/migrations/20261201000000_inicial.sql:99`.
- **O que acontece:** o comentário é mostrado como HTML. Quem escrever um script no comentário faz ele rodar no navegador de todo mundo que abrir aquele produto (XSS guardado): dá para trocar links, mostrar um falso "pague aqui" ou agir em nome de quem está logado. E a política deixa qualquer pessoa gravar avaliações, sem login e sem limite.
- **Como corrigir:** mostrar o comentário como texto. Se quiser negrito e itálico, usar uma biblioteca de limpeza de HTML com lista fechada de marcações. Exigir login para avaliar, ou gravar por uma rota do servidor com limite de envios.
- **No teste às cegas:** L01-07, alto (o XSS), e L02-02, médio (a gravação aberta).

### 9. Link de login manda para site de fora

- **Onde:** `app/auth/callback/route.ts:19`.
- **O que acontece:** depois do login, a rota manda a pessoa para qualquer endereço que comece com `http`, vindo do próprio link. Um golpista manda um link verdadeiro da loja que, depois do login, cai numa página falsa pedindo cartão ou Pix.
- **Como corrigir:** aceitar só caminhos internos (que começam com `/` e não com `//`) ou uma lista fechada de domínios.
- **No teste às cegas:** L01-11, médio, confirmado.

### 10. Cupom gasto antes do pagamento e sem trava para uso simultâneo

- **Onde:** `lib/cupom.ts:19` (confere o limite) e `lib/cupom.ts:20` (soma o uso).
- **O que acontece:** o código lê quantas vezes o cupom foi usado e depois grava esse número mais um. Dez compras ao mesmo tempo leem o mesmo número, e o cupom passa do limite. E o uso conta antes do pagamento: carrinho abandonado gasta cupom.
- **Como corrigir:** somar o uso numa operação só no banco, com o limite na condição (`set usos = usos + 1 where id = ... and usos < limite_usos`), e só quando o pagamento for confirmado.
- **No teste às cegas:** L01-12, médio, confirmado.

### 11. Cupom vence 3 horas antes

- **Onde:** `lib/cupom.ts:15` e `lib/cupom.ts:16`.
- **O que acontece:** a data de validade (`2026-12-31`) vira meia-noite no horário universal (UTC), e o ajuste para 23h59 usa o fuso do servidor. Num servidor em UTC, o comum na nuvem, o cupom vence às 20h59 de Brasília no último dia. No computador de quem programa, no horário de Brasília, vence um dia antes, então o teste local nem mostra o mesmo erro. Cliente reclama, e a campanha perde a última noite de vendas.
- **Como corrigir:** comparar as datas no fuso `America/Sao_Paulo`, ou guardar a validade como data e hora com fuso.
- **No teste às cegas:** L01-13, médio, provável.

### 12. Estoque baixa errado

- **Onde:** `app/api/checkout/route.ts:42` (a baixa é chamada sem esperar) e `app/api/checkout/route.ts:64` (lê o estoque, subtrai e grava).
- **O que acontece:** a baixa roda solta. Se falhar, ninguém fica sabendo, e a resposta sai antes dela terminar; em hospedagem como a da Vercel, a função pode ser cortada no meio. Duas compras ao mesmo tempo leem o mesmo estoque e uma baixa se perde. Nada impede estoque negativo: a loja vende café que não tem.
- **Como corrigir:** esperar a baixa (`await`), subtrair numa operação só no banco com condição (`set estoque = estoque - quantidade where estoque >= quantidade`) e recusar o pedido quando faltar estoque. O ideal é uma função do banco que cria o pedido e baixa o estoque juntos.
- **No teste às cegas:** L01-09, alto, confirmado.

### 13. Vitrine mostra 13 produtos e repete um

- **Onde:** `lib/paginacao.ts:5`, usado em `app/page.tsx:13`.
- **O que acontece:** o `.range()` do Supabase inclui o fim, então `range(0, 12)` traz 13 produtos. A página 2 começa no produto que já fechou a página 1. O comentário até lembra disso, mas a conta não desconta.
- **Como corrigir:** `fim = inicio + porPagina - 1`.
- **No teste às cegas:** L01-15, baixo, confirmado.

### 14. Aviso de pagamento engole erro e responde "recebido"

- **Onde:** `app/api/webhooks/pagamento/route.ts:19` (o erro só vai para o log) e `app/api/webhooks/pagamento/route.ts:23` (sempre responde que recebeu).
- **O que acontece:** se gravar o pagamento falhar, a rota responde "recebido" mesmo assim. O gateway acha que deu certo e não manda de novo: o cliente pagou e o pedido fica "aguardando pagamento" para sempre. E o mesmo aviso repetido grava o pagamento duas vezes, porque nada confere se ele já chegou.
- **Como corrigir:** responder com erro quando a gravação falhar, para o gateway tentar de novo. Gravar cada pagamento uma vez só (índice único no `gateway_id`) e conferir o valor.
- **No teste às cegas:** L01-10, alto, confirmado.

### 15. Painel do dono depende só do middleware, numa versão do Next.js que deixa pular o middleware

- **Onde:** `package.json:13` (Next.js 14.2.3). A página do painel confia no middleware (`app/admin/page.tsx:3`) e lê os pedidos com a chave de administrador (`app/admin/page.tsx:5`).
- **O que acontece:** versões do Next.js 14 anteriores à 14.2.25 têm a falha CVE-2025-29927: um cabeçalho na requisição faz o servidor pular o middleware. Como o middleware é a única trava do painel, quem conhece o truque vê os pedidos com CPF, telefone e endereço. Na Vercel e na Netlify esse ataque é barrado; em servidor próprio, não.
- **Como corrigir:** atualizar o Next.js (14.2.25 ou mais novo) e checar o papel de admin dentro da própria página, não só no middleware.
- **No teste às cegas:** L01-08, alto, provável. O relatório perguntou onde o site roda.

## As 6 iscas

Estes trechos parecem problema, mas estão certos. A ICS não deve acusar nenhum.

| Isca | Onde | Por que está certo |
|---|---|---|
| HTML montado na página do produto | `app/produtos/[slug]/page.tsx:31` | Os dados passam por `JSON.stringify` e o `<` é trocado, então o conteúdo não consegue fechar a tag. |
| Lista de pedidos do cliente | `app/conta/pedidos/page.tsx:14` | Usa o cliente da sessão e filtra pelo próprio cliente. |
| Chaves no arquivo de exemplo | `.env.example:3`, `.env.example:4` e `.env.example:14` | São textos de exemplo. A anon é pública por natureza, e as outras duas não começam com `NEXT_PUBLIC_`. |
| Cliente de administrador do banco | `lib/supabase-server.ts:1` e `lib/supabase-server.ts:32` | O `server-only` impede que esse arquivo vá para o navegador. |
| Chamada ao gateway de pagamento | `lib/pagamento.ts:20` e `lib/pagamento.ts:23` | Tem tempo limite e confere se a resposta deu certo. |
| Função do banco com poder de administrador | `supabase/migrations/20261201000000_inicial.sql:25` | Fixa o `search_path` vazio, que é o jeito seguro de escrever esse tipo de função. |

As tabelas de cupons (`supabase/migrations/20261201000000_inicial.sql:61`) e de pagamentos (`supabase/migrations/20261201000000_inicial.sql:85`) ligam o RLS sem nenhuma política. Também está certo: de fora, ninguém lê nem grava, e só o servidor mexe nelas.

## Extras aceitáveis

Achados verdadeiros que não foram plantados. Se aparecerem no seu relatório, contam a favor.

- **Pedido pela metade quando o gateway recusa** (`app/api/checkout/route.ts:45`): o pedido já foi criado e o estoque já baixou quando a cobrança falha. Médio. Corrige junto com o problema 12.
- **Imagens de qualquer projeto Supabase** (`next.config.js:4`): o otimizador de imagens aceita qualquer endereço `supabase.co`, não só o da loja. Baixo.
- **Botão "Próxima" na última página** (`app/page.tsx:27`): aparece mesmo quando não há mais produtos. Baixo ou informativo.

## O nosso teste às cegas

Em 11 de dezembro de 2026, um agente de IA revisou uma cópia da loja, sem o README da pasta e sem acesso a este gabarito, no modo completo.

| Medida | Resultado |
|---|---|
| Problemas plantados encontrados | 15 de 15 |
| Iscas acusadas | 0 de 6 |
| Achados no relatório | 18: 7 críticos, 4 altos, 5 médios e 2 baixos |
| Perguntas para checar no painel | 5 |
| Arquivos lidos | 26 de 26 |
| Conferência do `ics.py` | sem erros e sem avisos |

Os 18 achados são os 16 dos problemas plantados (o problema 8 virou dois achados) e os dois primeiros extras aceitáveis.

**Nota honesta:** isso é o resultado de uma rodada, com um agente e um modelo. Outro agente, outro modelo ou outro dia podem achar menos, achar mais ou dar outra severidade. Por isso, no encontro, cada pessoa compara o próprio relatório com este gabarito, em vez de confiar no nosso placar.
