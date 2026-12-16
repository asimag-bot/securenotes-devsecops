#!/usr/bin/env bash
# precommit-blocks-secret.sh — prove the pre-commit hook stops a secret before it is committed.
#
# Creates a file with a FAKE GitHub token and a fake DB password (random, generated now — not
# real credentials), stages it, tries to commit, and shows that the commit is rejected.
# The file is always removed and unstaged afterwards. Needs a clean index (nothing staged).
set -euo pipefail
cd "$(dirname "$0")/../.."

git diff --cached --quiet || { echo "Index not clean: commit or unstage your changes first." >&2; exit 2; }
[[ -x .git/hooks/pre-commit ]] || { echo "Run: .venv/bin/pre-commit install" >&2; exit 2; }

file="leaked-credentials.yaml"
cleanup() { git reset -q -- "${file}" 2>/dev/null || true; rm -f "${file}"; }
trap cleanup EXIT

rand() { python3 -c "import secrets,string,sys; a=string.ascii_letters+string.digits; print(''.join(secrets.choice(a) for _ in range(int(sys.argv[1]))))" "$1"; }
cat >"${file}" <<YAML
# a developer accidentally adds credentials
github_token: ghp_$(rand 36)
DB_PASSWORD: $(rand 24)
YAML

head_before="$(git rev-parse HEAD)"
echo "\$ git add ${file} && git commit -m 'add deploy config'"
git add "${file}"
set +e
git commit -m "add deploy config" 2>&1
rc=$?
set -e
echo
if [[ ${rc} -ne 0 && "$(git rev-parse HEAD)" == "${head_before}" ]]; then
  printf '\033[32mBLOCKED:\033[0m commit rejected (exit %s), HEAD unchanged — the secret never entered git history.\n' "${rc}"
else
  printf '\033[31mNOT BLOCKED\033[0m — investigate the pre-commit setup!\n'
  exit 1
fi
