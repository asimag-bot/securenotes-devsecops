#!/usr/bin/env bash
# capture.sh — run a command, keep its colours, and save the output as report evidence:
#   docs/screenshots/<name>.png  (terminal-style image)   docs/evidence/<name>.txt (plain text)
#
# Usage: scripts/evidence/capture.sh <NN-name> [--display "cmd shown in the image"] [--cols N] -- <command...>
# The command's own exit code does not stop the capture (a failing command can be the evidence,
# e.g. a blocked commit). NEVER capture commands that print secrets.
set -euo pipefail

cd "$(dirname "$0")/../.."
name="$1"
shift
display=""
cols=120
while [[ $# -gt 0 && "$1" != "--" ]]; do
  case "$1" in
    --display) display="$2"; shift 2 ;;
    --cols) cols="$2"; shift 2 ;;
    *) echo "unknown option $1" >&2; exit 2 ;;
  esac
done
[[ "${1:-}" == "--" ]] && shift
[[ $# -gt 0 ]] || { echo "usage: $0 <name> [--display text] [--cols N] -- <command...>" >&2; exit 2; }
[[ -n "${display}" ]] || display="$*"

mkdir -p docs/evidence docs/screenshots
raw="$(mktemp)"
trap 'rm -f "${raw}"' EXIT

# `script` gives the command a pseudo-terminal, so tools keep their colours.
cmd="$(printf '%q ' "$@")"
set +e
TERM=xterm-256color COLUMNS="${cols}" script -qefc "${cmd}" /dev/null >"${raw}" 2>&1
rc=$?
set -e

# Plain-text copy without colour codes, for grepping and for the appendix of the report.
# Strips CSI colour codes and OSC queries (e.g. gh asks the terminal for its background colour).
sed -E 's/\x1b\][^\x07\x1b]*(\x07|\x1b\\)//g; s/\x1b\[[0-9;?]*[A-Za-z]//g; s/\r+$//' "${raw}" >"docs/evidence/${name}.txt"
.venv-evidence/bin/python scripts/evidence/term2png.py \
  --out "docs/screenshots/${name}.png" --command "${display}" --cols "${cols}" <"${raw}"
echo "command exit code: ${rc}"
