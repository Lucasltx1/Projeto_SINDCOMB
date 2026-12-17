// ADP4 — configuração inicial (MongoDB Shell / mongosh).
// Banco exclusivo de demonstração; não conecta nem modifica o PostgreSQL.
{
  const banco = db.getSiblingDB("sindcomb_apd4");
  const nome = "historico_processos";

  const validador = {
    $jsonSchema: {
      bsonType: "object",
      required: ["_id", "numero_processo", "status", "movimentacoes"],
      properties: {
        _id: { bsonType: "string" },
        id_processo_relacional: { bsonType: "int" },
        numero_processo: { bsonType: "string" },
        tipo: { bsonType: "string" },
        assunto: { bsonType: "string" },
        status: { bsonType: "string" },
        arquivado: { bsonType: "bool" },
        data_abertura: { bsonType: "string" },
        movimentacoes: {
          bsonType: "array",
          items: {
            bsonType: "object",
            required: ["data_hora", "descricao", "tipo_evento", "origem"],
            properties: {
              id_evento_relacional: { bsonType: "int" },
              data_hora: { bsonType: "string" },
              descricao: { bsonType: "string" },
              tipo_evento: { bsonType: "string" },
              origem: { enum: ["manual", "automatico"] }
            }
          }
        }
      }
    }
  };

  if (banco.getCollectionInfos({ name: nome }).length === 0) {
    printjson(banco.createCollection(nome, {
      validator: validador,
      validationLevel: "strict",
      validationAction: "error"
    }));
  } else {
    print("Coleção já existe: preservada sem alteração do validador.");
  }

  const processos = banco.getCollection(nome);
  print(processos.createIndex({ numero_processo: 1 }, {
    unique: true,
    name: "numero_processo_unico"
  }));
  print(processos.createIndex({ "movimentacoes.tipo_evento": 1 }, {
    name: "idx_tipo_evento"
  }));
  print("Banco: " + banco.getName() + " | Coleção: " + nome);
  printjson(processos.getIndexes());
  printjson(banco.getCollectionInfos({ name: nome })[0].options);
}
