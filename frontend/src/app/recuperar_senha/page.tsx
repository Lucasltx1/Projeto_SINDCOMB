"use client";

import Link from "next/link";
import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import type { FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api } from "@/lib/api";

function RecuperarSenhaFormulario() {
  const searchParams = useSearchParams();
  const [email, setEmail] = useState("");
  const [mensagem, setMensagem] = useState("");
  const [erro, setErro] = useState("");
  const [carregando, setCarregando] = useState(false);
  const primeiroAcesso = searchParams.get("primeiro_acesso") === "1";

  async function enviarSolicitacao(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    setErro("");
    setMensagem("");
    setCarregando(true);

    try {
      const dados = await api.auth.solicitarRecuperacao(email);
      setMensagem(dados.mensagem ?? "Instruções enviadas.");
    } catch (error) {
      setErro(error instanceof Error ? error.message : "Falha de conexão com o sistema.");
    } finally {
      setCarregando(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-muted/30 px-4 py-10">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle>{primeiroAcesso ? "Primeiro acesso" : "Recuperar senha"}</CardTitle>
          <CardDescription>
            {primeiroAcesso
              ? "Use o e-mail cadastrado pelo administrador. Confirme seu endereço e depois solicite o link para definir sua senha pessoal. "
              : ""}
            Informe o e-mail da sua conta. Se ela estiver ativa e confirmada, enviaremos um link de redefinição.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form className="grid gap-4" onSubmit={enviarSolicitacao}>
            <Label className="grid gap-2 text-sm font-medium" htmlFor="email">
              E-mail
              <Input
                id="email"
                name="email"
                type="email"
                autoComplete="email"
                required
                maxLength={255}
                value={email}
                onChange={(evento) => setEmail(evento.target.value)}
                className="font-normal"
              />
            </Label>
            {mensagem && <p role="status" className="text-sm text-foreground">{mensagem}</p>}
            {erro && <p role="alert" className="text-sm text-destructive">{erro}</p>}
            <Button type="submit" disabled={carregando}>
              {carregando ? "Enviando…" : "Enviar instruções"}
            </Button>
          </form>
          <Link className="mt-5 inline-block text-sm underline underline-offset-4" href="/login">
            Voltar para o login
          </Link>
        </CardContent>
      </Card>
    </main>
  );
}

export default function RecuperarSenhaPage() {
  return (
    <Suspense
      fallback={
        <div role="status" aria-label="Carregando" className="mx-auto grid max-w-md gap-3 p-6">
          <Skeleton className="h-8 w-1/2" />
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-full" />
        </div>
      }
    >
      <RecuperarSenhaFormulario />
    </Suspense>
  );
}
