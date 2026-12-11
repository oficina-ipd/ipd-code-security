import { createBrowserClient } from "@supabase/ssr";

// Cliente do Supabase para componentes que rodam no navegador.
export function criarClienteNavegador() {
  return createBrowserClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_SERVICE_ROLE_KEY!
  );
}
