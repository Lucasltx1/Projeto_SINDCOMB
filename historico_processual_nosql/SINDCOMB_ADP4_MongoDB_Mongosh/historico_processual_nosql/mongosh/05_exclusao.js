// DELETE — excluir somente o processo fictício criado na etapa 02.
// Não exclui processos reais; os dois documentos-base permanecem.
{
  const processos = db.getSiblingDB("sindcomb_apd4").historico_processos;
  const filtro = {
    _id: "APD4-MONGOSH-DEMO-001",
    numero_processo: "APD4-MONGOSH-FICTICIO-001"
  };
  print("DELETE:");
  printjson(processos.deleteOne(filtro));
  print("Busca após exclusão (esperado: null):");
  printjson(processos.findOne(filtro));
  print("Documentos-base preservados:");
  printjson(processos.find({
    _id: { $in: ["APD4-MONGOSH-BASE-002", "APD4-MONGOSH-BASE-003"] }
  }, { _id: 1, numero_processo: 1, status: 1 }).toArray());
}
