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

## Container images (Phase 2, checked 2026-12-15) — all pinned by digest
| Image | Tag | Digest (index) | Used for |
|---|---|---|---|
| python | 3.15.3-slim-trixie | `sha256:b70a7fb3e60ceaf202ec9643be7d05cfddd334840ec58c54cda64242d743e41d` | app base (builder + runtime) |
| postgres | 19.0-alpine3.25 | `sha256:5ff02674c0b20dbb699e58729e56619dec69c9f3f691f303b629c0326f552c89` | database (compose, later k8s) |
| docker/dockerfile | 1.29.0 | `sha256:572cebbc2b15e6f84c077742952674889cb63cd5e9b80abdffcbe587b6f19183` | BuildKit syntax frontend |
| ghcr.io/aquasecurity/trivy | 0.77.0 (released 2026-12-01, immutable release) | `sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36` | image/fs/config scanning; signature verified: `reusable-release.yaml@refs/tags/v0.77.0` |
| hadolint/hadolint | v2.16.1 | `sha256:e34c5043282e5d76212d5aff8e0cf002fb9348d6ccf19bd487b4a4675a16ff6d` | Dockerfile lint |
| bridgecrew/checkov | 3.4.15 | `sha256:acd111fb24e3d81856817aa2fbd113f39f0d40fcc895fb7670e5421731a053bc` | IaC misconfiguration |

## Host CLI tools (installed by `scripts/install-tools.sh` into ~/.local/bin)
| Tool | Version | Verification |
|---|---|---|
| cosign | v3.1.6 (immutable release 2026-11-25) | sha256 `318a99ad…94c6` pinned + `gh release verify-asset` |

## Phase 3 — pre-commit and repository tooling (checked 2026-12-15)
| Tool | Version / pin | Notes |
|---|---|---|
| pre-commit | 4.7.0 | in `requirements-dev.txt` (hashed) |
| pre-commit-hooks | v6.0.0 → `3e8a8703264a2f4a69428a0aa4dcb512790b2c8c` | frozen with `pre-commit autoupdate --freeze` |
| ruff-pre-commit | v0.17.7 → `38633d9dcfcefeec97cfd6ca7d3466f08dd696d4` | same Ruff as `requirements-dev.txt` |
| shellcheck-py | v0.11.0.1-1 → `a6564f5d57444e123433a5c9af733e3975c77229` | ShellCheck 0.11.0 |
| zizmor-pre-commit | v1.33.1 → `c7d31dc612dffdd4d3b2f2b88b9660d3ab057ee8` | GitHub Actions security linter |
| ghcr.io/gitleaks/gitleaks | v8.30.1 `sha256:c00b6bd0aeb3071cbcb79009cb16a60dd9e0a7c60e2be9ab65d25e6bc8abbb7f` | same digest on GHCR and Docker Hub; local hook + CI |
| Dependabot | ecosystems pip, docker, docker-compose, github-actions, pre-commit | weekly, grouped, 7-day cooldown (docs checked 2026-12-15) |
