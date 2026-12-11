import { NextResponse } from "next/server";
import { criarClienteServidor } from "@/lib/supabase-server";

// Volta do link mágico: troca o código pela sessão e manda a pessoa para onde ela ia.
export async function GET(request: Request) {
  const url = new URL(request.url);
  const codigo = url.searchParams.get("code");
  const proximo = url.searchParams.get("next") ?? "/conta/pedidos";

  if (codigo) {
    const supabase = criarClienteServidor();
    const { error } = await supabase.auth.exchangeCodeForSession(codigo);
    if (error) {
      return NextResponse.redirect(new URL("/entrar?erro=link", url.origin));
    }
  }

  // Links completos (http…) vêm das campanhas de e-mail com UTM.
  if (proximo.startsWith("http")) {
    return NextResponse.redirect(proximo);
  }
  return NextResponse.redirect(new URL(proximo, url.origin));
}
