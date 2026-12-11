# Lente de engenharia

Pergunta-guia: **o que dá errado em uso normal, sem ninguém tentar atacar?** Cliente cobrado errado, pedido perdido, estoque negativo, relatório com número falso, tela que trava, dado que some.

Achado de engenharia bom tem exemplo concreto: "com a entrada X, o esperado é Y, o código faz Z". Sem isso, é palpite.

## 1. Regra de negócio

- O código faz o que o negócio promete? Compare com o nome da função, o texto da tela, o README e o `.ics/contexto.md`.
- Condição invertida (`>` no lugar de `>=`, `&&` no lugar de `||`, `!` esquecido).
- Caso de borda: zero, vazio, um só item, último item, valor negativo, texto com acento, nome com apóstrofo.
- Status fora de ordem: pedido "enviado" antes de "pago", cancelamento depois da entrega, reembolso duas vezes.
- Regra duplicada em dois lugares (tela e servidor) que já divergiu.
- Valor padrão perigoso: desconto padrão 100%, papel padrão `admin`, plano padrão pago.

## 2. Dinheiro

- Conta de dinheiro em ponto flutuante: `0.1 + 0.2` não dá `0.3`. Guardar e somar em centavos (inteiro) ou com tipo decimal.
- Mistura de reais e centavos: o gateway espera centavos e o código manda reais (ou o contrário). Cobra 100 vezes menos ou mais.
- Arredondamento feito antes da soma, ou em cada parcela, e o total não fecha.
- Desconto aplicado duas vezes, ou depois do frete quando devia ser antes.
- Preço lido do navegador (ver segurança) ou de cache velho.
- Moeda e formato: `toFixed` não formata para o Brasil; `Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' })` formata. Ler número digitado com vírgula (`"1.234,56"`) com `parseFloat` dá `1.234`.

## 3. Datas e fuso horário

- Em JavaScript, `new Date('2026-12-11')` é meia-noite **UTC**, que é 21h do dia anterior em Brasília. Validade de cupom, vencimento de boleto e "pedidos de hoje" erram por um dia.
- Comparar data com texto, ou `Date` com `string`.
- Servidor em UTC e regra escrita pensando em Brasília (`America/Sao_Paulo`, UTC−3). O Brasil não tem horário de verão desde 2019; código que ainda soma uma hora está errado.
- Mês em JavaScript começa em 0 (`new Date(2026, 0, 1)` é janeiro).
- "Fim do dia" calculado como `23:59` perde o último minuto; use "menor que o início do dia seguinte".
- Cron e agendamento: a hora do cron da Vercel e da maioria dos serviços é UTC.

## 4. Código assíncrono

- `await` esquecido: a função segue antes de salvar, ou o erro some sem ninguém ver.
- `array.forEach(async ...)` não espera nada; use `for ... of` com `await` ou `Promise.all`.
- `Promise.all` em que uma falha derruba todas e as outras ficam pela metade; às vezes o certo é `Promise.allSettled`.
- Tarefa disparada sem `await` dentro de função serverless (Vercel, Netlify, edge function): a função termina e a tarefa morre no meio.
- Resposta enviada antes de terminar o trabalho importante.

## 5. Concorrência (duas coisas ao mesmo tempo)

- Ler, alterar e gravar em passos separados (`select` saldo, soma no código, `update` saldo): dois pedidos juntos e um some. Use operação atômica no banco (`update ... set estoque = estoque - 1 where estoque >= 1`) ou transação com trava.
- Duplo clique no botão de pagar ou enviar cria dois pedidos. Precisa de chave de idempotência ou trava no banco (`unique`).
- Webhook repetido: o provedor reenvia o mesmo evento e o código processa duas vezes (credita, envia e-mail ou libera acesso de novo).
- Cupom de uso único usado por dois ao mesmo tempo.
- Contador incrementado no código em vez de no banco.

## 6. Erros e falhas

- `catch` vazio, ou que só faz `console.log` e segue como se tivesse dado certo.
- Erro devolvido como sucesso: resposta 200 com `{ ok: false }` que ninguém confere, ou o contrário.
- `fetch` **não** gera erro em resposta 4xx ou 5xx: sem checar `res.ok`, o código trata erro como sucesso.
- Chamada externa sem tempo limite: um serviço lento trava a página ou estoura o limite da função.
- Mensagem de erro técnica mostrada ao cliente (pilha, SQL, caminho de arquivo).
- Tentativa repetida sem limite, ou repetida em operação que não pode repetir (cobrança).

## 7. Banco de dados

- Consulta sem limite que hoje traz 50 linhas e daqui a um ano traz 500 mil.
- Paginação errada: no Supabase, `.range(de, ate)` **inclui** as duas pontas; página de 10 é `range(0, 9)`. Pular ou repetir um item por página é comum.
- Várias gravações que dependem uma da outra sem transação: falha no meio deixa dado pela metade (pedido sem itens, pagamento sem pedido).
- Migration destrutiva (`drop column`, `drop table`, `alter type`) sem cópia ou sem plano de volta.
- Consulta dentro de laço (N+1): uma consulta por item da lista.
- Campo obrigatório no negócio que aceita `null` no banco, ou `unique` que falta (dois clientes com o mesmo e-mail).
- `delete` ou `update` sem `where` correto.

## 8. Integrações (pagamento, WhatsApp, e-mail, IA)

- Status do provedor tratado errado (`pending` tratado como `approved`; `refunded` ignorado).
- Confiança no retorno da URL de sucesso do pagamento em vez de consultar o provedor.
- Limite de envio do provedor ignorado (WhatsApp, e-mail): disparo em massa sem fila nem pausa.
- Chave de teste e chave de produção misturadas.
- Formato de telefone: WhatsApp quer DDI 55 + DDD + número; com 9 extra ou sem, a mensagem não chega.

## 9. Interface

- Botão de ação sem bloquear durante o envio (duplo clique).
- Estado de carregando, vazio e erro que não existe: tela branca quando a API falha.
- Formulário que perde o que foi digitado ao dar erro.
- Valor exibido diferente do valor cobrado (arredondamento só na tela).
- `key` instável em listas React (índice do array com itens que mudam de ordem).

## 10. Configuração e ambiente

- Variável de ambiente usada sem checar se existe: em produção vira `undefined` e o código segue.
- Endereço de `localhost` ou de teste esquecido no código.
- Chave diferente entre ambientes sem aviso (preview usando banco de produção).
- Recurso ligado só em desenvolvimento por engano (ou o contrário).

## 11. Tipos e formatos brasileiros

- CPF, CNPJ, CEP e telefone guardados como número perdem o zero à esquerda. Guarde como texto.
- Validação de CPF ou CNPJ que só olha o tamanho.
- Comparação de texto com e sem acento, maiúscula e minúscula (busca por "joao" não acha "João").
- `parseInt` sem base, ou com texto que vira `NaN` e passa adiante.
- `==` no JavaScript misturando tipos (`'0' == 0`).

## O que não reportar

- Gosto de estilo: nome de variável, aspas, ponto e vírgula, ordem de imports, formatação.
- "Poderia ter mais testes", "poderia ser mais limpo" sem bug concreto.
- Performance sem número nem caminho real (micro-otimização).
- Código morto que não roda, a não ser que esconda um bug ou confunda o próximo leitor de forma perigosa.
- Duplicação de código sem divergência.

## Regras por tipo de arquivo

| Arquivo | Olhe primeiro |
|---|---|
| Rota de API, server action, função serverless | entrada validada, resposta de erro, `await`, tempo limite, idempotência |
| Página e componente | estados de carregando, vazio e erro; valor exibido igual ao cobrado; duplo clique |
| `lib/`, `utils/`, `services/` | regra de negócio, dinheiro, datas, erros engolidos |
| SQL e migrations | transação, `unique`, `not null`, migration destrutiva, índice para consulta comum |
| Webhook e cron | repetição, ordem dos eventos, fuso horário, tempo limite |
| Configuração (`next.config`, `vercel.json`, Docker, CI) | ambiente certo, segredo fora do código, recurso de debug ligado |

## Severidade (engenharia)

| Severidade | Quando |
|---|---|
| **crítico** | perde ou corrompe dado de muitos clientes, cobra errado em massa, derruba o sistema inteiro; acontece em uso normal |
| **alto** | erra dinheiro, pedido ou estoque em casos comuns; quebra um fluxo principal (compra, cadastro, login) |
| **médio** | erra em caso de borda real (fuso, data, segundo clique, falha de rede); confunde número de relatório |
| **baixo** | incômodo visível sem perda (paginação pulando item, mensagem errada) |
| **info** | risco futuro ou observação útil sem bug hoje |
