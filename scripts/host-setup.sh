#!/usr/bin/env bash
# host-setup.sh — Phase 0 host prerequisites for the SecureNotes project.
#
# What it does (safe to run more than once):
#   1. Adds the official GitHub CLI apt repository (signing key verified by fingerprint)
#      and installs gh.
#   2. Installs jq and the Docker Compose v2 plugin from the distro repository.
#   3. Adds the invoking user to the "docker" group (OPTIONAL, see DOCKER_GROUP below).
#      WARNING: membership of the docker group is equivalent to root, because a member can
#      start a container that mounts the host's / directory. Acceptable on a single-user lab VM.
#
# Run:   sudo ./scripts/host-setup.sh            (adds docker group)
#        sudo DOCKER_GROUP=no ./scripts/host-setup.sh
set -euo pipefail

if [[ ${EUID} -ne 0 ]]; then
  echo "Run as root: sudo $0" >&2
  exit 1
fi

TARGET_USER="${SUDO_USER:-kali}"
DOCKER_GROUP="${DOCKER_GROUP:-yes}"

# Fingerprints published in https://github.com/cli/cli/blob/trunk/docs/install_linux.md
# (checked 2026-12-15). The 2022 key expired 2026-09-05; the 2026 key signs current packages.
GH_KEY_URL="https://cli.github.com/packages/githubcli-archive-keyring.gpg"
GH_KEYRING="/etc/apt/keyrings/githubcli-archive-keyring.gpg"
GH_FPRS=("2C6106201985B60E6C7AC87323F3D4EA75716059" "7F38BBB59D064DBCB3D84D725612B36462313325")

log() { printf '\n==> %s\n' "$*"; }

# ---------------------------------------------------------------- 1. GitHub CLI repo
log "GitHub CLI apt repository"
install -d -m 0755 /etc/apt/keyrings
tmp_key="$(mktemp)"
trap 'rm -f "${tmp_key}"' EXIT
curl -fsSL --max-time 30 -o "${tmp_key}" "${GH_KEY_URL}"

# Every key in the downloaded keyring must be one of the published fingerprints.
mapfile -t got_fprs < <(gpg --show-keys --with-colons "${tmp_key}" 2>/dev/null \
  | awk -F: '$1=="pub"{getline; if ($1=="fpr") print $10}')
if [[ ${#got_fprs[@]} -eq 0 ]]; then
  echo "ERROR: could not read any key from ${GH_KEY_URL}" >&2
  exit 1
fi
for f in "${got_fprs[@]}"; do
  ok=no
  for want in "${GH_FPRS[@]}"; do [[ "$f" == "$want" ]] && ok=yes; done
  if [[ $ok != yes ]]; then
    echo "ERROR: unexpected key fingerprint $f in GitHub CLI keyring — aborting." >&2
    exit 1
  fi
done
echo "Key fingerprints verified: ${got_fprs[*]}"
install -m 0644 "${tmp_key}" "${GH_KEYRING}"

arch="$(dpkg --print-architecture)"
echo "deb [arch=${arch} signed-by=${GH_KEYRING}] https://cli.github.com/packages stable main" \
  > /etc/apt/sources.list.d/github-cli.list

# ---------------------------------------------------------------- 2. packages
log "Installing gh, jq, docker-compose, python3.15 (no system upgrade)"
apt-get update -qq
# python3.15 = same minor version as the container base image (python:3.15.x-slim),
# so local tests and `pip-compile` run on the version used in production.
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
  gh jq docker-compose python3.15 python3.15-venv

# ---------------------------------------------------------------- 3. docker group
if [[ "${DOCKER_GROUP}" == "yes" ]]; then
  log "docker group for ${TARGET_USER}"
  if id -nG "${TARGET_USER}" | tr ' ' '\n' | grep -qx docker; then
    echo "${TARGET_USER} is already in the docker group"
  else
    usermod -aG docker "${TARGET_USER}"
    echo "Added ${TARGET_USER} to the docker group — log out and in again (or reboot) to apply."
  fi
fi

log "Versions"
gh --version | head -1
jq --version
docker compose version
python3.15 --version
echo "Done."
