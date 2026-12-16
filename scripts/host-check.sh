#!/usr/bin/env bash
# host-check.sh — read-only environment check (brief Phase 0). Changes nothing.
# Run it as the normal user (not root): it also proves that docker works without sudo
# and shows that user's GitHub CLI login and git identity.
set -euo pipefail

row() { printf '  %-22s %s\n' "$1" "$2"; }
have() { command -v "$1" >/dev/null 2>&1; }
ver() { if have "$1"; then "$@" 2>/dev/null | head -n1; else echo "not installed"; fi; }

echo "== Host =="
row "user" "$(id -un) (uid $(id -u))"
row "OS" "$(sed -n 's/^PRETTY_NAME="\{0,1\}\([^"]*\)"\{0,1\}$/\1/p' /etc/os-release)"
row "kernel / arch" "$(uname -r) / $(uname -m)"
row "CPU" "$(nproc) vCPU"
row "RAM" "$(free -h | awk '/^Mem:/ {print $2 " total, " $7 " available"}')"
row "disk (/)" "$(df -h / | awk 'NR==2 {print $2 " total, " $4 " free"}')"
row "cgroup" "$( [[ -f /sys/fs/cgroup/cgroup.controllers ]] && echo v2 || echo v1)"
row "BTF (Falco eBPF)" "$( [[ -r /sys/kernel/btf/vmlinux ]] && echo "present" || echo "MISSING")"
row "LAN IP" "$(hostname -I | awk '{print $1}')"

echo "== Ports needed by k3s Traefik / API =="
for p in 80 443 6443; do
  if ss -ltnH "sport = :${p}" | grep -q .; then row "port ${p}" "IN USE"; else row "port ${p}" "free"; fi
done

echo "== Tools =="
row "git" "$(ver git --version)"
row "gh" "$(ver gh --version)"
row "docker" "$(ver docker --version)"
row "docker compose" "$(if have docker; then docker compose version 2>/dev/null || echo "not installed"; else echo "not installed"; fi)"
row "python3" "$(ver python3 --version)"
row "jq" "$(ver jq --version)"
for t in kubectl helm k3s; do row "${t}" "$(have "${t}" && echo installed || echo "not installed yet")"; done

echo "== Access =="
if docker info >/dev/null 2>&1; then row "docker without sudo" "yes"; else row "docker without sudo" "NO"; fi
row "git user.name" "$(git config --global --get user.name || echo "NOT SET")"
row "git user.email" "$(git config --global --get user.email || echo "NOT SET")"
if have gh && gh auth status >/dev/null 2>&1; then
  row "GitHub CLI" "logged in as $(gh api user --jq .login)"
else
  row "GitHub CLI" "NOT logged in"
fi
