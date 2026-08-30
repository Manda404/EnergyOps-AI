import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "EnergyOps-AI",
  description: "Agent IA multi-agent pour le support technique energetique",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="fr">
      <body className="bg-energy-bg text-energy-ink antialiased">{children}</body>
    </html>
  );
}
