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
| postgres | 19.0-alpine3.25 | `sha256:5ff02674c0b20dbb699e58729e56619dec69c9f3f691f303b629c0326f552c89` | database (docker compose) |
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

## Phase 4 — GitHub Actions (resolved with `gh api` from the official repos, 2026-12-15)
| Action | Version | Commit SHA |
|---|---|---|
| actions/checkout | v7.0.1 | `3d3c42e5aac5ba805825da76410c181273ba90b1` |
| actions/upload-artifact | v7.0.2 | `cf430e030ddbb5b0abf93d22962f4752f3646cd9` |
| actions/download-artifact | v8.0.2 | `9000827ccba6bdab643e8b6fd33ac0654aef8333` |
| actions/cache | v6.1.0 | `55cc8345863c7cc4c66a329aec7e433d2d1c52a9` |
| actions/setup-python | v7.1.0 | `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` (Python 3.15) |
| actions/attest-build-provenance | v4.2.2 | `4d101475d8b20a2381f78447822ac1eab6504dd8` (composite; uses actions/attest by SHA) |
| github/codeql-action (init, analyze, upload-sarif) | v4.39.7 | `536ab0cf61cdc964bbc218ac93b5274e7c297b2c` |
| docker/setup-buildx-action | v4.4.1 | `f87e5991a6d7451dcb8d9637bfbc97413f497069` (runner's preinstalled buildx) |
| docker/build-push-action | v7.4.0 | `c3c9e263c25d99ce0380d002d59b67737d91b0dc` |
| docker/login-action | v4.8.0 | `8aa5831fb8d48d8f76594c7ddde61ae58019f550` |
| sigstore/cosign-installer | v4.1.4 | `881c63bd87e38389154debd8331404ce7ca8a3ab` (installs cosign v3.1.6) |

## Phase 4 — scanner and tool images (all in `scripts/lib/images.env`, pinned by digest)
| Image | Version | Digest |
|---|---|---|
| semgrep/semgrep | 1.189.0 | `sha256:2408c330d17e5454690bb878ecbe48161ca20dca131c763128f0dc4b01e27d40` |
| ghcr.io/anchore/syft | v1.57.2 | `sha256:e97e20b6e6d1699c60296b66ab337941724f9bd06ac279d893eda89601fc4b2a` |
| ghcr.io/zizmorcore/zizmor | 1.33.1 | `sha256:ecd3ffe6158de1322e05a044ed43749bee12b1dccb7e1a7859bc6ac4b2a1c516` |
| rhysd/actionlint | 1.7.12 | `sha256:b1934ee5f1c509618f2508e6eb47ee0d3520686341fec936f3b79331f9315667` |
| moby/buildkit | v0.35.2 | `sha256:806a47f64ca083ba5729962932a9a5221cce2caf09948e20e671161835091f0c` |

Evidence-only images (local screenshots and the diagram; not used by the pipeline):

| Image | Version | Digest |
|---|---|---|
| mcr.microsoft.com/playwright/python | v1.66.0-noble (headless Chromium for `web-capture.sh`) | `sha256:3bf4f79ee1a783259b966e0b6f5ec2275c50090afdcb08b12bb4cc03d53396d0` |
| ghcr.io/mermaid-js/mermaid-cli/mermaid-cli | 12.0.0 (`mmdc --version`; published only as `:latest`, checked 2026-12-16) | `sha256:18938e53497376d524e04b1fc0bf7b6d61a491ce9ff7032bb2855d57155acb10` |

**How pins are updated.** Dependabot updates the Actions SHAs, the Dockerfile/compose images,
Python hashes and pre-commit hooks. It cannot see `scripts/lib/images.env`, so those scanner
digests are updated by hand: look up the new release in the tool's official repo, resolve the
digest (`docker buildx imagetools inspect <image>:<tag>`), verify the signature where the
project signs its images (Trivy, Syft: `cosign verify …`), edit `images.env` (and the two
copies in `.pre-commit-config.yaml` for Gitleaks/Hadolint) and open a PR — `check-pins.sh` and
the whole pipeline then run against the new versions before anything merges.
