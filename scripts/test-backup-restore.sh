#!/usr/bin/env bash
# Valida pg_dump + pg_restore com PostgreSQL do Compose em banco descartável.
# Uso: ./scripts/test-backup-restore.sh [caminho/arquivo.env]
set -euo pipefail

if [[ ${1:-} != "" ]]; then
  ENV_FILE="$1"
  COMPOSE=(docker compose --env-file "$ENV_FILE")
else
  COMPOSE=(docker compose)
fi

RESTORE_DB="sindcomb_restore_issue26"
BACKUP="$(mktemp)"
cleanup() {
  "${COMPOSE[@]}" exec -T postgres dropdb -U sindcomb --if-exists --force "$RESTORE_DB" >/dev/null 2>&1 || true
  rm -f "$BACKUP"
}
trap cleanup EXIT

echo "Verificando serviço PostgreSQL..."
"${COMPOSE[@]}" exec -T postgres pg_isready -U sindcomb -d sindcomb

echo "Gerando backup lógico em formato customizado..."
"${COMPOSE[@]}" exec -T postgres pg_dump -U sindcomb -d sindcomb -Fc > "$BACKUP"
test -s "$BACKUP"

echo "Criando banco temporário para restaurar o backup..."
"${COMPOSE[@]}" exec -T postgres dropdb -U sindcomb --if-exists --force "$RESTORE_DB"
"${COMPOSE[@]}" exec -T postgres createdb -U sindcomb "$RESTORE_DB"
"${COMPOSE[@]}" exec -T postgres pg_restore --exit-on-error --no-owner --no-privileges -U sindcomb -d "$RESTORE_DB" < "$BACKUP"

echo "Comparando registros e estrutura essencial..."
ORIGINAL=$("${COMPOSE[@]}" exec -T postgres psql -U sindcomb -d sindcomb -At -c "SELECT count(*) FROM public.usuario")
RESTAURADO=$("${COMPOSE[@]}" exec -T postgres psql -U sindcomb -d "$RESTORE_DB" -At -c "SELECT count(*) FROM public.usuario")
test "$ORIGINAL" = "$RESTAURADO"
test "$RESTAURADO" -gt 0
"${COMPOSE[@]}" exec -T postgres psql -U sindcomb -d "$RESTORE_DB" -At -c "SELECT to_regclass('public.processo') IS NOT NULL" | grep -qx t

echo "SUCESSO: backup restaurado no banco descartável, registros e tabela processo conferidos."
echo "Contagem de usuários em ambos os bancos: $ORIGINAL"
