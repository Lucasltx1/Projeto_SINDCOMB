"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { JSONContent } from "@tiptap/core";
import TextAlign from "@tiptap/extension-text-align";
import { EditorContent, useEditor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import { startTransition, useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError, api } from "@/lib/api";
import ToolbarFormatacao from "./toolbar-formatacao";

function textoParaDocumento(texto: string): JSONContent {
  return {
    type: "doc",
    content: texto.split(/\r?\n/).map((linha) => ({
      type: "paragraph",
      ...(linha ? { content: [{ type: "text", text: linha }] } : {}),
    })),
  };
}

export default function EditorComponent({ peticaoId }: { peticaoId: number }) {
  const queryClient = useQueryClient();
  const [documentoCarregadoId, setDocumentoCarregadoId] = useState<number | null>(null);
  const [modeloSelecionado, setModeloSelecionado] = useState("");
  const [confirmarAplicacao, setConfirmarAplicacao] = useState(false);
  const documentoCarregadoRef = useRef<number | null>(null);
  const chaveConteudo = ["peticoes", peticaoId, "conteudo-tiptap"] as const;
  const peticaoQuery = useQuery({
    queryKey: ["peticoes", peticaoId],
    queryFn: () => api.peticoes.obter(peticaoId),
    refetchOnMount: "always",
    retry: false,
  });
  const conteudoQuery = useQuery({
    queryKey: chaveConteudo,
    queryFn: () => api.peticoes.conteudoTiptap(peticaoId),
    refetchOnMount: "always",
    retry: false,
  });
  const modelosQuery = useQuery({
    queryKey: ["peticoes", "modelos"],
    queryFn: api.peticoes.listarModelos,
  });
  const editor = useEditor({
    extensions: [
      StarterKit.configure({
        link: {
          openOnClick: false,
        },
      }),
      TextAlign.configure({
        types: ["heading", "paragraph"],
      }),
    ],
    content: "",
    immediatelyRender: false,
    editorProps: {
      attributes: {
        class:
          "min-h-[65vh] w-full p-8 outline-none [&_blockquote]:my-4 [&_blockquote]:border-l-4 [&_blockquote]:border-muted-foreground/30 [&_blockquote]:pl-4 [&_blockquote]:italic [&_h1]:my-4 [&_h1]:text-3xl [&_h1]:font-bold [&_h2]:my-3 [&_h2]:text-2xl [&_h2]:font-semibold [&_h3]:my-2 [&_h3]:text-xl [&_h3]:font-semibold [&_hr]:my-6 [&_li]:ml-6 [&_li]:pl-1 [&_ol]:list-decimal [&_p]:my-3 [&_pre]:my-4 [&_pre]:overflow-x-auto [&_pre]:rounded-md [&_pre]:bg-muted [&_pre]:p-4 [&_ul]:list-disc [&_a]:text-primary [&_a]:underline",
      },
    },
  });
  const salvarMutation = useMutation({
    mutationFn: async (conteudo: JSONContent) => {
      const { csrf_token } = await api.auth.csrf();
      return api.peticoes.salvarConteudoTiptap(peticaoId, conteudo, csrf_token);
    },
    onSuccess: (conteudoSalvo) => {
      queryClient.setQueryData(chaveConteudo, conteudoSalvo);
      toast.success("Petição salva no sistema.");
    },
    onError: (erro: Error) => {
      toast.error(erro.message || "Não foi possível salvar a petição.");
    },
  });
  const aplicarModeloMutation = useMutation({
    mutationFn: async () => {
      const { csrf_token } = await api.auth.csrf();
      return api.peticoes.aplicarModelo(peticaoId, Number(modeloSelecionado), csrf_token);
    },
    onSuccess: (documento) => {
      editor?.commands.setContent(documento.conteudo_json);
      queryClient.setQueryData(chaveConteudo, documento);
      void queryClient.invalidateQueries({ queryKey: ["peticoes", "versoes", peticaoId] });
      setConfirmarAplicacao(false);
      setModeloSelecionado("");
      toast.success("Modelo aplicado à petição.");
    },
    onError: (erro: Error) => {
      toast.error(erro.message || "Não foi possível aplicar o modelo.");
    },
  });

  useEffect(() => {
    if (
      !editor ||
      !peticaoQuery.data ||
      peticaoQuery.isFetching ||
      conteudoQuery.isFetching ||
      documentoCarregadoRef.current === peticaoId
    ) {
      return;
    }

    const conteudoNaoEncontrado =
      conteudoQuery.error instanceof ApiError && conteudoQuery.error.status === 404;
    if (conteudoQuery.isError && !conteudoNaoEncontrado) {
      return;
    }

    editor.commands.setContent(
      conteudoQuery.data?.conteudo_json ?? textoParaDocumento(peticaoQuery.data.conteudo),
    );
    documentoCarregadoRef.current = peticaoId;
    startTransition(() => setDocumentoCarregadoId(peticaoId));
  }, [
    conteudoQuery.data,
    conteudoQuery.error,
    conteudoQuery.isError,
    conteudoQuery.isFetching,
    editor,
    peticaoId,
    peticaoQuery.data,
    peticaoQuery.isFetching,
  ]);

  const erroConteudo =
    conteudoQuery.error instanceof ApiError && conteudoQuery.error.status === 404
      ? null
      : conteudoQuery.error;
  const erro = peticaoQuery.error ?? erroConteudo;
  if (erro) {
    return <p role="alert" className="text-sm text-destructive">{erro.message}</p>;
  }

  if (
    !editor ||
    !peticaoQuery.data ||
    peticaoQuery.isFetching ||
    conteudoQuery.isFetching ||
    documentoCarregadoId !== peticaoId
  ) {
    return (
      <div className="flex w-full max-w-xs flex-col gap-2">
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-4 w-3/4" />
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-lg border">
      {modelosQuery.data && modelosQuery.data.length > 0 && (
        <div className="flex flex-wrap items-center gap-2 border-b p-2">
          <Select value={modeloSelecionado} onValueChange={setModeloSelecionado}>
            <SelectTrigger aria-label="Modelo para aplicar" className="w-64">
              <SelectValue placeholder="Selecionar modelo" />
            </SelectTrigger>
            <SelectContent>
              {modelosQuery.data.map((modelo) => (
                <SelectItem key={modelo.id_modelo} value={String(modelo.id_modelo)}>
                  {modelo.nome} · {modelo.tipo}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Button
            type="button"
            variant="outline"
            disabled={!modeloSelecionado || aplicarModeloMutation.isPending}
            onClick={() => setConfirmarAplicacao(true)}
          >
            Aplicar modelo
          </Button>
        </div>
      )}
      <ToolbarFormatacao
        editor={editor}
        saving={salvarMutation.isPending}
        onSave={() => salvarMutation.mutate(editor.getJSON())}
      />
      <EditorContent editor={editor} />
      <Dialog open={confirmarAplicacao} onOpenChange={setConfirmarAplicacao}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Substituir conteúdo da petição?</DialogTitle>
            <DialogDescription>
              O modelo selecionado substituirá todo o conteúdo atual. A aplicação ficará salva como uma nova versão.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setConfirmarAplicacao(false)}>
              Cancelar
            </Button>
            <Button
              type="button"
              disabled={aplicarModeloMutation.isPending}
              onClick={() => aplicarModeloMutation.mutate()}
            >
              Confirmar aplicação
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
