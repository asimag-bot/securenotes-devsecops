#!/usr/bin/env bash
# smoke-test.sh — end-to-end check of a RUNNING SecureNotes instance (local, compose or cluster).
#
# Usage: scripts/smoke-test.sh [BASE_URL] [METRICS_URL]
#   BASE_URL     default http://127.0.0.1:8080
#   METRICS_URL  optional, e.g. http://127.0.0.1:9200/metrics (internal metrics port)
#   INSECURE=1   accept a self-signed certificate (cluster ingress with the local CA)
#
# Creates two throwaway users with random passwords (never printed). Exit code 1 on any failure.
set -euo pipefail

BASE="${1:-http://127.0.0.1:8080}"
BASE="${BASE%/}"
METRICS="${2:-}"
CURL=(curl -sS --max-time 15)
[[ "${INSECURE:-0}" == "1" ]] && CURL+=(-k)

work="$(mktemp -d)"
trap 'rm -rf "${work}"' EXIT
jar_a="${work}/a.jar"
jar_b="${work}/b.jar"
pass_count=0
fail_count=0

rand() { head -c 32 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c "$1"; }
user_a="smoke_a_$(rand 8 | tr '[:upper:]' '[:lower:]')"
user_b="smoke_b_$(rand 8 | tr '[:upper:]' '[:lower:]')"
password="$(rand 24)-Pw"

check() { # check <description> <expected> <actual>
  if [[ "$2" == "$3" ]]; then
    printf '  \033[32mPASS\033[0m  %s\n' "$1"
    pass_count=$((pass_count + 1))
  else
    printf '  \033[31mFAIL\033[0m  %s (expected %s, got %s)\n' "$1" "$2" "$3"
    fail_count=$((fail_count + 1))
  fi
}
contains() { # contains <description> <needle> <haystack>
  if grep -qF -- "$2" <<<"$3"; then check "$1" yes yes; else check "$1" yes no; fi
}
status() { # status <jar> <method> <path> [curl args...] -> HTTP status code
  local jar="$1" method="$2" path="$3"
  shift 3
  "${CURL[@]}" -o /dev/null -w '%{http_code}' -b "${jar}" -c "${jar}" -X "${method}" \
    -e "${BASE}${path}" "$@" "${BASE}${path}"
}
csrf() { # csrf <jar> <path> -> token from the rendered form
  "${CURL[@]}" -b "$1" -c "$1" "${BASE}$2" |
    grep -o 'name="csrf_token"[^>]*value="[^"]*"' | head -1 | sed 's/.*value="//; s/"$//'
}
post_form() { # post_form <jar> <path> <form fields...> -> status code (CSRF token added)
  local jar="$1" path="$2" token
  shift 2
  token="$(csrf "${jar}" "${path}")"
  local args=(--data-urlencode "csrf_token=${token}")
  for field in "$@"; do args+=(--data-urlencode "${field}"); done
  status "${jar}" POST "${path}" "${args[@]}"
}

echo "SecureNotes smoke test against ${BASE}"
echo "== Probes"
check "GET /healthz returns 200" 200 "$("${CURL[@]}" -o /dev/null -w '%{http_code}' "${BASE}/healthz")"
check "GET /readyz returns 200 (database reachable)" 200 \
  "$("${CURL[@]}" -o /dev/null -w '%{http_code}' "${BASE}/readyz")"

echo "== Security headers"
headers="$("${CURL[@]}" -D - -o /dev/null "${BASE}/login" | tr -d '\r')"
contains "Content-Security-Policy with default-src 'none'" "content-security-policy: default-src 'none'" "${headers,,}"
contains "X-Content-Type-Options: nosniff" "x-content-type-options: nosniff" "${headers,,}"
contains "X-Frame-Options: DENY" "x-frame-options: deny" "${headers,,}"
contains "Referrer-Policy: same-origin" "referrer-policy: same-origin" "${headers,,}"
contains "Permissions-Policy present" "permissions-policy:" "${headers,,}"
contains "Cache-Control: no-store" "cache-control: no-store" "${headers,,}"
if [[ "${BASE}" == https://* ]]; then
  contains "Strict-Transport-Security (HTTPS)" "strict-transport-security: max-age=" "${headers,,}"
fi

echo "== Authentication"
check "anonymous GET /notes redirects to login" 302 "$(status "${jar_a}" GET /notes)"
check "register user A" 302 \
  "$(post_form "${jar_a}" /register "username=${user_a}" "password=${password}" "confirm=${password}")"
check "login with a wrong password is refused (200 + generic error)" 200 \
  "$(post_form "${jar_a}" /login "username=${user_a}" "password=wrong-${password}")"
check "login user A" 302 "$(post_form "${jar_a}" /login "username=${user_a}" "password=${password}")"
check "POST without CSRF token is rejected" 400 \
  "$(status "${jar_a}" POST /notes/new --data-urlencode 'title=no token')"

echo "== Notes"
token="$(csrf "${jar_a}" /notes/new)"
location="$("${CURL[@]}" -o /dev/null -w '%{redirect_url}' -b "${jar_a}" -c "${jar_a}" \
  -e "${BASE}/notes/new" --data-urlencode "csrf_token=${token}" \
  --data-urlencode 'title=Smoke <script>alert(1)</script>' \
  --data-urlencode 'body=created by the smoke test' "${BASE}/notes/new")"
note_path="/${location#*://*/}"
check "create note redirects to /notes/<id>" yes "$([[ "${note_path}" =~ ^/notes/[0-9]+$ ]] && echo yes || echo no)"
page="$("${CURL[@]}" -b "${jar_a}" "${BASE}${note_path}")"
contains "note page shows the note" "created by the smoke test" "${page}"
contains "HTML in the title is escaped (no XSS)" "&lt;script&gt;alert(1)&lt;/script&gt;" "${page}"
page="$("${CURL[@]}" -b "${jar_a}" "${BASE}/notes?q=smoke+test")"
contains "search finds the note" "1 result(s)" "${page}"
page="$("${CURL[@]}" -b "${jar_a}" --get --data-urlencode "q=' OR '1'='1" "${BASE}/notes")"
contains "SQL injection string in search is treated as text" "0 result(s)" "${page}"

echo "== Object-level authorisation"
post_form "${jar_b}" /register "username=${user_b}" "password=${password}" "confirm=${password}" >/dev/null
post_form "${jar_b}" /login "username=${user_b}" "password=${password}" >/dev/null
check "user B gets 404 for user A's note" 404 "$(status "${jar_b}" GET "${note_path}")"
check "user B gets 404 editing user A's note" 404 "$(status "${jar_b}" GET "${note_path}/edit")"

echo "== Metrics"
check "no /metrics on the public app port" 404 "$(status "${jar_a}" GET /metrics)"
if [[ -n "${METRICS}" ]]; then
  metrics="$("${CURL[@]}" "${METRICS}")"
  contains "internal port: request latency by endpoint/status" 'flask_http_request_duration_seconds_count{endpoint="notes.view"' "${metrics}"
  contains "internal port: login failure counter" "securenotes_login_failures_total" "${metrics}"
  contains "internal port: rate-limit counter" "securenotes_rate_limit_hits_total" "${metrics}"
fi

echo
echo "Result: ${pass_count} passed, ${fail_count} failed"
[[ ${fail_count} -eq 0 ]]
