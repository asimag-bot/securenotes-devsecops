#!/usr/bin/env bash
# scan-local.sh — run the container scanners locally with the SAME pinned images as CI:
#   1. Hadolint  — Dockerfile best practices          (gate: any finding)
#   2. Checkov   — Dockerfile misconfigurations        (gate: any failed check)
#   3. Trivy     — image vulnerabilities (OS + Python) (gate: fixable HIGH/CRITICAL)
#                  + Dockerfile misconfiguration scan  (gate: HIGH/CRITICAL)
# Trivy's image signature is verified with cosign before it is run (see the March-2026 incident).
# No scanner gets the Docker socket: Trivy reads an exported image tarball instead.
#
# Usage: scripts/scan-local.sh [image]     (default securenotes:local — build it first)
# Reports: reports/ (gitignored). Exit code 1 if any gate fails.
set -euo pipefail
cd "$(dirname "$0")/.."
# shellcheck source=scripts/lib/images.env
source scripts/lib/images.env

IMAGE="${1:-securenotes:local}"
REPORTS="${PWD}/reports"
TRIVY_CACHE="${HOME}/.cache/trivy"
mkdir -p "${REPORTS}" "${TRIVY_CACHE}"
as_me=(--user "$(id -u):$(id -g)" -e HOME=/tmp)
failed=()

step() { printf '\n\033[1;34m== %s\033[0m\n' "$*"; }
gate() { # gate <name> <exit code>
  if [[ "$2" -eq 0 ]]; then
    printf '\033[32mPASS\033[0m %s\n' "$1"
  else
    printf '\033[31mFAIL\033[0m %s (exit %s)\n' "$1" "$2"
    failed+=("$1")
  fi
}

step "Hadolint ${HADOLINT_IMAGE%%@*}"
set +e
docker run --rm -i "${HADOLINT_IMAGE}" hadolint --failure-threshold style - <Dockerfile &&
  echo "no findings"
gate "Hadolint" $?
docker run --rm -i "${HADOLINT_IMAGE}" hadolint --no-fail --format sarif - <Dockerfile \
  >"${REPORTS}/hadolint.sarif"
set -e

step "Checkov ${CHECKOV_IMAGE%%@*} (Dockerfile)"
set +e
docker run --rm "${as_me[@]}" -v "${PWD}:/src:ro" -v "${REPORTS}:/reports" "${CHECKOV_IMAGE}" \
  --file /src/Dockerfile --framework dockerfile --compact --quiet --skip-download \
  -o cli -o sarif --output-file-path console,/reports/checkov-dockerfile.sarif
gate "Checkov (Dockerfile)" $?
set -e

step "Verify Trivy image signature (cosign, keyless)"
if cosign verify --certificate-identity "${TRIVY_SIGNER}" \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com \
  "${TRIVY_IMAGE}" >/dev/null 2>&1; then
  echo "signature OK: ${TRIVY_SIGNER}"
else
  echo "Trivy image signature could NOT be verified — refusing to run it." >&2
  exit 1
fi

trivy() {
  docker run --rm "${as_me[@]}" -e TRIVY_CACHE_DIR=/cache -v "${TRIVY_CACHE}:/cache" \
    -v "${REPORTS}:/reports" -v "${PWD}:/src:ro" "${TRIVY_IMAGE}" "$@"
}

step "Trivy ${TRIVY_IMAGE%%@*} — image ${IMAGE}"
docker save "${IMAGE}" -o "${REPORTS}/image.tar"
# Full report (all severities) for the record, then the gate: fixable HIGH/CRITICAL only.
trivy image --quiet --input /reports/image.tar --scanners vuln --format json \
  --output /reports/trivy-image.json
trivy image --quiet --input /reports/image.tar --scanners vuln --format sarif \
  --output /reports/trivy-image.sarif
set +e
trivy image --quiet --skip-db-update --input /reports/image.tar --scanners vuln \
  --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 --format table --table-mode detailed
gate "Trivy image (fixable HIGH/CRITICAL)" $?
set -e
echo "All findings by severity (fixed and unfixed):"
jq -r '[.Results[]?.Vulnerabilities[]? | .Severity] | group_by(.) | map("  \(.[0]): \(length)") | .[]' \
  "${REPORTS}/trivy-image.json"
echo "  (of which have a fix available: $(jq '[.Results[]?.Vulnerabilities[]? | select(.FixedVersion != null and .FixedVersion != "")] | length' "${REPORTS}/trivy-image.json"))"
rm -f "${REPORTS}/image.tar"

step "Trivy — Dockerfile misconfiguration"
set +e
trivy config --quiet --severity HIGH,CRITICAL --exit-code 1 --table-mode detailed /src/Dockerfile
gate "Trivy config (Dockerfile)" $?
set -e

echo
if [[ ${#failed[@]} -eq 0 ]]; then
  printf '\033[32mAll scanner gates passed.\033[0m Reports in reports/\n'
else
  printf '\033[31mFailed gates: %s\033[0m\n' "${failed[*]}"
  exit 1
fi
