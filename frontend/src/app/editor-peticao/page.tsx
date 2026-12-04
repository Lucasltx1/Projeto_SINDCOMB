import Link from "next/link";
import { Button } from "@/components/ui/button";
import EditorComponent from "./editor";

type EditorPeticaoPageProps = {
  searchParams: Promise<{ peticaoId?: string | string[] }>;
};

export default async function EditorPeticaoPage({ searchParams }: EditorPeticaoPageProps) {
  const { peticaoId: valorPeticaoId } = await searchParams;
  const peticaoIdTexto = typeof valorPeticaoId === "string" ? valorPeticaoId : "";
  const peticaoId = Number(peticaoIdTexto);
  const peticaoIdValido = /^\d+$/.test(peticaoIdTexto) && Number.isSafeInteger(peticaoId) && peticaoId > 0;

  return (
    <main className="px-4 py-8 sm:px-8">
      <section className="mx-auto max-w-5xl space-y-4">
        <header className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-3xl font-semibold">Editor de petição</h1>
            {peticaoIdValido && (
              <p className="text-sm text-muted-foreground">Petição {peticaoId}</p>
            )}
          </div>
          <Button asChild variant="outline">
            <Link href="/processos">Voltar aos processos</Link>
          </Button>
        </header>

        {peticaoIdValido ? (
          <EditorComponent key={peticaoId} peticaoId={peticaoId} />
        ) : (
          <p role="status" className="rounded-lg border p-4 text-sm text-muted-foreground">
            Abra o editor pelo botão “Editar no Tiptap” em um rascunho na gestão do processo.
          </p>
        )}
      </section>
    </main>
  );
}
