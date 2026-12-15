"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import type { JSONContent } from "@tiptap/core";
import TextAlign from "@tiptap/extension-text-align";
import { EditorContent, useEditor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import { useState } from "react";
import type { FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api";
import type { ModeloPeticao } from "@/lib/api";
import ToolbarFormatacao from "@/app/editor-peticao/toolbar-formatacao";

function textoDocumento(documento: JSONContent): string {
  if (documento.type === "text") return documento.text ?? "";
  const conteudos = documento.content?.map(textoDocumento) ?? [];
  return conteudos.join(documento.type === "doc" ? "\n" : "");
}

export default function ModelosPage() {
  const [nome, setNome] = useState("");
  const [tipo, setTipo] = useState("");
  const [modeloEditando, setModeloEditando] = useState<number | null>(null);
  const [erro, setErro] = useState("");
  const [mensagem, setMensagem] = useState("");
  const [salvando, setSalvando] = useState(false);

  const editor = useEditor({
    extensions: [
      StarterKit.configure({ link: { openOnClick: false } }),
      TextAlign.configure({ types: ["heading", "paragraph"] }),
    ],
    content: { type: "doc", content: [{ type: "paragraph" }] },
    immediatelyRender: false,
    editorProps: {
      attributes: {
        class:
          "min-h-[40vh] w-full p-8 outline-none [&_blockquote]:my-4 [&_blockquote]:border-l-4 [&_blockquote]:border-muted-foreground/30 [&_blockquote]:pl-4 [&_blockquote]:italic [&_h1]:my-4 [&_h1]:text-3xl [&_h1]:font-bold [&_h2]:my-3 [&_h2]:text-2xl [&_h2]:font-semibold [&_h3]:my-2 [&_h3]:text-xl [&_h3]:font-semibold [&_hr]:my-6 [&_li]:ml-6 [&_li]:pl-1 [&_ol]:list-decimal [&_p]:my-3 [&_pre]:my-4 [&_pre]:overflow-x-auto [&_pre]:rounded-md [&_pre]:bg-muted [&_pre]:p-4 [&_ul]:list-disc [&_a]:text-primary [&_a]:underline",
      },
    },
  });

  const csrfQuery = useQuery({
    queryKey: ["auth", "csrf"],
    queryFn: api.auth.csrf,
  });
  const csrfToken = csrfQuery.data?.csrf_token ?? "";
  const modelosQuery = useQuery({
    queryKey: ["peticoes", "modelos"],
    queryFn: async () => {
      const perfil = await api.auth.perfil();
      const podeGerenciar = perfil.papel === "advogado";
      return {
        advogado: podeGerenciar,
        modelos: podeGerenciar ? await api.peticoes.listarModelos() : [],
        erro: podeGerenciar ? "" : "A área de modelos está disponível para advogados.",
      };
    },
  });
  const advogado = modelosQuery.data?.advogado ?? false;
  const modelos = modelosQuery.data?.modelos ?? [];
  const carregando = modelosQuery.isPending || csrfQuery.isPending;
  const erroExibido = erro || modelosQuery.data?.erro || modelosQuery.error?.message || csrfQuery.error?.message || "";

  async function recarregar() {
    const resultado = await modelosQuery.refetch();
    if (resultado.error) throw resultado.error;
    setErro("");
  }

  function cancelarEdicao() {
    setModeloEditando(null);
    setNome("");
    setTipo("");
    editor?.commands.setContent({ type: "doc", content: [{ type: "paragraph" }] });
  }

  async function salvar(evento?: FormEvent<HTMLFormElement>) {
    evento?.preventDefault();
    setErro("");
    setMensagem("");
    if (!csrfToken) {
      setErro(csrfQuery.error?.message ?? "Token CSRF indisponível.");
      return;
    }
    if (!editor) return;

    setSalvando(true);
    try {
      const payload = { nome, tipo, conteudo_json: editor.getJSON() };
      if (modeloEditando === null) {
        await api.peticoes.criarModelo(payload, csrfToken);
        setMensagem("Modelo criado.");
      } else {
        await api.peticoes.atualizarModelo(modeloEditando, payload, csrfToken);
        setMensagem("Modelo atualizado.");
      }
      cancelarEdicao();
      await recarregar();
    } catch (error) {
      setErro(error instanceof Error ? error.message : "Não foi possível salvar o modelo.");
    } finally {
      setSalvando(false);
    }
  }

  function editar(modelo: ModeloPeticao) {
    setModeloEditando(modelo.id_modelo);
    setNome(modelo.nome);
    setTipo(modelo.tipo);
    editor?.commands.setContent(modelo.conteudo_json);
  }

  async function alterarStatus(modelo: ModeloPeticao) {
    setErro("");
    setMensagem("");
    if (!csrfToken) {
      setErro(csrfQuery.error?.message ?? "Token CSRF indisponível.");
      return;
    }
    try {
      if (modelo.ativo) {
        await api.peticoes.excluirModelo(modelo.id_modelo, csrfToken);
      } else {
        await api.peticoes.atualizarModelo(modelo.id_modelo, { ativo: true }, csrfToken);
      }
      await recarregar();
      setMensagem(modelo.ativo ? "Modelo desativado." : "Modelo ativado.");
    } catch (error) {
      setErro(error instanceof Error ? error.message : "Falha ao atualizar status do modelo.");
    }
  }

  return (
    <main className="min-h-screen px-6 py-10 sm:px-10">
      <section className="mx-auto max-w-5xl space-y-6">
        <header className="flex justify-between gap-4">
          <div>
            <h1 className="text-3xl font-semibold">Modelos de petição</h1>
            <p className="text-sm text-muted-foreground">
              Variáveis: processo_numero, processo_tribunal, processo_classe, processo_assunto,
              associado_nome, advogado_nome, advogado_oab, vara e comarca.
            </p>
          </div>
          <Button asChild variant="outline"><Link href="/processos">Voltar</Link></Button>
        </header>

        {erroExibido && <p role="alert" className="text-destructive">{erroExibido}</p>}
        {mensagem && <p role="status">{mensagem}</p>}
        {carregando && (
          <div role="status" aria-label="Carregando modelos de petição" className="grid gap-3">
            <Skeleton className="h-8 w-1/2" />
            <Skeleton className="h-24 w-full" />
            <Skeleton className="h-24 w-full" />
          </div>
        )}

        {advogado && (
          <form onSubmit={(evento) => void salvar(evento)} className="grid gap-3 rounded-lg border p-4">
            <h2 className="text-xl font-semibold">
              {modeloEditando === null ? "Novo modelo" : "Editar modelo"}
            </h2>
            <div className="grid gap-2">
              <Label htmlFor="modelo-nome">Nome</Label>
              <Input
                id="modelo-nome"
                required
                minLength={2}
                value={nome}
                onChange={(evento) => setNome(evento.target.value)}
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="modelo-tipo">Tipo</Label>
              <Input
                id="modelo-tipo"
                required
                minLength={2}
                value={tipo}
                onChange={(evento) => setTipo(evento.target.value)}
              />
            </div>
            {editor ? (
              <div className="overflow-hidden rounded-lg border">
                <ToolbarFormatacao
                  editor={editor}
                  saving={salvando}
                  onSave={() => void salvar()}
                  showSaveButton={false}
                />
                <EditorContent editor={editor} />
              </div>
            ) : (
              <Skeleton className="h-64 w-full" />
            )}
            <div className="flex gap-2">
              <Button className="w-fit" disabled={salvando || !editor}>
                {salvando ? "Salvando…" : "Salvar modelo"}
              </Button>
              {modeloEditando !== null && (
                <Button type="button" variant="outline" onClick={cancelarEdicao}>
                  Cancelar edição
                </Button>
              )}
            </div>
          </form>
        )}

        <div className="grid gap-3">
          {modelos.map((modelo) => (
            <article key={modelo.id_modelo} className="flex flex-wrap justify-between gap-3 rounded-lg border p-4">
              <div>
                <p className="font-semibold">
                  {modelo.nome} · {modelo.tipo} {modelo.ativo ? "" : "(inativo)"}
                </p>
                <Collapsible className="mt-2">
                  <CollapsibleTrigger className="cursor-pointer text-sm">Prévia</CollapsibleTrigger>
                  <CollapsibleContent>
                    <pre className="mt-2 whitespace-pre-wrap text-sm">
                      {textoDocumento(modelo.conteudo_json)}
                    </pre>
                  </CollapsibleContent>
                </Collapsible>
              </div>
              {advogado && (
                <div className="flex gap-2">
                  <Button size="sm" variant="outline" onClick={() => editar(modelo)}>Editar</Button>
                  <Button
                    size="sm"
                    variant={modelo.ativo ? "destructive" : "secondary"}
                    onClick={() => void alterarStatus(modelo)}
                  >
                    {modelo.ativo ? "Desativar" : "Ativar"}
                  </Button>
                </div>
              )}
            </article>
          ))}
        </div>
      </section>
    </main>
  );
}
