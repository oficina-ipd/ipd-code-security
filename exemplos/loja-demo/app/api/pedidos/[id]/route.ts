import { NextResponse } from "next/server";
import { criarClienteServidor, supabaseAdmin } from "@/lib/supabase-server";

// Detalhe do pedido, usado pela tela de acompanhamento da entrega.
export async function GET(_request: Request, { params }: { params: { id: string } }) {
  const supabase = criarClienteServidor();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) {
    return NextResponse.json({ erro: "Entre na sua conta." }, { status: 401 });
  }

  const { data: pedido } = await supabaseAdmin
    .from("pedidos")
    .select("id, itens, total_centavos, status, criado_em, clientes(nome, cpf, telefone, endereco)")
    .eq("id", params.id)
    .single();
  if (!pedido) {
    return NextResponse.json({ erro: "Pedido não encontrado." }, { status: 404 });
  }

  return NextResponse.json(pedido);
}
