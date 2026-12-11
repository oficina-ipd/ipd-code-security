// Converte o número da página (começa em 1) no intervalo que o Supabase espera.
export function paginar(paginaTexto: string | null, porPagina = 12) {
  const pagina = Math.max(1, parseInt(paginaTexto ?? "1", 10) || 1);
  const inicio = (pagina - 1) * porPagina;
  const fim = inicio + porPagina; // .range() do Supabase inclui o fim
  return { pagina, inicio, fim };
}
