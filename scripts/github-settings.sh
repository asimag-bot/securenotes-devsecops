#!/usr/bin/env bash
# github-settings.sh — apply and verify the repository's security settings with the GitHub API.
# Idempotent: run it again at any time; it re-applies the settings and prints a verification
# table. Needs `gh auth login` (repo scope) by the repository owner. Prints no secrets.
#
# Usage: scripts/github-settings.sh [owner/repo]   (default: the repo of the current checkout)
#        VERIFY_ONLY=1 scripts/github-settings.sh  (no changes, just the table)
set -euo pipefail
REPO="${1:-$(gh repo view --json nameWithOwner --jq .nameWithOwner)}"

# Third-party actions the pipeline may use, besides GitHub-owned ones (actions/*, github/*).
# Brief: keep this list minimal. Add an entry here (reviewed) before a workflow uses a new one.
ALLOWED_PATTERNS='["docker/*", "sigstore/cosign-installer@*"]'

api() { gh api -H "Accept: application/vnd.github+json" -H "X-GitHub-Api-Version: 2022-11-28" "$@"; }

if [[ "${VERIFY_ONLY:-0}" != 1 ]]; then
  echo "Applying settings to ${REPO} ..."
  # Dependabot alerts + Dependabot security updates (automatic fix PRs)
  api -X PUT "repos/${REPO}/vulnerability-alerts" --silent
  api -X PUT "repos/${REPO}/automated-security-fixes" --silent
  # Secret scanning + push protection (blocks pushes that contain a recognised secret)
  api -X PATCH "repos/${REPO}" --silent --input - <<'JSON'
{"security_and_analysis": {
   "secret_scanning": {"status": "enabled"},
   "secret_scanning_push_protection": {"status": "enabled"}},
 "delete_branch_on_merge": true,
 "allow_merge_commit": false, "allow_rebase_merge": false, "allow_squash_merge": true,
 "has_wiki": false}
JSON
  # Optional extras (may not be available on every plan): report, do not fail.
  # The API can accept the request without enabling the feature, so read back the real state.
  for feature in secret_scanning_non_provider_patterns secret_scanning_validity_checks; do
    api -X PATCH "repos/${REPO}" --silent --input - >/dev/null 2>&1 <<JSON || true
{"security_and_analysis": {"${feature}": {"status": "enabled"}}}
JSON
    state="$(api "repos/${REPO}" --jq ".security_and_analysis.${feature}.status // \"n/a\"")"
    if [[ "${state}" == enabled ]]; then
      echo "  ${feature}: enabled"
    else
      echo "  ${feature}: ${state} (not offered for this repository/plan; optional)"
    fi
  done
  # Private vulnerability reporting (the "Report a vulnerability" button, see SECURITY.md)
  api -X PUT "repos/${REPO}/private-vulnerability-reporting" --silent
  # Actions: only allow-listed actions, and every action must be pinned to a full commit SHA
  api -X PUT "repos/${REPO}/actions/permissions" --silent \
    -F enabled=true -f allowed_actions=selected -F sha_pinning_required=true
  api -X PUT "repos/${REPO}/actions/permissions/selected-actions" --silent --input - <<JSON
{"github_owned_allowed": true, "verified_allowed": false, "patterns_allowed": ${ALLOWED_PATTERNS}}
JSON
  # GITHUB_TOKEN read-only by default; workflows cannot create or approve pull requests
  api -X PUT "repos/${REPO}/actions/permissions/workflow" --silent \
    -f default_workflow_permissions=read -F can_approve_pull_request_reviews=false
  # Workflows from forks need a maintainer's approval for every outside contributor
  api -X PUT "repos/${REPO}/actions/permissions/fork-pr-contributor-approval" --silent \
    -f approval_policy=all_external_contributors
  echo
fi

# ---- Verification ------------------------------------------------------------------------
fail=0
check() { # check <label> <actual> <expected>
  if [[ "$2" == "$3" ]]; then
    printf '  \033[32m✔\033[0m %-48s %s\n' "$1" "$2"
  else
    printf '  \033[31m✘\033[0m %-48s %s (want %s)\n' "$1" "$2" "$3"
    fail=1
  fi
}
repo_json="$(api "repos/${REPO}")"
sa() { jq -r ".security_and_analysis.$1.status // \"n/a\"" <<<"${repo_json}"; }
status_of() { api "$1" -i 2>/dev/null | head -1 | awk '{print $2}'; }

echo "Security settings of ${REPO}"
check "Repository visibility" "$(jq -r .visibility <<<"${repo_json}")" public
check "Dependabot alerts" "$([[ $(status_of "repos/${REPO}/vulnerability-alerts") == 204 ]] && echo enabled || echo disabled)" enabled
check "Dependabot security updates" "$(api "repos/${REPO}/automated-security-fixes" --jq 'if .enabled then "enabled" else "disabled" end')" enabled
check "Secret scanning" "$(sa secret_scanning)" enabled
check "Secret scanning push protection" "$(sa secret_scanning_push_protection)" enabled
check "Private vulnerability reporting" "$(api "repos/${REPO}/private-vulnerability-reporting" --jq 'if .enabled then "enabled" else "disabled" end')" enabled
perms="$(api "repos/${REPO}/actions/permissions")"
check "Actions: allowed actions" "$(jq -r .allowed_actions <<<"${perms}")" selected
check "Actions: require full-length commit SHA pins" "$(jq -r .sha_pinning_required <<<"${perms}")" true
sel="$(api "repos/${REPO}/actions/permissions/selected-actions")"
check "Actions: GitHub-owned actions allowed" "$(jq -r .github_owned_allowed <<<"${sel}")" true
check "Actions: all Marketplace 'verified' allowed" "$(jq -r .verified_allowed <<<"${sel}")" false
check "Actions: third-party allow-list" "$(jq -c .patterns_allowed <<<"${sel}")" "$(jq -c . <<<"${ALLOWED_PATTERNS}")"
wf="$(api "repos/${REPO}/actions/permissions/workflow")"
check "Default GITHUB_TOKEN permissions" "$(jq -r .default_workflow_permissions <<<"${wf}")" read
check "Actions can create/approve pull requests" "$(jq -r .can_approve_pull_request_reviews <<<"${wf}")" false
check "Fork PR workflows need approval" "$(api "repos/${REPO}/actions/permissions/fork-pr-contributor-approval" --jq .approval_policy)" all_external_contributors
check "CodeQL default setup (we use a workflow)" "$(api "repos/${REPO}/code-scanning/default-setup" --jq .state 2>/dev/null || echo n/a)" not-configured
check "Merge: squash only, delete branch on merge" "$(jq -r '"\(.allow_squash_merge)/\(.allow_merge_commit)/\(.allow_rebase_merge)/\(.delete_branch_on_merge)"' <<<"${repo_json}")" "true/false/false/true"
echo "  (info) secret scanning non-provider patterns: $(sa secret_scanning_non_provider_patterns), validity checks: $(sa secret_scanning_validity_checks)"
echo "  (info) repository secrets stored: $(api "repos/${REPO}/actions/secrets" --jq .total_count) (target: 0)"
echo "  (info) branch ruleset for main: added in Phase 4, once the pipeline's check names exist"
exit "${fail}"
