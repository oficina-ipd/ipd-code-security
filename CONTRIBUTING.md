# Contribuindo / Contributing

[Português](#português) · [English](#english)

---

## Português

Obrigado por querer ajudar. Aqui o padrão é simples: **clareza pra leigo** e **cuidado com o código e os dados de quem usa**.

### Como ajudar (sem ser programador)

1. Use a ICS num projeto seu.
2. Abra um **issue** com o [template de feedback](https://github.com/oficina-ipd/ipd-code-security/issues/new?template=feedback.md).
3. Conte o que quebrou, o que ficou confuso no README ou no relatório, um alarme falso ou um problema que ela deixou passar.
4. Não cole chave de IA, senha, dado pessoal de cliente nem trecho de código que você não pode mostrar.

### Como ajudar com código

1. Abra um issue descrevendo o problema ou a ideia (evita trabalho duplicado).
2. Fork, depois uma branch com nome curto (`fix/…`, `docs/…`, `feat/…`).
3. Mudança pequena e focada. Atualize o README, o [CHANGELOG](CHANGELOG.md) e os avisos de risco se a mudança afetar uso ou privacidade.
4. Rode os testes da raiz do repositório: `python3 -m unittest discover -s testes -v`.
5. Pull request apontando para o issue.

### Regras desta skill

- **Texto escrito do zero**, em português claro. Nada copiado de outros projetos, nem traduzido. Veja os [créditos](CREDITOS.md).
- **Só leitura de código.** Nada que ataque, varra ou teste sistema no ar.
- **Script sem surpresa.** O `ics.py` continua sem dependências, sem internet e compatível com Python 3.9.
- **Regra nova vem com caso.** Mostre o código com o problema e o que a ICS deve dizer. Se der, plante o caso na [loja de demonstração](exemplos/loja-demo/) e ponha a linha no [gabarito](docs/gabarito-loja-demo.md).
- **Sem emoji e sem travessão** nos textos. O teste confere.

### Padrões que não negociamos

- Nome no formato `Donos …`.
  - *Exceção declarada:* a **IPD Code Security** leva o nome da comunidade (IPD, de IA para Donos), porque é a revisão de código da própria comunidade.
- README em PT-BR claro (EN acompanha).
- Instalação em um comando.
- Roda na máquina de quem usa, dentro do agente de IA de quem usa. Nada vai para a Oficina.
- Licença, `CHANGELOG`, tags de versão.

Dúvida? Abra um issue. É o caminho certo.

---

## English

Thanks for wanting to help. The bar here is simple: **clarity for laypeople** and **care with the code and data of whoever uses it**.

### How to help (without coding)

1. Use ICS on one of your own projects.
2. Open an **issue** with the [feedback template](https://github.com/oficina-ipd/ipd-code-security/issues/new?template=feedback.md).
3. Tell us what broke, what was confusing in the README or the report, a false alarm, or a problem it missed.
4. Do not paste AI keys, passwords, customer personal data, or code you are not allowed to share.

### How to help with code

1. Open an issue describing the problem or idea (avoids duplicate work).
2. Fork, then a short-named branch (`fix/…`, `docs/…`, `feat/…`).
3. Small, focused change. Update the README, the [CHANGELOG](CHANGELOG.md), and risk warnings if the change affects use or privacy.
4. Run the tests from the repository root: `python3 -m unittest discover -s testes -v`.
5. Pull request linking the issue.

### Rules for this skill

- **Written from scratch**, in plain Portuguese. Nothing copied from other projects, not even translated. See the [credits](CREDITOS.md).
- **Code reading only.** Nothing that attacks, scans, or tests a live system.
- **No surprises in the script.** `ics.py` stays dependency-free, offline, and Python 3.9 compatible.
- **A new rule comes with a case.** Show the code with the problem and what ICS should say. If you can, plant the case in the [demo store](exemplos/loja-demo/) and add the line to the [answer key](docs/gabarito-loja-demo.md).
- **No emoji and no em dash** in the texts. The tests check it.

### Non-negotiable standards

- Name in the `Donos …` line.
  - *Declared exception:* **IPD Code Security** carries the community name (IPD, from IA para Donos), because it is the community's own code review.
- Plain PT-BR README (EN follows).
- Install in one command.
- Runs on the user's machine, inside the user's own AI agent. Nothing goes to the Oficina.
- License, `CHANGELOG`, version tags.

Unsure? Open an issue. That is the right path.
