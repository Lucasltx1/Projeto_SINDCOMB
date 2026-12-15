"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useQueries, useQuery } from "@tanstack/react-query";
import type { FormEvent } from "react";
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
import { Textarea } from "@/components/ui/textarea";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api";
import type { Documento, Peticao, StatusProcesso } from "@/lib/api";

const statusProcesso: StatusProcesso[] = ["novo","em_acompanhamento","aguardando_prazo","suspenso","encerrado"];
const transicoes: Record<string, string[]> = {rascunho:["em_revisao"],em_revisao:["aprovada","rejeitada"],rejeitada:["em_revisao"],aprovada:["protocolada"],protocolada:[]};
const dataLocal = (value:string) => new Date(value).toLocaleString("pt-BR");

export default function GestaoProcessoPage({params}:{params:Promise<{numeroProcesso:string}>}) {
  const [processoId,setProcessoId]=useState("");
  const [comentario,setComentario]=useState("");const [movimento,setMovimento]=useState("");const [prazoDesc,setPrazoDesc]=useState("");const [prazoData,setPrazoData]=useState("");const [responsavel,setResponsavel]=useState("");const [nomePeticao,setNomePeticao]=useState("");const [tipoPeticao,setTipoPeticao]=useState("");const [modelo,setModelo]=useState("");const [dialogCriarPeticao,setDialogCriarPeticao]=useState(false);const [peticaoRenomeando,setPeticaoRenomeando]=useState<number|null>(null);const [novoNomePeticao,setNovoNomePeticao]=useState("");
  const [versoesSolicitadas,setVersoesSolicitadas]=useState<number[]>([]);const [peticaoAnexo,setPeticaoAnexo]=useState("");
  const [erro,setErro]=useState("");const [mensagem,setMensagem]=useState("");

  const csrfQuery = useQuery({
    queryKey: ["auth", "csrf"],
    queryFn: api.auth.csrf,
  });
  const csrfToken = csrfQuery.data?.csrf_token ?? "";
  const processoQuery = useQuery({
    queryKey: ["processo-gestao", processoId],
    enabled: Boolean(processoId),
    queryFn: async () => {
      const perfil = await api.auth.perfil();
      const [processo, documentos, prazos, peticoes] = await Promise.all([
        api.processos.obter(processoId),
        api.documentos.listar(processoId),
        api.prazos.doProcesso(processoId),
        api.peticoes.listar(processoId),
      ]);
      const comentarios = perfil.papel === "advogado" ? await api.comentarios.listar(processoId) : [];
      const [auditoria, sincronizacoes] = await Promise.all([
        api.processos.auditoria(processoId, { limite: 50 }),
        api.processos.sincronizacoes(processoId, 50),
      ]);
      let responsaveis: Awaited<ReturnType<typeof api.prazos.responsaveis>> = [];
      let modelos: Awaited<ReturnType<typeof api.peticoes.listarModelos>> = [];
      if (perfil.papel === "advogado") {
        [responsaveis, modelos] = await Promise.all([
          api.prazos.responsaveis(processoId),
          api.peticoes.listarModelos(),
        ]);
      }
      return {
        processo,
        advogado: perfil.papel === "advogado",
        comentarios,
        documentos,
        prazos,
        peticoes,
        auditoria: auditoria.itens,
        sincronizacoes,
        responsaveis,
        modelos,
      };
    },
  });
  const processo = processoQuery.data?.processo ?? null;
  const advogado = processoQuery.data?.advogado ?? false;
  const comentarios = processoQuery.data?.comentarios ?? [];
  const documentos = processoQuery.data?.documentos ?? [];
  const prazos = processoQuery.data?.prazos ?? [];
  const peticoes = processoQuery.data?.peticoes ?? [];
  const auditoria = processoQuery.data?.auditoria ?? [];
  const sincronizacoes = processoQuery.data?.sincronizacoes ?? [];
  const responsaveis = processoQuery.data?.responsaveis ?? [];
  const modelos = processoQuery.data?.modelos ?? [];
  const carregando = !processoId || processoQuery.isPending || csrfQuery.isPending;
  const queryError = processoQuery.error?.message || csrfQuery.error?.message || "";
  const versoesQueries = useQueries({
    queries: peticoes.map((peticao) => ({
      queryKey: ["peticoes", "versoes", peticao.id_peticao],
      queryFn: () => api.peticoes.versoes(peticao.id_peticao),
      enabled: versoesSolicitadas.includes(peticao.id_peticao),
    })),
  });
  const versoes = Object.fromEntries(
    peticoes.map((peticao, index) => [peticao.id_peticao, versoesQueries[index]?.data]),
  );
  const erroExibido = erro || queryError
    || versoesQueries.find((query) => query.error)?.error?.message
    || "";
  useEffect(()=>{let vivo=true;void params.then(({numeroProcesso:id})=>{if(vivo)setProcessoId(id);});return()=>{vivo=false;};},[params]);
  async function acao(fn:()=>Promise<unknown>,ok:string):Promise<boolean>{setErro("");setMensagem("");if(!csrfToken){setErro(csrfQuery.error?.message??"Token CSRF indisponível.");return false;}try{await fn();setMensagem(ok);}catch(e){setErro(e instanceof Error?e.message:"A operação não foi concluída.");return false;}const resultado=await processoQuery.refetch();if(resultado.error)setErro(resultado.error.message);return true;}
  async function enviarComentario(e:FormEvent){e.preventDefault();if(await acao(()=>api.comentarios.criar(processoId,comentario,csrfToken),"Comentário publicado."))setComentario("");}
  async function enviarMovimento(e:FormEvent){e.preventDefault();if(await acao(()=>api.processos.registrarMovimentacao(processoId,{texto:movimento},csrfToken),"Movimentação registrada."))setMovimento("");}
  async function criarPrazo(e:FormEvent){e.preventDefault();if(await acao(()=>api.prazos.criar(processoId,{descricao:prazoDesc,data_vencimento:prazoData,id_usuario_responsavel:responsavel?Number(responsavel):null},csrfToken),"Prazo criado.")){setPrazoDesc("");setPrazoData("");setResponsavel("");}}
  async function criarPeticao(e:FormEvent){e.preventDefault();if(modelo){setDialogCriarPeticao(true);return;}await efetivarCriacaoPeticao();}
  async function efetivarCriacaoPeticao(){const input={...(modelo?{id_modelo:Number(modelo)}:{tipo:tipoPeticao,conteudo_json:{type:"doc",content:[{type:"paragraph"}]}}),...(nomePeticao.trim()?{nome:nomePeticao.trim()}:{})};if(await acao(()=>api.peticoes.criar(processoId,input,csrfToken),"Petição criada como rascunho.")){setTipoPeticao("");setNomePeticao("");setModelo("");setDialogCriarPeticao(false);}}
  async function renomearPeticao(id:number){const nome=novoNomePeticao.trim();if(nome.length<2){setErro("O nome deve ter pelo menos 2 caracteres.");return;}if(await acao(()=>api.peticoes.atualizar(id,{nome},csrfToken),"Nome da petição atualizado.")){setPeticaoRenomeando(null);setNovoNomePeticao("");}}
  async function upload(e:FormEvent<HTMLFormElement>){e.preventDefault();const form=e.currentTarget;const arquivo=(new FormData(form).get("arquivo")) as File|null;if(arquivo&&await acao(()=>api.documentos.enviar(processoId,arquivo,csrfToken,peticaoAnexo?Number(peticaoAnexo):undefined),"Documento enviado.")){form.reset();setPeticaoAnexo("");}}
  async function baixarDocumento(d:Documento){try{const blob=await api.documentos.baixar(d.id_documento);const url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download=d.nome;a.click();URL.revokeObjectURL(url);}catch(e){setErro(e instanceof Error?e.message:"Falha no download.");}}
  async function exportar(id:number,formato:"pdf"|"docx"){try{const blob=await api.peticoes.exportar(id,formato);const url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download=`peticao_${id}.${formato}`;a.click();URL.revokeObjectURL(url);}catch(e){setErro(e instanceof Error?e.message:"Falha ao exportar petição.");}}

  return <main className="min-h-screen px-6 py-10 sm:px-10"><section className="mx-auto max-w-6xl space-y-8">
    <header className="flex flex-wrap items-center justify-between gap-3"><div><h1 className="text-3xl font-semibold">Gestão do processo</h1><p className="text-sm text-muted-foreground">{processo?.dados.numero??processoId}</p></div><div className="flex gap-2"><Button asChild variant="outline"><Link href={`/processos/${encodeURIComponent(processoId)}`}>Detalhes</Link></Button><Button asChild variant="outline"><Link href="/processos">Processos</Link></Button></div></header>
    {carregando&&<div role="status" aria-label="Carregando dados do processo" className="grid gap-4"><Skeleton className="h-32 w-full" /><Skeleton className="h-48 w-full" /><Skeleton className="h-48 w-full" /></div>}{erroExibido&&<p role="alert" className="text-sm text-destructive">{erroExibido}</p>}{mensagem&&<p role="status" className="text-sm">{mensagem}</p>}
    {processo&&<>
      <section className="grid gap-4 rounded-lg border p-4 md:grid-cols-2">
        <div>
          <h2 className="font-semibold">Status: {processo.status.replaceAll("_", " ")}</h2>
          <p className="text-sm text-muted-foreground">{processo.dados.assunto}</p>
        </div>
        {advogado && !processo.arquivado && (
          <div className="grid gap-1 text-sm">
            <Label htmlFor="status-processo">Alterar status</Label>
            <Select
              value={processo.status}
              onValueChange={(status) =>
                void acao(
                  () => api.processos.alterarStatus(processoId, { status: status as StatusProcesso }, csrfToken),
                  "Status alterado.",
                )
              }
            >
              <SelectTrigger id="status-processo" aria-label="Alterar status do processo">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {statusProcesso.map((status) => (
                  <SelectItem key={status} value={status}>
                    {status.replaceAll("_", " ")}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        )}
      </section>
      {advogado && !processo.arquivado && (
        <form onSubmit={enviarMovimento} className="grid gap-3 rounded-lg border p-4">
          <h2 className="text-xl font-semibold">Registrar movimentação manual</h2>
          <Textarea
            required
            minLength={1}
            maxLength={5000}
            rows={3}
            value={movimento}
            onChange={(evento) => setMovimento(evento.target.value)}
            placeholder="Descrição da movimentação"
          />
          <Button className="w-fit">Registrar movimentação</Button>
        </form>
      )}
      <section className="grid gap-8 lg:grid-cols-2">
        <div className="space-y-3">
          <h2 className="text-xl font-semibold">Comentários</h2>
          {!advogado && (
            <p className="text-sm text-muted-foreground">
              Comentários internos disponíveis para advogados.
            </p>
          )}
          {comentarios.map((item) => (
            <article key={item.id_comentario} className="rounded-lg border p-3">
              <p>{item.conteudo}</p>
              <p className="mt-2 text-xs text-muted-foreground">
                {item.autor ?? "Usuário"} · {dataLocal(item.criado_em)}
              </p>
            </article>
          ))}
          {advogado && (
            <form onSubmit={enviarComentario} className="grid gap-2">
              <Textarea
                required
                maxLength={5000}
                value={comentario}
                onChange={(evento) => setComentario(evento.target.value)}
                placeholder="Escreva um comentário"
              />
              <Button className="w-fit">Comentar</Button>
            </form>
          )}
        </div>
        <div className="space-y-3">
          <h2 className="text-xl font-semibold">Documentos</h2>
          {documentos.map((documento) => (
            <article
              key={documento.id_documento}
              className="flex flex-wrap justify-between gap-2 rounded-lg border p-3"
            >
              <div>
                <p className="font-medium">{documento.nome}</p>
                <p className="text-xs text-muted-foreground">
                  Enviado em {dataLocal(documento.data_upload)}
                  {documento.id_peticao ? ` · Petição ${documento.id_peticao}` : ""}
                </p>
              </div>
              <div className="flex gap-2">
                <Button size="sm" variant="outline" onClick={() => void baixarDocumento(documento)}>
                  Baixar
                </Button>
                {advogado && (
                  <Button
                    size="sm"
                    variant="destructive"
                    onClick={() =>
                      void acao(
                        () => api.documentos.excluir(documento.id_documento, csrfToken),
                        "Documento excluído.",
                      )
                    }
                  >
                    Excluir
                  </Button>
                )}
              </div>
            </article>
          ))}
          {advogado && (
            <form onSubmit={upload} className="grid gap-2">
              <Input name="arquivo" type="file" required className="min-w-0 flex-1 text-sm" />
              <Select
                value={peticaoAnexo || "documento-geral"}
                onValueChange={(value) =>
                  setPeticaoAnexo(value === "documento-geral" ? "" : value)
                }
              >
                <SelectTrigger aria-label="Petição do documento">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="documento-geral">Documento geral do processo</SelectItem>
                  {peticoes.map((peticao) => (
                    <SelectItem
                      key={peticao.id_peticao}
                      value={String(peticao.id_peticao)}
                    >
                      Anexar à petição {peticao.id_peticao} · {peticao.tipo}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <Button className="w-fit">Enviar documento</Button>
            </form>
          )}
        </div>
      </section>
      <section className="space-y-3">
        <h2 className="text-xl font-semibold">Prazos</h2>
        {prazos.map((prazo) => (
          <article
            key={prazo.id_prazo}
            className="flex flex-wrap justify-between gap-2 rounded-lg border p-3"
          >
            <div>
              <p className="font-medium">{prazo.descricao}</p>
              <p className="text-sm text-muted-foreground">
                Vence em {new Date(`${prazo.data_vencimento}T12:00:00`).toLocaleDateString("pt-BR")}
                {" · "}{prazo.status}{prazo.atrasado ? " · Atrasado" : ""}
              </p>
            </div>
            {advogado && prazo.status === "pendente" && (
              <div className="flex gap-2">
                <Button
                  size="sm"
                  onClick={() =>
                    void acao(
                      () => api.prazos.atualizar(prazo.id_prazo, { status: "concluido" }, csrfToken),
                      "Prazo concluído.",
                    )
                  }
                >
                  Concluir
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() =>
                    void acao(() => api.prazos.excluir(prazo.id_prazo, csrfToken), "Prazo removido.")
                  }
                >
                  Excluir
                </Button>
              </div>
            )}
          </article>
        ))}
        {advogado && !processo.arquivado && (
          <form onSubmit={criarPrazo} className="grid gap-3 rounded-lg border p-4 sm:grid-cols-3">
            <Input
              required
              placeholder="Descrição"
              value={prazoDesc}
              onChange={(evento) => setPrazoDesc(evento.target.value)}
            />
            <Input
              required
              type="date"
              value={prazoData}
              onChange={(evento) => setPrazoData(evento.target.value)}
            />
            <Select
              value={responsavel || "sem-responsavel"}
              onValueChange={(value) =>
                setResponsavel(value === "sem-responsavel" ? "" : value)
              }
            >
              <SelectTrigger aria-label="Responsável pelo prazo">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="sem-responsavel">Sem responsável</SelectItem>
                {responsaveis.map((responsavelItem) => (
                  <SelectItem
                    key={responsavelItem.id_usuario}
                    value={String(responsavelItem.id_usuario)}
                  >
                    {responsavelItem.nome} · OAB {responsavelItem.oab}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Button className="sm:col-span-3 sm:w-fit">Criar prazo</Button>
          </form>
        )}
      </section>
      <section className="space-y-3">
        <h2 className="text-xl font-semibold">Petições</h2>
        {peticoes.map((peticao) => (
          <article key={peticao.id_peticao} className="space-y-3 rounded-lg border p-4">
            <div className="flex flex-wrap justify-between gap-2">
              <div>
                <p className="font-medium">
                  {peticao.nome || peticao.tipo} · {peticao.status.replaceAll("_", " ")}
                </p>
                <p className="text-sm text-muted-foreground">
                  {peticao.tipo} · Versão {peticao.versao_atual} · {peticao.descricao ?? "Sem descrição"}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <Button size="sm" variant="outline" onClick={() => void exportar(peticao.id_peticao, "pdf")}>
                  PDF
                </Button>
                <Button size="sm" variant="outline" onClick={() => void exportar(peticao.id_peticao, "docx")}>
                  DOCX
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => setVersoesSolicitadas((atuais) =>
                    atuais.includes(peticao.id_peticao) ? atuais : [...atuais, peticao.id_peticao]
                  )}
                >
                  Versões
                </Button>
                {advogado && ["rascunho", "rejeitada"].includes(peticao.status) && (
                  <>
                    <Button asChild size="sm" variant="outline">
                      <Link href={`/editor-peticao?peticaoId=${peticao.id_peticao}`}>
                        Editar
                      </Link>
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => {
                        setPeticaoRenomeando(peticao.id_peticao);
                        setNovoNomePeticao(peticao.nome || peticao.tipo);
                      }}
                    >
                      Renomear
                    </Button>
                  </>
                )}
              </div>
            </div>
            {peticaoRenomeando === peticao.id_peticao && (
              <div className="flex flex-wrap items-end gap-2">
                <div className="grid gap-1">
                  <Label htmlFor={`nome-peticao-${peticao.id_peticao}`}>Nome da petição</Label>
                  <Input
                    id={`nome-peticao-${peticao.id_peticao}`}
                    required
                    minLength={2}
                    maxLength={150}
                    value={novoNomePeticao}
                    onChange={(evento) => setNovoNomePeticao(evento.target.value)}
                  />
                </div>
                <Button size="sm" onClick={() => void renomearPeticao(peticao.id_peticao)}>
                  Salvar nome
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => setPeticaoRenomeando(null)}
                >
                  Cancelar
                </Button>
              </div>
            )}

            {versoes[peticao.id_peticao]?.map((versao) => (
              <p key={versao.id_versao} className="text-sm text-muted-foreground">
                Versão {versao.numero_versao} · {dataLocal(versao.data_versao)}
              </p>
            ))}

            {advogado && transicoes[peticao.status]?.length > 0 && (
              <div className="flex flex-wrap gap-2">
                {transicoes[peticao.status].map((proximoStatus) => (
                  <Button
                    key={proximoStatus}
                    size="sm"
                    variant="secondary"
                    onClick={() =>
                      void acao(
                        () =>
                          api.peticoes.alterarStatus(peticao.id_peticao, {
                            status: proximoStatus as Exclude<Peticao["status"], "rascunho">,
                          }, csrfToken),
                        `Petição movida para ${proximoStatus.replaceAll("_", " ")}.`,
                      )
                    }
                  >
                    {proximoStatus.replaceAll("_", " ")}
                  </Button>
                ))}
              </div>
            )}
          </article>
        ))}

        {advogado && (
          <form onSubmit={criarPeticao} className="grid gap-3 rounded-lg border p-4">
            <h3 className="font-semibold">Criar petição</h3>
            <Select
              value={modelo || "sem-modelo"}
              onValueChange={(value) => setModelo(value === "sem-modelo" ? "" : value)}
            >
              <SelectTrigger aria-label="Modelo de petição">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="sem-modelo">Criar sem modelo</SelectItem>
                {modelos.map((item) => (
                  <SelectItem key={item.id_modelo} value={String(item.id_modelo)}>
                  {item.nome} · {item.tipo}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Input
              minLength={2}
              maxLength={150}
              placeholder="Nome da petição (opcional)"
              value={nomePeticao}
              onChange={(evento) => setNomePeticao(evento.target.value)}
            />
            {!modelo && (
              <Input
                required
                minLength={2}
                placeholder="Tipo da petição"
                value={tipoPeticao}
                onChange={(evento) => setTipoPeticao(evento.target.value)}
              />
            )}
            <Button className="w-fit">{modelo ? "Criar rascunho com modelo" : "Criar rascunho vazio"}</Button>
          </form>
        )}
      </section>
      <section className="grid gap-8 lg:grid-cols-2"><div className="space-y-3"><h2 className="text-xl font-semibold">Auditoria</h2>{auditoria.map(a=><article key={a.id} className="rounded-lg border p-3"><p className="font-medium">{a.operacao}</p><p className="text-sm">{a.descricao}</p><p className="text-xs text-muted-foreground">{dataLocal(a.ocorrido_em)} · {a.resultado}</p></article>)}</div><div className="space-y-3"><h2 className="text-xl font-semibold">Sincronizações</h2>{sincronizacoes.map(s=><article key={s.id_sincronizacao} className="rounded-lg border p-3"><p className="font-medium">{s.status} · {s.quantidade_atualizacoes} atualização(ões)</p><p className="text-sm">{s.descricao}</p><p className="text-xs text-muted-foreground">{dataLocal(s.data_hora)}</p></article>)}</div></section>
    </>}
  </section>
  <Dialog open={dialogCriarPeticao} onOpenChange={setDialogCriarPeticao}>
    <DialogContent>
      <DialogHeader>
        <DialogTitle>Criar petição com modelo?</DialogTitle>
        <DialogDescription>
          O modelo {modelos.find((item) => String(item.id_modelo) === modelo)?.nome ?? "selecionado"} será importado para uma nova petição.
        </DialogDescription>
      </DialogHeader>
      <DialogFooter>
        <Button type="button" variant="outline" onClick={() => setDialogCriarPeticao(false)}>
          Cancelar
        </Button>
        <Button type="button" onClick={() => void efetivarCriacaoPeticao()}>
          Confirmar e criar
        </Button>
      </DialogFooter>
    </DialogContent>
  </Dialog>
  </main>;
}
