# Formato dos achados

Cada lote revisado vira um arquivo `.ics/achados/lote-NN.json` (o mesmo número do `.ics/lotes/lote-NN.txt`). Revisões extras, para cobrir lacunas apontadas pelo `confere`, vão em `.ics/achados/extra-NN.json`, no mesmo formato. O `ics.py confere` e o `ics.py relatorio` leem esses arquivos; JSON fora do formato gera erro.

## Estrutura

```json
{
  "lote": "lote-01",
  "arquivos_lidos": [
    "app/api/checkout/route.ts",
    "lib/cupom.ts"
  ],
  "arquivos_pulados": [
    { "arquivo": "lib/gerado.ts", "motivo": "arquivo gerado pelo ORM, sem lógica" }
  ],
  "achados": [
    {
      "id": "L01-01",
      "titulo": "Preço do pedido vem do navegador",
      "lente": "seguranca",
      "categoria": "confianca-no-navegador",
      "severidade": "critico",
      "veredito": "confirmado",
      "arquivo": "app/api/checkout/route.ts",
      "linha": 14,
      "linha_fim": 18,
      "trecho": "const total = itens.reduce((soma, item) => soma + item.preco * item.quantidade, 0)",
      "tambem_em": [],
      "duplicado_de": null,
      "encadeia_com": [],
      "explicacao": "O total é calculado com o preço enviado pelo navegador. Quem edita a requisição escolhe quanto paga.",
      "prova": {
        "quem_dispara": "Qualquer visitante, com um POST para /api/checkout.",
        "caminho": "route.ts:14 soma item.preco do corpo → route.ts:25 cria a cobrança com esse total.",
        "travas_verificadas": "Não há validação de esquema; o middleware não cobre /api; o preço não é buscado no banco.",
        "impacto_negocio": "Qualquer pessoa compra qualquer produto pelo preço que quiser.",
        "depende_de": "",
        "reproducao": "Num ambiente de teste, enviar o checkout com preco 0.01 e ver o valor da cobrança."
      },
      "correcao": "Buscar o preço de cada produto no banco pelo id e calcular o total no servidor. Validar quantidade inteira entre 1 e um máximo.",
      "prompt_correcao": "Em app/api/checkout/route.ts (linhas 14 a 18), o total usa o preço enviado pelo navegador. ..."
    }
  ]
}
```

## Campos do lote

| Campo | Obrigatório | Regra |
|---|---|---|
| `lote` | sim | igual ao nome do arquivo, sem `.json` (`lote-01`, `extra-01`) |
| `arquivos_lidos` | sim | caminhos relativos à raiz, com `/`, exatamente como no `.txt` do lote |
| `arquivos_pulados` | sim (pode ser vazio) | só para arquivos do lote que você decidiu não ler; `motivo` obrigatório |
| `achados` | sim (pode ser vazio) | lista de achados |

Todo arquivo do `.txt` do lote precisa aparecer em `arquivos_lidos` ou em `arquivos_pulados`.

## Campos do achado

| Campo | Obrigatório | Regra |
|---|---|---|
| `id` | sim | único em toda a revisão. Sugestão: `L` + número do lote + `-` + sequência (`L01-03`); extras usam `X01-01` |
| `titulo` | sim | até 90 caracteres, em português simples, dizendo o problema ("Cliente vê pedido de outro cliente") |
| `lente` | sim | `engenharia` ou `seguranca` |
| `categoria` | sim | uma da lista abaixo; outra vira aviso, não erro |
| `severidade` | sim | `critico`, `alto`, `medio`, `baixo` ou `info` |
| `veredito` | sim | `confirmado`, `provavel`, `depende-de-configuracao`, `aceito`, `duplicado` ou `falso-positivo` |
| `arquivo` | sim | caminho relativo à raiz, com `/` |
| `linha` | sim | número da linha (a primeira linha do arquivo é 1) onde o problema aparece |
| `linha_fim` | não | última linha do trecho com problema |
| `trecho` | sim | cópia exata de uma linha do arquivo, a da `linha` (pode cortar com `…` no fim; espaço no começo da linha não conta). Até 200 caracteres. Segredo sempre mascarado |
| `tambem_em` | não | outros lugares com a mesma causa, como `"arquivo:linha"` |
| `duplicado_de` | se `duplicado` | id do achado original |
| `encadeia_com` | não | ids de achados que se somam a este num estrago maior |
| `explicacao` | sim | o que está errado e por quê, em 1 a 4 frases |
| `prova` | ver abaixo | respostas do portão (`references/portao.md`) |
| `correcao` | sim | o que mudar, de forma concreta |
| `prompt_correcao` | não | pedido pronto para colar numa IA. Em geral, deixe de fora: o relatório monta um a partir dos outros campos. Escreva só quando a correção pede um cuidado que os campos não dizem |

### Quando a `prova` é obrigatória

- Severidade `critico` ou `alto` com veredito `confirmado` ou `provavel`: `quem_dispara`, `caminho`, `travas_verificadas` e `impacto_negocio` preenchidos.
- Veredito `depende-de-configuracao`: `depende_de` preenchido com a pergunta para o dono.
- Nos outros casos a `prova` é opcional, mas ajuda.

`depende_de` vale em qualquer veredito. Num achado `confirmado` ou `provavel`, ele diz o que o dono ainda precisa conferir fora do código ("a variável está preenchida na Vercel?"). O relatório junta essas perguntas na seção "Checar no painel".

### Grafia

O script aceita acento e maiúscula e normaliza: `crítico` vira `critico`, `segurança` vira `seguranca`, `depende de configuração` vira `depende-de-configuracao`. Prefira escrever sem acento.

## Categorias

**Segurança:** `segredo-exposto`, `banco-aberto`, `acesso-a-dado-de-outro-cliente`, `funcao-sem-permissao`, `confianca-no-navegador`, `webhook-sem-assinatura`, `injecao`, `xss`, `redirecionamento-aberto`, `ssrf`, `autenticacao`, `sessao-e-cookies`, `upload`, `corrida-e-logica`, `cors`, `abuso-e-custo`, `ia-e-agentes`, `dependencia-vulneravel`, `vazamento-de-dados`, `configuracao`.

**Engenharia:** `logica`, `dinheiro`, `datas-e-fuso`, `assincrono`, `concorrencia`, `erros-engolidos`, `dados-e-banco`, `integracao`, `desempenho`, `interface`, `configuracao`, `tipos`.

## Boas práticas

- Um achado por causa. Se a correção é a mesma, é o mesmo achado (use `tambem_em`).
- `trecho` copiado do arquivo, não reescrito de memória. É ele que permite ao `confere` achar a linha certa.
- Nada de segredo inteiro em nenhum campo: 4 primeiros caracteres e `…`.
- Arquivo sem achado também conta: ele entra em `arquivos_lidos` e pronto.
- JSON válido: aspas duplas, sem vírgula sobrando, sem comentários.
