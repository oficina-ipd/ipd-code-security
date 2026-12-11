# Prompts prontos da ICS

[Português](#português) · [English](#english)

---

## Português

Frases para colar no seu agente de IA, com a ICS já instalada (veja a [instalação](README.md#instalação-3-passos)). Abra o agente na pasta do projeto antes. Troque o que está entre colchetes.

### Revisão completa

Para a primeira revisão, antes de lançar ou uma vez por mês.

```text
Revisa este projeto com a ICS, modo completo. O código é meu. Quero o relatório em português, para o dono, com o que corrigir primeiro.
```

### Só o que mudou

Antes de juntar ou publicar uma mudança.

```text
Revisa com a ICS, modo diff, só o que mudou em relação à branch main.
```

### Revisão rápida

Quando você tem uns 15 minutos.

```text
Faz uma revisão rápida com a ICS: portas de entrada, banco e configuração. Me diz o que é urgente e quantos arquivos ficaram de fora.
```

### Projeto de cliente

Só com autorização por escrito do cliente.

```text
Revisa este projeto com a ICS, modo completo. O código é de um cliente, e eu tenho autorização por escrito para revisar. Não rode nada do projeto e não copie segredo nenhum para o relatório.
```

### Entender um achado

```text
Me explica o achado [L01-01] do relatório da ICS como se eu não fosse programador: o que pode acontecer no negócio, quem conseguiria fazer isso e quanto é urgente.
```

### Corrigir um achado

A ICS só corrige quando você pede, um item por vez.

```text
Corrige o achado [L01-01] do relatório da ICS, seguindo o passo de correção da skill. Antes de mexer, me mostra o plano. Trabalha numa branch nova, prova o problema antes de consertar e, no fim, revisa com a ICS o que mudou. Não faz commit nem push sem eu pedir.
```

Se o achado for uma chave vazada, lembre: apagar do código não basta. Troque a chave no painel do serviço (Supabase, Stripe, OpenAI e outros).

### Checar no painel

```text
Me guia, passo a passo, para responder as perguntas da seção "Checar no painel" do relatório da ICS. Diga onde clicar em cada painel e o que eu devo ver.
```

### Instalar pelo OpenBot

```text
Baixe a pasta skills/ipd-code-security do repositório https://github.com/oficina-ipd/ipd-code-security, com as pastas scripts, references e assets, e crie uma skill local com ela.
```

### Instalar por outro agente

```text
Instale a skill IPD Code Security pelo instalador oficial do repositório https://github.com/oficina-ipd/ipd-code-security (instalar.sh no Mac e no Linux, instalar.ps1 no Windows). Leia o instalador antes de rodar e me diga em que pasta a skill ficou.
```

---

## English

Prompts to paste into your AI agent, with ICS already installed (see [install](README.md#install-3-steps)). Open the agent in the project folder first. Replace what is in brackets. Reports come out in Brazilian Portuguese.

### Full review

For the first review, before launch, or once a month.

```text
Review this project with ICS, full mode (completa). The code is mine. I want the report for the owner, with what to fix first.
```

### Only what changed

Before merging or shipping a change.

```text
Review with ICS, diff mode, only what changed compared to the main branch.
```

### Quick review

When you have about 15 minutes.

```text
Do a quick review with ICS (rápida): entry points, database and configuration. Tell me what is urgent and how many files were left out.
```

### Client project

Only with the client's written permission.

```text
Review this project with ICS, full mode (completa). The code belongs to a client, and I have written permission to review it. Do not run anything from the project and do not copy any secret into the report.
```

### Understand a finding

```text
Explain finding [L01-01] from the ICS report as if I were not a programmer: what could happen to the business, who could do it, and how urgent it is.
```

### Fix a finding

ICS only fixes when you ask, one item at a time.

```text
Fix finding [L01-01] from the ICS report, following the skill's fix step. Show me the plan before changing anything. Work on a new branch, prove the problem before fixing it and, at the end, review what changed with ICS. Do not commit or push unless I ask.
```

If the finding is a leaked key, remember: deleting it from the code is not enough. Rotate the key in the service's dashboard (Supabase, Stripe, OpenAI and others).

### Check in the dashboard

```text
Guide me, step by step, through the questions in the "Checar no painel" section of the ICS report. Tell me where to click in each dashboard and what I should see.
```

### Install via OpenBot

```text
Download the skills/ipd-code-security folder from https://github.com/oficina-ipd/ipd-code-security, including the scripts, references and assets folders, and create a local skill from it.
```

### Install via another agent

```text
Install the IPD Code Security skill with the official installer from https://github.com/oficina-ipd/ipd-code-security (instalar.sh on Mac and Linux, instalar.ps1 on Windows). Read the installer before running it and tell me which folder the skill went to.
```
