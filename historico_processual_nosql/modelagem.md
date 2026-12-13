# APD4 — Modelagem NoSQL orientada a documentos

## Contexto e escolha
Projeto Integrador: **SINDCOMB — Sistema de Acompanhamento Processual**.
Abordagem 1: mapear as tabelas relacionais `processo` (1) e `linha_tempo` (N), existentes no esquema `backend/database/001_postgresql_schema.sql`, para uma colecao de documentos MongoDB. O PostgreSQL continua sendo o banco principal da aplicacao. Esta APD e uma prova de conceito independente, sem migracao nem sincronizacao automatica.

## Mapeamento de campos

| PostgreSQL | MongoDB | Observacao |
| --- | --- | --- |
| processo.id_processo | id_processo_relacional | Referencia ilustrativa, sem FK no MongoDB |
| processo.numero_processo | numero_processo | Indice unico |
| processo.tipo | tipo | String |
| processo.assunto | assunto | String |
| processo.status | status | Atualizado por CRUD |
| processo.arquivado | arquivado | Booleano |
| processo.data_abertura | data_abertura | String ISO `YYYY-MM-DD` nesta demonstracao |
| linha_tempo.id_evento | movimentacoes[].id_evento_relacional | Opcional |
| linha_tempo.data_hora | movimentacoes[].data_hora | String ISO 8601 nesta demonstracao |
| linha_tempo.descricao | movimentacoes[].descricao | String |
| linha_tempo.tipo_evento | movimentacoes[].tipo_evento | String |
| linha_tempo.origem | movimentacoes[].origem | `manual` ou `automatico` |

Relacao **1:N**: um processo possui muitas movimentacoes, agora incorporadas no array `movimentacoes`. Documentos aninhados favorecem consultas que exibem o processo e sua linha do tempo juntos. Em contrapartida, o crescimento irrestrito do array pode exigir outra colecao em producao. Esta demonstração usa apenas poucos eventos ficticios.

## Estrutura e restricoes
- Banco isolado: `sindcomb_apd4`; colecao `historico_processos`.
- `_id` como identificador unico do documento.
- `numero_processo` possui indice unico.
- MongoDB recebe validador `$jsonSchema` na criacao da colecao, exigindo dados principais e formato das movimentacoes.
- `data_abertura` e `data_hora` sao strings ISO para manter os exemplos em JSON puro; em producao pode-se usar o tipo BSON Date.
- Nao replica permissoes, senhas, CPF, documentos reais nem dados juridicos sigilosos.
- Os IDs e numeros de processo em `dados_exemplo.json` sao **ficticios**, nao sao numeros CNJ reais e nao representam registros efetivamente importados do PostgreSQL.

## CRUD demonstrado
1. **Create**: `insert_one` insere documento de processo com movimentacoes.
2. **Read/Search**: `find_one` busca pelo numero e `find` filtra por tipo de movimentacao.
3. **Update**: `update_one` altera status com `$set` e inclui evento com `$push`.
4. **Delete**: `delete_one` remove apenas o documento de demonstracao e confirma que ele nao existe mais.

## Integracao e limites
A integracao aqui e **conceitual/complementar**, pois reusa o modelo de dados do Projeto Integrador; nao ha dual-write nem migracao, o que e permitido pelo enunciado. Uma integracao em producao precisaria de sincronizacao, controles de acesso, governanca e privacidade. Nao conecte a demonstração a bancos reais sem revisar os controles.

Consulte `README.md` para execucao e `../docs/banco-nosql.md` para a secao de documentacao tecnica da APD4.
