#!/usr/bin/env bash
# gate-table.sh — print the Security gate table of a pipeline run, rebuilt from the gate job's own
# input (the NEEDS JSON in its log). GitHub shows the rendered job summary only to signed-in users.
# Usage: scripts/evidence/gate-table.sh <run-id>
set -euo pipefail
run="$1"
gh run view "$run" --log | awk -F'\t' '$1 == "Security gate"' |
  sed -E 's/^[^\t]*\t[^\t]*\t//; s/^\xEF\xBB\xBF//; s/^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:.]+Z //' |
  awk '/^  NEEDS: \{/{on=1; print "{"; next} on && /^\}$/{print "}"; exit} on{print}' |
  jq -r --arg run "$run" '
    {"secrets":"Secrets scan (Gitleaks)","sast":"SAST (Semgrep)","sca":"SCA (pip-audit, Trivy fs)","iac":"IaC & workflow scan","tests":"Unit tests (Ruff, pytest)","build":"Build & image scan (Trivy, Syft)"} as $n
    | "Security gate — pipeline run \($run)", "",
      (to_entries[] | "  \(if .value.result == "success" then "✔" else "✘" end)  \($n[.key] // .key | . + (" " * (34 - length)))  \(.value.outputs.findings // "-")"),
      "", "Gate: \(if all(.[]; .result == "success") then "✔ PASS — all security jobs succeeded" else "✘ BLOCKED" end)"'
