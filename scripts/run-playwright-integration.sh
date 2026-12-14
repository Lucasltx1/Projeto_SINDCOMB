#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
environment_file="$(mktemp "${TMPDIR:-/tmp}/sindcomb-e2e.XXXXXX")"
project_name="sindcomb-e2e-${BASHPID}"
maildev_url="$(
  python3 - "$environment_file" <<'PY'
import base64
import secrets
import socket
import sys
from pathlib import Path


def porta_disponivel() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


porta_maildev = porta_disponivel()
porta_smtp = porta_disponivel()
valores = {
    "SINDCOMB_ENVIRONMENT": "test",
    "SINDCOMB_AUTH_SECRET": secrets.token_urlsafe(48),
    "SINDCOMB_EMAIL_ENCRYPTION_KEY": base64.urlsafe_b64encode(
        secrets.token_bytes(32)
    ).decode("ascii"),
    "SINDCOMB_BOOTSTRAP_ADMIN_PASSWORD": secrets.token_urlsafe(24),
    "SINDCOMB_ML_API_KEY": secrets.token_urlsafe(32),
    "SINDCOMB_CORS_ORIGINS": "http://127.0.0.1:3100",
    "SINDCOMB_PUBLIC_APP_URL": "http://127.0.0.1:3100",
    "SINDCOMB_WORKER_POLL_SECONDS": "5",
    "SMTP_HOST": "maildev",
    "SMTP_PORT": "1025",
    "SMTP_FROM": "e2e@sindcomb.test",
    "SMTP_STARTTLS": "false",
    "SMTP_USE_SSL": "false",
    "POSTGRES_PASSWORD": secrets.token_urlsafe(24),
    "SINDCOMB_E2E_MAILDEV_PORT": str(porta_maildev),
    "SINDCOMB_E2E_SMTP_PORT": str(porta_smtp),
}
path = Path(sys.argv[1])
path.write_text("".join(f"{key}={value}\n" for key, value in valores.items()))
path.chmod(0o600)
print(f"http://127.0.0.1:{porta_maildev}")
PY
)"

compose() {
  docker compose \
    --env-file "$environment_file" \
    --project-name "$project_name" \
    --project-directory "$repo_root" \
    "$@"
}

cleanup() {
  resultado=$?
  trap - EXIT
  if ! compose --profile mocksmtp down --volumes --remove-orphans; then
    printf '%s\n' "Aviso: não foi possível limpar completamente o ambiente Docker de teste." >&2
    resultado=1
  fi
  rm -f -- "$environment_file"
  exit "$resultado"
}
trap cleanup EXIT

docker info >/dev/null
if ! docker compose version >/dev/null 2>&1; then
  printf '%s\n' "Docker Compose não está disponível neste ambiente. Instale o plugin docker compose e execute novamente." >&2
  exit 1
fi
compose --profile mocksmtp up --build --detach --wait postgres redis backend maildev
compose run --build --rm \
  --entrypoint python \
  --env PYTHONPATH=/app \
  --env "DATABASE_URL=postgresql+psycopg://sindcomb:$(sed -n 's/^POSTGRES_PASSWORD=//p' "$environment_file")@postgres:5432/sindcomb" \
  backend-tests /tests/seed_playwright.py

for tentativa in {1..30}; do
  if curl --fail --silent "$maildev_url/email" >/dev/null; then
    break
  fi
  if [[ "$tentativa" == 30 ]]; then
    printf '%s\n' "MailDev não ficou disponível para a suíte integrada." >&2
    exit 1
  fi
  sleep 1
done

cd "$repo_root/frontend"
SINDCOMB_E2E_REAL_API=1 SINDCOMB_E2E_MAILDEV_URL="$maildev_url" yarn test:e2e
