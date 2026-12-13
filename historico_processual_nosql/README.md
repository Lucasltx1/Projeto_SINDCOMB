# APD4 — Banco de dados NoSQL (MongoDB)

Atividade academica isolada do SINDCOMB. **Nao modifica a main, o PostgreSQL nem as tabelas existentes.** Os exemplos sao ficticios. A abordagem escolhida e orientada a documentos, mapeando `processo` (1) e `linha_tempo` (N) para um documento com array de movimentacoes.

## Requisitos
Docker Desktop com Docker Compose. Alternativamente, Python 3.11+ e uma instancia MongoDB ou MongoDB Atlas.

## Executar CRUD completo no Docker

Na raiz do repositorio, com Docker Desktop ligado:

```powershell
docker compose -f historico_processual_nosql/docker-compose.yml up --build --abort-on-container-exit --exit-code-from demo
```

A saida deve conter `CREATE`, `READ`, `SEARCH`, `UPDATE`, `DELETE` e `CRUD APD4: SUCESSO`. A demonstracao opera **somente** no banco `sindcomb_apd4` e remove o documento de teste que ela mesma acabou de inserir. Caso o documento ja exista, ela aborta sem sobrescreve-lo. O MongoDB fica acessivel apenas na rede interna do Compose.

Para executar os testes unitarios em memoria, sem necessidade de instalar Python no Windows:

```powershell
docker compose -f historico_processual_nosql/docker-compose.yml run --build --rm --no-deps demo python -m unittest -v test_crud
```

Para inserir os dois documentos ficticios de `dados_exemplo.json` e depois lista-los:

```powershell
docker compose -f historico_processual_nosql/docker-compose.yml up -d --build mongodb
docker compose -f historico_processual_nosql/docker-compose.yml run --rm demo python crud_mongodb.py seed
docker compose -f historico_processual_nosql/docker-compose.yml run --rm demo python crud_mongodb.py listar
```

Os comandos de `seed` preservam registros existentes com a mesma chave. Para encerrar sem apagar o volume:

```powershell
docker compose -f historico_processual_nosql/docker-compose.yml down
```

**Nao execute `down -v` se quiser preservar os dados da demonstracao.**

## Execucao local / Atlas (opcional)
Instale `pip install -r historico_processual_nosql/requirements.txt`, configure `MONGODB_URI` em uma variavel de ambiente e execute `python historico_processual_nosql/crud_mongodb.py demo`. A demonstracao exige explicitamente o nome de banco `sindcomb_apd4`. Nunca coloque URI com usuario e senha no GitHub; mantenha-a fora do repositorio.

## Resultados dos testes e evidencias

Em 13/12/2026, o CRUD demonstrativo foi executado no MongoDB real por Docker Compose, com `CREATE`, `READ`, `SEARCH`, `UPDATE`, `DELETE` e mensagem final `CRUD APD4: SUCESSO` (processo encerrado com codigo 0).

Os quatro testes automatizados com `unittest` e `mongomock` foram executados e terminaram em `Ran 4 tests` e `OK`, sem falhas.

Capturas versionadas:
- [CRUD em MongoDB real](resultados_testes/crud_mongodb.png)
- [Testes automatizados aprovados](resultados_testes/testes_automatizados.png)

Esta e uma prova de conceito isolada, com dados ficticios. Os testes nao validam integracao com o banco relacional, API ou interface de producao. Consulte [a documentacao tecnica](../docs/banco-nosql.md) para o detalhamento e os limites da validacao.

## Arquivos
- `modelagem.md`: descricao, escolha do SGBD, mapeamento e limites.
- `dados_exemplo.json`: dois processos ficticios com listas de movimentacoes.
- `crud_mongodb.py`: criacao da colecao, indice, validacao, CRUD e pesquisa.
- `test_crud.py`: testes automatizados de CRUD com `mongomock`.
- `Dockerfile`, `docker-compose.yml`, `requirements.txt`: configuracao e execucao.
- `../docs/banco-nosql.md`: documentacao tecnica da APD4.
