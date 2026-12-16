# SecureNotes — DevSecOps pipeline with SAST and SCA

**Author:** ⟪Your name⟫ · GitHub: asimag-bot
**Date:** December 2026
**Repository:** <https://github.com/asimag-bot/securenotes-devsecops>

---

## 1. Goal and scope

**Goal.** Show how a small web application is delivered so that security checks run
automatically on every change, and an insecure change cannot reach the `main` branch.

Two words used throughout:

- **SAST** (Static Application Security Testing) reads our own code and configuration
  *without running it* and looks for insecure patterns (for example SQL injection).
- **SCA** (Software Composition Analysis) lists the third-party components we use (Python
  packages, OS packages in the container) and matches them against vulnerability databases
  (CVEs).

**In scope**

- A small Flask + PostgreSQL app (SecureNotes) with security built in, and a hardened container.
- "Shift-left" checks on the developer machine (pre-commit hooks).
- A GitHub Actions pipeline with **SAST** and **SCA** jobs and one **Security gate** that decides.
- Repository protection: a ruleset on `main`, secret scanning with push protection, Dependabot,
  locked-down Actions settings.
- On `main` only: the scanned image is published to GitHub Container Registry (GHCR) with a
  keyless signature, an SBOM and build provenance.
- Four scenarios that prove the controls work (section 7).

**Out of scope (decided because of the time available)**

- **DAST** (dynamic testing of the running app, e.g. OWASP ZAP).
- **Kubernetes runtime and GitOps delivery**: k3s, Argo CD, Kyverno admission control, Sealed
  Secrets, TLS, NetworkPolicies. First drafts of the manifests, policies and a GitOps job were
  removed again to keep the project small and easy to explain.
- **Monitoring and runtime security**: Prometheus/Grafana, Falco.

![The public repository on GitHub](screenshots/01-repo-home.png)

## 2. The application and its built-in security

Users register, log in and keep private notes. Stack: Python 3.15, Flask 3.1, SQLAlchemy 2.1,
PostgreSQL 19, gunicorn.

| Threat | Control in the app |
|---|---|
| Stolen or cracked passwords | Argon2id password hashing (OWASP parameters) |
| Cross-site request forgery | CSRF token on every form (Flask-WTF) |
| Cross-site scripting | Auto-escaping templates + strict Content-Security-Policy and other security headers |
| Session theft | `__Host-` cookie (Secure, HttpOnly, SameSite); session revoked at logout |
| Password guessing | Rate limit on login (5/min, 20/h) and registration |
| Reading someone else's note (IDOR) | Every query filters by the owner; other users' notes return 404 |
| SQL injection | Only SQLAlchemy queries with bound parameters, never SQL built from strings |
| Secrets in code | Secrets are random, read from files (`*_FILE`), never committed |

**Tests:** 57 automated tests (18 of them security tests); coverage 97.9 % counting lines and
branches, 99 % counting lines only (the CI summary); the gate is ≥ 80 %.

**Container:** multi-stage build, base image pinned by digest, runs as non-root user 10001,
read-only root filesystem, all Linux capabilities dropped, no `pip` and no setuid programs in the
image, health check. Local scan: Hadolint clean, Checkov 80 passed / 0 failed, Trivy: 0 fixable
HIGH/CRITICAL vulnerabilities.

![The app: login page](screenshots/24-app-ui.png)
![Security headers sent with every response](screenshots/25-security-headers.png)

*Screenshot 25 was taken over plain HTTP with the production cookie setting
(`SESSION_COOKIE_SECURE=true`), so the session cookie is `__Host-securenotes` with
`Secure; HttpOnly; Path=/; SameSite=Lax`; `X-RateLimit-Limit: 300` is the global limit of 300
requests per minute per client IP (login attempts have their own, stricter limit of 5 per minute
and 20 per hour). HSTS is missing only because the request is plain HTTP — the app sends it only
over HTTPS (`request.is_secure` in `app/security.py`) — and the tests `test_hsts_only_over_https`
and `test_production_session_cookie_flags` (screenshot 32) prove HSTS and these cookie flags over
HTTPS.*

![Unit tests and coverage](screenshots/31-unit-tests-coverage.png)
![The 18 security tests by name](screenshots/32-security-tests.png)
![Hardened compose stack at runtime](screenshots/35-compose-hardening.png)
![Container scans](screenshots/36-container-scans.png)

## 3. Architecture

![Architecture: from commit to signed image](screenshots/00-architecture.png)

*Diagram source: [`docs/architecture.mmd`](architecture.mmd), rendered by
`scripts/evidence/render-diagram.sh` with a digest-pinned mermaid-cli container, so the diagram
also shows in PDF and slides.*

A pull request runs the whole pipeline. The **Security gate** job turns the results of all
scanning jobs into one yes/no. The ruleset on `main` allows a merge only when the gate and both
CodeQL jobs passed. After the merge the pipeline runs again on `main`; only there is the
*Publish, sign & attest* job allowed to run (never for pull requests), so nothing from an
unmerged change can be published.

## 4. Shift-left: pre-commit hooks

`.pre-commit-config.yaml` runs these checks on every `git commit`, before anything enters git history:

| Hook | What it finds |
|---|---|
| Gitleaks (+ a custom rule for hard-coded app secrets) | Passwords, tokens, keys |
| Ruff (lint incl. the Bandit `S` security rules, and formatting) | Bugs and insecure code, e.g. SQL built from strings (`S608`) |
| Hadolint | Dockerfile mistakes |
| ShellCheck | Shell script bugs |
| zizmor | Insecure GitHub Actions workflows |
| `check-pins` | Any container image not pinned by digest, or a hook repo not frozen to a commit SHA |
| pre-commit-hooks | Private keys, large files, merge conflicts, broken YAML/JSON/TOML |

Hook versions are frozen to commit SHAs. Gitleaks and Hadolint run as **the same digest-pinned
images as in CI**, so the laptop and the pipeline give the same answer.

Hooks give fast feedback but **can be skipped** (`git commit --no-verify`). That is why the
pipeline repeats the security checks (Gitleaks, Ruff, Hadolint, zizmor, the pin check) on the
server (scenario 3 shows this).

## 5. The pipeline

Workflows: `.github/workflows/devsecops.yml` and `.github/workflows/codeql.yml`. They run on every
pull request to `main`, every push to `main`, and on demand.

| Job | Type | Tools | What it finds | Fails when… |
|---|---|---|---|---|
| Secrets scan | SAST (secrets) | Gitleaks over the full git history | Secrets in any commit | any leak |
| SAST | SAST | Semgrep (rulesets: Python, Flask, OWASP Top 10, secrets) | Injection, insecure functions, risky Flask settings | any ERROR finding |
| CodeQL (own workflow) | SAST | CodeQL `security-extended` for Python and GitHub Actions | Data-flow bugs, e.g. user input reaching SQL | the analysis fails (required check); alerts shown on the PR |
| SCA | SCA | pip-audit (runtime + dev requirements), Trivy filesystem scan | Known CVEs in Python dependencies | pip-audit: any vulnerability **with a fix** · Trivy: fixable HIGH/CRITICAL |
| IaC & workflow scan | SAST (config) | Checkov, Hadolint, zizmor, actionlint, pin check | Insecure Dockerfile and workflow settings; unpinned images/actions | any check fails |
| Unit tests | Quality + security tests | Ruff, pytest | Failing tests, lint errors | any failure, or coverage < 80 % |
| Build & image scan | SCA (image) | Docker Buildx, Trivy image scan, Syft | CVEs in OS packages and libraries inside the image; SBOM (SPDX + CycloneDX) | fixable HIGH/CRITICAL |
| **Security gate** | Decision | `needs:` every job above except CodeQL (own workflow; the ruleset requires it separately) | — | any job is not "success" |
| Publish, sign & attest | Supply chain (`main` only) | GHCR, cosign (keyless), GitHub attestations | — | runs only after the gate passed |

The gate is **fail-closed**: a scanner that crashes counts as a failure, not as a pass.

**Findings in GitHub.** Every scanner except pip-audit, actionlint and the pin check also writes
**SARIF** (a standard JSON format for findings) and uploads it with its own category (`gitleaks`,
`semgrep`, `trivy-fs`, `trivy-image`, `hadolint`, `checkov-repo`, `zizmor`; CodeQL
`/language:python` and `/language:actions`). The upload runs with `if: always()` *before* the job
fails, so these findings always reach **Security → Code scanning** and appear as annotations on
the pull request diff. Full reports (JSON, SBOMs, JUnit, coverage) are kept as run artifacts.
Every job also writes a short summary to the run page.
Screenshots 43 and 44 (section 7) list, per tool, the new code-scanning alerts on the two demo
pull requests, read from the GitHub API.

## 6. Securing the pipeline itself

The pipeline has access to the code and to the registry, so it is a target too.

- **Actions pinned to commit SHAs.** Every `uses:` points to a full 40-character commit SHA (with
  the version in a comment), looked up in the official repository with `gh api`. A tag can be
  moved by an attacker; a commit SHA cannot. The repository setting *Require actions to be pinned
  to a full-length commit SHA* enforces this, and only an allow-list of actions may run
  (GitHub's own, `docker/*`, `sigstore/cosign-installer`).
- **Scanner images pinned by digest** (`image:tag@sha256:…`) in `scripts/lib/images.env`;
  `scripts/check-pins.sh` fails if any image or pre-commit hook is unpinned.
- **Lesson from the Trivy compromise (March 2026, GHSA-69fq-xp46-6x23).** Malicious Trivy
  releases (v0.69.4–0.69.6) were published and the `trivy-action` / `setup-trivy` tags could not
  be trusted. We therefore do not use those actions: we run the official Trivy image pinned by
  digest and **verify its cosign signature** against Trivy's own release workflow before every
  scan. A security scanner is code running inside the pipeline: it is part of the supply chain.
- **Least privilege.** The workflow starts with `permissions: contents: read`. A job gets more only
  where needed: `security-events: write` to upload SARIF; `packages`, `id-token` and
  `attestations: write` only in *Publish*; no job can write to the repository.
  Checkouts use `persist-credentials: false` everywhere. No
  `pull_request_target`. The repository's default token is read-only and Actions cannot approve
  pull requests.
- **Zero stored secrets.** GHCR login uses the short-lived `GITHUB_TOKEN`. Signing is **keyless**:
  cosign gets a short-lived certificate from Sigstore for the workflow's GitHub identity (OIDC)
  and the signature is recorded in the public Rekor transparency log. There is no signing key
  that could be stolen.
- **Only the scanned bytes are published.** The image is built once and scanned; after the gate,
  that same image is pushed, signed, attested (CycloneDX SBOM + SLSA build provenance) and the
  signature and attestations are verified inside the job.
- **Workflows are scanned too:** zizmor, actionlint, Checkov and CodeQL (GitHub Actions).
- **Rulesets** (`scripts/github-rulesets.sh`):
  - `main`: pull request required (0 approvals, single developer; squash merge only); required
    checks *Security gate*, *CodeQL (python)* and *CodeQL (actions)*, accepted only from the
    GitHub Actions app (id 15368) so another app cannot fake them; no force push, no deletion.
    Enforcement is active with no bypass actors, so not even an admin can skip these rules.
- **Repository settings** (`scripts/github-settings.sh`): secret scanning + push protection,
  Dependabot alerts and security updates, private vulnerability reporting, fork PRs need approval.
- **Dependabot** checks pip, Docker, Compose, Actions and pre-commit weekly (7-day cooldown;
  security updates are not delayed).

![Repository settings read back from the API](screenshots/38-github-settings-api.png)
![Ruleset on main](screenshots/41-branch-ruleset.png)

## 7. Scenarios

Optional screenshots of GitHub pages that need the owner's login (the pull request merge box,
settings pages) are listed in [`docs/SCREENSHOTS.md`](SCREENSHOTS.md); the evidence below does
not depend on them.

### Scenario 1 — a clean change passes (basic situation)

**What we did.** The pipeline itself was added in pull request #1.

**What happened.** The first run of PR #1
([run 49693391898](https://github.com/asimag-bot/securenotes-devsecops/actions/runs/49693391898))
was green except *Build & image scan*: the SBOM tool (Syft) could not write to `/tmp` inside its
container. The **Security gate turned red** (its verdict: "blocked") — a broken scanner counts as
a failure, not as a pass (fail-closed, screenshot 45). That run still had the earlier, larger
pipeline, which also checked Kubernetes manifests, so its IaC row counts 9 checks instead of
today's 5. After the fix (a private `tmpfs` for Syft) the second run was fully green: all six
scanning jobs, the Security gate and both CodeQL jobs. The PR was squash-merged; the ruleset that
turns a red gate into a blocked merge was added to `main` a few minutes later (scenarios 3 and 4
show it blocking). After the scope was simplified to SAST + SCA (PR #4), the push of that merge
ran the pipeline on `main` again:
[main run #7](https://github.com/asimag-bot/securenotes-devsecops/actions/runs/49697298420)
(commit `d05697d`) passed every job and published, signed and attested the image
`ghcr.io/asimag-bot/securenotes-devsecops@sha256:424d6e23…` (full digest in section 11).
Screenshots 02 and 03 show that run; 13–15 verify exactly that digest from the student's machine
(signature, build provenance, signed SBOM).

**Evidence:** `02-pipeline-green.png`, `03-security-gate-summary.png`, `45-fail-closed-gate.png`,
`13-cosign-verify.png`, `14-gh-attestation-verify.png`, `15-sbom-excerpt.png`, `11-ghcr-package.png`,
`12-attestations.png`.

![Pipeline green on main](screenshots/02-pipeline-green.png)
![Security gate summary](screenshots/03-security-gate-summary.png)
![Fail-closed: the gate blocked the first run of PR #1](screenshots/45-fail-closed-gate.png)
![cosign verify](screenshots/13-cosign-verify.png)
![gh attestation verify: build provenance](screenshots/14-gh-attestation-verify.png)
![The signed SBOM (excerpt)](screenshots/15-sbom-excerpt.png)
![The public package in GHCR: images by commit, and their signature + attestation bundles](screenshots/11-ghcr-package.png)
![GitHub's attestations page: SLSA provenance for every image published from main](screenshots/12-attestations.png)

**Lesson.** The gate is fail-closed, and what is published is exactly what was scanned.

### Scenario 2 — a secret in a commit is blocked

**What we did.** A file with a fake GitHub token and a hard-coded database password was staged
and committed (`scripts/demo/precommit-blocks-secret.sh`).

**What happened.** The Gitleaks hook found both (rule `github-pat` and our custom rule
`securenotes-hardcoded-app-secret`) and rejected the commit; `HEAD` did not change. The test file
was then deleted. If someone skips the hook, two more layers remain: GitHub **push protection**
rejects known token formats at `git push`, and the *Secrets scan* job checks the full history on
every pull request.

**Evidence:** `17-precommit-blocks-secret.png`.

![pre-commit blocks a secret](screenshots/17-precommit-blocks-secret.png)

**Lesson.** The cheapest place to stop a secret is before it enters git history; once pushed it
must be treated as leaked and rotated.

### Scenario 3 — SAST: SQL injection (PR #2)

**What we did.** Pull request #2 adds a route `/notes/search-by-title` that builds its SQL with
an f-string:

```python
sql = f"SELECT id, title FROM notes WHERE user_id = {g.user.id} AND title = '{title}'"
rows = get_db().execute(text(sql)).mappings().all()
```

With `?title=' OR '1'='1` the condition is always true and **every user's notes** are returned
(CWE-89; OWASP Top 10:2025 A05 Injection, A03 in the 2021 list). The commit was made with
`git commit --no-verify`: the developer skipped the local hooks, which would have stopped it
(Ruff `S608`).

**What happened.** Before pushing, Semgrep with the CI rulesets reported **2 ERROR** findings:
`tainted-sql-string` (line 121: user input flows into an SQL string) and `avoid-sqlalchemy-text`
(line 122: raw SQL passed to `text()`). In the pipeline:
[PR #2](https://github.com/asimag-bot/securenotes-devsecops/pull/2), [run 49699659701](https://github.com/asimag-bot/securenotes-devsecops/actions/runs/49699659701): **SAST ❌** (Semgrep:
2 ERROR), **Unit tests ❌** (Ruff S608: "possible SQL injection vector through string-based query
construction"), **Security gate ❌**; secrets scan, SCA, IaC and the image scan stayed green, and
publishing was skipped. Code scanning on the PR also shows CodeQL `py/sql-injection` (high) at
`app/notes.py:122` next to the two Semgrep errors. The GitHub API reports the PR's merge state
as **BLOCKED** (screenshot 43; the run itself is screenshot 39).

**How to fix it.** Use the ORM with bound parameters, as the real search route `/notes` does; for
this route: `select(Note).where(Note.user_id == g.user.id, Note.title == title)`.

**Evidence:** `43-sast-pr-detail.png`, `39-sast-pr-findings.png`.

![PR #2 in one view: vulnerable lines, new alerts, merge blocked](screenshots/43-sast-pr-detail.png)
![SAST PR findings](screenshots/39-sast-pr-findings.png)

**Lesson.** Local hooks are optional; the server-side pipeline plus the ruleset is what
enforces. Two different SAST engines (Semgrep patterns, CodeQL data flow) and the linter catch
the same bug independently.

### Scenario 4 — SCA: vulnerable dependency (PR #3)

**What we did.** Pull request #3 pins **Jinja2** (Flask's template engine) back to **3.1.4**.
That version has three published vulnerabilities — CVE-2024-56201, CVE-2024-56326 and
CVE-2025-27516 (all rated *Moderate*: ways to break out of Jinja's template sandbox) — fixed in
3.1.5/3.1.6. `main` uses 3.1.6.

*Side note:* we first tried gunicorn 22.0.0, but neither the PyPI advisory database nor OSV lists
a vulnerability for that version, so the scanners would rightly stay green. A demo must be
checked against the real databases, not against memory.

**What happened.**
[PR #3](https://github.com/asimag-bot/securenotes-devsecops/pull/3), [run 49699666876](https://github.com/asimag-bot/securenotes-devsecops/actions/runs/49699666876): **SCA ❌** — pip-audit
reported the three Jinja2 advisories (6 entries, each fixed in 3.1.5 or 3.1.6); **Security gate ❌**.
Everything else stayed green, including the unit tests: the old version still *works*, which is
exactly why such problems go unnoticed without SCA. Trivy found the same CVEs in
`requirements.txt` and inside the image, but its own severity label for them is MEDIUM, so its
HIGH/CRITICAL gate did not fire (GitHub's code-scanning list shows two of them as "high" because
it uses the CVSS score). The stricter pip-audit rule — any vulnerability that has a fix — is what
blocked the PR. The GitHub API reports its merge state as **BLOCKED** (screenshot 44; the run
itself is screenshot 40).

**How to fix it.** Upgrade to the fixed version (Dependabot opens such pull requests
automatically for `main`).

**Evidence:** `44-sca-pr-detail.png`, `40-sca-pr-findings.png`.

![PR #3 in one view: the Jinja2 pin, CVEs, merge blocked](screenshots/44-sca-pr-detail.png)
![SCA PR findings](screenshots/40-sca-pr-findings.png)

**Lesson.** SCA reports the component, not whether our code reaches the vulnerable function;
"upgrade whenever a fix exists" is a simple, safe rule. The two SCA tools use different
thresholds on purpose: pip-audit fails on any fixable Python vulnerability, while Trivy fails
only on fixable HIGH/CRITICAL so that unfixable OS findings do not block every build (AR-07).

## 8. Results checklist

Legend: ✅ done · ❌ not met · ➖ out of scope by decision

| Requirement | Result | Evidence |
|---|---|---|
| App with built-in security controls; tests with coverage ≥ 80 % | ✅ 57 tests; coverage 97.9 % (lines + branches) — the CI summary shows 99 % (lines only) | 24, 25, 31, 32 |
| Hardened container: non-root, read-only, 0 fixable HIGH/CRITICAL | ✅ | 35, 36 |
| Pre-commit hooks block a secret locally | ✅ | 17 |
| Repository security settings (secret scanning + push protection, Dependabot, SHA pinning, read-only token) | ✅ | 38 |
| SAST in CI: Semgrep, CodeQL, Gitleaks, IaC/workflow checks | ✅ | 02, 03, 43 |
| SCA in CI: pip-audit, Trivy (filesystem + image), SBOM | ✅ | 02, 03, 15 |
| Findings per tool in Security → Code scanning (SARIF) | ✅ | 43, 44 |
| Ruleset on `main` (PR, required checks, no force push/deletion) | ✅ | 41 |
| Security gate + ruleset block an insecure change (SAST, PR #2) | ✅ | 43, 39 |
| Security gate + ruleset block a vulnerable dependency (SCA, PR #3) | ✅ | 44, 40 |
| Security gate is fail-closed: a crashed scanning job turns the gate red (PR #1, first run) | ✅ | 45 |
| Image published by digest, keyless-signed, SBOM + provenance attested, verified locally | ✅ | 13, 14, 15, 11, 12 |
| Zero stored secrets in CI | ✅ | 38 |
| DAST (OWASP ZAP) | ➖ | — |
| Kubernetes runtime and GitOps delivery (k3s, Argo CD, Kyverno admission, Sealed Secrets, TLS, NetworkPolicies) | ➖ out of scope | — |
| Monitoring and runtime security (Prometheus/Grafana, Falco) | ➖ | — |

## 9. Accepted risks

Rule of the project: **no check was weakened to make the pipeline green.** Real exceptions are
documented one by one, with a date and a "revisit when", in
[`docs/accepted-risks.md`](accepted-risks.md):

| ID | Risk | Why accepted |
|---|---|---|
| AR-01 | Ruff rules S101/S105/S106 ignored **in tests only** | `assert` and dummy passwords are normal in tests; app code is fully checked |
| AR-02 | Rate-limit counters kept in memory per app instance | One app container with one gunicorn worker, so the limit is exact; Argon2id makes each guess expensive; failed logins are logged |
| AR-03 | Registration reveals that a username is taken | Inherent to username sign-up; rate limited |
| AR-04 | Logout signs the user out on all devices | Safer default |
| AR-05 | Behind a reverse proxy the client IP would come from `X-Forwarded-For`, which a client can forge | No proxy is trusted by default (`TRUSTED_PROXY_COUNT=0`): the header is ignored and the direct connection's IP is used |
| AR-06 | No migration tool (`create_all()`) | Fixed schema |
| AR-07 | 48 HIGH findings **without a fix** in the Debian base image (12 CVEs, each counted once per affected package) | No fix exists; gate is "fixable HIGH/CRITICAL"; container hardening limits impact |
| AR-08 | 3 Gitleaks findings (dummy test keys) in old commits | Not real secrets; ignored by exact fingerprint, any new finding still fails |

## 10. Limitations and future work

- **DAST:** add an OWASP ZAP baseline scan of the running container (a trial run before the scope
  cut found 0 failures and 5 warnings).
- **Kubernetes deployment:** a GitOps job that commits each new image digest to a `gitops`
  branch, Argo CD on k3s pulling it, and Kyverno admission policies so that only signed,
  digest-pinned, non-root images can run; Sealed Secrets; TLS; NetworkPolicies.
- **Monitoring and runtime security:** Prometheus/Grafana alerts and Falco.
- **Let CodeQL alerts block on their own** (ruleset rule "require code scanning results"), in
  addition to the Semgrep gate.
- **OpenSSF Scorecard** workflow and badge.
- A hardened/distroless base image to remove the unfixable OS CVEs (AR-07); shared rate-limit
  storage (Redis) for more than one instance (AR-02).

## 11. How to reproduce

Prerequisites: Docker with the Compose plugin, Python 3.15, jq, `gh` and cosign
(`scripts/install-tools.sh` installs a checksum-verified cosign; `scripts/scan-local.sh` refuses
to run Trivy without verifying its signature).

```bash
git clone https://github.com/asimag-bot/securenotes-devsecops.git
cd securenotes-devsecops
scripts/dev-setup.sh && .venv/bin/pytest            # app + tests (coverage >= 80 %)
.venv/bin/pre-commit install                         # local hooks
scripts/gen-env.sh && docker compose up -d --build   # local stack on 127.0.0.1:8080
scripts/scan-local.sh                                # Hadolint, Checkov, Trivy (same pinned images as CI)
```

Verify the image published by main run #7 (scenario 1); anyone can do this, no key is needed
(only the `gh` command needs a GitHub login, `gh auth login`):

```bash
IMG=ghcr.io/asimag-bot/securenotes-devsecops@sha256:424d6e23a69700fdfa290eaa0b24accacd88c84709d0542617fa8edfe6c99474
cosign verify "$IMG" \
  --certificate-identity https://github.com/asimag-bot/securenotes-devsecops/.github/workflows/devsecops.yml@refs/heads/main \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
cosign verify-attestation "$IMG" --type cyclonedx \
  --certificate-identity https://github.com/asimag-bot/securenotes-devsecops/.github/workflows/devsecops.yml@refs/heads/main \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com > /dev/null
gh attestation verify "oci://$IMG" --repo asimag-bot/securenotes-devsecops \
  --signer-workflow asimag-bot/securenotes-devsecops/.github/workflows/devsecops.yml
```

Tool and action versions: [`docs/versions.md`](versions.md). Build log and decisions:
[`PROGRESS.md`](../PROGRESS.md). Screenshot list: [`docs/SCREENSHOTS.md`](SCREENSHOTS.md).
