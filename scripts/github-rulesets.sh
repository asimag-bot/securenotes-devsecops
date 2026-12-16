#!/usr/bin/env bash
# github-rulesets.sh — branch rulesets (brief Phase 4). Idempotent: updates a ruleset that exists.
#   main:   changes only through a pull request whose "Security gate" and CodeQL checks passed
#           (0 approvals: single developer; squash merge only); no force push, no deletion.
# Checks must be reported by the GitHub Actions app (id 15368), so nothing else can fake them.
# Needs `gh auth login` with admin rights on the repo.
set -euo pipefail
REPO="${REPO:-asimag-bot/securenotes-devsecops}"
ACTIONS_APP_ID=15368

upsert() { # upsert <name> <json>
  local id
  id="$(gh api "repos/${REPO}/rulesets" --jq ".[] | select(.name == \"$1\") | .id")"
  if [[ -n "${id}" ]]; then
    gh api -X PUT "repos/${REPO}/rulesets/${id}" --input - --jq '"updated ruleset \(.name) (#\(.id))"' <<<"$2"
  else
    gh api -X POST "repos/${REPO}/rulesets" --input - --jq '"created ruleset \(.name) (#\(.id))"' <<<"$2"
  fi
}

upsert main "$(jq -n --argjson app "${ACTIONS_APP_ID}" '{
  name: "main", target: "branch", enforcement: "active", bypass_actors: [],
  conditions: {ref_name: {include: ["~DEFAULT_BRANCH"], exclude: []}},
  rules: [
    {type: "deletion"},
    {type: "non_fast_forward"},
    {type: "pull_request", parameters: {
      required_approving_review_count: 0, dismiss_stale_reviews_on_push: true,
      require_code_owner_review: false, require_last_push_approval: false,
      required_review_thread_resolution: false, allowed_merge_methods: ["squash"]}},
    {type: "required_status_checks", parameters: {
      strict_required_status_checks_policy: false, do_not_enforce_on_create: false,
      required_status_checks: [
        {context: "Security gate", integration_id: $app},
        {context: "CodeQL (python)", integration_id: $app},
        {context: "CodeQL (actions)", integration_id: $app}]}}]}')"

echo "Rules now enforced on main:"
gh api "repos/${REPO}/rules/branches/main" --jq '.[] | "  - \(.type)\(if .type == "required_status_checks" then ": " + ([.parameters.required_status_checks[].context] | join(", ")) else "" end)"'
