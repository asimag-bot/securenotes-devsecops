# Tool versions

Every tool, image and chart used by the project, with the version and how it is pinned.
Updated in each phase. "Checked" = date the version was looked up in the official source.

## Host (Phase 0, checked 2026-12-15)
| Tool | Version | Source |
|---|---|---|
| OS | Kali GNU/Linux Rolling 2025.2, kernel 6.12.25-amd64, x86_64 | — |
| git | 2.47.2 | Kali apt |
| Python | 3.13.3 | Kali apt |
| pip | 25.1.1 | Kali apt |
| pipx | 1.7.1 | Kali apt |
| Docker Engine | 28.5.2 (`docker.io` 28.5.2+dfsg4-3) | Kali apt |
| Docker buildx | 0.29.1 | Kali apt |
| containerd (Docker's) | 2.1.9 | Kali apt |
| runc | 1.3.5 | Kali apt |
| GitHub CLI (gh) | 2.107.0 (2026-12-10) | cli.github.com official apt repo, key fingerprints verified |
| jq | 1.8.2 | Kali apt |
| Docker Compose plugin | 2.40.3 (`docker-compose` 2.40.3-3) | Kali apt |

## Application runtime (Phase 1, checked 2026-12-15 on PyPI)
Locked with hashes in `requirements.txt` (runtime) and `requirements-dev.txt` (dev/CI tools),
compiled with pip-tools 7.7.0 on Python 3.15. Only the top-level packages are listed here.

| Package | Version | Why this version |
|---|---|---|
| Python | 3.15 (local 3.15.2 Kali apt; container 3.15.3) | Newest CPython for which every compiled dependency (markupsafe, sqlalchemy, psycopg-binary, cffi, argon2-cffi-bindings abi3) ships binary wheels |
| Flask | 3.1.3 | latest |
| SQLAlchemy | 2.1.10 | latest 2.x (used directly; Flask-SQLAlchemy 3.1.1 predates SQLAlchemy 2.1) |
| psycopg (+ psycopg-binary) | 3.3.10 | latest; binary wheel bundles libpq |
| argon2-cffi | 25.1.0 (bindings 26.2.0) | latest |
| Flask-WTF / WTForms | 1.3.0 / 3.3.2 | latest |
| Flask-Limiter / limits | 4.1.1 / 5.8.0 | latest |
| gunicorn | 27.0.1 | latest (control socket — new in 25.1 — disabled) |
| prometheus-flask-exporter / prometheus-client | 0.23.2 / 0.27.0 | latest |

| Dev tool | Version |
|---|---|
| pip | 26.3.1 (bootstrapped from a sha256-pinned 26.3 wheel, see `scripts/dev-setup.sh`) |
| pip-tools | 7.7.0 |
| pytest / pytest-cov / coverage | 9.2.0 / 7.1.0 / 7.18.0 |
| ruff | 0.17.7 |
| pip-audit | 2.10.1 |
