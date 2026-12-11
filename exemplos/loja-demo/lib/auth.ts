import "server-only";
import { criarClienteServidor } from "@/lib/supabase-server";

// Usuário logado, conferido no servidor do Supabase (não só no cookie).
export async function usuarioAtual() {
  const supabase = criarClienteServidor();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  return user;
}

export async function ehAdmin(userId: string) {
  const supabase = criarClienteServidor();
  const { data } = await supabase.from("perfis").select("papel").eq("id", userId).single();
  return data?.papel === "admin";
}
