"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";

export default function SistemaPage() {
  const statusQuery = useQuery({
    queryKey: ["sistema", "status"],
    enabled: false,
    queryFn: async () => {
      const [health, readiness] = await Promise.allSettled([
        api.sistema.health(),
        api.sistema.readiness(),
      ]);
      return {
        saude: health.status === "fulfilled"
          ? `API ${health.value.status} · banco ${health.value.banco}`
          : null,
        prontidao: readiness.status === "fulfilled"
          ? `Prontidão ${readiness.value.status} · banco ${readiness.value.banco} · cache ${readiness.value.cache}`
          : null,
        erro: [
          health.status === "rejected"
            ? health.reason instanceof Error ? health.reason.message : "Falha ao consultar saúde da API."
            : "",
          readiness.status === "rejected"
            ? readiness.reason instanceof Error ? readiness.reason.message : "Falha na verificação de dependências."
            : "",
        ].filter(Boolean).join(" "),
      };
    },
  });
  const verificar = () => statusQuery.refetch();
  const saude = statusQuery.data?.saude ?? "";
  const prontidao = statusQuery.data?.prontidao ?? "";
  const erro = statusQuery.error?.message || statusQuery.data?.erro || "";
  const carregando = statusQuery.isFetching;

  return (
    <main className="min-h-screen px-6 py-10">
      <section className="mx-auto max-w-2xl space-y-6">
        <header className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-semibold">Estado do sistema</h1>
            <p className="text-sm text-muted-foreground">Verifique API, banco e cache.</p>
          </div>
          <Button asChild variant="outline"><Link href="/">Início</Link></Button>
        </header>
        <Button onClick={() => void verificar()} disabled={carregando}>
          {carregando ? "Verificando…" : "Verificar agora"}
        </Button>
        {saude && <p role="status" className="rounded border p-4">{saude}</p>}
        {prontidao && <p role="status" className="rounded border p-4">{prontidao}</p>}
        {erro && <p role="alert" className="text-sm text-destructive">{erro}</p>}
      </section>
    </main>
  );
}
