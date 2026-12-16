# Screenshot checklist

All images live in `docs/screenshots/NN-name.png`. Every terminal screenshot also has a
plain-text twin in `docs/evidence/NN-name.txt`, so the exact numbers can be copied.

**Scope:** the SAST + SCA pipeline and its scenarios (user decision, 2026-12-16). DAST, the
Kubernetes runtime and monitoring are out of scope (see "Removed" below).

How they are made. All of these are reproducible and read-only:
- **Terminal**: `scripts/evidence/capture.sh` runs a command and renders its real output as an
  image, plus the `.txt` twin.
- **Browser**: `scripts/evidence/web-capture.sh` uses headless Chromium in a digest-pinned
  container. It opens a public GitHub page (no login) or the app running locally.
- **Diagram**: `scripts/evidence/render-diagram.sh` renders `docs/architecture.mmd` with a
  digest-pinned mermaid-cli container.

Status: ✅ captured · 👤 optional, needs your GitHub login

## Used in the report and the presentation (all captured)
| # | File | What it shows | How | Status |
|---|---|---|---|---|
| 00 | `00-architecture.png` | How a change flows: pre-commit → pull request → pipeline + CodeQL → Security gate → ruleset on `main` → squash merge → publish, sign and attest the exact scanned image | Diagram | ✅ |
| 01 | `01-repo-home.png` | Public repo home: file list, About text (SAST + SCA scope), README title, badges (pipeline and CodeQL passing) | Browser: repo home | ✅ |
| 02 | `02-pipeline-green.png` | Main run #7 (49697298420): every job green → Security gate → Publish, sign & attest; the 8 run artifacts (scanner reports, SBOMs, image) | Browser: that run's page | ✅ |
| 03 | `03-security-gate-summary.png` | Gate table of the same run as 02: one ✔ row per job with its key number → "Gate: ✔ PASS" | Terminal: `scripts/evidence/gate-table.sh 49697298420` | ✅ |
| 13 | `13-cosign-verify.png` | `cosign verify` of the image run #7 pushed (digest read from the run's own log). Identity = the main-branch workflow, issuer = GitHub OIDC, transparency log checked → "1 valid signature(s)" | Terminal: `scripts/evidence/verify-image.sh 49697298420 signature` | ✅ |
| 14 | `14-gh-attestation-verify.png` | `gh attestation verify` of the same digest: SLSA build provenance, signed by `devsecops.yml` of this repo | Terminal: `… verify-image.sh 49697298420 provenance` | ✅ |
| 15 | `15-sbom-excerpt.png` | The signed CycloneDX SBOM of the same digest, decoded: 2831 components (116 packages + 2715 files), excerpt of the Python packages | Terminal: `… verify-image.sh 49697298420 sbom` | ✅ |
| 11 | `11-ghcr-package.png` | The public GHCR package: image versions tagged by commit (`sha-<commit>`), and next to each image digest a `sha256-<digest>` entry that holds its Sigstore bundles (signature + attestations), e.g. `sha256-424d6e23…` for run #7's image | Browser: the package page (public, no login) | ✅ |
| 12 | `12-attestations.png` | GitHub's Attestations page: 3 SLSA provenance attestations (`https://slsa.dev/provenance/v1`), one per image published from `main`, each by `devsecops.yml@refs/heads/main` | Browser: repo → Attestations (public) | ✅ |
| 17 | `17-precommit-blocks-secret.png` | Pre-commit: Gitleaks blocks a fake token + password (`github-pat` + custom rule). "BLOCKED", HEAD unchanged | Terminal: `scripts/demo/precommit-blocks-secret.sh` | ✅ |
| 24 | `24-app-ui.png` | The app (login page) | Browser: local stack | ✅ |
| 25 | `25-security-headers.png` | `curl -sI /login` with the production cookie setting: CSP and the other security headers, `__Host-` cookie (Secure, HttpOnly, SameSite=Lax). HSTS is sent only over HTTPS (proven by a test in 32). `X-RateLimit-*` = the general per-IP limit | Terminal: local stack started with `SESSION_COOKIE_SECURE=true` | ✅ |
| 31 | `31-unit-tests-coverage.png` | Ruff clean + 57 tests passing, 97.9 % coverage incl. branches (gate 80 %). The CI summary in 03 shows 99 % because it counts lines only | Terminal | ✅ |
| 32 | `32-security-tests.png` | The 18 security tests by name, all passing | Terminal | ✅ |
| 35 | `35-compose-hardening.png` | Compose stack: uid 10001, read-only rootfs, all caps dropped, no-new-privileges, no pip, 0 setuid/setgid files, secrets as files, ports on localhost only | Terminal: `scripts/evidence/compose-hardening.sh` | ✅ |
| 36 | `36-container-scans.png` | Hadolint clean, Checkov 80 passed / 0 failed, Trivy image signature verified (cosign), 0 fixable HIGH/CRITICAL | Terminal: `scripts/scan-local.sh` | ✅ |
| 38 | `38-github-settings-api.png` | Every repo security setting read back from the GitHub API (all ✔), 0 stored secrets | Terminal: `VERIFY_ONLY=1 scripts/github-settings.sh` | ✅ |
| 39 | `39-sast-pr-findings.png` | PR #2 run (49699659701): SAST ✘, Unit tests ✘ → Security gate ✘, publish skipped; annotations | Browser: that run's page | ✅ |
| 40 | `40-sca-pr-findings.png` | PR #3 run (49699666876): SCA ✘ → Security gate ✘, publish skipped; annotations | Browser: that run's page | ✅ |
| 41 | `41-branch-ruleset.png` | Ruleset on `main` read back from the API: active, **no bypass actors**, PR required (squash only), no force push or deletion, required checks only from the GitHub Actions app | Terminal: `scripts/evidence/ruleset.sh` | ✅ |
| 43 | `43-sast-pr-detail.png` | PR #2 in one view: merge state **BLOCKED**, required checks (Security gate ✘), the added vulnerable lines, the NEW alerts (CodeQL `py/sql-injection` high + 2 Semgrep errors) | Terminal: `scripts/evidence/pr-findings.sh 2` | ✅ |
| 44 | `44-sca-pr-detail.png` | PR #3 in one view: merge state **BLOCKED**, required checks, the Jinja2 3.1.4 pin, NEW Trivy alerts, pip-audit's 3 advisories with fixed versions | Terminal: `scripts/evidence/pr-findings.sh 3` | ✅ |
| 45 | `45-fail-closed-gate.png` | Fail-closed: in PR #1's first run only *Build & image scan* failed (the SBOM tool crashed) → "Gate: ✘ BLOCKED". This was the earlier, larger pipeline, so the IaC row counts 9 checks instead of 5 | Terminal: `scripts/evidence/gate-table.sh 49693391898` | ✅ |

## Optional: GitHub UI screenshots that need your login
They make the slides more visual, but the report does not depend on them: the API read-backs
already prove the same facts (43/44: merge state BLOCKED + required checks; 38/41: settings and
ruleset). If you take one, save it under the exact file name in `docs/screenshots/` and run
`scripts/package-presentation.sh` again. The presentation prompt then uses it automatically.
Most useful: **04 and 42**.

| # | File | What must be visible | Where (click path) | Status |
|---|---|---|---|---|
| 04 | `04-vulnerable-pr-blocked.png` | PR #2 merge box: "Merging is blocked" + the required checks | Repo → **Pull requests** → **#2 DEMO (SAST)** → **Conversation** → scroll to the merge box at the bottom. Expand the checks list (**Show all checks**) so *Security gate — Required* (failing) and *CodeQL (python) / (actions) — Required* (passing) are visible together with "Merging is blocked" | 👤 |
| 42 | `42-sca-pr-blocked.png` | PR #3 merge box, same view | Repo → **Pull requests** → **#3 DEMO (SCA)** → **Conversation** → merge box, checks expanded as for 04 | 👤 |
| 05 | `05-pr-code-scanning-annotations.png` | Code-scanning annotations on the PR diff | PR #2 → **Files changed** → `app/notes.py` (annotations next to the new route) | 👤 |
| 06 | `06-code-scanning-by-tool.png` | Code-scanning results and the list of tools | Repo → **Security and quality** → **Code scanning** → open the **Tool** filter. The open alerts on `main` are all Trivy findings in the Debian base image: no HIGH one has a fix (AR-07), and the only 2 with a fix are LOW, below the gate. Say so when you show it | 👤 |
| 08 | `08-secret-scanning-settings.png` | Secret scanning + push protection enabled | Repo → **Settings** → **Advanced Security** → scroll to **Secret Protection** (*Push protection: Enabled*). Zoom out (Ctrl −) to fit | 👤 |
| 09 | `09-actions-settings.png` | SHA pinning required, read-only token | Repo → **Settings** → **Actions** → **General**: *Actions permissions* (allow-list + ☑ *Require actions to be pinned to a full-length commit SHA*) and *Workflow permissions* (◉ *Read repository contents and packages permissions*, ☐ *Allow GitHub Actions to create and approve pull requests*) | 👤 |
| 07 | `07-dependabot.png` | Dependabot alerts or PRs | Repo → **Security and quality** → **Dependabot** | 👤 |

**Talking point for 04/42.** A PR page lists two kinds of checks:
- The *code-scanning result* checks ("CodeQL", "Semgrep OSS", "Trivy"), one per uploaded tool,
  which may show red.
- The *required jobs* of the ruleset: "Security gate", "CodeQL (python)" and "CodeQL (actions)".

The ruleset blocks the merge through the required jobs.

## Removed (scope cut)
- **10** ruleset page → covered by **41** (the same ruleset read back from the API).
- **16** ZAP summary → no DAST (decision 2026-12-16).
- **18–23, 26–30** Kubernetes runtime, Argo CD, Kyverno admission, NetworkPolicy, monitoring,
  Falco, kube-bench, Scorecard → out of scope. (24 and 25 are taken from the local app instead.)
- **33, 34, 37** GitHub CLI login, host check, compose smoke test → setup evidence that the report
  does not use. Removed 2026-12-16 after two independent checks; `scripts/smoke-test.sh` stays.
