import { NextResponse } from "next/server";
import { criarClienteServidor, supabaseAdmin } from "@/lib/supabase-server";
import { aplicarCupom } from "@/lib/cupom";
import { criarCobranca } from "@/lib/pagamento";

type Item = { produtoId: number; quantidade: number; precoCentavos: number };

export async function POST(request: Request) {
  const supabase = criarClienteServidor();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) {
    return NextResponse.json({ erro: "Entre na sua conta para finalizar." }, { status: 401 });
  }

  const { itens, cupom } = (await request.json()) as { itens: Item[]; cupom?: string };
  if (!Array.isArray(itens) || itens.length === 0) {
    return NextResponse.json({ erro: "Carrinho vazio." }, { status: 400 });
  }

  let total = itens.reduce((soma, item) => soma + item.precoCentavos * item.quantidade, 0);

  if (cupom) {
    const resultado = await aplicarCupom(cupom, total);
    if (!resultado.ok) {
      return NextResponse.json({ erro: resultado.erro }, { status: 400 });
    }
    total = resultado.totalCentavos;
  }

  const { data: pedido, error } = await supabaseAdmin
    .from("pedidos")
    .insert({ cliente_id: user.id, itens, total_centavos: total, cupom: cupom ?? null })
    .select("id")
    .single();
  if (error || !pedido) {
    return NextResponse.json({ erro: "Não deu para criar o pedido." }, { status: 500 });
  }

  for (const item of itens) {
    baixarEstoque(item.produtoId, item.quantidade);
  }

  const cobranca = await criarCobranca({
    pedidoId: pedido.id,
    valorCentavos: total,
    email: user.email ?? "",
  });
  await supabaseAdmin.from("pedidos").update({ cobranca_id: cobranca.id }).eq("id", pedido.id);

  return NextResponse.json({ pedidoId: pedido.id, linkPagamento: cobranca.link });
}

async function baixarEstoque(produtoId: number, quantidade: number) {
  const { data: produto } = await supabaseAdmin
    .from("produtos")
    .select("estoque")
    .eq("id", produtoId)
    .single();
  if (!produto) return;
  await supabaseAdmin
    .from("produtos")
    .update({ estoque: produto.estoque - quantidade })
    .eq("id", produtoId);
}
