"use client";

import type { Editor } from "@tiptap/core";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useState } from "react";
import { useEditorState } from "@tiptap/react";
import type { FormEvent, ReactNode } from "react";
import {
  AlignCenter,
  AlignJustify,
  AlignLeft,
  AlignRight,
  Bold,
  Code,
  CodeXml,
  Italic,
  Link,
  List,
  ListOrdered,
  Minus,
  Quote,
  Redo2,
  Strikethrough,
  Underline as UnderlineIcon,
  Undo2,
  Unlink,
} from "lucide-react";

type ToolbarFormatacaoProps = {
  editor: Editor;
  onSave: () => void;
  saving: boolean;
  showSaveButton?: boolean;
};

type ToolbarButtonProps = {
  label: string;
  active?: boolean;
  disabled?: boolean;
  onClick: () => void;
  children: ReactNode;
};

function ToolbarButton({
  label,
  active = false,
  disabled = false,
  onClick,
  children,
}: ToolbarButtonProps) {
  return (
    <Button
      type="button"
      variant="ghost"
      size="icon-sm"
      className={active ? "bg-accent text-accent-foreground" : undefined}
      aria-label={label}
      aria-pressed={active}
      title={label}
      disabled={disabled}
      onClick={onClick}
    >
      {children}
    </Button>
  );
}

export default function ToolbarFormatacao({
  editor,
  onSave,
  saving,
  showSaveButton = true,
}: ToolbarFormatacaoProps) {
  const [linkDialogOpen, setLinkDialogOpen] = useState(false);
  const [linkUrl, setLinkUrl] = useState("");
  const [linkError, setLinkError] = useState("");
  const state = useEditorState({
    editor,
    selector: ({ editor: currentEditor }) => ({
      bold: currentEditor.isActive("bold"),
      italic: currentEditor.isActive("italic"),
      underline: currentEditor.isActive("underline"),
      strike: currentEditor.isActive("strike"),
      code: currentEditor.isActive("code"),
      codeBlock: currentEditor.isActive("codeBlock"),
      heading1: currentEditor.isActive("heading", { level: 1 }),
      heading2: currentEditor.isActive("heading", { level: 2 }),
      heading3: currentEditor.isActive("heading", { level: 3 }),
      bulletList: currentEditor.isActive("bulletList"),
      orderedList: currentEditor.isActive("orderedList"),
      blockquote: currentEditor.isActive("blockquote"),
      link: currentEditor.isActive("link"),
      alignLeft: currentEditor.isActive({ textAlign: "left" }),
      alignCenter: currentEditor.isActive({ textAlign: "center" }),
      alignRight: currentEditor.isActive({ textAlign: "right" }),
      alignJustify: currentEditor.isActive({ textAlign: "justify" }),
      canUndo: currentEditor.can().undo(),
      canRedo: currentEditor.can().redo(),
    }),
  });

  const setLink = () => {
    if (editor.isActive("link")) {
      editor.chain().focus().unsetLink().run();
      return;
    }

    setLinkUrl("");
    setLinkError("");
    setLinkDialogOpen(true);
  };

  const aplicarLink = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const applied = editor.chain().focus().setLink({ href: linkUrl.trim() }).run();
    if (!applied) {
      setLinkError("Não foi possível aplicar esse endereço como link.");
      return;
    }
    setLinkDialogOpen(false);
  };

  return (
    <>
      <div
        className="flex flex-wrap items-center gap-1 border-b bg-muted/30 p-2"
        role="toolbar"
        aria-label="Formatação do documento"
      >
      <div className="flex items-center gap-1 border-r pr-2">
        <ToolbarButton label="Desfazer" disabled={!state.canUndo} onClick={() => editor.chain().focus().undo().run()}>
          <Undo2 />
        </ToolbarButton>
        <ToolbarButton label="Refazer" disabled={!state.canRedo} onClick={() => editor.chain().focus().redo().run()}>
          <Redo2 />
        </ToolbarButton>
      </div>

      <Select
        value={state.heading1 ? "1" : state.heading2 ? "2" : state.heading3 ? "3" : "paragraph"}
        onValueChange={(value) => {
          switch (value) {
            case "1":
              editor.chain().focus().toggleHeading({ level: 1 }).run();
              break;
            case "2":
              editor.chain().focus().toggleHeading({ level: 2 }).run();
              break;
            case "3":
              editor.chain().focus().toggleHeading({ level: 3 }).run();
              break;
            default:
              editor.chain().focus().setParagraph().run();
          }
        }}
      >
        <SelectTrigger aria-label="Estilo do parágrafo" size="sm" className="w-36">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="paragraph">Parágrafo</SelectItem>
          <SelectItem value="1">Título 1</SelectItem>
          <SelectItem value="2">Título 2</SelectItem>
          <SelectItem value="3">Título 3</SelectItem>
        </SelectContent>
      </Select>

      <div className="flex items-center gap-1 border-r pr-2">
        <ToolbarButton label="Negrito" active={state.bold} onClick={() => editor.chain().focus().toggleBold().run()}>
          <Bold />
        </ToolbarButton>
        <ToolbarButton label="Itálico" active={state.italic} onClick={() => editor.chain().focus().toggleItalic().run()}>
          <Italic />
        </ToolbarButton>
        <ToolbarButton label="Sublinhado" active={state.underline} onClick={() => editor.chain().focus().toggleUnderline().run()}>
          <UnderlineIcon />
        </ToolbarButton>
        <ToolbarButton label="Tachado" active={state.strike} onClick={() => editor.chain().focus().toggleStrike().run()}>
          <Strikethrough />
        </ToolbarButton>
        <ToolbarButton label="Código em linha" active={state.code} onClick={() => editor.chain().focus().toggleCode().run()}>
          <Code />
        </ToolbarButton>
      </div>

      <div className="flex items-center gap-1 border-r pr-2">
        <ToolbarButton label="Lista com marcadores" active={state.bulletList} onClick={() => editor.chain().focus().toggleBulletList().run()}>
          <List />
        </ToolbarButton>
        <ToolbarButton label="Lista numerada" active={state.orderedList} onClick={() => editor.chain().focus().toggleOrderedList().run()}>
          <ListOrdered />
        </ToolbarButton>
        <ToolbarButton label="Citação" active={state.blockquote} onClick={() => editor.chain().focus().toggleBlockquote().run()}>
          <Quote />
        </ToolbarButton>
        <ToolbarButton label="Bloco de código" active={state.codeBlock} onClick={() => editor.chain().focus().toggleCodeBlock().run()}>
          <CodeXml />
        </ToolbarButton>
        <ToolbarButton label="Inserir linha horizontal" onClick={() => editor.chain().focus().setHorizontalRule().run()}>
          <Minus />
        </ToolbarButton>
      </div>

      <div className="flex items-center gap-1 border-r pr-2">
        <ToolbarButton label="Alinhar à esquerda" active={state.alignLeft} onClick={() => editor.chain().focus().setTextAlign("left").run()}>
          <AlignLeft />
        </ToolbarButton>
        <ToolbarButton label="Centralizar" active={state.alignCenter} onClick={() => editor.chain().focus().setTextAlign("center").run()}>
          <AlignCenter />
        </ToolbarButton>
        <ToolbarButton label="Alinhar à direita" active={state.alignRight} onClick={() => editor.chain().focus().setTextAlign("right").run()}>
          <AlignRight />
        </ToolbarButton>
        <ToolbarButton label="Justificar" active={state.alignJustify} onClick={() => editor.chain().focus().setTextAlign("justify").run()}>
          <AlignJustify />
        </ToolbarButton>
      </div>

      <div className="flex items-center gap-1">
        <ToolbarButton label={state.link ? "Remover link" : "Inserir link"} active={state.link} onClick={setLink}>
          {state.link ? <Unlink /> : <Link />}
        </ToolbarButton>
      </div>
        {showSaveButton && (
          <Button type="button" className="ml-auto" disabled={saving} onClick={onSave}>
            {saving ? "Salvando..." : "Salvar"}
          </Button>
        )}
      </div>
      <Dialog open={linkDialogOpen} onOpenChange={setLinkDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Inserir link</DialogTitle>
            <DialogDescription>
              Informe o endereço que será aplicado ao texto selecionado.
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={aplicarLink} className="grid gap-4">
            <div className="grid gap-2">
              <Label htmlFor="tiptap-link-url">Endereço do link</Label>
              <Input
                id="tiptap-link-url"
                type="url"
                required
                autoFocus
                placeholder="https://exemplo.com"
                value={linkUrl}
                onChange={(event) => setLinkUrl(event.target.value)}
              />
              {linkError && <p role="alert" className="text-sm text-destructive">{linkError}</p>}
            </div>
            <DialogFooter>
              <Button
                type="button"
                variant="outline"
                onClick={() => setLinkDialogOpen(false)}
              >
                Cancelar
              </Button>
              <Button type="submit">Aplicar link</Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </>
  );
}
