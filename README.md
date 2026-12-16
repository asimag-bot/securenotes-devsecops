# SecureNotes — a secure-by-design DevSecOps pipeline

[![DevSecOps Pipeline](https://github.com/asimag-bot/securenotes-devsecops/actions/workflows/devsecops.yml/badge.svg?branch=main)](https://github.com/asimag-bot/securenotes-devsecops/actions/workflows/devsecops.yml)
[![CodeQL](https://github.com/asimag-bot/securenotes-devsecops/actions/workflows/codeql.yml/badge.svg?branch=main)](https://github.com/asimag-bot/securenotes-devsecops/actions/workflows/codeql.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

> 📄 **[Project report](docs/report.md)** — scope, pipeline, the SAST and SCA scenarios, results.

SecureNotes is a small Flask + PostgreSQL note-taking web app. The app is deliberately simple;
the project is about **how it is built, checked and shipped securely**: every change goes through
automated **SAST** and **SCA** checks, a single security gate decides, and only a change that
passed it can be merged and published as a signed image.

```mermaid
flowchart LR
  dev[Developer] -->|pre-commit:<br/>gitleaks, ruff,<br/>hadolint, shellcheck| pr[Pull request]
  pr --> ci[GitHub Actions<br/>security pipeline<br/>+ CodeQL]
  ci -->|SAST, SCA, secrets,<br/>IaC, tests, image scan| gate{Security gate}
  gate -->|pass + ruleset| main[merge to main]
  main --> img[Signed image + SBOM<br/>+ provenance in GHCR]
  img --> gitops[gitops branch<br/>image digest]
  gitops -.->|not in this delivery| k8s[Kubernetes runtime:<br/>Argo CD, Kyverno]
```

**Scope of this delivery:** SAST + SCA pipeline and its scenarios. Not included: DAST, the
Kubernetes runtime (k3s, Argo CD, Kyverno admission, Sealed Secrets) and monitoring
(Prometheus/Grafana, Falco) — see the [report](docs/report.md#1-goal-and-scope).

## Security controls at a glance

| Layer | Controls |
|---|---|
| Application | Argon2id passwords, CSRF on every form, strict CSP and security headers, `__Host-` session cookie, login rate limiting, per-user authorization (no IDOR), parameterised SQL, JSON security logs, Prometheus metrics |
| Dependencies | Python deps pinned with hashes, every image pinned by digest, every Action pinned by commit SHA, Dependabot with a 7-day cooldown |
| Container | Multi-stage build, non-root uid 10001, read-only root filesystem, all capabilities dropped, no pip/setuid binaries, health check |
| Developer laptop | pre-commit: Gitleaks, Ruff, Hadolint, ShellCheck, zizmor, pin checks |
| CI/CD | **SAST:** Semgrep, CodeQL, Gitleaks (secrets), Checkov, Hadolint, kubeconform, zizmor, actionlint, Kyverno CLI · **SCA:** pip-audit, Trivy (dependencies + image), Syft SBOM — SARIF to code scanning, one security gate |
| Supply chain | Keyless cosign signatures, SBOM (Syft) and SLSA provenance attestations, zero stored secrets, branch rulesets |
| Runtime | *Out of scope for this delivery.* Kubernetes manifests and Kyverno policies are in `deploy/` and validated in CI, but not deployed; no DAST, no runtime monitoring |

## Run it locally

Requirements: Docker with Compose v2, Python 3.15 (for tests).

```bash
scripts/dev-setup.sh                 # venv with hash-pinned dependencies
.venv/bin/pytest                     # 57 tests incl. security tests, coverage ≥ 80 %
scripts/gen-env.sh                   # random credentials into .secrets/ (gitignored)
docker compose up -d --build         # postgres + one-shot schema init + app
scripts/smoke-test.sh http://127.0.0.1:8080 http://127.0.0.1:9200/metrics
scripts/scan-local.sh                # Hadolint, Checkov, Trivy (same pinned images as CI)
```

The app listens on <http://127.0.0.1:8080> (metrics on `127.0.0.1:9200`, both localhost only).

Install the git hooks once: `.venv/bin/pre-commit install`.

## Repository layout

| Path | What |
|---|---|
| `app/`, `tests/` | Flask application and its pytest suite |
| `Dockerfile`, `docker-compose.yml`, `gunicorn.conf.py` | Container image and local stack |
| `.github/` | Workflows (DevSecOps pipeline, CodeQL) and Dependabot |
| `deploy/` | Kubernetes manifests and Kyverno policies (validated in CI; not deployed in this delivery) |
| `scripts/` | Setup, scans, checks, demos and evidence capture — all idempotent |
| `docs/` | [Report](docs/report.md), [accepted risks](docs/accepted-risks.md), [tool versions](docs/versions.md), [screenshots](docs/SCREENSHOTS.md) |
| [`PROGRESS.md`](PROGRESS.md) | Build log: what is done, decisions, deviations |

## Security

See [SECURITY.md](SECURITY.md) to report a vulnerability (private reporting is enabled).

## License

[MIT](LICENSE)
