#!/usr/bin/env bash
# check-pins.sh — every container image must be pinned by digest, and copies of a pin must agree.
#
# Checks: Dockerfile FROM lines, the Dockerfile syntax frontend, docker-compose.yml images,
# Kubernetes manifests (deploy/k8s) and the scanner images in scripts/lib/images.env.
# Runs locally and in the CI "IaC & workflow scan" job.
set -euo pipefail
cd "$(dirname "$0")/.."

fail=0
bad() { printf '\033[31mFAIL\033[0m %s\n' "$*"; fail=1; }
ok() { printf '\033[32mok\033[0m   %s\n' "$*"; }
digest_of() { grep -oE 'sha256:[0-9a-f]{64}' <<<"$1" | head -1; }

# 1. Dockerfile
while IFS= read -r line; do
  [[ "${line}" == *"@sha256:"* ]] || bad "Dockerfile: FROM without digest: ${line}"
done < <(grep -E '^\s*FROM\s' Dockerfile)
grep -qE '^# syntax=.*@sha256:[0-9a-f]{64}' Dockerfile || bad "Dockerfile: syntax frontend not pinned"
python_pins="$(grep -E '^\s*FROM\s' Dockerfile | grep -oE 'python:[^ ]+' | sort -u)"
[[ "$(wc -l <<<"${python_pins}")" -eq 1 ]] || bad "Dockerfile: builder and runtime use different python pins"
ok "Dockerfile pins: $(grep -cE '^\s*FROM\s' Dockerfile) FROM lines + syntax frontend"

# 2. docker-compose.yml (the app image is built locally and is allowed to be a variable)
while IFS= read -r line; do
  [[ "${line}" == *"@sha256:"* || "${line}" == *'${APP_IMAGE'* ]] || bad "compose: image without digest: ${line}"
done < <(grep -E '^\s*image:' docker-compose.yml)
compose_pg="$(grep -oE 'postgres:[^ "]+' docker-compose.yml | head -1)"
ok "docker-compose.yml pins (postgres ${compose_pg%%@*})"

# 3. Kubernetes manifests (from Phase 5 on)
if [[ -d deploy/k8s ]]; then
  while IFS= read -r line; do
    [[ "${line}" == *"@sha256:"* ]] || bad "deploy/k8s: image without digest: ${line}"
  done < <(grep -rhE '^\s*-?\s*image:\s' deploy/k8s || true)
  k8s_pg="$(grep -rhoE 'postgres:[^ "]+' deploy/k8s | sort -u)"
  if [[ -n "${k8s_pg}" ]]; then
    [[ "$(digest_of "${k8s_pg}")" == "$(digest_of "${compose_pg}")" ]] ||
      bad "postgres pin differs between docker-compose.yml and deploy/k8s"
  fi
  ok "deploy/k8s pins"
fi

# 4. Scanner images
while IFS= read -r line; do
  [[ "${line}" == *"@sha256:"* ]] || bad "images.env: not pinned: ${line}"
done < <(grep -E '^[A-Z_]+_IMAGE=' scripts/lib/images.env)
ok "scripts/lib/images.env: $(grep -cE '^[A-Z_]+_IMAGE=' scripts/lib/images.env) scanner images pinned"

exit "${fail}"
