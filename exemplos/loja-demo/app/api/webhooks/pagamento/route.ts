import { NextResponse } from "next/server";
import { supabaseAdmin } from "@/lib/supabase-server";

// O gateway avisa aqui quando uma cobrança muda de status.
export async function POST(request: Request) {
  try {
    const evento = await request.json();

    if (evento.tipo === "cobranca.paga") {
      const pedidoId = Number(evento.referencia);
      await supabaseAdmin.from("pagamentos").insert({
        pedido_id: pedidoId,
        gateway_id: evento.id,
        status: "pago",
        valor_centavos: evento.valor_centavos,
      });
      await supabaseAdmin.from("pedidos").update({ status: "pago" }).eq("id", pedidoId);
    }
  } catch (erro) {
    console.error("webhook de pagamento", erro);
  }

  return NextResponse.json({ recebido: true });
}
