# Banco de dados PostgreSQL do SINDCOMB

`001_postgresql_schema.sql` é o esquema PostgreSQL 17.11 exportado do banco que foi modelado no Supabase. Supabase foi apenas a origem do dump; a aplicação usa PostgreSQL autogerenciado no Docker Compose.

O dump contém o esquema original sem dados. O Compose monta o arquivo em `/docker-entrypoint-initdb.d`, executado automaticamente quando o volume `postgres_data` é criado. O serviço `migracoes` aplica as extensões versionadas em `backend/migrations` e prepara o administrador inicial antes de iniciar a API.

## Atualizar um volume existente

Faça backup do PostgreSQL e dos documentos antes do upgrade. Em um ambiente de manutenção, pare a API e execute:

```powershell
docker compose stop gateway backend
docker compose build migracoes backend frontend
docker compose run --rm migracoes
docker compose up -d
```

A primeira revisão aceita um banco que já tenha as extensões introduzidas no startup legado. O Alembic registra a revisão aplicada em `alembic_version`. Se um volume existente estiver vazio e ainda não tiver as tabelas do esquema original, aplique o dump uma vez antes do upgrade:

```powershell
docker compose up -d --wait postgres
docker compose exec -T postgres psql -v ON_ERROR_STOP=1 -U sindcomb -d sindcomb -f /docker-entrypoint-initdb.d/001_postgresql_schema.sql
```

Para reverter a revisão inicial, restaure o backup pré-upgrade e implante a versão anterior da aplicação. O PostgreSQL permanece acessível na rede interna do Compose.
