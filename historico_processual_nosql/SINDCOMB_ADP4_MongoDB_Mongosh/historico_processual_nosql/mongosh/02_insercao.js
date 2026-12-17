// CREATE — inserir processos fictícios e suas movimentações.
// Os IDs são diferentes dos usados na demonstração Python existente.
{
  const processos = db.getSiblingDB("sindcomb_apd4").historico_processos;
  const documentos = [
    {
      _id: "APD4-MONGOSH-DEMO-001",
      id_processo_relacional: NumberInt(901),
      numero_processo: "APD4-MONGOSH-FICTICIO-001",
      tipo: "trabalhista",
      assunto: "Acompanhamento de processo trabalhista fictício",
      status: "ativo",
      arquivado: false,
      data_abertura: "2026-12-01",
      movimentacoes: [
        {
          id_evento_relacional: NumberInt(1901),
          data_hora: "2026-12-01T12:00:00Z",
          descricao: "Cadastro manual do processo",
          tipo_evento: "cadastro",
          origem: "manual"
        },
        {
          id_evento_relacional: NumberInt(1902),
          data_hora: "2026-12-03T14:00:00Z",
          descricao: "Registro manual de despacho fictício",
          tipo_evento: "despacho",
          origem: "manual"
        }
      ]
    },
    {
      _id: "APD4-MONGOSH-BASE-002",
      id_processo_relacional: NumberInt(902),
      numero_processo: "APD4-MONGOSH-FICTICIO-002",
      tipo: "civel",
      assunto: "Acompanhamento de processo cível fictício",
      status: "ativo",
      arquivado: false,
      data_abertura: "2026-12-02",
      movimentacoes: [
        {
          id_evento_relacional: NumberInt(1903),
          data_hora: "2026-12-02T10:00:00Z",
          descricao: "Cadastro manual do processo",
          tipo_evento: "cadastro",
          origem: "manual"
        }
      ]
    },
    {
      _id: "APD4-MONGOSH-BASE-003",
      id_processo_relacional: NumberInt(903),
      numero_processo: "APD4-MONGOSH-FICTICIO-003",
      tipo: "trabalhista",
      assunto: "Processo fictício arquivado",
      status: "encerrado",
      arquivado: true,
      data_abertura: "2026-12-01",
      movimentacoes: [
        {
          id_evento_relacional: NumberInt(1904),
          data_hora: "2026-12-04T11:00:00Z",
          descricao: "Encerramento registrado manualmente",
          tipo_evento: "encerramento",
          origem: "manual"
        }
      ]
    }
  ];

  // Mantém os exemplos existentes; não sobrescreve registros.
  for (const documento of documentos) {
    const existente = processos.findOne({
      $or: [{ _id: documento._id }, { numero_processo: documento.numero_processo }]
    });
    if (existente) {
      if (existente._id !== documento._id ||
          existente.numero_processo !== documento.numero_processo) {
        throw new Error("Conflito de identificadores: " + documento._id);
      }
      print("Já existe (preservado): " + documento._id);
    } else {
      print("CREATE:");
      printjson(processos.insertOne(documento));
    }
  }
  print("Total de exemplos desta demonstração:");
  print(processos.countDocuments({
    _id: { $in: documentos.map(documento => documento._id) }
  }));
}
