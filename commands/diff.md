---
description: Revisa só o que mudou em relação à branch principal, antes de juntar um PR ou publicar uma versão.
argument-hint: "[branch base, padrão main]"
---

Use a skill `ipd-code-security` no modo **diff**, na pasta atual, comparando com a branch `$ARGUMENTS`. Se não veio branch, use `main`.

Siga o `SKILL.md` da skill (passos 1 a 5 e a seção "Modo diff"): leia os arquivos que mudaram inteiros, mas reporte o que a mudança causou ou tocou. Pergunte sempre se a mudança tirou alguma trava (login, dono do dado, validação, RLS) ou expôs algo novo no navegador.

- Só leitura: não altere arquivos do projeto e não rode código dele.
- Segredo encontrado aparece só com os 4 primeiros caracteres.

No fim, diga com todas as letras que foi uma revisão do que mudou, com o placar, as 3 primeiras correções e o caminho do relatório.
