"use client";

import { useEffect, useState } from "react";
import { criarClienteNavegador } from "@/lib/supabase-browser";

type Avaliacao = { id: number; nome: string; nota: number; comentario: string; criado_em: string };

export default function Avaliacoes({ produtoId }: { produtoId: number }) {
  const [lista, setLista] = useState<Avaliacao[]>([]);
  const [nome, setNome] = useState("");
  const [nota, setNota] = useState(5);
  const [comentario, setComentario] = useState("");
  const [aviso, setAviso] = useState("");

  async function carregar() {
    const supabase = criarClienteNavegador();
    const { data } = await supabase
      .from("avaliacoes")
      .select("id, nome, nota, comentario, criado_em")
      .eq("produto_id", produtoId)
      .order("criado_em", { ascending: false });
    setLista(data ?? []);
  }

  useEffect(() => {
    carregar();
  }, [produtoId]);

  async function enviar(evento: React.FormEvent) {
    evento.preventDefault();
    const supabase = criarClienteNavegador();
    const { error } = await supabase
      .from("avaliacoes")
      .insert({ produto_id: produtoId, nome, nota, comentario });
    if (error) {
      setAviso("Não deu para enviar agora. Tente de novo.");
      return;
    }
    setComentario("");
    setAviso("Obrigado pela avaliação!");
    carregar();
  }

  return (
    <section>
      <h2>Avaliações</h2>
      {lista.map((a) => (
        <article key={a.id}>
          <strong>{a.nome}</strong> · nota {a.nota}/5
          {/* Aceita <b> e <i> para o cliente destacar partes do comentário. */}
          <p dangerouslySetInnerHTML={{ __html: a.comentario }} />
        </article>
      ))}

      <form onSubmit={enviar}>
        <input value={nome} onChange={(e) => setNome(e.target.value)} placeholder="Seu nome" required />
        <select value={nota} onChange={(e) => setNota(Number(e.target.value))}>
          {[5, 4, 3, 2, 1].map((n) => (
            <option key={n} value={n}>
              {n}
            </option>
          ))}
        </select>
        <textarea value={comentario} onChange={(e) => setComentario(e.target.value)} required />
        <button type="submit">Enviar avaliação</button>
        {aviso && <p>{aviso}</p>}
      </form>
    </section>
  );
}
