<p align="center">
  <img src="docs/img/banner.png" alt="IPD Code Security: engenharia e segurança numa revisão só, com relatório em português para o dono" width="100%" />
</p>

# IPD Code Security

**Revisão de código que acha o bug que dá prejuízo e a brecha que alguém usaria contra você, numa passada só, com relatório em português para o dono.**

Feito pela [Oficina IPD](https://github.com/oficina-ipd), o braço open-source da comunidade [IA para Donos](https://www.iaparadonos.com/comunidade).

[Português](#português) · [English](#english)

---

## Português

<p align="center">
  <img src="docs/img/relatorio-exemplo.png" alt="Relatório da ICS para a Loja do Zé: resumo para o dono, placar por gravidade e o que corrigir primeiro" width="640" />
</p>

### O que faz

Em uma frase: **você pede ao seu agente de IA "revisa o meu projeto com a ICS" e recebe um relatório que diz, sem jargão, o que pode dar prejuízo, o que alguém poderia usar contra o seu sistema e o que corrigir primeiro.**

A ICS (IPD Code Security) é uma skill: um manual que o seu agente de IA segue para revisar código. Ela funciona no Claude Code, no Codex, no OpenCode, no OpenBot e em outros agentes que aceitam skills. Lê o código com duas lentes ao mesmo tempo:

| Lente | O que procura | Exemplo da Loja do Zé |
|---|---|---|
| **Engenharia** | o que quebra, cobra errado, perde venda ou estraga dado no uso normal | o cupom do último dia para de valer às 20h59, por causa do fuso do servidor |
| **Segurança** | o que alguém de fora, ou um cliente espertinho, usaria contra o sistema | a chave que abre o banco inteiro foi parar no site, e qualquer visitante lê o CPF dos clientes |

Como ela trabalha:

1. **Mapa.** Escolhe os arquivos que importam e separa em lotes, os mais arriscados primeiro.
2. **Revisão por lote.** Lê cada lote com as duas lentes.
3. **Portão de prova.** Nenhum problema grave entra no relatório sem o caminho completo, as travas conferidas e o impacto no negócio. É isso que corta o alarme falso.
4. **Conferência.** Um script confere se cada arquivo e linha citados existem e se nenhum arquivo ficou sem leitura.
5. **Relatório.** Resumo para o dono, placar por gravidade, ordem de correção, perguntas para checar no painel e um prompt pronto para corrigir cada item.

Três modos:

| Modo | Quando usar | O que lê |
|---|---|---|
| **completa** | primeira revisão, antes de lançar, uma vez por mês | o projeto inteiro |
| **diff** | antes de juntar ou publicar uma mudança | só o que mudou |
| **rápida** | "tenho 15 minutos" | portas de entrada, banco e configuração |

Pra quem: dono de pequeno negócio que tem um app, site ou automação feito com IA e quer saber se está seguro antes de publicar. Também serve para quem programa e quer uma segunda leitura.

Não faz:

- **não ataca nem testa site no ar.** Só lê código: o seu, ou o de quem autorizou;
- **não corrige sozinha.** Corrige só o item que você pedir, depois do relatório;
- **não substitui um pentest** (teste de invasão feito por especialista) em sistema que guarda muito dinheiro ou dado sensível.

### Instalação (3 passos)

Escolha **um** caminho. Prefira o mais curto que funcionar na sua máquina.

#### Opção A: um comando

No Mac ou no Linux, abra o Terminal e cole:

```bash
curl -fsSL https://raw.githubusercontent.com/oficina-ipd/ipd-code-security/main/instalar.sh | bash
```

No Windows, abra o PowerShell e cole:

```powershell
irm https://raw.githubusercontent.com/oficina-ipd/ipd-code-security/main/instalar.ps1 | iex
```

O instalador acha os agentes que você tem e copia a skill para a pasta de cada um:

| Agente | Pasta da skill |
|---|---|
| Claude Code | `~/.claude/skills` |
| Codex e OpenCode | `~/.agents/skills` |
| Hermes | `~/.hermes/skills` |
| Antigravity | `~/.gemini/config/skills` |

Ele não pede senha de administrador, não instala mais nada e guarda a versão anterior em `~/.ics-backup`. Prefere ler antes de rodar? O [instalar.sh](instalar.sh) e o [instalar.ps1](instalar.ps1) são curtos e comentados. Para atualizar, rode o mesmo comando de novo.

#### Opção B: plugin do Claude Code

Dentro do Claude Code, digite:

```text
/plugin marketplace add oficina-ipd/ipd-code-security
/plugin install ics@oficina-ipd
```

O plugin traz a skill e três atalhos: `/ics:completa` (o projeto todo), `/ics:diff` (só o que mudou) e `/ics:rapida` (cerca de 15 minutos). Se os atalhos não aparecerem, rode `/reload-plugins`.

#### Opção C: OpenBot

Peça ao seu agente do OpenBot:

```text
Baixe a pasta skills/ipd-code-security do repositório https://github.com/oficina-ipd/ipd-code-security, com as pastas scripts, references e assets, e crie uma skill local com ela.
```

Outro agente que aceita skills (uma pasta com `SKILL.md`)? Copie a pasta [`skills/ipd-code-security`](skills/ipd-code-security/) inteira para a pasta de skills dele.

#### Depois de instalar

1. Feche e abra o agente de novo, para ele achar a skill.
2. Abra o agente na pasta do seu projeto e peça: `Revisa o meu projeto com a ICS.` Outras frases prontas estão no [PROMPT.md](PROMPT.md).
3. No fim, abra o arquivo `.ics/relatorio.html` no navegador. Se travar, abra um [issue de feedback](https://github.com/oficina-ipd/ipd-code-security/issues/new?template=feedback.md).

Primeira vez? Treine na [Loja do Zé](exemplos/loja-demo/), um projeto com erros de propósito, e compare o seu relatório com o [gabarito](docs/gabarito-loja-demo.md).

### Configurar a chave de IA

**Não precisa de chave nova.** A ICS roda dentro do agente que você já usa, com o modelo e o plano dele. A gente não guarda nem cobra nada.

1. Use o seu agente já configurado, com a sua conta ou a sua chave.
2. Opcional, mas recomendado: instale o Python 3.9 ou mais novo, pelo [python.org](https://www.python.org/downloads/). Com ele, o script da ICS confere cada achado sozinho e gera o relatório em HTML. Sem ele, a ICS funciona com a conferência feita à mão. O script não usa internet e não instala nada.
   - No Mac, se aparecer o pedido para instalar as ferramentas de linha de comando da Apple, aceite. É gratuito.
   - No Windows, durante a instalação do Python, marque **Add python.exe to PATH**.
3. Uma revisão completa gasta mais do seu plano do que uma conversa comum. Em projeto grande, comece pela **rápida**.

**Não compartilhe a chave** em issue, print, vídeo ou grupo. Se a ICS achar uma chave no seu código, o relatório mostra só os 4 primeiros caracteres.

### Riscos e limites

- **Só código seu ou autorizado.** Código de cliente ou de outra empresa, só com autorização por escrito.
- **IA erra.** O portão de prova e a conferência cortam muito alarme falso, mas ainda pode sobrar achado errado ou passar problema. Trate o relatório como uma segunda opinião forte, não como certificado de segurança.
- **Só leitura.** A ICS não roda o código do projeto (nem instalação de pacotes, build ou testes) e só escreve na pasta `.ics/`. Correção só quando você pedir, um item por vez.
- **O painel fica de fora.** O que está configurado no painel do Supabase, da Vercel ou do Firebase não aparece no código. Isso vira pergunta na seção "Checar no painel" do relatório.
- **O modelo pesa.** O resultado depende do modelo do seu agente. Para a revisão completa, use o melhor que o seu plano permite.
- Limites conhecidos: projeto com mais de 600 arquivos pede começar pela rápida. A ICS tem referência própria para 15 stacks comuns, entre elas Next.js, Supabase, Vercel, Firebase, Lovable e Bolt, n8n e Make, WhatsApp, pagamentos e WordPress. Fora delas, usa as regras gerais.

### Privacidade e LGPD

- Roda **na sua máquina**, dentro do seu agente. Nada vai para a Oficina IPD nem para a comunidade.
  - *Exceção declarada:* para revisar, o seu agente envia o código ao provedor de IA dele (Anthropic, OpenAI ou outro), como em qualquer conversa com código. Vale a política de dados da sua conta nesse provedor.
- O script da ICS não usa internet. Os arquivos da revisão ficam na pasta `.ics/` do projeto, que fica de fora do Git e não sobe para o GitHub.
- Senha, chave ou token encontrado aparece mascarado no relatório.
- Você é o responsável pelos dados pessoais que estiverem no código (nome, CPF, telefone de clientes). Em código de cliente, revise só com autorização e não cole trechos do relatório em grupo.

### FAQ

**Preciso saber programar?**  
Não. Você pede em português e recebe um relatório em português. Cada achado vem com um prompt pronto para o seu agente corrigir. Se o README pedir algo além de colar um comando, abra um issue: a gente reescreve.

**Os dados vão pra nuvem de vocês?**  
Não. Nada vai para a Oficina IPD. O código só vai para o provedor de IA que o seu agente já usa.

**Posso usar no meu time?**  
Sim, dentro da licença MIT. Cada pessoa usa o próprio agente e a própria conta. Em código de cliente, só com autorização.

**Deu erro. E agora?**  
Abra um issue com o [template de feedback](https://github.com/oficina-ipd/ipd-code-security/issues/new?template=feedback.md). Cole a mensagem de erro, sem chave, sem dado pessoal e sem trecho de código que você não pode mostrar.

**Eu já uso o Open Code Review ou o Claude-BugHunter. E agora?**  
A ICS junta as duas ideias numa revisão só, em português e para o dono. Veja a [comparação lado a lado](docs/vindo-do-ocr-e-bughunter.md), com o que muda no dia a dia e quando ainda vale usar cada uma.

**Como sei que funciona?**  
Teste na [Loja do Zé](exemplos/loja-demo/), uma lojinha com 15 problemas plantados e 6 iscas (trechos que parecem errados, mas estão certos). No nosso teste às cegas, a ICS achou os 15 e não caiu em nenhuma isca. O [gabarito](docs/gabarito-loja-demo.md) mostra tudo. O resultado varia de uma rodada para outra e de um modelo para outro.

**Vou apresentar para um grupo. Tem roteiro?**  
Tem. O [guia do encontro](docs/guia-do-encontro.md) traz convite pronto, agenda de 90 minutos e prática na Loja do Zé.

### O que tem aqui

| Pasta ou arquivo | O que é |
|---|---|
| [`skills/ipd-code-security/`](skills/ipd-code-security/) | a skill: `SKILL.md`, referências, script e ícone |
| [`commands/`](commands/) | os atalhos `/ics:completa`, `/ics:diff` e `/ics:rapida` do plugin do Claude Code |
| [`exemplos/loja-demo/`](exemplos/loja-demo/) | a Loja do Zé, projeto de treino com erros de propósito |
| [`docs/`](docs/) | gabarito, guia do encontro e comparação com o OCR e o BugHunter |
| [`PROMPT.md`](PROMPT.md) | frases prontas para cada tipo de revisão |
| [`testes/`](testes/) | testes automáticos, que rodam a cada mudança no Mac, no Linux e no Windows |
| [`instalar.sh`](instalar.sh), [`instalar.ps1`](instalar.ps1) | os instaladores |

### Sobre o nome

*Exceção declarada:* as ferramentas da Oficina levam o nome `Donos …`. A **IPD Code Security** leva o nome da comunidade (IPD, de IA para Donos), porque é a revisão de código da própria comunidade.

### Créditos

A ICS foi escrita do zero, em português. Ela parte de ideias de dois projetos abertos que a comunidade já usava: o [Open Code Review](https://github.com/alibaba/open-code-review), da Alibaba, e o [Claude-BugHunter](https://github.com/elementalsouls/Claude-BugHunter), de Sachin Sharma. Nenhum texto foi copiado. O que veio de cada um está em [CREDITOS.md](CREDITOS.md).

### Changelog

Veja [CHANGELOG.md](./CHANGELOG.md). Versões saem com **tag** no Git.

### Licença

[MIT](./LICENSE). As fontes do relatório (Geist, Geist Mono e Anton) seguem a licença SIL OFL 1.1, com os arquivos de licença junto delas.

### Contribuindo

Leia [CONTRIBUTING.md](./CONTRIBUTING.md). Feedback por issue é tão bem-vindo quanto código.

---

## English

<p align="center">
  <img src="docs/img/relatorio-exemplo.png" alt="ICS report for the demo store: owner summary, severity scoreboard and what to fix first" width="640" />
</p>

### What it does

In one sentence: **you ask your AI agent to "review my project with ICS" and get a report that says, without jargon, what can cost you money, what someone could use against your system, and what to fix first.**

ICS (IPD Code Security) is a skill: a playbook your AI agent follows to review code. It works in Claude Code, Codex, OpenCode, OpenBot and other agents that support skills. It reads the code through two lenses at once:

| Lens | What it looks for | Example from the demo store |
|---|---|---|
| **Engineering** | what breaks, charges wrong, loses sales or corrupts data in normal use | the last-day coupon stops working at 8:59 PM because of the server time zone |
| **Security** | what an outsider, or a sneaky customer, would use against the system | the key that opens the whole database ended up in the website, so any visitor can read customer data |

How it works:

1. **Map.** Picks the files that matter and splits them into batches, riskiest first.
2. **Batch review.** Reads each batch through both lenses.
3. **Proof gate.** No serious finding reaches the report without the full path, the checked safeguards and the business impact. This is what cuts false alarms.
4. **Check.** A script confirms every cited file and line exists and that no file went unread.
5. **Report.** Owner summary, severity scoreboard, fix order, questions to check in your dashboards, and a ready-made prompt to fix each item.

Three modes:

| Mode | When to use | What it reads |
|---|---|---|
| **completa** (full) | first review, before launch, once a month | the whole project |
| **diff** | before merging or shipping a change | only what changed |
| **rápida** (quick) | "I have 15 minutes" | entry points, database and configuration |

For: small-business owners with an app, site or automation built with AI who want to know if it is safe before publishing. Also useful for developers who want a second read.

Does not:

- **attack or test live sites.** It only reads code: yours, or code you are authorized to review;
- **fix things on its own.** It fixes only the item you ask for, after the report;
- **replace a pentest** (a penetration test by a specialist) for systems that hold a lot of money or sensitive data.

Reports are written in Brazilian Portuguese, for Brazilian small-business owners.

### Install (3 steps)

Pick **one** path. Prefer the shortest that works on your machine.

#### Option A: one command

On Mac or Linux, open Terminal and paste:

```bash
curl -fsSL https://raw.githubusercontent.com/oficina-ipd/ipd-code-security/main/instalar.sh | bash
```

On Windows, open PowerShell and paste:

```powershell
irm https://raw.githubusercontent.com/oficina-ipd/ipd-code-security/main/instalar.ps1 | iex
```

The installer finds the agents you have and copies the skill into each one's skills folder:

| Agent | Skills folder |
|---|---|
| Claude Code | `~/.claude/skills` |
| Codex and OpenCode | `~/.agents/skills` |
| Hermes | `~/.hermes/skills` |
| Antigravity | `~/.gemini/config/skills` |

It does not ask for an administrator password, installs nothing else, and keeps the previous version in `~/.ics-backup`. Prefer to read before running? [instalar.sh](instalar.sh) and [instalar.ps1](instalar.ps1) are short and commented. To update, run the same command again.

#### Option B: Claude Code plugin

Inside Claude Code, type:

```text
/plugin marketplace add oficina-ipd/ipd-code-security
/plugin install ics@oficina-ipd
```

The plugin brings the skill and three shortcuts: `/ics:completa` (the whole project), `/ics:diff` (only what changed) and `/ics:rapida` (about 15 minutes). If the shortcuts do not show up, run `/reload-plugins`.

#### Option C: OpenBot

Ask your OpenBot agent:

```text
Download the skills/ipd-code-security folder from https://github.com/oficina-ipd/ipd-code-security, including the scripts, references and assets folders, and create a local skill from it.
```

Another agent that supports skills (a folder with a `SKILL.md`)? Copy the whole [`skills/ipd-code-security`](skills/ipd-code-security/) folder into its skills folder.

#### After install

1. Close and reopen your agent so it finds the skill.
2. Open the agent in your project folder and ask: `Review my project with ICS.` More ready-made prompts are in [PROMPT.md](PROMPT.md).
3. At the end, open `.ics/relatorio.html` in your browser. If you get stuck, open a [feedback issue](https://github.com/oficina-ipd/ipd-code-security/issues/new?template=feedback.md).

First time? Practice on the [demo store](exemplos/loja-demo/), a project with planted bugs, and compare your report with the [answer key](docs/gabarito-loja-demo.md).

### Configure your AI key

**No new key needed.** ICS runs inside the agent you already use, with its model and plan. We don't store or bill anything.

1. Use your agent as already set up, with your account or key.
2. Optional, but recommended: install Python 3.9 or newer from [python.org](https://www.python.org/downloads/). With it, the ICS script checks each finding by itself and builds the HTML report. Without it, ICS still works, with the check done by hand. The script does not use the internet and installs nothing.
   - On Mac, if you are asked to install Apple's command line tools, accept. It is free.
   - On Windows, tick **Add python.exe to PATH** while installing Python.
3. A full review uses more of your plan than a normal chat. On a large project, start with the **quick** mode.

**Do not share the key** in issues, screenshots, videos, or groups. If ICS finds a key in your code, the report shows only its first 4 characters.

### Risks and limits

- **Only your code, or code you are authorized to review.** Client or third-party code only with written permission.
- **AI makes mistakes.** The proof gate and the check cut many false alarms, but a wrong finding can remain or a problem can slip through. Treat the report as a strong second opinion, not a security certificate.
- **Read only.** ICS does not run the project's code (no package installs, builds or tests) and writes only to the `.ics/` folder. Fixes only when you ask, one item at a time.
- **Dashboards are out of reach.** What is configured in the Supabase, Vercel or Firebase dashboard is not in the code. It becomes a question in the report's "Checar no painel" (check in the dashboard) section.
- **The model matters.** Results depend on your agent's model. For a full review, use the best one your plan allows.
- Known limits: projects with more than 600 files should start with the quick mode. ICS has its own reference for 15 common stacks, including Next.js, Supabase, Vercel, Firebase, Lovable and Bolt, n8n and Make, WhatsApp, payments and WordPress. Outside them, it uses the general rules.

### Privacy and LGPD

- Runs **on your machine**, inside your agent. Nothing goes to the Oficina IPD or the community.
  - *Declared exception:* to review, your agent sends the code to its AI provider (Anthropic, OpenAI or another), as in any chat about code. Your account's data policy with that provider applies.
- The ICS script does not use the internet. Review files stay in the project's `.ics/` folder, which is left out of Git and never goes to GitHub.
- Any password, key or token found shows up masked in the report.
- You are responsible for personal data found in the code (customer names, IDs, phone numbers). For client code, review only with permission and do not paste report excerpts in groups.

### FAQ

**Do I need to know how to code?**  
No. You ask in plain words and get a plain-language report. Each finding comes with a ready-made prompt for your agent to fix it. If the README asks for more than pasting a command, open an issue and we will rewrite it.

**Does my data go to your cloud?**  
No. Nothing goes to the Oficina IPD. The code only goes to the AI provider your agent already uses.

**Can my team use it?**  
Yes, under the MIT license. Each person uses their own agent and account. For client code, only with permission.

**Something broke. Now what?**  
Open an issue with the [feedback template](https://github.com/oficina-ipd/ipd-code-security/issues/new?template=feedback.md). Paste the error message, with no key, no personal data and no code you are not allowed to share.

**I already use Open Code Review or Claude-BugHunter. Now what?**  
ICS brings both ideas into a single review, in Portuguese and for the owner. See the [side-by-side comparison](docs/vindo-do-ocr-e-bughunter.md), with what changes day to day and when each one is still worth using.

**How do I know it works?**  
Try it on the [demo store](exemplos/loja-demo/), a small shop with 15 planted problems and 6 decoys (code that looks wrong but is fine). In our blind test, ICS found all 15 and fell for none of the decoys. The [answer key](docs/gabarito-loja-demo.md) shows everything. Results vary from run to run and from model to model.

**I am presenting it to a group. Is there a script?**  
Yes. The [meeting guide](docs/guia-do-encontro.md) has a ready invitation, a 90-minute agenda and practice on the demo store.

### What's in here

| Folder or file | What it is |
|---|---|
| [`skills/ipd-code-security/`](skills/ipd-code-security/) | the skill: `SKILL.md`, references, script and icon |
| [`commands/`](commands/) | the `/ics:completa`, `/ics:diff` and `/ics:rapida` shortcuts for the Claude Code plugin |
| [`exemplos/loja-demo/`](exemplos/loja-demo/) | the demo store, a practice project with planted bugs |
| [`docs/`](docs/) | answer key, meeting guide and comparison with OCR and BugHunter |
| [`PROMPT.md`](PROMPT.md) | ready-made prompts for each kind of review |
| [`testes/`](testes/) | automated tests that run on every change on Mac, Linux and Windows |
| [`instalar.sh`](instalar.sh), [`instalar.ps1`](instalar.ps1) | the installers |

### About the name

*Declared exception:* Oficina tools are named `Donos …`. **IPD Code Security** carries the community name (IPD, from IA para Donos), because it is the community's own code review.

### Credits

ICS was written from scratch, in Portuguese. It builds on ideas from two open projects the community already used: [Open Code Review](https://github.com/alibaba/open-code-review), by Alibaba, and [Claude-BugHunter](https://github.com/elementalsouls/Claude-BugHunter), by Sachin Sharma. No text was copied. What came from each one is listed in [CREDITOS.md](CREDITOS.md).

### Changelog

See [CHANGELOG.md](./CHANGELOG.md). Releases are **tagged** in Git.

### License

[MIT](./LICENSE). The report fonts (Geist, Geist Mono and Anton) are under the SIL OFL 1.1, with their license files next to them.

### Contributing

Read [CONTRIBUTING.md](./CONTRIBUTING.md). Feedback via issues is as welcome as code.
