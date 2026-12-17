# Banco de Dados NoSQL — APD4

**Projeto Integrador:** SINDCOMB — Sistema de Acompanhamento Processual.

**Objetivo:** avaliar, em escopo reduzido, como um banco NoSQL orientado a documentos pode representar processos e suas movimentacoes, sem substituir o PostgreSQL relacional.

**Modelo e SGBD escolhidos:** documentos, MongoDB 7 (opcao local via Docker; Atlas e opcional).

**Abordagem do enunciado:** 1 — mapeamento de estruturas relacionais existentes, usando as tabelas `processo` e `linha\_tempo` do esquema `backend/database/001\_postgresql\_schema.sql`.

**Estrutura criada:** banco `sindcomb\_apd4`, colecao `historico\_processos`, documentos com metadados de processo e array de movimentacoes, indice unico em `numero\_processo` e validacao MongoDB por `$jsonSchema`. Os numeros e IDs apresentados sao inventados exclusivamente para testes.

**Operacoes:** insercao (`insert\_one`), busca simples (`find\_one`), pesquisa por evento (`find`), atualizacao (`update\_one` com `$set` e `$push`) e exclusao (`delete\_one`). O script imprime resultados em cada etapa e verifica os efeitos das operacoes.

**Complementaridade:** a demonstracao segue a estrutura logica do dominio SINDCOMB, mas sua base e isolada da aplicacao; nenhuma migracao ou sincronizacao com PostgreSQL e realizada. A adocao em producao exige uma politica especifica de privacidade, controle de acesso e sincronizacao.

**Execucao, dados e scripts:** consulte [historico\_processual\_nosql/README.md](../historico_processual_nosql/README.md) e [historico\_processual\_nosql/modelagem.md](../historico_processual_nosql/modelagem.md).

## Verificacao e evidencias (13/12/2026)

A equipe executou o fluxo CRUD em uma instancia real de MongoDB 7 iniciada com Docker Compose. A saida registrada mostra:

* `CREATE`: insercao do documento ficticio `APD4-DEMO-001`;
* `READ` e `SEARCH`: consulta por numero e pesquisa por tipo de movimentacao;
* `UPDATE`: alteracao do status e inclusao de movimentacao no array;
* `DELETE`: exclusao do documento de demonstracao, com ausencia confirmada;
* mensagem final `CRUD APD4: SUCESSO` e encerramento do processo de demonstracao com codigo 0.

Os testes automatizados foram executados com Python `unittest` e `mongomock` (MongoDB simulado em memoria) e apresentaram **4 testes executados, 0 falhas, resultado `OK`**. Isso complementa, mas nao substitui, a demonstracao com MongoDB real.

Comandos utilizados, a partir da raiz do repositorio:

```powershell
docker compose -f historico\_processual\_nosql/docker-compose.yml up --build --abort-on-container-exit --exit-code-from demo
docker compose -f historico\_processual\_nosql/docker-compose.yml run --build --rm --no-deps demo python -m unittest -v test\_crud
```

Capturas de tela versionadas na branch:

* [Evidencia do CRUD no MongoDB real](../historico_processual_nosql/resultados_testes/crud_mongodb.png)
* [Evidencia dos quatro testes automatizados](../historico_processual_nosql/resultados_testes/testes_automatizados.png)

**Limites da validacao:** os resultados comprovam o CRUD demonstrativo e os testes unitarios isolados. Nao comprovam integracao automatica com o PostgreSQL, comportamento do frontend, uso em producao ou testes com dados judiciais reais.

**Artefatos versionados:** modelagem, arquivo de exemplo, script CRUD, testes, Dockerfile, Compose, requisitos, documentacao e capturas dos resultados. A documentacao preserva a base PostgreSQL como fonte principal do SINDCOMB.

\---

## Complemento da ADP4 — demonstração em MongoDB Shell (16/12/2026)

### 1\. Contextualização e objetivo

O SINDCOMB permite o acompanhamento de processos e o registro de seus andamentos.
A solução documental representa o histórico de cada processo em um único
documento, contendo seus metadados e uma lista de movimentações. Assim é possível
consultar um processo e seu histórico juntos, alterar seu status e registrar
novos andamentos, sem depender de um JOIN para recuperar os dados já incorporados.

A solução original em Python é preservada. Este complemento disponibiliza os
mesmos conceitos por comandos nativos de MongoDB, com exemplos de registro
manual, para uso didático e demonstração direta no mongosh.

### 2\. Modelo e abordagem selecionados

Foi mantida a abordagem 1 (mapeamento de estruturas existentes), com o modelo
orientado a documentos e o SGBD MongoDB. O PostgreSQL continua como base principal
do sistema; a coleção NoSQL é uma prova de conceito complementar e independente.

Fonte primária da modelagem: [001\_postgresql\_schema.sql](../backend/database/001_postgresql_schema.sql)
da árvore Git `5c986bc42bb7bb086f01408627e7d09fa6b0e5f1`, consultada em 16/12/2026.

No esquema relacional, `processo.id\_processo` é chave primária e
`linha\_tempo.id\_processo` é chave estrangeira obrigatória. Muitos eventos
podem pertencer ao mesmo processo (1:N). No MongoDB, cada processo é um documento
e os eventos são documentos aninhados no array `movimentacoes`.

```mermaid
erDiagram
    PROCESSO ||--o{ LINHA\_TEMPO : possui
    PROCESSO {
        bigint id\_processo PK
        varchar numero\_processo UK
        varchar status
        boolean arquivado
    }
    LINHA\_TEMPO {
        bigint id\_evento PK
        bigint id\_processo FK
        timestamptz data\_hora
        varchar tipo\_evento
        varchar origem
    }
```

Estrutura documental correspondente:

```text
sindcomb\_apd4
└── historico\_processos (coleção)
    ├── Documento de processo A
    │   ├── \_id, id\_processo\_relacional, numero\_processo
    │   ├── tipo, assunto, status, arquivado, data\_abertura
    │   └── movimentacoes (array)
    │       ├── Evento 1 { id\_evento\_relacional, data\_hora, descricao,
    │       │              tipo\_evento, origem }
    │       └── Evento 2 { ... }
    └── Documento de processo B
        └── movimentacoes (outro array de eventos)
```

### 3\. Mapeamento e estrutura

|Campo PostgreSQL|Campo MongoDB|Tipo BSON / observação|
|-|-|-|
|processo.id\_processo|id\_processo\_relacional|int; referência ilustrativa, opcional|
|processo.numero\_processo|numero\_processo|string; obrigatório, único|
|processo.tipo|tipo|string; opcional|
|processo.assunto|assunto|string; opcional|
|processo.status|status|string; obrigatório|
|processo.arquivado|arquivado|bool; opcional|
|processo.data\_abertura|data\_abertura|string ISO YYYY-MM-DD; opcional|
|linha\_tempo.id\_evento|movimentacoes\[].id\_evento\_relacional|int; referência ilustrativa, opcional|
|linha\_tempo.id\_processo|Contenção no documento do processo|relação 1:N por embedding|
|linha\_tempo.data\_hora|movimentacoes\[].data\_hora|string ISO 8601; obrigatório no evento|
|linha\_tempo.descricao|movimentacoes\[].descricao|string; obrigatório no evento|
|linha\_tempo.tipo\_evento|movimentacoes\[].tipo\_evento|string; obrigatório no evento|
|linha\_tempo.origem|movimentacoes\[].origem|enum manual/automatico; obrigatório no evento|
|—|\_id|string; identificador único MongoDB|
|—|movimentacoes|array de objetos; obrigatório|

O recorte não replica `processo.data\_encerramento` nem
`linha\_tempo.id\_usuario`, pois os exemplos se limitam à consulta do histórico.
Não copia senhas, CPF ou documentos judiciais. Os IDs SQL são BIGINT;
foi mantido BSON int (32 bits) para compatibilidade com o protótipo original e
seus valores pequenos. Em uma eventual importação real, seria necessário
adaptar ambos os validadores para suportar BSON long. As datas usam strings
por compatibilidade; para consultas temporais mais robustas, considerar BSON Date
e validações de formato. Os campos de referência não têm chave estrangeira
efetiva entre os bancos.

### 4\. Implementação e integridade

O arquivo `01\_modelagem.js` cria a coleção com `$jsonSchema` se ainda não
existir. Caso já exista, preserva sua configuração. O índice único
`numero\_processo\_unico`, equivalente à unicidade do número no PostgreSQL,
impede duplicação. O índice não único `idx\_tipo\_evento` sobre
`movimentacoes.tipo\_evento` é multikey por indexar elementos de um array
e favorece pesquisas por tipo de evento.

O validador exige os campos principais, verifica tipos e limita a origem
de uma movimentação a `manual` ou `automatico`, em conformidade com a
restrição CHECK do esquema SQL. Ele não valida a existência dos IDs no PostgreSQL,
nem aplica a restrição relacional ON DELETE RESTRICT do relacionamento.
A remoção de um documento implica somente a remoção de seu array incorporado
no MongoDB; não afeta o processo nem seus eventos na base relacional.

### 5\. Operações funcionais

|Operação|Comando MongoDB|Exemplo no contexto|
|-|-|-|
|Inserção|insertOne|cadastrar processo fictício com movimentações|
|Consulta|findOne|recuperar processo por número e sua linha do tempo|
|Pesquisa|find, notação de ponto|identificar processo com despacho|
|Agregação|aggregate, $match, $group|contar exemplos por status|
|Atualização|updateOne, $set e $push|alterar status e incorporar andamento manual na mesma operação|
|Exclusão|deleteOne|remover exclusivamente o documento fictício de demonstração|

A atualização de status e a inclusão de uma movimentação são feitas em
uma operação atômica sobre um único documento. Todas as operações são
demonstradas por scripts em
[historico\_processual\_nosql/mongosh](../historico_processual_nosql/mongosh/README.md).
A utilização de exemplos fictícios permite demonstrar o CRUD sem modificar
o PostgreSQL, sem exportar dados jurídicos e sem autenticar na aplicação.

### 6\. Evidências de execução

Os scripts complementares foram executados em uma instância local real
MongoDB 7.0.29, usando mongosh 2.6.0, em 16/12/2026.
A evidência registra a versão, o ping, a criação da coleção, os índices e
a saída dos comandos. Na primeira execução em uma base vazia, são
inseridos três documentos; o processo de demonstração tem inicialmente
duas movimentações. Após a atualização, possui três e o status
`em\_acompanhamento`. Após exclusão, a busca retorna `null` e os demais
dois exemplos continuam disponíveis.

O roteiro de testes automatizados no servidor real verifica: inserção,
consulta, pesquisa de campo aninhado, atualização, rejeição de número
duplicado (erro 11000), rejeição de origem inválida (erro 121), exclusão
e preservação de outro documento. Os registros temporários são removidos.
A implementação Python original também foi revalidada contra MongoDB real
e seus testes unitários com mongomock foram executados separadamente.

* [Evidência do CRUD e testes em MongoDB real](../historico_processual_nosql/mongosh/evidencias/01_mongosh_crud_real.txt)
* [Evidência da revalidação Python](../historico_processual_nosql/mongosh/evidencias/02_python_original.txt)
* [Evidência de reexecução no mongosh](../historico_processual_nosql/mongosh/evidencias/03_reexecucao.txt)

### 7\. Complementaridade e limitações

A opção de incorporar eventos é apropriada para a leitura conjunta do
processo e seu histórico. Em produção, arrays com crescimento ilimitado
podem tornar o documento grande e atingir o limite de 16 MiB do BSON;
seria adequado avaliar outra coleção de eventos ou armazenamento em lotes.
Não há sincronização/dual-write nem migração automática, e não se
afirma ganho de desempenho medido. Uma eventual integração exigiria
controle de acesso, regras de atualização, tratamento de inconsistências,
privacidade e estratégia de sincronização a partir do PostgreSQL.

Não houve acesso a um cluster Atlas da equipe. Os testes foram locais em
servidor real. O README complementar orienta como provisionar e demonstrar
o mesmo módulo no Atlas e como versionar os arquivos em uma branch do
GitHub. A publicação depende de permissão de escrita no repositório.

### 8\. Atendimento aos requisitos da atividade

|Requisito|Artefato ou evidência|
|-|-|
|(i) Modelagem e implementação|Mapeamento, diagrama e 01\_modelagem.js|
|(ii) CRUD demonstrado|02\_insercao.js a 05\_exclusao.js e registros de execução|
|(iii) Documentação técnica|Esta seção, complementando o documento original|
|(iv) Evidências e versionamento|06\_testes.js, logs reais e README com comandos Git; arquivos prontos para commit/push|











\## Validação no MongoDB Atlas



Em 17/12/2026, a solução NoSQL foi implementada e

validada no MongoDB Atlas.



Todas as operações CRUD foram executadas com sucesso,

assim como as oito verificações automatizadas de

funcionamento e integridade.



As capturas de tela estão disponíveis na pasta

historico\_processual\_nosql/mongosh/evidencias/atlas.

