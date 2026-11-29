import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";
import { TooltipProvider } from "@/components/ui/tooltip";
import { LimparTokenLegado } from "@/components/security/limpar-token-legado";
import { AppShell } from "@/components/navigation/app-shell";
import { Toaster } from "@/components/ui/sonner";
import { QueryProvider } from "@/components/query-provider";

export const metadata: Metadata = {
  title: "SINDCOMB | Acompanhamento Processual",
  description: "Sistema interno de acompanhamento processual do SINDCOMB.",
};

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="pt-BR">
      <TooltipProvider>
      <body>
        <QueryProvider>
          <LimparTokenLegado />
          <AppShell>{children}</AppShell>
          <Toaster />
        </QueryProvider>
      </body>
      </TooltipProvider>
    </html>
  );
}
