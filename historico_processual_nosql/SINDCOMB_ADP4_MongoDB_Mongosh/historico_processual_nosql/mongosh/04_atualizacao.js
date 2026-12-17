// UPDATE — alterar status e registrar nova movimentação manual.
// Filtro restrito ao documento de demonstração. Evita duplicar o evento.
{
  const processos = db.getSiblingDB("sindcomb_apd4").historico_processos;
  const filtro = {
    _id: "APD4-MONGOSH-DEMO-001",
    numero_processo: "APD4-MONGOSH-FICTICIO-001"
  };

  const resultado = processos.updateOne({
    ...filtro,
    "movimentacoes.id_evento_relacional": { $ne: NumberInt(1905) }
  }, {
    $set: { status: "em_acompanhamento" },
    $push: {
      movimentacoes: {
        id_evento_relacional: NumberInt(1905),
        data_hora: "2026-12-05T15:00:00Z",
        descricao: "Novo andamento registrado manualmente",
        tipo_evento: "atualizacao",
        origem: "manual"
      }
    }
  });
  print("UPDATE:");
  printjson(resultado);
  print("Estado após alteração:");
  const atualizado = processos.findOne(filtro);
  if (!atualizado) throw new Error("Execute 02_insercao.js primeiro.");
  printjson(atualizado);
}
