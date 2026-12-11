"use client";

import { useState } from "react";
import { criarClienteNavegador } from "@/lib/supabase-browser";

type Estado = "livre" | "enviando" | "enviado" | "erro";

export default function Entrar({ searchParams }: { searchParams: { next?: string } }) {
  const proximo = searchParams.next ?? "/conta/pedidos";
  const [email, setEmail] = useState("");
  const [estado, setEstado] = useState<Estado>("livre");

  async function enviar(evento: React.FormEvent) {
    evento.preventDefault();
    setEstado("enviando");
    const supabase = criarClienteNavegador();
    const { error } = await supabase.auth.signInWithOtp({
      email,
      options: {
        emailRedirectTo: `${location.origin}/auth/callback?next=${encodeURIComponent(proximo)}`,
      },
    });
    setEstado(error ? "erro" : "enviado");
  }

  if (estado === "enviado") {
    return (
      <main>
        <h1>Confira seu e-mail</h1>
        <p>Mandamos um link de acesso para {email}.</p>
      </main>
    );
  }

  return (
    <main>
      <h1>Entrar</h1>
      <form onSubmit={enviar}>
        <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        <button type="submit" disabled={estado === "enviando"}>
          Receber link de acesso
        </button>
        {estado === "erro" && <p>Não deu para enviar o link. Tente de novo em instantes.</p>}
      </form>
    </main>
  );
}
