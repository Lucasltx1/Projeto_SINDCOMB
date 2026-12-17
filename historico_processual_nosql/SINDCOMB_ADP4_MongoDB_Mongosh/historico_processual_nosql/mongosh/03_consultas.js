// READ — consultas de processos e dados aninhados.
{
  const processos = db.getSiblingDB("sindcomb_apd4").historico_processos;

  print("1. Buscar um processo pelo número (inclui sua linha do tempo):");
  printjson(processos.findOne({
    numero_processo: "APD4-MONGOSH-FICTICIO-001"
  }));

  print("2. Listar exemplos não arquivados, exibindo apenas alguns campos:");
  printjson(processos.find({
    _id: { $in: ["APD4-MONGOSH-DEMO-001", "APD4-MONGOSH-BASE-002",
                 "APD4-MONGOSH-BASE-003"] },
    arquivado: false
  }, {
    _id: 0, numero_processo: 1, tipo: 1, status: 1
  }).sort({ numero_processo: 1 }).toArray());

  print("3. Buscar processos que possuam uma movimentação de despacho:");
  printjson(processos.find({
    _id: { $in: ["APD4-MONGOSH-DEMO-001", "APD4-MONGOSH-BASE-002",
                 "APD4-MONGOSH-BASE-003"] },
    "movimentacoes.tipo_evento": "despacho"
  }, {
    _id: 0, numero_processo: 1, movimentacoes: 1
  }).toArray());

  print("4. Contar exemplos por status (agregação):");
  printjson(processos.aggregate([
    { $match: { _id: { $in: ["APD4-MONGOSH-DEMO-001",
      "APD4-MONGOSH-BASE-002", "APD4-MONGOSH-BASE-003"] } } },
    { $group: { _id: "$status", quantidade: { $sum: 1 } } },
    { $sort: { _id: 1 } }
  ]).toArray());
}
