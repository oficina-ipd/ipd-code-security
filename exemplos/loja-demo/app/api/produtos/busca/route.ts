import { NextResponse } from "next/server";
import { pool } from "@/lib/db";

const POR_PAGINA = 12;

// Busca da vitrine: /api/produtos/busca?q=bourbon&ordem=preco_centavos&pagina=2
export async function GET(request: Request) {
  const url = new URL(request.url);
  const termo = url.searchParams.get("q") ?? "";
  const ordem = url.searchParams.get("ordem") ?? "nome";
  const pagina = Math.max(1, parseInt(url.searchParams.get("pagina") ?? "1", 10) || 1);

  const { rows } = await pool.query(
    `select id, slug, nome, preco_centavos
       from produtos
      where ativo and nome ilike '%${termo}%'
      order by ${ordem}
      limit ${POR_PAGINA} offset ${(pagina - 1) * POR_PAGINA}`
  );

  return NextResponse.json(rows);
}
