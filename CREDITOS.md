# Créditos

A IPD Code Security é um método da Oficina IPD, escrito do zero em português. Ela junta ideias de dois projetos abertos que a comunidade IA para Donos já usava. Nenhum texto, regra, lista, catálogo ou código desses projetos foi copiado: o que veio deles foram ideias, e cada uma está listada abaixo com a forma que tomou aqui.

## Open Code Review, da Alibaba

- Repositório: https://github.com/alibaba/open-code-review
- Licença: Apache-2.0

| Ideia do OCR | Como ficou na ICS |
|---|---|
| Engenharia determinística junto com agente: o programa faz o que precisa ser exato, o agente faz o julgamento | O `ics.py` escolhe arquivos, monta lotes, confere linhas e cobertura e gera o relatório. O agente lê e julga. |
| Arquivos agrupados em unidades de revisão, cada uma num sub-agente com contexto isolado | Lotes por pasta e por risco, com os arquivos da raiz juntos. Um sub-agente por lote quando o ambiente permite. |
| Módulo próprio para acertar a posição de cada comentário no código | O `confere` checa se arquivo e linha existem e se o trecho citado está perto da linha; `--corrigir` acerta a linha deslocada. |
| Revisão sobre o diff do git e varredura de arquivos inteiros | Modo diff (só o que mudou) e modo completo. |

## Claude-BugHunter, de Sachin Sharma ("ElementalSoul")

- Repositório: https://github.com/elementalsouls/Claude-BugHunter
- Licenças: código MIT; conteúdo (metodologia, listas, catálogos e rubricas) CC BY 4.0

| Ideia do BugHunter | Como ficou na ICS |
|---|---|
| Um portão de perguntas antes de enviar qualquer achado (o "7-Question Gate") | O portão da ICS, com cinco perguntas próprias. Sem prova, nada sobe para alto ou crítico. |
| Severidade pelo impacto real, não pelo nome da falha | Severidade pelo que o negócio perde: dinheiro, dado de cliente, estoque, reputação. |
| Encadear falhas pequenas num ataque maior | Achados ligados por `encadeia_com`. Se a soma é pior, o mais grave sobe um nível. |
| Higiene de evidência: não vazar segredo nem dado pessoal no relatório | Segredo aparece só com os 4 primeiros caracteres, em qualquer lugar do relatório. |

**A diferença de propósito.** O BugHunter é feito para caçar falhas em sistemas no ar, com autorização (bug bounty e red team). A ICS só **lê o código** do próprio usuário ou de quem autorizou. Ela não ataca, não varre e não testa site, API ou servidor de ninguém.

## Referências públicas

- OWASP Top 10 para aplicações com LLM, versão 2025: base da tabela em `skills/ipd-code-security/references/ia-e-agentes.md`. https://genai.owasp.org/llm-top-10/
- Avisos de segurança do Next.js citados no script: CVE-2025-29927 e CVE-2025-55182.

## Fontes do relatório HTML

O relatório embute três fontes. Cada uma tem a licença ao lado do arquivo, em `skills/ipd-code-security/assets/fontes/`:

- Geist e Geist Mono, da Vercel, em colaboração com a basement.studio: SIL Open Font License 1.1.
- Anton, dos autores do Anton Project: SIL Open Font License 1.1.

## Marca

O logo, o símbolo e as cores vêm do kit de design da IA para Donos. A licença MIT cobre o código e os textos deste repositório. Para usar a marca IA para Donos ou Oficina IPD em outro produto, fale com a comunidade antes.
