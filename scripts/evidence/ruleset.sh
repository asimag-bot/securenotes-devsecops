#!/usr/bin/env bash
# ruleset.sh — read the branch ruleset on main back from the GitHub API (read-only) and print what
# it enforces: enforcement mode, bypass list and every rule with its parameters.
# Usage: scripts/evidence/ruleset.sh [owner/repo]
set -euo pipefail
REPO="${1:-asimag-bot/securenotes-devsecops}"
id="$(gh api "repos/${REPO}/rulesets" --jq '.[] | select(.name == "main") | .id')"
actions_app="$(gh api apps/github-actions --jq .id)"   # the GitHub Actions app (id 15368)
gh api "repos/${REPO}/rulesets/${id}" | jq -r --argjson actions "${actions_app}" '
  "Ruleset \"\(.name)\" (#\(.id)), read back from the GitHub API",
  "  enforcement:   \(.enforcement)",
  "  applies to:    \(.conditions.ref_name.include | join(", "))  (= main)",
  "  bypass actors: \(if (.bypass_actors | length) == 0 then "none (nobody can skip these rules, not even an admin)"
                     else (.bypass_actors | map(.actor_type) | join(", ")) end)",
  "",
  "Rules:",
  (.rules[] |
    if .type == "deletion" then "  ✔ deletion                 main cannot be deleted"
    elif .type == "non_fast_forward" then "  ✔ non_fast_forward         no force push (history cannot be rewritten)"
    elif .type == "pull_request" then
      "  ✔ pull_request             every change goes through a pull request",
      "                             approvals required: \(.parameters.required_approving_review_count), merge method: \(.parameters.allowed_merge_methods | join(", "))"
    elif .type == "required_status_checks" then
      "  ✔ required_status_checks   these checks must pass before merging:",
      (.parameters.required_status_checks[] |
        "      - \(.context | . + " " * (18 - length)) accepted only from app \(.integration_id)\(if .integration_id == $actions then " (GitHub Actions)" else "" end)")
    else "  ✔ \(.type)" end)'
echo
echo "Rules GitHub applies to the branch main right now:"
gh api "repos/${REPO}/rules/branches/main" --jq '[.[].type] | unique | join(", ")' | sed 's/^/  /'
