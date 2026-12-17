// Validação automatizada no servidor MongoDB real.
// Usa documentos temporários exclusivos; não toca nos exemplos das etapas 02–05.
// Execute após 01_modelagem.js. Qualquer falha encerra com erro.
{
  const banco = db.getSiblingDB("sindcomb_apd4");
  const processos = banco.historico_processos;
  const sufixo = new ObjectId().toHexString();
  const id = "APD4-TESTE-" + sufixo;
  const outroId = id + "-CONTROLE";
  const idsTemporarios = [id, outroId, id + "-DUPLICADO", id + "-INVALIDO"];
  const evento = {
    data_hora: "2026-12-01T12:00:00Z",
    descricao: "Evento de teste",
    tipo_evento: "despacho",
    origem: "manual"
  };
  const documento = {
    _id: id,
    numero_processo: id,
    status: "ativo",
    movimentacoes: [evento]
  };

  print("MongoDB " + banco.version() + " | testes com dados temporários fictícios");
  try {
    assert(processos.insertOne(documento).acknowledged, "CREATE falhou");
    print("PASS 1 — CREATE: inserção confirmada");

    const controle = { ...documento, _id: outroId, numero_processo: outroId };
    processos.insertOne(controle);
    assert(processos.findOne({ _id: id }).numero_processo === id, "READ falhou");
    print("PASS 2 — READ: consulta por identificador");
    assert(processos.find({
      _id: id, "movimentacoes.tipo_evento": "despacho"
    }).hasNext(), "SEARCH falhou");
    print("PASS 3 — SEARCH: consulta por campo do documento aninhado");

    const atualizado = processos.updateOne({ _id: id }, {
      $set: { status: "em_acompanhamento" },
      $push: { movimentacoes: { ...evento, tipo_evento: "atualizacao" } }
    });
    const atual = processos.findOne({ _id: id });
    assert(atualizado.modifiedCount === 1 && atual.status === "em_acompanhamento" &&
      atual.movimentacoes.length === 2, "UPDATE falhou");
    print("PASS 4 — UPDATE: status alterado e evento incluído");

    let erroDuplicado = false;
    try {
      processos.insertOne({ ...documento, _id: id + "-DUPLICADO" });
    } catch (erro) {
      if (erro.code !== 11000) throw erro;
      erroDuplicado = true;
    }
    assert(erroDuplicado, "INTEGRIDADE falhou");
    print("PASS 5 — INTEGRIDADE: número duplicado rejeitado (11000)");

    let erroValidacao = false;
    try {
      processos.insertOne({
        ...documento, _id: id + "-INVALIDO", numero_processo: id + "-INVALIDO",
        movimentacoes: [{ ...evento, origem: "invalida" }]
      });
    } catch (erro) {
      if (erro.code !== 121) throw erro;
      erroValidacao = true;
    }
    assert(erroValidacao, "VALIDAÇÃO falhou");
    print("PASS 6 — VALIDAÇÃO: origem inválida rejeitada (121)");

    assert(processos.deleteOne({ _id: id }).deletedCount === 1 &&
      processos.findOne({ _id: id }) === null, "DELETE falhou");
    print("PASS 7 — DELETE: exclusão e ausência verificadas");
    assert(processos.findOne({ _id: outroId }).status === "ativo" &&
      processos.findOne({ _id: outroId }).movimentacoes.length === 1, "ISOLAMENTO falhou");
    print("PASS 8 — ISOLAMENTO: documento de controle inalterado");
  } finally {
    processos.deleteMany({ _id: { $in: idsTemporarios } });
  }

  assert(processos.countDocuments({ _id: { $in: idsTemporarios } }) === 0, "Limpeza falhou");
  print("RESULTADO: 8 verificações aprovadas; dados temporários removidos.");
}
