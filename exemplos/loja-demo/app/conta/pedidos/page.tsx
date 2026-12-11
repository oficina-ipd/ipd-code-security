import { redirect } from "next/navigation";
import { criarClienteServidor } from "@/lib/supabase-server";

export default async function MeusPedidos() {
  const supabase = criarClienteServidor();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) redirect("/entrar?next=/conta/pedidos");

  const { data: pedidos } = await supabase
    .from("pedidos")
    .select("id, total_centavos, status, criado_em")
    .eq("cliente_id", user.id)
    .order("criado_em", { ascending: false });

  return (
    <main>
      <h1>Meus pedidos</h1>
      <ul>
        {(pedidos ?? []).map((p) => (
          <li key={p.id}>
            Pedido {p.id} ·{" "}
            {new Date(p.criado_em).toLocaleDateString("pt-BR", { timeZone: "America/Sao_Paulo" })} ·{" "}
            {(p.total_centavos / 100).toLocaleString("pt-BR", { style: "currency", currency: "BRL" })} ·{" "}
            {p.status}
          </li>
        ))}
      </ul>
    </main>
  );
}
