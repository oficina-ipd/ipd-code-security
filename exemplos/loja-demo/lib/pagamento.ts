import "server-only";

type NovaCobranca = { pedidoId: number; valorCentavos: number; email: string };
type Cobranca = { id: string; link: string };

// Cria a cobrança no gateway e devolve o link de pagamento.
export async function criarCobranca(dados: NovaCobranca): Promise<Cobranca> {
  const resposta = await fetch(`${process.env.PAGAMENTO_API_URL}/cobrancas`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${process.env.PAGAMENTO_API_KEY}`,
      "Idempotency-Key": `pedido-${dados.pedidoId}`,
    },
    body: JSON.stringify({
      referencia: String(dados.pedidoId),
      valor_centavos: dados.valorCentavos,
      email: dados.email,
    }),
    signal: AbortSignal.timeout(10_000),
  });

  if (!resposta.ok) {
    throw new Error(`O gateway recusou a cobrança (HTTP ${resposta.status}).`);
  }
  return (await resposta.json()) as Cobranca;
}
