# ADP4 – Demonstração NoSQL diretamente no MongoDB Shell

Este complemento utiliza a **mesma modelagem de histórico processual** já presente
no SINDCOMB. Não substitui o código Python, o Docker Compose original ou o
PostgreSQL. Os arquivos JavaScript são comandos nativos do MongoDB, úteis para
explicar o CRUD sem a camada de Python.

- SGBD: MongoDB 7 (testado localmente com MongoDB 7.0.29 e mongosh 2.6.0).
- Modelo: orientado a documentos, abordagem 1 do enunciado.
- Banco: `sindcomb_apd4`.
- Coleção: `historico_processos`.
- Origem relacional: `public.processo` e `public.linha_tempo`.
- Dados: exclusivamente fictícios, sem acesso à base de produção.

## 1. Preparação no MongoDB Atlas

1. Crie ou utilize um projeto **separado para a atividade acadêmica** no Atlas.
2. Crie um cluster gratuito, caso disponível, e um usuário de banco com
   acesso de leitura e escrita ao banco `sindcomb_apd4`.
3. Na configuração de rede, autorize somente o IP de onde será feita a
   demonstração. Não é necessário liberar acesso irrestrito à internet.
4. Instale o MongoDB Shell (mongosh) pelo [site oficial](https://www.mongodb.com/try/download/shell).
5. No Atlas, abra a opção de conexão do cluster, escolha Shell e copie o
   comando de conexão. No terminal, execute-o; informe a senha quando
   solicitado. Não salve a senha ou URI com credenciais em scripts/GitHub.

Exemplo ilustrativo de conexão (substituir pelos dados mostrados no Atlas):

```powershell
mongosh "mongodb+srv://SEU-CLUSTER.mongodb.net/" --username SEU_USUARIO
```

Se já houver um MongoDB local em execução, também pode usar:

```powershell
mongosh "mongodb://localhost:27017"
```

O MongoDB Atlas não foi provisionado nesta entrega: crie o cluster e execute
os scripts na sua conta. O teste local real comprova os comandos no MongoDB,
não a conexão com o seu Atlas.

## 2. Executar a demonstração

Abra o terminal na raiz do repositório Projeto_SINDCOMB e inicie o mongosh
conforme acima. **Dentro do shell conectado ao MongoDB**, execute cada linha
separadamente e observe a saída antes de prosseguir:

```javascript
load("historico_processual_nosql/mongosh/01_modelagem.js")
load("historico_processual_nosql/mongosh/02_insercao.js")
load("historico_processual_nosql/mongosh/03_consultas.js")
load("historico_processual_nosql/mongosh/04_atualizacao.js")
load("historico_processual_nosql/mongosh/05_exclusao.js")
load("historico_processual_nosql/mongosh/06_testes.js")
```

Cada arquivo começa selecionando o banco correto. Não precisa criar tabelas
por SQL. Para executar um arquivo isoladamente pelo PowerShell, fora do
mongosh, com um servidor local:

```powershell
mongosh "mongodb://localhost:27017" --file historico_processual_nosql/mongosh/01_modelagem.js
```

### Resultados esperados em uma primeira execução

| Arquivo | Função | Resultado |
| --- | --- | --- |
| 01_modelagem.js | Configuração | Coleção com validador e índices |
| 02_insercao.js | Create | 3 documentos de exemplo |
| 03_consultas.js | Read/Search | Processo e suas movimentações; 2 não arquivados; 1 com despacho; 2 ativos e 1 encerrado |
| 04_atualizacao.js | Update | 1 documento alterado; status em_acompanhamento; 3 movimentações |
| 05_exclusao.js | Delete | 1 documento excluído; consulta retorna null; 2 exemplos-base permanecem |
| 06_testes.js | Testes | 8 verificações aprovadas; documentos temporários removidos |

Na reexecução, a etapa 02 mantém os exemplos-base que já existem e insere
novamente o documento de demonstração se ele estiver ausente. A etapa 04
não duplica o evento se executada duas vezes. A etapa 05 exclui somente a
chave de demonstração específica; se já tiver sido removida, deletedCount
será 0. A etapa 06 pode ser repetida com identificadores temporários distintos.

### Acompanhar visualmente

No Atlas, abra Data Explorer, selecione `sindcomb_apd4` e
`historico_processos`. Atualize a página depois de cada operação:
- Antes da etapa 05, expanda o array `movimentacoes` do processo de demonstração.
- Compare os estados antes e depois da atualização.
- Após a exclusão, verifique que os dois documentos-base permanecem.

**Importante:** não use um banco de produção, nem importe dados judiciais reais.
Não execute comandos de remoção global, como dropDatabase(), para repetir a
demonstração. A exclusão dos exemplos não apaga registros no PostgreSQL.

## 3. Evidências e testes

Arquivos de saída gerados por execução real:
- [01_mongosh_crud_real.txt](evidencias/01_mongosh_crud_real.txt): configuração,
  três inserções, consultas, atualização, exclusão e oito verificações no MongoDB.
- [02_python_original.txt](evidencias/02_python_original.txt): revalidação do
  CRUD Python original no MongoDB e quatro testes unitários com mongomock.
- [03_reexecucao.txt](evidencias/03_reexecucao.txt): reexecução na mesma sessão,
  com preservação dos exemplos e prevenção de duplicação do evento.

Capturas de tela adicionais podem ser feitas durante a apresentação do Atlas.
Não foram produzidas capturas do Atlas porque nenhum cluster da equipe foi
acessado. As evidências de texto acima são registros de execução local real.

## 4. Versionar no GitHub

O ZIP contém apenas o complemento e a seção de documentação técnica atualizada.
Extraia o conteúdo mantendo os caminhos relativos na raiz de um clone
atualizado do repositório. Revise o diff de documentação para não sobrescrever
alterações feitas pela equipe depois da versão usada como fonte.

Em uma cópia de trabalho limpa, crie uma branch antes de copiar os arquivos:

```powershell
git switch main
git pull --ff-only
git switch -c adp4-mongodb-mongosh
```

Após copiar os arquivos, execute:

```powershell
git status
git diff -- docs/banco-nosql.md
git add historico_processual_nosql/mongosh docs/banco-nosql.md
git diff --cached --stat
git commit -m "Complementa ADP4 com CRUD no mongosh e evidências reais"
git push -u origin adp4-mongodb-mongosh
```

Abra um Pull Request para revisão e eventual incorporação à main.
A publicação depende de acesso de escrita ao repositório; não há commit nem
push remoto realizado nesta entrega.

## 5. Referências

- Modelagem original: [../modelagem.md](../modelagem.md)
- Implementação Python original: [../crud_mongodb.py](../crud_mongodb.py)
- Documentação técnica ampliada: [../../docs/banco-nosql.md](../../docs/banco-nosql.md)
- Documentação MongoDB: https://www.mongodb.com/docs/manual/crud/
- Validação: https://www.mongodb.com/docs/manual/core/schema-validation/
- Embedding: https://www.mongodb.com/docs/manual/data-modeling/embedding/
