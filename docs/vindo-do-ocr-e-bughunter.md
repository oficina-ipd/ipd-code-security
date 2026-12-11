# Vindo do Open Code Review e do Claude-BugHunter

Se você já usa uma dessas ferramentas, esta página mostra o que a ICS aproveitou de cada uma, o que ela faz diferente e quando ainda vale usar a original.

Em uma frase:

- O **Open Code Review** (OCR), da Alibaba, revisa mudanças de código e aponta defeitos linha a linha, para quem programa.
- O **Claude-BugHunter**, de Sachin Sharma, é um kit para caçar falhas em sistemas no ar, com autorização (bug bounty e red team).
- A **IPD Code Security** (ICS) junta as duas ideias numa revisão só: lê o código, acha o bug que custa dinheiro e a falha que alguém usaria contra você, prova cada achado sério e explica tudo para o dono do negócio. Não ataca nada.

## Lado a lado

| | ICS | Open Code Review | Claude-BugHunter |
|---|---|---|---|
| Revisa só o que mudou | sim | sim | não |
| Revisa o projeto inteiro | sim | sim | não é o foco |
| Testa site, API ou servidor no ar | não | não | sim |
| Roda com o modelo e a conta do seu agente | sim | sim, no modo delegado | sim |
| Pede outro programa além da skill | não (Python ajuda, mas é opcional) | sim (o `ocr` e o Git 2.41 ou mais novo) | não (o `cbh` é opcional) |
| Filtro contra alarme falso antes do relatório | sim (portão de 5 perguntas) | sim (módulo de reflexão) | sim (portão de 7 perguntas) |
| Relatório escrito para o dono do negócio, em português | sim | não (comentários para quem programa) | não (relatórios para plataformas de bug bounty e entregas de red team) |
| Projeto de treino com gabarito, para aprender em grupo | sim | não (tem o AACR-Bench, que mede modelos) | não |

Comparação feita a partir do README de cada projeto em dezembro de 2026. Se algo mudou, abra um [issue](https://github.com/oficina-ipd/ipd-code-security/issues/new?template=feedback.md) que a gente corrige.

## O que a ICS aproveitou

| Ideia | De onde veio | Como ficou na ICS |
|---|---|---|
| O programa faz o que precisa ser exato e a IA faz o julgamento | OCR | O `ics.py` escolhe arquivos, monta lotes, confere linhas e cobertura e gera o relatório. O agente lê e julga. |
| Arquivos agrupados em lotes, cada um revisado com contexto próprio | OCR | Lotes por pasta e por risco, um sub-agente por lote quando o seu agente permite. |
| Posição de cada achado conferida por código | OCR | O `confere` checa arquivo, linha e trecho; `--corrigir` acerta a linha deslocada. |
| Revisar a mudança ou o projeto todo | OCR | Modos diff e completo, mais o rápido, de uns 15 minutos. |
| Funil de trabalho do mapa até o relatório | BugHunter | Passos 1 a 5 da skill: mapa, lotes, portão, conferência e relatório. |
| Perguntas obrigatórias antes de relatar | BugHunter | O portão: sem prova, nada sobe para alto ou crítico. |
| Falhas pequenas que somadas viram um ataque maior | BugHunter | Achados ligados entre si; se a soma é pior, o mais grave sobe um nível. |
| Segredo e dado pessoal fora do relatório | BugHunter | Segredo aparece só com os 4 primeiros caracteres, em qualquer lugar. |

Só as ideias vieram deles. Todo o texto, as regras e o código da ICS foram escritos do zero. Licenças e detalhes em [CREDITOS.md](../CREDITOS.md).

## O que muda no seu dia a dia

| Você fazia | Na ICS |
|---|---|
| `ocr review` antes de juntar uma mudança | Modo diff: "Revisa só o que mudou com a ICS" ou `/ics:diff` no Claude Code |
| `ocr scan` num projeto que você não conhece | Modo completo: "Revisa este projeto com a ICS" ou `/ics:completa` |
| Pedir ao BugHunter para olhar o código do seu app | Modo completo ou rápido (`/ics:rapida`), com foco nos "10 perigos do dono" |
| Testar um site no ar com o BugHunter | Continua no BugHunter. A ICS não faz isso, de propósito. |

## Quando ainda vale usar a original

- **OCR:** se o seu time já usa o OCR no fluxo de pull requests e quer comentários técnicos para programadores. Atenção: no modo nativo, o OCR manda o código para o provedor de modelo que você configurou. Em código de cliente, só com autorização.
- **BugHunter:** para bug bounty, pentest ou red team com autorização por escrito. Testar sistema no ar é outro trabalho, e a ICS fica de fora dele.

## Posso usar junto?

Pode. Não precisa desinstalar nada. Um caminho que funciona:

1. ICS no código, antes de publicar e antes de juntar cada mudança.
2. Corrige o que ela achou, começando pelos críticos.
3. Se o negócio pede, um teste no ar com autorização, feito por quem sabe (ou com o BugHunter).

Se você é da comunidade, o próximo passo é a [instalação](../README.md#instalação-3-passos).
