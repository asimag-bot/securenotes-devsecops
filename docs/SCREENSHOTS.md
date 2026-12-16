# Screenshot checklist

All images live in `docs/screenshots/NN-name.png` and are referenced from `docs/report.md`.

- **Auto** = Claude captures it with `scripts/evidence/capture.sh` (terminal output rendered as an
  image; a plain-text copy is saved in `docs/evidence/NN-name.txt`) or with a headless browser.
- **Auto (browser)** = a headless Chromium in a digest-pinned container opens the page and saves it
  (public GitHub pages without login; local UIs through `kubectl port-forward`).
- **You** = needs your GitHub login or your own browser: take it yourself (Kali: `Shift+PrtSc`
  or *Applications → Accessories → Screenshot*), save it under the exact file name below.

Status: ✅ captured · ⏳ phase not reached yet · 👤 waiting for you

## GitHub (brief §7)
| # | File | What must be visible | Who | Where | Status |
|---|---|---|---|---|---|
| 01 | `01-repo-home.png` | Repo home with README and badges | Auto (browser, public page) — you only if it needs your login | `https://github.com/asimag-bot/securenotes-devsecops` | ⏳ |
| 02 | `02-pipeline-green.png` | Pipeline graph, all jobs green on main | Auto (browser, public page) — you only if it needs your login | Actions → DevSecOps Pipeline → latest main run | ⏳ |
| 03 | `03-security-gate-summary.png` | Security gate summary table | Auto (browser, public page) — you only if it needs your login | same run → scroll to the job summary | ⏳ |
| 04 | `04-vulnerable-pr-blocked.png` | Vulnerable PR: failed checks + "Merging is blocked" | You | Pull requests → demo PR → bottom of Conversation tab | ⏳ |
| 05 | `05-pr-code-scanning-annotations.png` | Code scanning annotations on the PR diff | You | demo PR → Files changed | ⏳ |
| 06 | `06-code-scanning-by-tool.png` | Security → Code scanning, filtered/grouped by tool | You | Security → Code scanning → Tool filter | ⏳ |
| 07 | `07-dependabot.png` | Dependabot alerts or PRs | You | Security → Dependabot / Pull requests | ⏳ |
| 08 | `08-secret-scanning-settings.png` | Secret scanning + push protection enabled | You | Repo → **Settings** → left menu **Security** → **Advanced Security** → scroll to **Secret Protection** (shows *Push protection: Enabled*; Dependabot and *Private vulnerability reporting* are on the same page). Zoom out (Ctrl −) to fit. | ⏳ |
| 09 | `09-actions-settings.png` | SHA pinning required, read-only token | You | Repo → **Settings** → **Actions** → **General**: section *Actions permissions* (allow-list + ☑ *Require actions to be pinned to a full-length commit SHA*) and section *Workflow permissions* (◉ *Read repository contents and packages permissions*, ☐ *Allow GitHub Actions to create and approve pull requests*). Zoom out to get both in one shot, or take 09a/09b. | ⏳ |
| 10 | `10-branch-ruleset.png` | Ruleset for main with required checks | You | Settings → Rules → Rulesets → main | ⏳ |
| 11 | `11-ghcr-package.png` | GHCR package page | Auto (browser, public page) — you only if it needs your login | Repo home → Packages → securenotes-devsecops | ⏳ |
| 12 | `12-attestations.png` | Artifact attestations page | Auto (browser, public page) — you only if it needs your login | Actions → Attestations (left menu) | ⏳ |

## Terminal (brief §7)
| # | File | What | Who | Status |
|---|---|---|---|---|
| 13 | `13-cosign-verify.png` | `cosign verify` output | Auto | ⏳ |
| 14 | `14-gh-attestation-verify.png` | `gh attestation verify` output | Auto | ⏳ |
| 15 | `15-sbom-excerpt.png` | SBOM artifact excerpt | Auto | ⏳ |
| 16 | ~~`16-zap-summary.png`~~ | ~~ZAP report summary~~ — **removed**: no DAST (your decision, 2026-12-16) | — | — |
| 17 | `17-precommit-blocks-secret.png` | pre-commit hook blocking a secret (gitleaks: github-pat + custom rule) | Auto | ✅ |

## Cluster (brief §7)
| # | File | What | Who | Status |
|---|---|---|---|---|
| 18 | `18-kubectl-get-all.png` | `kubectl get all,networkpolicy,sealedsecrets -n securenotes` | Auto | ⏳ |
| 19 | `19-argocd-tree.png` | Argo CD app tree, Synced/Healthy | Auto (browser) | ⏳ |
| 20 | `20-kyverno-unsigned-denied.png` | Kyverno denying the unsigned image | Auto | ⏳ |
| 21 | `21-kyverno-privileged-denied.png` | Kyverno denying a privileged pod | Auto | ⏳ |
| 22 | `22-policy-reports.png` | `kubectl get policyreports -A` | Auto | ⏳ |
| 23 | `23-networkpolicy-blocked.png` | NetworkPolicy test blocked | Auto | ⏳ |
| 24 | `24-app-ui.png` | App UI in the browser | Auto (browser) + You (optional, with address bar) | ⏳ |
| 25 | `25-security-headers.png` | `curl -sI` security headers | Auto | ⏳ |
| 26 | `26-grafana-dashboard.png` | Grafana dashboard with traffic | Auto (browser) | ⏳ |
| 27 | `27-prometheus-rules.png` | Prometheus alert rules | Auto (browser) | ⏳ |
| 28 | `28-falco-alert.png` | Falco alert in Falcosidekick UI | Auto (browser) | ⏳ |
| 29 | `29-kube-bench.png` | (optional) kube-bench results | Auto | ⏳ |
| 30 | `30-scorecard.png` | (optional) OpenSSF Scorecard | You | ⏳ |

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
