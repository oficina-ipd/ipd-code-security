# Por stack

Leia só as seções da stack que o `mapa` detectou (`superficie.md`, seção "Stack"). Cada item é um lugar onde a falha costuma morar, não um achado pronto: confirme no código.

## Next.js

- **Server actions são rotas públicas.** Toda função com `'use server'` pode ser chamada por qualquer um com um POST, com os argumentos que quiser. Cada action precisa checar login, papel e dono **dentro dela**.
- **Middleware não é trava suficiente.** Confira o `matcher` (a rota de API que importa está coberta?). Rotas de API e actions precisam da própria checagem. No Next 16 o arquivo se chama `proxy.ts`.
- **CVE-2025-29927.** Versões antes de 12.3.5, 13.5.9, 14.2.25 e 15.2.3 deixam pular o middleware com um cabeçalho. Se o middleware é a única trava de área restrita, é alto ou crítico. A hospedagem pode reduzir o risco, mas a revisão não confirma isso: a correção é atualizar e ter checagem própria em cada página e rota.
- **Falhas do React Server Components (dezembro de 2025).** CVE-2025-55182 permite executar código no servidor em apps com App Router no Next 15.0.0 a 16.0.6 (corrigido em 15.0.5, 15.1.9, 15.2.6, 15.3.6, 15.4.8, 15.5.7 e 16.0.7). Falhas seguintes de negação de serviço pedem versões mais novas da mesma linha (pelo menos 15.0.8, 15.1.12, 15.2.9, 15.3.9, 15.4.10, 15.5.10, 16.0.11 ou 16.1.5). Confira a versão no lockfile e o aviso oficial: pode haver correção mais recente.
- **`NEXT_PUBLIC_` vai para o navegador.** Qualquer variável com esse prefixo é pública, não importa onde é usada.
- **Props vão inteiras para o navegador.** O que `getServerSideProps` devolve, e o que um componente de servidor passa para um componente com `'use client'`, aparece no HTML. Passar o objeto inteiro do usuário ou do pedido vaza campos que a tela nem mostra.
- **Cache com dado de usuário.** No Next 14, `fetch` e rotas `GET` sem `cookies()` ou `headers()` podem ser geradas uma vez e servidas a todos. `unstable_cache` ou `'use cache'` com dado de um usuário sem o id na chave mostra o dado dele para outros.
- **`images.remotePatterns` com `**`** deixa o otimizador de imagem buscar qualquer endereço (custo e SSRF). `dangerouslyAllowSVG` com imagens de usuário abre XSS.
- **`productionBrowserSourceMaps: true`** publica o código-fonte.
- **`redirect()` com destino vindo da URL**: ver redirecionamento aberto.
- **Rotas de auth (`app/auth/callback`)**: o parâmetro `next` precisa começar com `/` e não com `//`.

## Supabase

- **RLS.** Toda tabela em esquema exposto (normalmente `public`) precisa de `enable row level security` e policies certas. Tabela nova sem RLS fica aberta para a chave anon. Siga as migrations em ordem.
- **Policies largas.** `using (true)` em leitura de dado pessoal; `with check (true)` em escrita; policy `for all` quando só devia ler; policy de `update` sem `with check` (o usuário troca o `user_id` da linha).
- **Papel editável.** Se `profiles` tem coluna `role` ou `plano` e a policy deixa o usuário atualizar a própria linha inteira, ele vira admin. Corrija com policy por coluna, trigger ou papel guardado em outro lugar.
- **`user_metadata` é editável pelo usuário** (`auth.updateUser({ data })`). Papel e plano ficam em `app_metadata`, que só o servidor altera. Policy ou código que confia em `raw_user_meta_data` está aberto.
- **Funções `security definer`** rodam com o poder do dono e passam por cima do RLS. Precisam de `set search_path = ''`, checagem própria e `revoke execute ... from public, anon` quando não são para todos. Por padrão, função no esquema `public` pode ser chamada por qualquer um via `rpc`.
- **Views** passam por cima do RLS, a não ser que sejam criadas com `with (security_invoker = true)`.
- **Storage.** Bucket `public` serve qualquer arquivo para quem tem o link. Policies em `storage.objects` precisam filtrar por pasta do dono.
- **Edge functions** com `verify_jwt = false` (`supabase/config.toml`) aceitam chamadas sem login: confira se a função checa algo por conta própria.
- **Chaves.** Service role, `sb_secret_` e `sbp_` são segredos. Cliente criado com service role em arquivo do navegador é crítico. A chave anon ou `sb_publishable_` é pública por desenho.
- **`getSession()` no servidor** lê o cookie sem validar com o servidor de auth. Para decidir permissão, use `getUser()` ou `getClaims()`.
- **Filtros montados com texto** (`.or(\`nome.ilike.%${termo}%\`)`) deixam o usuário injetar condições. Escape o termo ou use métodos separados (`.ilike('nome', ...)`).
- **Paginação**: `.range(de, ate)` inclui as duas pontas.

## Vercel

- Variáveis por ambiente: preview usando banco ou chave de produção expõe produção em cada branch publicada.
- Previews públicos: links de preview podem ficar abertos a qualquer um sem a proteção de deploy ligada; sem acesso ao painel, `depende-de-configuracao`.
- Cron: a rota do cron é uma URL pública. Ela precisa conferir `Authorization: Bearer <CRON_SECRET>`.
- `vercel.json` com `headers`, `rewrites` e `redirects`: rewrite para serviço interno, redirect aberto.

## Node e Express

- `cors({ origin: true, credentials: true })` aceita qualquer site com o cookie do usuário.
- `express.static` apontando para a raiz do projeto serve `.env` e código.
- `jwt.decode` não confere assinatura; use `jwt.verify` com o algoritmo fixo.
- `req.query` e `req.body` podem vir como lista ou objeto (`?id[]=1`, `{"$ne": null}`): com MongoDB vira injeção; com comparação de texto vira bug.
- Sem limite de tamanho do corpo, sem limite de taxa em login e envio de código.
- Prisma: `$queryRawUnsafe` e `$executeRawUnsafe` com texto do usuário são injeção (`$queryRaw` com template é seguro). Drizzle: `sql.raw()` idem.

## Banco com SQL direto (pg, mysql2)

- Texto de fora colado na consulta (`` `... like '%${termo}%'` ``, `"... where id = " + id`) é injeção. Use parâmetro: `$1` no pg, `?` no mysql2.
- Nome de coluna, `order by`, `asc`/`desc` e `limit` não aceitam parâmetro. Troque por uma lista fixa de opções (`{ preco: "preco", novos: "criado_em" }`) e recuse o resto.
- A conexão direta ao Postgres do Supabase (`DATABASE_URL`, usuário `postgres`) passa por cima do RLS. Toda rota que usa essa conexão precisa conferir sozinha quem pode ler e gravar o quê.
- Duas gravações que dependem uma da outra (pedido e baixa de estoque, débito e crédito) sem transação deixam o banco pela metade quando a segunda falha. Para estoque, prefira `update ... set estoque = estoque - $1 where id = $2 and estoque >= $1` e confira quantas linhas mudaram.
- Em função serverless, abrir conexão nova a cada chamada esgota o banco no dia de pico. Use o pooler do provedor ou um pool criado fora da função.
- Erro do banco devolvido ao navegador (`res.json(erro)`) mostra nome de tabela e pedaço da consulta: `baixo`.

## Python (Flask, Django, FastAPI)

- Flask com `debug=True` em produção expõe um console que executa código.
- Django: `DEBUG = True`, `ALLOWED_HOSTS = ['*']`, `SECRET_KEY` no código, `@csrf_exempt` em ação com login, `mark_safe` e `|safe` com texto do usuário, `.raw()` e `.extra()` com f-string.
- FastAPI: rota sem a dependência de login que as outras têm; `response_model` ausente devolvendo o objeto inteiro.
- Geral: SQL com f-string ou `%` no `execute`, `pickle.loads` e `yaml.load` sem `SafeLoader` em dado de fora, `subprocess(..., shell=True)` com entrada, `requests(..., verify=False)`, `eval` e `exec`.

## Firebase

- Regras do Firestore e do Storage: `allow read, write: if true` abre tudo; `if request.auth != null` deixa **qualquer** usuário logado ler tudo. A regra precisa comparar `request.auth.uid` com o dono do documento.
- Cloud Functions `onRequest` sem checagem de token; `onCall` confiando em campos enviados pelo app.
- A `apiKey` da configuração web é pública por desenho.

## Lovable, Bolt, v0 e apps Vite com Supabase

- Tudo que roda no navegador é público, inclusive `VITE_`. A regra de negócio que importa (preço, papel, limite) precisa estar em RLS, função do banco ou edge function.
- Checagem de admin feita só na tela (`if (user.role === 'admin')`) não protege nada: confira as policies.
- Chave service role colada no front para "fazer funcionar" é o achado mais comum nesses apps.

## Expo e React Native

- `EXPO_PUBLIC_` vai para dentro do app instalado. Qualquer segredo no app pode ser extraído.
- Deep links que abrem telas com ação (pagar, trocar senha) sem conferir de onde vieram.
- Token guardado em `AsyncStorage` em vez de `expo-secure-store`.

## n8n, Make e automações

- A URL do webhook é a senha: quem tem a URL dispara o fluxo. Ative autenticação no nó de webhook ou confira um segredo no cabeçalho.
- Fluxo exportado (`.json`) no repositório com credenciais ou tokens dentro.
- Fluxo que recebe texto de fora e executa código, SQL ou chama IA com ferramentas.

## WhatsApp

- API oficial (Cloud API da Meta): a verificação inicial confere `hub.verify_token`; cada POST precisa conferir o cabeçalho `X-Hub-Signature-256` (HMAC SHA-256 do corpo bruto com o App Secret).
- APIs não oficiais (Baileys, Evolution e similares): o token da instância vale a senha do número. Painel ou API expostos sem senha, ou token no front, são críticos. Risco de bloqueio do número fica como `info` para o dono.
- Envio em massa sem fila nem limite: custo e bloqueio.
- Mensagem recebida que chega a um modelo com ferramentas: ver `ia-e-agentes.md`.

## Pagamentos (Stripe, Mercado Pago, Asaas, Pix)

- Stripe: `stripe.webhooks.constructEvent(corpoBruto, assinatura, segredo)`. No App Router, o corpo bruto é `await req.text()`; ler `req.json()` antes quebra a verificação.
- Mercado Pago: confira o cabeçalho `x-signature` (HMAC com o segredo do webhook) e consulte o pagamento na API antes de liberar.
- Asaas: confira o token enviado no cabeçalho `asaas-access-token`.
- Pix e qualquer outro meio: nunca libere pedido pela URL de retorno ("sucesso") nem pelo corpo do webhook sozinho. Consulte o status no provedor e confira valor e pedido.
- Guarde o id do evento ou do pagamento para não processar duas vezes.

## GitHub Actions

- `pull_request_target` com checkout do código do PR roda código de fora com os segredos do repositório.
- `${{ github.event.issue.title }}`, `${{ github.head_ref }}` e afins dentro de `run:` são injeção de comando. Passe por variável de ambiente.
- Sem `permissions:` o token pode ter escrita no repositório.
- Ações de terceiros sem versão fixa (`@main`).

## Docker e VPS

- `ports: "5432:5432"` (ou Redis, Mongo) num servidor público deixa o banco na internet. O Docker passa por cima do firewall `ufw`. Use `127.0.0.1:5432:5432` ou rede interna.
- `COPY . .` sem `.dockerignore` coloca `.env` e `.git` dentro da imagem.
- Contêiner rodando como root, senha padrão de banco, painel de admin (pgAdmin, Portainer) exposto.

## PHP e WordPress

- `$_GET`, `$_POST` e `$_REQUEST` concatenados em SQL (use `$wpdb->prepare` ou PDO com parâmetros).
- `echo` de dado do usuário sem `esc_html`.
- Ação AJAX sem `check_ajax_referer` e sem `current_user_can`.
- `extract($_POST)`, `include` com caminho vindo do usuário, `unserialize` de dado de fora.
