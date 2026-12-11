import Link from "next/link";
import { criarClienteServidor } from "@/lib/supabase-server";
import { paginar } from "@/lib/paginacao";

export default async function Vitrine({ searchParams }: { searchParams: { pagina?: string } }) {
  const { pagina, inicio, fim } = paginar(searchParams.pagina ?? null);
  const supabase = criarClienteServidor();
  const { data: produtos } = await supabase
    .from("produtos")
    .select("id, slug, nome, preco_centavos")
    .eq("ativo", true)
    .order("nome")
    .range(inicio, fim);

  return (
    <main>
      <h1>Cafés especiais do Zé</h1>
      <ul>
        {(produtos ?? []).map((p) => (
          <li key={p.id}>
            <Link href={`/produtos/${p.slug}`}>{p.nome}</Link> · {emReais(p.preco_centavos)}
          </li>
        ))}
      </ul>
      <nav>
        {pagina > 1 && <Link href={`/?pagina=${pagina - 1}`}>Anterior</Link>}
        <Link href={`/?pagina=${pagina + 1}`}>Próxima</Link>
      </nav>
    </main>
  );
}

function emReais(centavos: number) {
  return (centavos / 100).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
}
