import { NextResponse } from "next/server";
import { supabaseAdmin } from "@/lib/supabase-server";

// Protegido pelo middleware (área /admin).
export async function POST(request: Request) {
  const { codigo, percentual, validoAte, limiteUsos } = await request.json();

  const { data, error } = await supabaseAdmin
    .from("cupons")
    .insert({
      codigo: String(codigo).trim().toUpperCase(),
      percentual,
      valido_ate: validoAte,
      limite_usos: limiteUsos ?? 100,
    })
    .select()
    .single();
  if (error) {
    return NextResponse.json({ erro: "Não deu para criar o cupom." }, { status: 400 });
  }

  return NextResponse.json(data, { status: 201 });
}

export async function GET() {
  const { data } = await supabaseAdmin.from("cupons").select("*").order("id", { ascending: false });
  return NextResponse.json(data ?? []);
}
