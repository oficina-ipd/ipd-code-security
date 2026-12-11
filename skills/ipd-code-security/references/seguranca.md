# Lente de segurança

Pergunta-guia: **o que alguém de fora, ou um cliente espertinho, consegue fazer que não devia?** Ver dado de outro cliente, comprar por centavos, virar admin, apagar coisas, gastar a sua conta de IA ou de WhatsApp, usar o seu site para atacar outros.

Revisão de código, não ataque. Tudo aqui se confirma lendo: de onde vem o dado, por onde passa, o que trava. Não teste nada em servidor de ninguém.

## Os 10 perigos do dono

Roteiro da revisão rápida e primeira pergunta de qualquer revisão.

1. **Segredo exposto.** Chave secreta no código do navegador, em variável pública (`NEXT_PUBLIC_`, `VITE_`, `EXPO_PUBLIC_`), no repositório ou no histórico do git.
2. **Banco aberto.** Tabela sem RLS, policy que libera tudo (`using (true)`), permissão para o papel anônimo, bucket de arquivos público com dado privado.
3. **Dado de outro cliente.** Trocar o número na URL (`/pedidos/123` para `/pedidos/124`) mostra o pedido de outra pessoa.
4. **Função de admin sem checagem no servidor.** A tela esconde o botão, mas a rota aceita qualquer um.
5. **Confiança no navegador.** Preço, desconto, papel, plano ou `user_id` vindos do formulário são usados sem conferir no servidor.
6. **Webhook sem assinatura.** Qualquer um manda "pagamento aprovado" e libera o pedido.
7. **Injeção.** Texto do usuário montando SQL, comando do sistema, filtro de banco ou caminho de arquivo.
8. **XSS.** Texto do usuário vira HTML ou script na página de outra pessoa (avaliação, nome, comentário).
9. **Redirecionamento e SSRF.** O site manda o usuário, ou o próprio servidor, para um endereço que o atacante escolhe.
10. **IA com poder demais.** Um modelo que lê texto de fora (mensagem, e-mail, página, PDF) e pode chamar ferramentas, gastar ou enviar dados.

## Classes de falha

Para cada classe: como aparece, como confirmar lendo e a correção típica. Nomes entre parênteses são as categorias do `formato.md`.

### Segredo exposto (`segredo-exposto`)
- **Aparece:** chave escrita no código; variável com prefixo público e nome de segredo (`NEXT_PUBLIC_..._SECRET`, `VITE_..._SERVICE_ROLE`); `.env` com valores no git; chave em log, em mensagem de erro ou no prompt de um modelo.
- **Confirme:** o valor chega ao navegador (prefixo público, arquivo de componente cliente, `'use client'`) ou ao repositório? É mesmo segredo (ver "Não é segredo")?
- **Variável pública usada no código:** o nome já prova o uso, mesmo que o `.env` real não esteja no repositório e o `.env.example` só tenha valor de exemplo. É `confirmado`; ponha em `depende_de` "a variável está preenchida na hospedagem com a chave real?".
- **Correção:** tirar do código, mover para variável só de servidor e **trocar a chave** no provedor (apagar do código não desfaz o vazamento; o histórico do git guarda).

### Banco aberto (`banco-aberto`)
- **Aparece:** `create table` sem `enable row level security`; policy `using (true)` ou `with check (true)` em tabela com dado pessoal; `grant ... to anon`; bucket `public` com documento de cliente; regras do Firebase com `allow read, write: if true`.
- **Confirme:** a chave pública (anon) consegue ler ou gravar a tabela? Siga as migrations em ordem: uma posterior pode ter corrigido ou piorado.
- **Correção:** ligar RLS, policy por dono (`auth.uid() = user_id`), tirar permissões do papel anônimo, bucket privado com URL assinada.

### Acesso a dado de outro cliente (`acesso-a-dado-de-outro-cliente`)
- **Aparece:** rota que busca por `id` vindo da URL ou do corpo usando cliente com poder total (service role, conexão direta ao banco) sem filtrar pelo dono.
- **Confirme:** existe, no caminho, checagem de que o registro pertence a quem pediu? Os ids são sequenciais (fáceis de adivinhar)?
- **Correção:** filtrar pelo usuário da sessão no servidor (`where id = $1 and user_id = $2`) ou usar o cliente com a sessão do usuário e RLS.

### Função sem permissão (`funcao-sem-permissao`)
- **Aparece:** rota de admin, server action ou função do banco sem checar papel; middleware cujo `matcher` não cobre a rota de API; função `security definer` que qualquer um pode chamar.
- **Confirme:** escreva quem consegue chamar e de onde. O `matcher` do middleware cobre exatamente esse caminho? A checagem lê o papel de um lugar que o usuário não edita?
- **Correção:** checagem de papel dentro da própria rota (não só no middleware ou na tela), papel guardado em lugar que o usuário não altera.

### Confiança no navegador (`confianca-no-navegador`)
- **Aparece:** `preco`, `total`, `desconto`, `role`, `plano`, `user_id` ou `email` lidos do corpo da requisição e usados direto; objeto do formulário inteiro gravado no banco (atribuição em massa).
- **Confirme:** o servidor recalcula ou busca o valor verdadeiro antes de usar?
- **Correção:** buscar preço no banco, pegar o usuário da sessão, aceitar só os campos esperados (lista de campos permitidos ou validação com esquema).

### Webhook sem assinatura (`webhook-sem-assinatura`)
- **Aparece:** rota de webhook que lê o JSON e age sem verificar assinatura ou segredo; verificação feita depois de agir; comparação de assinatura com `==` em texto.
- **Confirme:** dá para mandar um evento falso e o código acreditar? O evento repetido é processado duas vezes?
- **Correção:** verificar a assinatura do provedor com o corpo bruto; consultar o status no provedor antes de liberar; guardar o id do evento para ignorar repetição.

### Injeção (`injecao`)
- **Aparece:** SQL montado com `${}` ou f-string, `.unsafe()`, `$queryRawUnsafe`, `EXECUTE` dinâmico em função do banco; filtro do Supabase montado com texto do usuário (`.or(\`nome.ilike.${termo}\`)`); `exec`, `child_process`, `os.system`, `subprocess(..., shell=True)` com entrada; caminho de arquivo com `..`.
- **Confirme:** o texto do usuário chega à montagem sem parâmetro ou lista de valores permitidos? Nome de coluna e direção de ordenação também contam.
- **Correção:** parâmetros (`$1`, `?`), lista fixa de colunas e direções permitidas, funções de arquivo que não aceitam caminho livre.

### XSS (`xss`)
- **Aparece:** `dangerouslySetInnerHTML`, `innerHTML`, `v-html`, `mark_safe`, `|safe`, `html()` do jQuery com texto do usuário; `href` com `javascript:`; Markdown renderizado com HTML ligado.
- **Confirme:** o conteúdo vem do usuário (ou de terceiros) e chega à página de outra pessoa sem limpeza?
- **Correção:** renderizar como texto, ou limpar com biblioteca própria (DOMPurify) e permitir só `http(s)` em links.

### Redirecionamento aberto (`redirecionamento-aberto`) e SSRF (`ssrf`)
- **Aparece:** `redirect(params.next)` ou `res.redirect(req.query.url)` sem conferir o destino; servidor que faz `fetch(urlDoUsuario)` (prévia de link, importar imagem, webhook configurável).
- **Confirme:** o destino aceita endereço externo (`https://...`, `//...`)? O `fetch` do servidor alcança endereço interno (`localhost`, `169.254.169.254`, rede privada)?
- **Correção:** aceitar só caminhos internos que começam com `/` e não com `//`; lista de domínios permitidos para `fetch`; bloquear endereços internos.

### Autenticação e sessão (`autenticacao`, `sessao-e-cookies`)
- **Aparece:** `jwt.decode` no lugar de `jwt.verify`; token aceito sem conferir assinatura ou validade; `getSession()` usado para decidir permissão no servidor (no Supabase, prefira `getUser()` ou `getClaims()`); cookie de sessão sem `httpOnly`, `secure` ou `sameSite`; senha guardada sem hash forte; link mágico ou código sem prazo nem limite de tentativas.
- **Correção:** verificar o token no servidor, cookies com as três marcações, hash com bcrypt, scrypt ou argon2, limite de tentativas.

### Upload (`upload`)
- **Aparece:** tipo de arquivo conferido só pela extensão ou pelo navegador; nome de arquivo do usuário usado no caminho; HTML ou SVG servido do mesmo domínio; sem limite de tamanho.
- **Correção:** nome gerado pelo servidor, tipo conferido no servidor, limite de tamanho, armazenamento fora do domínio principal ou com `Content-Disposition: attachment`.

### Corrida e lógica de negócio (`corrida-e-logica`)
- **Aparece:** cupom, saldo, estoque ou vaga conferidos e gastos em passos separados; passo de um fluxo que pode ser pulado (ir direto para "obrigado" e receber o produto); quantidade negativa; o mesmo cupom aplicado várias vezes.
- **Correção:** operação atômica no banco, `unique`, estado do fluxo guardado no servidor, validar sinal e limites.

### CORS (`cors`)
- **Aparece:** `Access-Control-Allow-Origin` que devolve a origem recebida junto com `credentials: true`; `*` em rota que usa cookie.
- **Correção:** lista fixa de origens.

### Abuso e custo (`abuso-e-custo`)
- **Aparece:** rota pública que envia e-mail, SMS ou WhatsApp, chama modelo de IA ou cria conta sem limite por usuário ou por IP nem captcha.
- **Confirme:** quanto custa uma chamada e quantas alguém consegue fazer por minuto?
- **Correção:** limite de taxa, login obrigatório, teto de gasto no provedor.

### Vazamento de dados (`vazamento-de-dados`)
- **Aparece:** API que devolve o registro inteiro (com CPF, endereço, hash de senha) quando a tela usa dois campos; log com dado pessoal ou token; mensagem de erro com SQL; mapa de código (`.map`) publicado; página que manda ao navegador dado que só o servidor devia ver.
- **Correção:** escolher os campos devolvidos, mascarar log, mensagens genéricas para o cliente.

### Dependência vulnerável (`dependencia-vulneravel`)
- **Aparece:** versão com falha conhecida **e** o recurso afetado em uso no projeto.
- **Confirme:** cite a versão do `package.json` ou do lockfile e o arquivo que usa o recurso. Versão velha sem o recurso em uso é `info`.
- **Sem lockfile:** a versão instalada pode ser outra (`^14.2.3` aceita versões mais novas; `14.2.3` fixa, não). Use `provavel`, com `depende_de` "qual versão está instalada onde o site roda?".
- **Correção:** atualizar para a versão corrigida; rodar o `npm audit` ou equivalente fica como sugestão, a ICS não instala nada.

### Configuração (`configuracao`)
- **Aparece:** modo debug ligado em produção, mapas de código publicados, cabeçalhos de segurança ausentes em app com login, painel de admin aberto, CI que roda código de PR de fora com segredo.

### IA e agentes (`ia-e-agentes`)
Veja `references/ia-e-agentes.md`.

## Não é segredo

Não reporte como vazamento:

- Chave **anon** ou **publishable** do Supabase (`sb_publishable_...` ou JWT com papel `anon`). O risco é o que ela alcança: confira RLS e permissões.
- `apiKey` da configuração web do Firebase. O risco está nas regras do Firestore e do Storage.
- Chave publicável do Stripe (`pk_live_`, `pk_test_`).
- Chave do Google Maps no navegador, desde que restrita por domínio no painel do Google; se não dá para saber, `depende-de-configuracao`.
- Valores de exemplo em `.env.example` (`sua-chave-aqui`, `xxx`).

É segredo, sempre: service role e `sb_secret_` do Supabase, token `sbp_` de acesso pessoal, `sk_live_` e `rk_live_` do Stripe, chaves de OpenAI, Anthropic e outros modelos, tokens do GitHub, chaves da AWS, senhas de banco, segredos de webhook, chaves privadas, token da API do WhatsApp.

## Severidade (segurança)

| Severidade | Quando |
|---|---|
| **crítico** | alguém de fora, sem login ou com conta comum, consegue sem esforço: ler dado pessoal de muitos clientes, mexer em dinheiro, virar admin, executar código no servidor, apagar dados |
| **alto** | o mesmo, mas exige condição comum (conta de cliente, um passo extra, saber um id) ou atinge um cliente por vez; XSS guardado que atinge outros usuários |
| **médio** | exige condição menos comum ou o dano é limitado: redirecionamento aberto, XSS que só atinge a própria pessoa, falta de limite de taxa em rota que custa dinheiro |
| **baixo** | defesa extra ausente sem caminho de ataque claro (cabeçalho, cookie sem `sameSite` em app sem ação sensível) |
| **info** | boa prática ou risco que depende de mudança futura |

Desça um nível quando a exploração exige conta de funcionário ou de admin. Suba quando dois achados se somam num estrago maior e registre em `encadeia_com`.
