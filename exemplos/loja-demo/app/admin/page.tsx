import { supabaseAdmin } from "@/lib/supabase-server";

// O middleware só deixa entrar quem é admin.
export default async function PainelDoDono() {
  const { data: pedidos } = await supabaseAdmin
    .from("pedidos")
    .select("id, total_centavos, status, criado_em, clientes(nome, cpf, telefone, endereco)")
    .order("criado_em", { ascending: false })
    .limit(50);

  return (
    <main>
      <h1>Pedidos recentes</h1>
      <table>
        <thead>
          <tr>
            <th>Pedido</th>
            <th>Cliente</th>
            <th>CPF</th>
            <th>Telefone</th>
            <th>Total</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          {(pedidos ?? []).map((p: any) => (
            <tr key={p.id}>
              <td>{p.id}</td>
              <td>{p.clientes?.nome}</td>
              <td>{p.clientes?.cpf}</td>
              <td>{p.clientes?.telefone}</td>
              <td>{(p.total_centavos / 100).toLocaleString("pt-BR", { style: "currency", currency: "BRL" })}</td>
              <td>{p.status}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </main>
  );
}
