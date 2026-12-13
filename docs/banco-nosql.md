# Banco de Dados NoSQL — APD4

**Projeto Integrador:** SINDCOMB — Sistema de Acompanhamento Processual.

**Objetivo:** avaliar, em escopo reduzido, como um banco NoSQL orientado a documentos pode representar processos e suas movimentacoes, sem substituir o PostgreSQL relacional.

**Modelo e SGBD escolhidos:** documentos, MongoDB 7 (opcao local via Docker; Atlas e opcional).

**Abordagem do enunciado:** 1 — mapeamento de estruturas relacionais existentes, usando as tabelas `processo` e `linha_tempo` do esquema `backend/database/001_postgresql_schema.sql`.

**Estrutura criada:** banco `sindcomb_apd4`, colecao `historico_processos`, documentos com metadados de processo e array de movimentacoes, indice unico em `numero_processo` e validacao MongoDB por `$jsonSchema`. Os numeros e IDs apresentados sao inventados exclusivamente para testes.

**Operacoes:** insercao (`insert_one`), busca simples (`find_one`), pesquisa por evento (`find`), atualizacao (`update_one` com `$set` e `$push`) e exclusao (`delete_one`). O script imprime resultados em cada etapa e verifica os efeitos das operacoes.

**Complementaridade:** a demonstracao segue a estrutura logica do dominio SINDCOMB, mas sua base e isolada da aplicacao; nenhuma migracao ou sincronizacao com PostgreSQL e realizada. A adocao em producao exige uma politica especifica de privacidade, controle de acesso e sincronizacao.

**Execucao, dados e scripts:** consulte [historico_processual_nosql/README.md](../historico_processual_nosql/README.md) e [historico_processual_nosql/modelagem.md](../historico_processual_nosql/modelagem.md).

## Verificacao e evidencias (13/12/2026)

A equipe executou o fluxo CRUD em uma instancia real de MongoDB 7 iniciada com Docker Compose. A saida registrada mostra:
- `CREATE`: insercao do documento ficticio `APD4-DEMO-001`;
- `READ` e `SEARCH`: consulta por numero e pesquisa por tipo de movimentacao;
- `UPDATE`: alteracao do status e inclusao de movimentacao no array;
- `DELETE`: exclusao do documento de demonstracao, com ausencia confirmada;
- mensagem final `CRUD APD4: SUCESSO` e encerramento do processo de demonstracao com codigo 0.

Os testes automatizados foram executados com Python `unittest` e `mongomock` (MongoDB simulado em memoria) e apresentaram **4 testes executados, 0 falhas, resultado `OK`**. Isso complementa, mas nao substitui, a demonstracao com MongoDB real.

Comandos utilizados, a partir da raiz do repositorio:

```powershell
docker compose -f historico_processual_nosql/docker-compose.yml up --build --abort-on-container-exit --exit-code-from demo
docker compose -f historico_processual_nosql/docker-compose.yml run --build --rm --no-deps demo python -m unittest -v test_crud
```

Capturas de tela versionadas na branch:
- [Evidencia do CRUD no MongoDB real](../historico_processual_nosql/resultados_testes/crud_mongodb.png)
- [Evidencia dos quatro testes automatizados](../historico_processual_nosql/resultados_testes/testes_automatizados.png)

**Limites da validacao:** os resultados comprovam o CRUD demonstrativo e os testes unitarios isolados. Nao comprovam integracao automatica com o PostgreSQL, comportamento do frontend, uso em producao ou testes com dados judiciais reais.

**Artefatos versionados:** modelagem, arquivo de exemplo, script CRUD, testes, Dockerfile, Compose, requisitos, documentacao e capturas dos resultados. A documentacao preserva a base PostgreSQL como fonte principal do SINDCOMB.
