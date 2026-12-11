import "server-only";
import { supabaseAdmin } from "@/lib/supabase-server";

type Resultado = { ok: true; totalCentavos: number } | { ok: false; erro: string };

export async function aplicarCupom(codigo: string, totalCentavos: number): Promise<Resultado> {
  const { data: cupom } = await supabaseAdmin
    .from("cupons")
    .select("id, percentual, valido_ate, usos, limite_usos")
    .eq("codigo", codigo.trim().toUpperCase())
    .single();
  if (!cupom) return { ok: false, erro: "Cupom não encontrado." };

  // valido_ate vem do banco como "2026-12-31" (coluna date): vale até o fim desse dia.
  const fimDaValidade = new Date(cupom.valido_ate);
  fimDaValidade.setHours(23, 59, 59, 999);
  if (new Date() > fimDaValidade) return { ok: false, erro: "Cupom vencido." };

  if (cupom.usos >= cupom.limite_usos) return { ok: false, erro: "Cupom esgotado." };
  await supabaseAdmin.from("cupons").update({ usos: cupom.usos + 1 }).eq("id", cupom.id);

  const desconto = Math.round((totalCentavos * cupom.percentual) / 100);
  return { ok: true, totalCentavos: totalCentavos - desconto };
}
