"use client";

import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api";
import type { Prazo as PrazoApi, StatusPrazo } from "@/lib/api";
import PrazosCalendario from "./prazosCalendario";

const statusLabels: Record<StatusPrazo, string> = {
  pendente: "Pendente",
  concluido: "Concluído",
  cancelado: "Cancelado",
};

function formatarData(valor: string): string {
  return new Date(`${valor}T12:00:00`).toLocaleDateString("pt-BR");
}

export default function PrazosPage() {
  const [status, setStatus] = useState<StatusPrazo | "">("pendente");
  const [atrasados, setAtrasados] = useState(false);
  const [erro, setErro] = useState("");
  const queryClient = useQueryClient();

  const csrfQuery = useQuery({
    queryKey: ["auth", "csrf"],
    queryFn: api.auth.csrf,
  });
  const csrfToken = csrfQuery.data?.csrf_token ?? "";
  const prazosQuery = useQuery({
    queryKey: ["prazos", status, atrasados],
    queryFn: () => api.prazos.listar({
      status: status || undefined,
      somente_atrasados: atrasados || undefined,
    }),
  });
  const prazos = prazosQuery.data ?? [];
  const carregando = prazosQuery.isFetching || csrfQuery.isFetching;
  const erroExibido = erro || prazosQuery.error?.message || csrfQuery.error?.message || "";
  const atualizarMutation = useMutation({
    mutationFn: ({ prazo, novoStatus }: { prazo: PrazoApi; novoStatus: StatusPrazo }) => {
      if (!csrfToken) throw new Error(csrfQuery.error?.message ?? "Token CSRF indisponível.");
      return api.prazos.atualizar(prazo.id_prazo, { status: novoStatus }, csrfToken);
    },
    onSuccess: async () => {
      setErro("");
      await queryClient.invalidateQueries({ queryKey: ["prazos"] });
    },
    onError: (error: unknown) => {
      setErro(error instanceof Error ? error.message : "Não foi possível atualizar o prazo.");
    },
  });

  function atualizar(prazo: PrazoApi, novoStatus: StatusPrazo) {
    setErro("");
    atualizarMutation.mutate({ prazo, novoStatus });
  }

  function atualizarFiltroStatus(valor: StatusPrazo | "") {
    setErro("");
    setStatus(valor);
  }

  function atualizarFiltroAtrasados(valor: boolean) {
    setErro("");
    setAtrasados(valor);
  }

  function atualizarLista() {
    setErro("");
    void prazosQuery.refetch();
  }

  const prazosCalendario = prazos.map((prazo) => ({
    prazo: new Date(`${prazo.data_vencimento}T12:00:00`),
    numeroProcesso: String(prazo.id_processo),
    tipo: prazo.descricao,
  }));

  return (
    <main className="min-h-screen px-6 py-10 sm:px-10">
      <section className="mx-auto max-w-5xl space-y-6">
        <header className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-3xl font-semibold">Prazos</h1>
            <p className="text-sm text-muted-foreground">Prazos carregados da API e vinculados aos processos.</p>
          </div>
          <Button asChild variant="outline"><Link href="/processos">Processos</Link></Button>
        </header>

        <div className="grid gap-6 lg:grid-cols-[auto_1fr]">
          <PrazosCalendario prazos={prazosCalendario} />

          <section className="space-y-4">
            <div className="flex flex-wrap items-end gap-3">
              <Label className="grid gap-1 text-sm" htmlFor="filtro-status">
                Status
                <Select
                  value={status || "todos"}
                  onValueChange={(valor) => atualizarFiltroStatus(valor === "todos" ? "" : valor as StatusPrazo)}
                >
                  <SelectTrigger id="filtro-status" className="w-full">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="todos">Todos</SelectItem>
                    {Object.entries(statusLabels).map(([valor, rotulo]) => (
                      <SelectItem key={valor} value={valor}>{rotulo}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </Label>
              <Label className="flex items-center gap-2 self-end pb-2 text-sm" htmlFor="filtro-atrasados">
                <Checkbox
                  id="filtro-atrasados"
                  checked={atrasados}
                  onCheckedChange={(checked) => atualizarFiltroAtrasados(checked === true)}
                />
                Somente atrasados
              </Label>
              <Button className="self-end" variant="outline" onClick={atualizarLista}>
                Atualizar
              </Button>
            </div>

            {erroExibido && (
              <p role="alert" className="text-sm text-destructive">
                {erroExibido} <Link className="underline" href="/login">Verifique a sessão</Link>
              </p>
            )}
            {carregando ? (
              <div role="status" aria-label="Carregando prazos" className="grid gap-3">
                <Skeleton className="h-24 w-full" />
                <Skeleton className="h-24 w-full" />
                <Skeleton className="h-24 w-full" />
              </div>
            ) : prazos.length === 0 ? (
              <p className="text-sm text-muted-foreground">Nenhum prazo encontrado.</p>
            ) : (
              <ul className="grid gap-3">
                {prazos.map((prazo) => (
                  <li key={prazo.id_prazo} className="rounded-lg border p-4">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="space-y-1">
                        <p className="font-medium">{prazo.descricao}</p>
                        <p className="text-sm text-muted-foreground">
                          Vencimento: {formatarData(prazo.data_vencimento)} ·{" "}
                          {prazo.atrasado
                            ? "Atrasado"
                            : prazo.dias_restantes === 0
                              ? "Vence hoje"
                              : `${prazo.dias_restantes} dia(s)`}
                        </p>
                        <Link className="text-sm text-primary underline" href={`/processos/${encodeURIComponent(String(prazo.id_processo))}`}>
                          Abrir processo #{prazo.id_processo}
                        </Link>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className="text-sm">{statusLabels[prazo.status]}</span>
                        {prazo.status === "pendente" && (
                          <>
                            <Button size="sm" onClick={() => atualizar(prazo, "concluido")}>
                              Concluir
                            </Button>
                            <Button size="sm" variant="outline" onClick={() => atualizar(prazo, "cancelado")}>
                              Cancelar
                            </Button>
                          </>
                        )}
                      </div>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      </section>
    </main>
  );
}
