#!/usr/bin/env bash
# install-tools.sh — install pinned CLI tools into ~/.local/bin (no root needed).
#
# Every download is checked TWO ways before it is installed:
#   1. its SHA-256 must equal the value pinned below (recorded when the version was chosen), and
#   2. `gh release verify-asset` must confirm GitHub's signed attestation for an immutable release
#      (when the project publishes immutable releases).
# A tool that is already installed at the pinned version is skipped (idempotent).
#
# Usage: scripts/install-tools.sh [tool ...]     (default: all tools)
set -euo pipefail

BIN_DIR="${BIN_DIR:-$HOME/.local/bin}"
mkdir -p "${BIN_DIR}"
work="$(mktemp -d)"
trap 'rm -rf "${work}"' EXIT

# name | version | GitHub repo | release asset | sha256 of the asset | verify-asset (yes/no)
# Checked 2026-12-15. To update: pick a new release, download, compare with the project's
# checksum file, run `gh release verify-asset`, then change the version and sha256 here.
TOOLS=(
  "cosign|v3.1.6|sigstore/cosign|cosign-linux-amd64|318a99ade4156a0c4113aa983b46c0a0830fa7896a096c63121ee47b610a94c6|yes"
)

version_of() {
  case "$1" in
    cosign) "${BIN_DIR}/cosign" version 2>/dev/null | awk '/^GitVersion:/ {print $2}' ;;
    *) echo "" ;;
  esac
}

install_one() {
  local name="$1" version="$2" repo="$3" asset="$4" sha="$5" attest="$6"
  if [[ "$(version_of "${name}")" == "${version}" ]]; then
    echo "${name} ${version} already installed"
    return
  fi
  echo "==> ${name} ${version} from github.com/${repo}"
  gh release download "${version}" -R "${repo}" -p "${asset}" -D "${work}" --clobber
  echo "${sha}  ${work}/${asset}" | sha256sum -c --quiet -
  echo "    sha256 OK"
  if [[ "${attest}" == "yes" ]]; then
    gh release verify-asset "${version}" "${work}/${asset}" -R "${repo}" >/dev/null
    echo "    GitHub release attestation OK"
  fi
  install -m 0755 "${work}/${asset}" "${BIN_DIR}/${name}"
  echo "    installed ${BIN_DIR}/${name}"
}

wanted=("$@")
for entry in "${TOOLS[@]}"; do
  IFS='|' read -r name version repo asset sha attest <<<"${entry}"
  if [[ ${#wanted[@]} -eq 0 ]] || printf '%s\n' "${wanted[@]}" | grep -qx "${name}"; then
    install_one "${name}" "${version}" "${repo}" "${asset}" "${sha}" "${attest}"
  fi
done
