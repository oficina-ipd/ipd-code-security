# Relatório para o dono

O relatório é para quem decide, não para quem programa. O dono precisa saber, em dois minutos: está seguro? O que pode dar errado no negócio? O que corrigir primeiro?

## O resumo (`.ics/resumo.md`)

Até 8 linhas, escritas por você antes de rodar `ics.py relatorio`. O script coloca esse texto no topo, em destaque.

1. Uma frase de veredito: "Dá para publicar depois de corrigir 3 pontos" ou "Não publique ainda: qualquer pessoa consegue ver os pedidos dos clientes".
2. Os riscos de negócio mais graves, em linguagem de dono (dinheiro, dados de clientes, reputação, conta bloqueada).
3. O que corrigir hoje, sem jargão.
4. O que depende de checar no painel (Supabase, Vercel, provedor), se houver.
5. Se a revisão foi rápida ou diff, diga o que ficou de fora.

Exemplo:

> Não publique ainda. Hoje, qualquer pessoa consegue comprar pagando o preço que quiser e ver o CPF e o endereço de outros clientes.
> Corrija primeiro: o preço calculado no servidor, a checagem de dono nos pedidos e a assinatura do webhook de pagamento.
> Antes de abrir para o público, confira no painel do Supabase se a tabela de clientes está com RLS ligado.
> O resto pode entrar na rotina das próximas semanas.

## Ondas de correção

O script agrupa os achados (sem os descartados) assim:

| Onda | O que entra | Prazo sugerido |
|---|---|---|
| **Onda 1** | crítico | hoje |
| **Onda 2** | alto | esta semana |
| **Onda 3** | médio | este mês |
| **Depois** | baixo e info | quando der |
| **Checar no painel** | `depende-de-configuracao` | antes de publicar |

## Linguagem simples

- Fale do efeito, não da técnica: "qualquer pessoa vê o pedido de outro cliente", não "IDOR em endpoint REST".
- Termo técnico, só com explicação curta na primeira vez: "RLS (a trava do banco que decide quem vê cada linha)".
- Nada de medo genérico ("seu sistema pode ser hackeado"). Diga o que acontece e com quem.
- Nada de culpa. O código foi feito com o que se sabia; a revisão serve para melhorar.
- Números: quantos achados por severidade, quantos arquivos lidos de quantos.

## Prompt de correção

Cada achado leva um pedido pronto para colar numa IA de código. Se você não escrever `prompt_correcao`, o script monta um com este modelo:

```
Corrija um problema em <arquivo> (linhas <linha> a <linha_fim>).

Problema: <titulo>. <explicacao>
Também em: <tambem_em>
Correção esperada: <correcao>

Regras:
- Antes de corrigir, escreva um teste (ou um roteiro de verificação) que mostra o problema acontecendo.
- Faça a menor mudança que resolve. Não mexa em outras partes.
- Depois, rode o teste e mostre que passou.
- Mostre o diff e explique em 3 linhas o que mudou.
- Não faça commit nem push. Não use chaves ou dados reais.
```

Mudanças de banco (RLS, permissões, migrations) pedem também: "gere a migration em arquivo novo, não aplique, e diga como testar fora da produção".

## Corrigindo (passo 6)

Só quando o usuário pedir.

1. **Uma onda por vez**, começando pela Onda 1. Dentro da onda, agrupe achados que mexem nos mesmos arquivos num pacote.
2. **Branch própria por pacote** (`ics/onda-1-checkout`, por exemplo). Nada direto na branch principal.
3. **Primeiro a prova, depois o conserto:** teste ou roteiro que falha hoje, correção, teste passando.
4. **Banco separado:** migration nova em arquivo próprio, testada num banco local ou de teste. Nunca aplique em produção sem o ok do dono.
5. **Segredo vazado:** além de tirar do código, o dono precisa trocar a chave no provedor. Diga isso com todas as letras; apagar do código não desfaz o vazamento.
6. **Revise o que mudou:** rode `ics.py diff <raiz> --base <branch principal>` e revise os lotes do diff.
7. **Commit, push e merge** só quando o usuário pedir.
8. No fim, atualize o resumo: o que foi corrigido, o que falta, o que depende do painel.
