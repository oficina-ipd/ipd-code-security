# Changelog

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/). Versões seguem [SemVer](https://semver.org/lang/pt-BR/).

## [0.1.0] - 2026-12-11

### Adicionado
- **Skill `ipd-code-security`** (`skills/ipd-code-security/`): revisão de código em duas lentes, engenharia e segurança, numa passada só.
  - Três modos: completa, diff (só o que mudou) e rápida (cerca de 15 minutos).
  - Portão de prova: nenhum achado alto ou crítico entra no relatório sem caminho completo, travas conferidas e impacto no negócio.
  - Referências em português: engenharia, segurança (com os "10 perigos do dono"), portão, formato, relatório, IA e agentes (com o OWASP Top 10 para LLM 2025) e 15 stacks (Next.js, Supabase, Vercel, Node, SQL direto, Python, Firebase, Lovable e Bolt, Expo, n8n e Make, WhatsApp, pagamentos, GitHub Actions, Docker e VPS, PHP e WordPress).
  - Script `ics.py` (Python 3.9 ou mais novo, sem dependências, sem internet): escolhe arquivos, monta lotes, prepara o diff, confere linha, trecho e cobertura de cada achado, mascara segredos e gera o relatório em Markdown e HTML.
  - Relatório para o dono: resumo sem jargão, placar por severidade, ordem de correção, perguntas para checar no painel e um prompt de correção por achado.
- **Plugin do Claude Code** (`ics@oficina-ipd`) com a skill e os atalhos `/ics:completa`, `/ics:diff` e `/ics:rapida`.
- **Instaladores** `instalar.sh` (macOS e Linux) e `instalar.ps1` (Windows): acham os agentes instalados, não usam sudo e guardam a versão anterior em `~/.ics-backup`.
- **Loja de demonstração** (`exemplos/loja-demo/`) com 15 problemas plantados e 6 iscas, e o gabarito em `docs/gabarito-loja-demo.md`.
- Guia do encontro, comparação com o Open Code Review e o Claude-BugHunter, testes automáticos e CI.
- README bilíngue no padrão da Oficina, com banner e imagem de exemplo do relatório, PROMPT.md com frases prontas, LICENSE (MIT), CREDITOS, CONTRIBUTING e template de feedback.
