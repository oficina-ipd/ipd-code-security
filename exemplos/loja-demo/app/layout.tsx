export const metadata = {
  title: "Loja do Zé · Cafés especiais",
  description: "Cafés especiais torrados na semana, direto do produtor.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR">
      <body>{children}</body>
    </html>
  );
}
