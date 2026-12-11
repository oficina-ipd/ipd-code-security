# Guia do encontro: IPD Code Security

Roteiro para apresentar a ICS num encontro da comunidade, com prática na [Loja do Zé](../exemplos/loja-demo/), uma lojinha feita com erros de propósito. Cabe em 90 minutos.

## Antes do encontro (quem conduz)

- [ ] Instalar a ICS e revisar a Loja do Zé uma vez no seu agente. Anote quanto tempo levou e quanto do seu plano consumiu.
- [ ] Mandar o convite (texto abaixo) um ou dois dias antes.
- [ ] Deixar o [gabarito](gabarito-loja-demo.md) aberto numa aba, sem mostrar antes da hora.
- [ ] Separar um projeto seu para mostrar o modo rápido. Feche arquivos com chave ou senha antes de compartilhar a tela.

### Convite pronto

> **Encontro: IPD Code Security, a revisão de código da comunidade.** A gente vai instalar, revisar uma loja cheia de erros de propósito e ver quantos a IA acha. Traga o notebook com o seu agente de IA funcionando (Claude Code, Codex, OpenCode, Hermes, Antigravity ou OpenBot) e, se der, o Python instalado. Quando: [dia e hora]. Repositório: https://github.com/oficina-ipd/ipd-code-security

### O que cada pessoa precisa

- Um agente de IA instalado e funcionando.
- Python 3.9 ou mais novo. Não é obrigatório, mas deixa a conferência automática. No Mac, se aparecer um pedido para instalar as ferramentas de linha de comando, aceite: é o que traz o Python. No Windows, instale pelo python.org.
- O repositório baixado, para ter a Loja do Zé: no GitHub, botão **Code** e depois **Download ZIP**.

## Roteiro (90 minutos)

| Tempo | Bloco | O que acontece |
|---|---|---|
| 0 a 10 | Por que revisar | Três problemas da Loja do Zé contados como história de negócio (abaixo). As duas lentes. |
| 10 a 25 | Instalação ao vivo | Todo mundo roda o comando de instalação. Quem termina ajuda o vizinho. |
| 25 a 50 | Revisão às cegas | Cada pessoa revisa a própria cópia da loja. Enquanto roda, explique os passos. |
| 50 a 70 | Gabarito | Abrir o relatório e comparar com o gabarito. Contar acertos e iscas. |
| 70 a 85 | Projeto de cada um | Modo rápido num projeto próprio ou autorizado. Escolher o primeiro conserto. |
| 85 a 90 | Fechamento | Feedback e próximo passo. |

### 1. Por que revisar (10 min)

Conte como história, sem código na tela:

- **O café de um centavo.** A loja calcula o total com o preço que o navegador manda. Qualquer pessoa muda o preço e paga R$ 0,01.
- **A chave mestra na vitrine.** A chave que abre o banco inteiro foi parar no site. Qualquer visitante consegue ler o CPF dos clientes.
- **O cupom que vence cedo.** No último dia da campanha, o cupom para de funcionar às 20h59, porque o servidor está em outro fuso.

Depois, as duas lentes:

- **Engenharia:** o que quebra, cobra errado ou estraga dado em uso normal.
- **Segurança:** o que alguém de fora, ou um cliente espertinho, usaria contra você.

E três frases para repetir:

- "A ICS só lê. Não ataca site, não roda o seu código e não manda nada para a Oficina."
- "Ela pode errar. Por isso cada achado grave vem com prova, e o que depende do painel vira pergunta."
- "Corrige um de cada vez, começando pelo primeiro da lista."

### 2. Instalação ao vivo (15 min)

Use os comandos da seção [Instalação](../README.md#instalação-3-passos) do README. Para conferir, cada pessoa fecha e abre o agente e pergunta: "Você tem a skill ipd-code-security?"

Problemas comuns:

| Sintoma | O que fazer |
|---|---|
| O agente não acha a skill | Fechar e abrir o agente. Se continuar, rodar o instalador de novo e ler onde ele instalou. |
| `python3` não existe | Instalar o Python ou seguir sem ele: a skill tem um caminho sem Python, só mais manual. |
| No Windows, o `python` abre a loja da Microsoft | Instalar pelo python.org e marcar "Add python.exe to PATH". |
| Claude Code sem os atalhos `/ics:completa`, `/ics:diff` e `/ics:rapida` | Os atalhos vêm só no plugin (Opção B do README). Sem ele, basta pedir em texto: "Revisa este projeto com a ICS". Instalou o plugin e eles não aparecem? Rode `/reload-plugins`. |

### 3. Revisão às cegas (25 min)

1. Copie a pasta `exemplos/loja-demo` para fora do repositório, por exemplo para a área de trabalho.
2. Apague o `README.md` da cópia, para a revisão ser às cegas.
3. Abra a cópia no agente e peça: `Revisa este projeto com a ICS, modo completo.`

Enquanto roda, mostre na tela o que ela está fazendo:

- **Mapa:** o `ics.py` lista os arquivos e monta os lotes, os mais arriscados primeiro.
- **Lotes:** a IA lê cada arquivo inteiro e passa as duas lentes.
- **Portão:** cada achado grave precisa de prova: quem dispara, o caminho no código, as travas e o que o negócio perde.
- **Conferência:** o `ics.py` confere se cada arquivo e linha citados existem e se nenhum arquivo ficou sem leitura.

Se o tempo apertar, troque para o modo rápido: `Revisa este projeto com a ICS, modo rápido.`

### 4. Gabarito (20 min)

1. Abra o `.ics/relatorio.html` da cópia no navegador.
2. Abra o [gabarito](gabarito-loja-demo.md).
3. Cada pessoa conta: quantos dos 15 problemas achou e quantas das 6 iscas acusou.
4. Conversem sobre as diferenças. Severidade um nível acima ou abaixo é normal. O que ela não achou? Por quê?

No nosso teste às cegas, um agente achou 15 de 15 e não acusou nenhuma isca. Resultados variam com o agente e o modelo, e essa variação é um bom assunto para a conversa.

### 5. Projeto de cada um (15 min)

- Só código próprio ou com autorização do dono.
- Comece pelo modo rápido: `Revisa este projeto com a ICS, modo rápido.`
- Leia o resumo do topo do relatório em voz alta. Ele foi escrito para o dono, não para o programador.
- Escolha o primeiro conserto da lista. Não precisa corrigir no encontro.

### 6. Fechamento (5 min)

- Feedback pelo [template de issue](https://github.com/oficina-ipd/ipd-code-security/issues/new?template=feedback.md): o que travou, o que ficou confuso, alarme falso, problema que passou.
- Próximo passo de cada um: corrigir os críticos, um por vez, com o prompt que vem em cada achado.

## Perguntas que sempre aparecem

**"Deu um monte de crítico. Meu projeto está perdido?"**  
Não. Comece pelo primeiro da ordem de correção. Muitas vezes, poucas mudanças fecham boa parte do risco.

**"Quanto custa?"**  
A ICS usa o seu agente, então gasta do seu plano ou dos seus créditos. Projeto grande gasta mais. Comece pelo modo rápido.

**"Posso rodar no projeto de um cliente?"**  
Só com autorização dele. E lembre que o código passa pelo provedor de IA do seu agente.

**"Ela conserta sozinha?"**  
Só se você pedir. Cada achado traz um prompt de correção. Um conserto por vez, numa branch própria, com teste.

**"E o OCR e o BugHunter, que a gente usava?"**  
Veja [Vindo do OCR e do BugHunter](vindo-do-ocr-e-bughunter.md).

## Segundo encontro (opcional): corrigir

1. Cada pessoa escolhe um crítico do próprio relatório.
2. Pede a correção com o prompt do achado e lê o que mudou antes de aceitar.
3. Roda o modo diff: `Revisa só o que mudou com a ICS.`
4. Confere se o achado sumiu e se nada novo apareceu.
