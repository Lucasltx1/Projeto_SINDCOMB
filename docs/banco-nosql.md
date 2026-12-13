# Banco de Dados NoSQL — APD4

**Projeto Integrador:** SINDCOMB — Sistema de Acompanhamento Processual.

**Objetivo:** avaliar, em escopo reduzido, como um banco NoSQL orientado a documentos pode representar processos e suas movimentacoes, sem substituir o PostgreSQL relacional.

**Modelo e SGBD escolhidos:** documentos, MongoDB 7 (opcao local via Docker; Atlas e opcional).

**Abordagem do enunciado:** 1 — mapeamento de estruturas relacionais existentes, usando as tabelas `processo` e `linha_tempo` do esquema `backend/database/001_postgresql_schema.sql`.

**Estrutura criada:** banco `sindcomb_apd4`, colecao `historico_processos`, documentos com metadados de processo e array de movimentacoes, indice unico em `numero_processo` e validacao MongoDB por `$jsonSchema`. Os numeros e IDs apresentados sao inventados exclusivamente para testes.

**Operacoes:** insercao (`insert_one`), busca simples (`find_one`), pesquisa por evento (`find`), atualizacao (`update_one` com `$set` e `$push`) e exclusao (`delete_one`). O script imprime resultados em cada etapa e verifica os efeitos das operacoes.

**Complementaridade:** a demonstracao segue a estrutura logica do dominio SINDCOMB, mas sua base e isolada da aplicacao; nenhuma migracao ou sincronizacao com PostgreSQL e realizada. A adocao em producao exige uma politica especifica de privacidade, controle de acesso e sincronizacao.

**Execucao, dados e scripts:** consulte [historico_processual_nosql/README.md](../historico_processual_nosql/README.md) e [historico_processual_nosql/modelagem.md](../historico_processual_nosql/modelagem.md).

**Verificacao e evidencias:** execute `docker compose -f historico_processual_nosql/docker-compose.yml up --build --abort-on-container-exit --exit-code-from demo` e o teste `docker compose -f historico_processual_nosql/docker-compose.yml run --build --rm --no-deps demo python -m unittest -v test_crud`. Os comandos estao documentados, **mas sua execucao real e as capturas de tela ainda estao pendentes de validacao pela equipe**. As capturas devem registrar a saida com CRUD e testes aprovados e ser adicionadas ao GitHub para a entrega.

**Artefatos versionados:** modelagem, arquivo de exemplo, script CRUD, testes, Dockerfile, Compose, requisitos e documentacao. A documentacao preserva a base PostgreSQL como fonte principal do SINDCOMB.
