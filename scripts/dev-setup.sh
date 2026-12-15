#!/usr/bin/env bash
# dev-setup.sh — create the local Python virtualenv (.venv) for development and tests.
#
# Why pip is bootstrapped by hand: Kali's python3.15 package runs `ensurepip` with Debian's
# bundled pip 25.1.1 wheel, which fails on Python 3.15. So we create the venv without pip and
# install a pinned pip wheel whose SHA-256 is fixed below (from PyPI, checked 2026-12-15).
# pip 26.3 is the newest pip that pip-tools 7.7.0 supports.
#
# Usage: ./scripts/dev-setup.sh          (idempotent; re-run after requirements change)
set -euo pipefail

cd "$(dirname "$0")/.."

PY="${PY:-python3.15}"
PIP_VERSION="26.3"
PIP_WHEEL="pip-26.3-py3-none-any.whl"
PIP_URL="https://files.pythonhosted.org/packages/07/25/ee8c38ae72d66b844ce8eb9711ba905dba21ca1a8a0c960057c41cd23337/${PIP_WHEEL}"
PIP_SHA256="f3b60b20ffaadd4415ed7957212a38ac63fa4c5fa375bd0f4a797777940fad13"
PIP_TOOLS_VERSION="7.7.0"

if [[ ! -x .venv/bin/python ]]; then
  echo "==> Creating .venv with ${PY}"
  "${PY}" -m venv --without-pip .venv
fi

# Only when the venv has no pip at all; afterwards pip itself is hash-pinned in requirements-dev.txt.
if ! .venv/bin/python -m pip --version >/dev/null 2>&1; then
  echo "==> Bootstrapping pip ${PIP_VERSION} (sha256-verified)"
  tmp="$(mktemp -d)"
  trap 'rm -rf "${tmp}"' EXIT
  curl -fsSL --max-time 60 -o "${tmp}/${PIP_WHEEL}" "${PIP_URL}"
  echo "${PIP_SHA256}  ${tmp}/${PIP_WHEEL}" | sha256sum -c --quiet -
  # A pip wheel can run itself: python <wheel>/pip install <wheel>
  .venv/bin/python "${tmp}/${PIP_WHEEL}/pip" install --quiet --no-index "${tmp}/${PIP_WHEEL}"
fi

if [[ -f requirements-dev.txt ]]; then
  echo "==> Installing hash-pinned dev + runtime dependencies"
  .venv/bin/python -m pip install --quiet --require-hashes -r requirements.txt -r requirements-dev.txt
else
  # First run only: the lock files do not exist yet, so install pip-tools to create them.
  echo "==> No lock files yet: installing pip-tools ${PIP_TOOLS_VERSION} to create them"
  .venv/bin/python -m pip install --quiet "pip-tools==${PIP_TOOLS_VERSION}"
fi

.venv/bin/python --version
.venv/bin/python -m pip --version
