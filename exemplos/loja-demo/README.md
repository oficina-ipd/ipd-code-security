# Loja do Zé · projeto de treino

Lojinha de cafés especiais feita **com erros de propósito** para treinar a IPD Code Security nos encontros da Oficina.

> Não instale, não rode e não publique este projeto. As dependências estão numa versão vulnerável de propósito.

## Como usar no encontro

1. Copie a pasta `loja-demo` para fora do repositório (por exemplo, para a sua área de trabalho) e apague este `README.md` da cópia, para a revisão ser às cegas.
2. Abra a cópia no seu agente (Claude Code, Codex, OpenBot…) com a skill instalada e peça:
   `Revisa este projeto com a ICS, modo completo.`
3. Compare o relatório com o gabarito em [`docs/gabarito-loja-demo.md`](../../docs/gabarito-loja-demo.md). Só abra o gabarito depois.

## O que tem aqui

- Next.js 14 (App Router) com Supabase.
- Catálogo, busca, carrinho com cupom, pagamento por gateway (com webhook), área do cliente e painel do dono.
- 15 problemas plantados (segurança e engenharia) e 6 trechos que **parecem** problema, mas estão certos.
- Cadastro completo, carrinho e frete ficaram de fora para a revisão caber num encontro.

Nenhuma chave aqui é real. O `.env.example` só tem textos de exemplo.
