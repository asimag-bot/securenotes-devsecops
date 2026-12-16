# Screenshot checklist

All images live in `docs/screenshots/NN-name.png` and are referenced from `docs/report.md`.
**Scope:** the SAST + SCA pipeline and its scenarios (user decision, 2026-12-16). Screenshots of
DAST, the Kubernetes runtime and monitoring were dropped (see "Removed" below).

- **Auto** = Claude captures it with `scripts/evidence/capture.sh` (terminal output rendered as an
  image; a plain-text copy is saved in `docs/evidence/NN-name.txt`) or with a headless browser.
- **Auto (browser)** = a headless Chromium in a digest-pinned container opens a **public** GitHub
  page (no login) and saves it (`scripts/evidence/web-capture.sh`).
- **You** = needs your GitHub login: take it yourself (Kali: `Shift+PrtSc` or *Applications →
  Accessories → Screenshot*), save it under the exact file name below.

Status: ✅ captured · ⏳ not captured yet · 👤 waiting for you

## Auto — Claude captures these
| # | File | What must be visible | How | Status |
|---|---|---|---|---|
| 01 | `01-repo-home.png` | Repo home with README and badges | Auto (browser): `https://github.com/asimag-bot/securenotes-devsecops` | ✅ |
| 02 | `02-pipeline-green.png` | Pipeline graph, all jobs green on main | Auto (browser): Actions → DevSecOps Pipeline → latest `main` run | ✅ |
| 03 | `03-security-gate-summary.png` | Security gate table of the latest `main` run | Auto (terminal): `scripts/evidence/gate-table.sh <run-id>` rebuilds the table from the gate job's own input — GitHub shows the rendered job summary only to signed-in users (optional: Actions → latest run → scroll down) | ✅ |
| 13 | `13-cosign-verify.png` | `cosign verify` of the published image | Auto (terminal) — only if the main run published | ✅ |
| 14 | `14-gh-attestation-verify.png` | `gh attestation verify` output | Auto (terminal) — only if the main run published | ✅ |
| 15 | `15-sbom-excerpt.png` | SBOM excerpt | Auto (terminal) — only if the main run published | ✅ |
| 17 | `17-precommit-blocks-secret.png` | pre-commit hook blocking a secret (gitleaks: github-pat + custom rule) | Auto | ✅ |
| 39 | `39-sast-pr-findings.png` | SAST demo PR #2: gate table + Semgrep/Ruff findings | Auto (terminal) | ✅ |
| 40 | `40-sca-pr-findings.png` | SCA demo PR #3: gate table + pip-audit findings | Auto (terminal) | ✅ |
| 41 | `41-branch-ruleset.png` | `scripts/github-rulesets.sh`: rules enforced on `main` | Auto (terminal) | ✅ |

## You — needs your GitHub login (after the demo PRs have run)
| # | File | What must be visible | Where (click path) | Status |
|---|---|---|---|---|
| 04 | `04-vulnerable-pr-blocked.png` | SAST demo PR: red checks + "Merging is blocked" | Repo → **Pull requests** → **#2 DEMO (SAST)** → **Conversation** tab → scroll to the bottom (merge box) | 👤 |
| 05 | `05-pr-code-scanning-annotations.png` | Code scanning annotations on the PR diff | PR #2 → **Files changed** → `app/notes.py` (annotations next to the new route) | 👤 |
| 06 | `06-code-scanning-by-tool.png` | Code scanning results grouped by tool | Repo → **Security** → **Code scanning** → open the **Tool** filter (shows each tool); for the demo findings type `branch:demo/sast-sql-injection` in the search box | 👤 |
| 08 | `08-secret-scanning-settings.png` | Secret scanning + push protection enabled | Repo → **Settings** → left menu **Security** → **Advanced Security** → scroll to **Secret Protection** (shows *Push protection: Enabled*; Dependabot and *Private vulnerability reporting* are on the same page). Zoom out (Ctrl −) to fit. | 👤 |
| 09 | `09-actions-settings.png` | SHA pinning required, read-only token | Repo → **Settings** → **Actions** → **General**: section *Actions permissions* (allow-list + ☑ *Require actions to be pinned to a full-length commit SHA*) and section *Workflow permissions* (◉ *Read repository contents and packages permissions*, ☐ *Allow GitHub Actions to create and approve pull requests*). Zoom out to get both in one shot, or take 09a/09b. | 👤 |
| 42 | `42-sca-pr-blocked.png` | SCA demo PR: red checks + "Merging is blocked" | Repo → **Pull requests** → **#3 DEMO (SCA)** → **Conversation** tab → scroll to the bottom | 👤 |

## Optional
| # | File | What | Who / where |
|---|---|---|---|
| 07 | `07-dependabot.png` | Dependabot alerts or PRs | You: Security → Dependabot |
| 11 | `11-ghcr-package.png` | GHCR package page | Auto (browser) if the package is public: repo home → Packages |
| 12 | `12-attestations.png` | Artifact attestations page | Auto (browser): Actions → Attestations |

## Removed (scope cut)
- **10** ruleset page → covered by **41** (the same ruleset read back from the API).
- **16** ZAP summary → no DAST (decision 2026-12-16).
- **18–30** Kubernetes runtime, Argo CD, Kyverno admission, NetworkPolicy, app via ingress,
  monitoring, Falco, kube-bench, Scorecard → out of scope.

## Extra evidence (not in the brief's list, useful in the report)
| # | File | What | Phase | Status |
|---|---|---|---|---|
| 31 | `31-unit-tests-coverage.png` | ruff clean + 54 tests passing, 98 % coverage (gate 80 %) | 1 | ✅ |
| 32 | `32-security-tests.png` | The 18 security tests by name, all passing | 1 | ✅ |
| 33 | `33-gh-auth-status.png` | GitHub CLI logged in via browser OAuth; token kept in the OS keyring and shown masked; scopes incl. `workflow` | 0 | ✅ |
| 34 | `34-host-check.png` | `scripts/host-check.sh`: 8 GB RAM, cgroup v2, BTF present, ports 80/443/6443 free, docker without sudo, git identity | 0 | ✅ |
| 35 | `35-compose-hardening.png` | Compose stack: uid 10001, read-only rootfs, caps dropped, secrets as files, localhost-only ports | 2 | ✅ |
| 36 | `36-container-scans.png` | Hadolint clean, Checkov 80/0, Trivy signature verified, 0 fixable HIGH/CRITICAL | 2 | ✅ |
| 37 | `37-smoke-test-compose.png` | 24/24 live checks against the compose stack with PostgreSQL 19 | 2 | ✅ |
| 38 | `38-github-settings-api.png` | All repo security settings read back via the GitHub API (16/16 ✔) | 3 | ✅ |
