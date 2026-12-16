#!/usr/bin/env bash
# check-pins.sh — every container image must be pinned by digest, and copies of a pin must agree.
#
# Checks: Dockerfile FROM lines, the Dockerfile syntax frontend, docker-compose.yml images,
# Kubernetes manifests (deploy/k8s), the scanner images in scripts/lib/images.env and the
# pre-commit hooks (repos frozen to commit SHAs, hook images identical to the CI pins).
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
  [[ "${line}" == *"@sha256:"* || "${line}" == *"\${APP_IMAGE"* ]] || bad "compose: image without digest: ${line}"
done < <(grep -E '^\s*image:' docker-compose.yml)
compose_pg="$(grep -oE 'postgres:[^ "]+' docker-compose.yml | head -1)"
ok "docker-compose.yml pins (postgres ${compose_pg%%@*})"

# 3. Kubernetes manifests. The base may use the kustomize placeholder `image: securenotes` only
#    because the prod overlay maps that name to an image *digest* (set by the GitOps job).
if [[ -d deploy/k8s ]]; then
  section_fail=${fail}; fail=0
  overlay=deploy/k8s/overlays/prod/kustomization.yaml
  placeholder_ok=0
  grep -A3 -E '^\s*- name: securenotes\s*$' "${overlay}" 2>/dev/null |
    grep -qE 'digest: sha256:[0-9a-f]{64}' && placeholder_ok=1
  while IFS= read -r line; do
    [[ "${line}" == *"@sha256:"* ]] && continue
    [[ ${placeholder_ok} -eq 1 && "${line}" =~ image:\ securenotes(\ |$) ]] && continue
    bad "deploy/k8s: image without digest: ${line}"
  done < <(grep -rhE '^\s*-?\s*image:\s' deploy/k8s | sed 's/^ *//' || true)
  k8s_pg="$(grep -rhoE 'postgres:[^ "]+' deploy/k8s | sort -u)"
  if [[ -n "${k8s_pg}" ]]; then
    [[ "$(digest_of "${k8s_pg}")" == "$(digest_of "${compose_pg}")" ]] ||
      bad "postgres pin differs between docker-compose.yml and deploy/k8s"
  fi
  [[ ${fail} -eq 0 ]] && ok "deploy/k8s pins (app image digest set by the prod overlay)"
  fail=$((fail | section_fail))
fi

# 4. Scanner images
while IFS= read -r line; do
  [[ "${line}" == *"@sha256:"* ]] || bad "images.env: not pinned: ${line}"
done < <(grep -E '^[A-Z_]+_IMAGE=' scripts/lib/images.env)
ok "scripts/lib/images.env: $(grep -cE '^[A-Z_]+_IMAGE=' scripts/lib/images.env) scanner images pinned"

# 5. pre-commit hooks: docker images must equal the CI pins; remote repos pinned to a commit SHA
if [[ -f .pre-commit-config.yaml ]]; then
  while IFS= read -r img; do
    grep -qF "\"${img}\"" scripts/lib/images.env ||
      bad ".pre-commit-config.yaml: ${img} does not match scripts/lib/images.env"
  done < <(grep -oE '[a-z0-9./-]+:[A-Za-z0-9._-]+@sha256:[0-9a-f]{64}' .pre-commit-config.yaml)
  while IFS= read -r rev; do
    [[ "${rev}" =~ rev:\ [0-9a-f]{40}\ +#\ frozen: ]] || bad ".pre-commit-config.yaml: unpinned ${rev}"
  done < <(grep -E '^\s+rev:' .pre-commit-config.yaml | sed 's/^ *//')
  ok ".pre-commit-config.yaml: hook repos frozen to SHAs, images match CI pins"
fi

exit "${fail}"
