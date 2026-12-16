#!/usr/bin/env bash
# pr-findings.sh — one readable view of a demo pull request: the merge state GitHub reports, the
# required checks, the lines it adds, the code-scanning alerts that are NEW in it (not on main) and
# pip-audit on its requirements (if it changes them). Read-only (GitHub API + local pip-audit).
# Usage: scripts/evidence/pr-findings.sh <pr-number>
set -euo pipefail
cd "$(dirname "$0")/../.."
REPO="${REPO:-asimag-bot/securenotes-devsecops}"
pr="$1"

state=UNKNOWN
for _ in 1 2 3 4 5 6; do   # GitHub recomputes the merge state after every push to main
  state="$(gh pr view "${pr}" --repo "${REPO}" --json mergeStateStatus --jq .mergeStateStatus 2>/dev/null)"
  [[ "${state}" != UNKNOWN ]] && break
  sleep 5
done
branch="$(gh pr view "${pr}" --repo "${REPO}" --json headRefName --jq .headRefName 2>/dev/null)"
gh pr view "${pr}" --repo "${REPO}" --json number,title --jq '"PR #\(.number): \(.title)"' 2>/dev/null
echo "Merge state reported by GitHub: ${state}"
echo
echo "-- Required checks (ruleset on main) --"
{ gh pr checks "${pr}" --repo "${REPO}" --required 2>/dev/null || true; } |
  awk -F'\t' '{printf "  %-18s %s\n", $1, ($2 == "fail" ? "✘ fail" : ($2 == "pass" ? "✔ pass" : $2))}'
echo
echo "-- Lines added by the PR --"
gh pr diff "${pr}" --repo "${REPO}" 2>/dev/null |
  awk '/^\+\+\+ b\// {f = substr($0, 7); next}
       /^\+/ && length($0) > 1 && !/--hash=/ {printf "  %-17s + %s\n", f, substr($0, 2)}'
echo
echo "-- Code-scanning alerts that are NEW in this PR (not on main) --"
alerts() {
  gh api --paginate "repos/${REPO}/code-scanning/alerts?ref=$1&state=open&per_page=100" 2>/dev/null \
    --jq '.[] | "\(.tool.name)|\(.rule.id | split(".") | last)|\(.rule.security_severity_level // .rule.severity)|\(.most_recent_instance.location.path):\(.most_recent_instance.location.start_line)"'
}
comm -13 <(alerts refs/heads/main | sort -u) <(alerts "refs/pull/${pr}/merge" | sort -u) |
  awk -F'|' '{printf "  %-11s %-24s %-8s %s\n", $1, $2, $3, $4}'
if gh pr diff "${pr}" --repo "${REPO}" --name-only 2>/dev/null | grep -qx 'requirements.txt'; then
  echo
  echo "-- pip-audit on the PR's requirements.txt (what the SCA job runs) --"
  tmp="$(mktemp)"
  trap 'rm -f "${tmp}"' EXIT
  gh api "repos/${REPO}/contents/requirements.txt?ref=${branch}" --jq .content | base64 -d >"${tmp}"
  { .venv/bin/pip-audit -r "${tmp}" --require-hashes --disable-pip --progress-spinner off -f json 2>/dev/null || true; } |
    jq -r '[.dependencies[] | .name as $n | .version as $v | .vulns[]?
            | "  \($n) \($v)  \(.id)  \((.aliases // []) | map(select(startswith("CVE"))) | join(","))  -> fixed in \(.fix_versions | join(", "))"]
           | unique[]'
fi
