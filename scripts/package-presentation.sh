#!/usr/bin/env bash
# package-presentation.sh — build the zip to attach to Claude chat for the presentation:
#   00-PRESENTATION-PROMPT.md (copy of docs/presentation-prompt.md) on top, then every TRACKED file
#   of the repo (report, screenshots, evidence, build log, pipeline, app, tests, scripts) except the
#   instructions for the coding assistant (CLAUDE.md), plus screenshots you took yourself
#   (untracked docs/screenshots/NN-name.png). Nothing else untracked is included, so .env files
#   or local secrets cannot end up in the zip. Files are taken from the working tree.
# Usage: scripts/package-presentation.sh [output.zip]   (default: ~/securenotes-presentation.zip)
set -euo pipefail
cd "$(dirname "$0")/.."
out="$(realpath -m "${1:-${HOME}/securenotes-presentation.zip}")"
top="securenotes-presentation"
work="$(mktemp -d)"
trap 'rm -rf "${work}"' EXIT
mkdir -p "${work}/${top}"
git ls-files -z -- . ':(exclude)CLAUDE.md' |
  tar --null -T - -cf - | tar -xf - -C "${work}/${top}"
# Your own screenshots (e.g. 04, 42): only PNG files named like the others.
while IFS= read -r -d '' f; do
  if [[ "$(basename "${f}")" =~ ^[0-9]{2}[a-z]?-[a-z0-9-]+\.png$ && "$(head -c 4 "${f}" | tail -c 3)" == PNG ]]; then
    cp "${f}" "${work}/${top}/${f}" && echo "added your screenshot: ${f}"
  fi
done < <(git ls-files -z --others --exclude-standard -- docs/screenshots)
if [[ -f docs/presentation-prompt.md ]]; then
  cp docs/presentation-prompt.md "${work}/${top}/00-PRESENTATION-PROMPT.md"
else
  echo "note: docs/presentation-prompt.md not written yet; the zip has no prompt copy (paste it into the chat)"
fi
rm -f "${out}"
(cd "${work}" && python3 -m zipfile -c "${out}" "${top}")
shots="$(find "${work}/${top}/docs/screenshots" -name '*.png' | sort)"
echo "zip:         ${out} ($(du -h "${out}" | cut -f1), $(find "${work}/${top}" -type f | wc -l) files)"
echo "screenshots: $(echo "${shots}" | wc -l) — $(echo "${shots}" | xargs -n1 basename | cut -c1-2 | paste -sd' ')"
missing=""
for n in 04 05 06 08 09 42; do
  ls docs/screenshots/"${n}"-*.png >/dev/null 2>&1 || missing+="${n} "
done
[[ -z "${missing}" ]] || echo "optional (need your GitHub login, not in the zip): ${missing}"
