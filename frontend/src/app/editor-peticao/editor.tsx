"use client";

import { Skeleton } from "@/components/ui/skeleton";
import { EditorContent, useEditor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import TextAlign from "@tiptap/extension-text-align";
import { useEffect } from "react";
import ToolbarFormatacao from "./toolbar-formatacao";
import { toast } from "sonner";

export default function EditorComponent() {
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

  useEffect(() => {
    if (!editor) {
      return;
    }

    const savedContent = window.localStorage.getItem("editorContent");
    if (!savedContent) {
      return;
    }

    try {
      editor.commands.setContent(JSON.parse(savedContent));
    } catch (error) {
      console.error("Não foi possível carregar o conteúdo salvo do editor.", error);
    }
  }, [editor]);

  if (!editor) {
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
      <ToolbarFormatacao
        editor={editor}
        onSave={() => {
          const content = editor.getJSON();
          window.localStorage.setItem("editorContent", JSON.stringify(content));
          toast.success("Conteúdo salvo localmente com sucesso!");
        }}
      />
      <EditorContent editor={editor} />
    </div>
  );
}