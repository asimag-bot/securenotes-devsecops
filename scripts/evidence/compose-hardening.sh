#!/usr/bin/env bash
# compose-hardening.sh — print the security properties of the running docker compose stack.
set -euo pipefail
cd "$(dirname "$0")/../.."
echo "== Services"
docker compose ps -a --format 'table {{.Service}}\t{{.State}}\t{{.Status}}'
echo
echo "== Container settings (docker inspect)"
for svc in app db; do
  docker inspect "$(docker compose ps -q "${svc}")" --format \
    "${svc}: user={{.Config.User}} read-only-rootfs={{.HostConfig.ReadonlyRootfs}} cap-drop={{.HostConfig.CapDrop}} {{range .HostConfig.SecurityOpt}}{{.}}{{end}} mem-limit={{.HostConfig.Memory}}"
done
echo
echo "== Inside the app container (PID 1)"
docker compose exec -T app sh -c 'grep -E "^(Uid|CapEff|NoNewPrivs)" /proc/1/status
for p in / /app /tmp /run/metrics; do
  if touch "$p/.probe" 2>/dev/null; then rm -f "$p/.probe"; echo "writable:     $p"; else echo "NOT writable: $p"; fi
done'
echo
echo "== No pip and no setuid/setgid programs (checked as the app user)"
docker compose exec -T app sh -c 'python -c "import importlib.util as u; print(\"pip module:   \" + (\"present\" if u.find_spec(\"pip\") else \"not installed\"))"
command -v pip pip3 >/dev/null 2>&1 && echo "pip command:  present" || echo "pip command:  not found"
echo "setuid/setgid files: $(find / -xdev -type f -perm /6000 2>/dev/null | wc -l)"'
echo
echo "== Secrets are files, not environment variables"
docker compose exec -T app sh -c 'ls -l /run/secrets
echo "secret-related environment variables (they only hold file paths):"
env | grep -E "^(SECRET_KEY|DB_PASSWORD|POSTGRES_PASSWORD)" | sed "s/^/  /"'
echo
echo "== Published ports (localhost only)"
docker compose port app 8080
docker compose port app 9200
