import { notFound } from "next/navigation";
import { criarClienteServidor } from "@/lib/supabase-server";
import Avaliacoes from "@/components/Avaliacoes";

export default async function Produto({ params }: { params: { slug: string } }) {
  const supabase = criarClienteServidor();
  const { data: produto } = await supabase
    .from("produtos")
    .select("id, nome, descricao, preco_centavos, estoque")
    .eq("slug", params.slug)
    .eq("ativo", true)
    .single();
  if (!produto) notFound();

  const dadosParaBusca = {
    "@context": "https://schema.org",
    "@type": "Product",
    name: produto.nome,
    description: produto.descricao,
    offers: {
      "@type": "Offer",
      priceCurrency: "BRL",
      price: (produto.preco_centavos / 100).toFixed(2),
    },
  };

  return (
    <main>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(dadosParaBusca).replace(/</g, "\\u003c") }}
      />
      <h1>{produto.nome}</h1>
      <p>{produto.descricao}</p>
      <p>{(produto.preco_centavos / 100).toLocaleString("pt-BR", { style: "currency", currency: "BRL" })}</p>
      <p>{produto.estoque > 0 ? `${produto.estoque} em estoque` : "Esgotado"}</p>
      <Avaliacoes produtoId={produto.id} />
    </main>
  );
}
