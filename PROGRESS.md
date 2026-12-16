# PROGRESS — SecureNotes DevSecOps

> New session? Read `CLAUDE.md`, then this file, then the current phase in
> `DevSecOps-Final-Project-Prompt.md`.

## Status at a glance
| Phase | Status |
|---|---|
| 0 Environment check & plan | done |
| 1 Application | done (2026-12-15) |
| 2 Container | done (2026-12-15) |
| 3 GitHub repository | done (2026-12-15) — https://github.com/asimag-bot/securenotes-devsecops |
| 4 CI/CD pipeline | **done** (2026-12-16) — PR #1 green, squash-merged; main run 49694604130 green (published, signed, attested; verified locally); ruleset on `main` |
| 5 Kubernetes platform | **dropped** (scope cut, decision 8) — `deploy/` and the GitOps job removed (decision 9) |
| 6 Monitoring & runtime security | **dropped** (scope cut, decision 8) |
| 7 Vulnerable PR demo | **done** — PR #2 (SAST) and PR #3 (SCA) red, merging blocked; never merge them |
| 8 Documentation & evidence | **done** — `docs/report.md`; the user still takes 04, 05, 06, 08, 09, 42 |

## Phase 0 findings (2026-12-15)
| Check | Result |
|---|---|
| OS / kernel | Kali GNU/Linux Rolling 2025.2, kernel 6.12.25-amd64 |
| Architecture | x86_64 (amd64) → single-arch images are enough |
| CPU | 4 vCPU (VMware VM, host CPU AMD Ryzen 7 170) |
| RAM | **1.9 GiB (+ 0.9 GiB swap) — below the 4 GB minimum. BLOCKER for Phase 5+** |
| Disk | 79 GB, 52 GB free |
| BTF / eBPF | `/sys/kernel/btf/vmlinux` present, CONFIG_DEBUG_INFO_BTF=y → Falco modern eBPF OK |
| cgroups | v2 |
| Network | private LAN IP 192.168.0.104/24 (gateway 192.168.0.1), egress via NAT (router public IP). Not publicly reachable on 80/443 |
| sslip.io | `securenotes.192.168.0.104.sslip.io` resolves to 192.168.0.104 |
| Port 80 | **in use by an unrelated web service started by hand. Conflicts with k3s Traefik (ServiceLB binds host 80/443). Must not run while k3s runs** |
| Docker | 28.5.2 (Kali `docker.io` package, daemon active), buildx 0.29.1; **compose plugin missing**; user `kali` not in `docker` group |
| Installed | git 2.47.2, python3 3.13.3, pip 25.1.1, pipx 1.7.1, curl 8.20 |
| Missing | gh, kubectl, helm, k3s, kustomize, kubeseal, cosign, kyverno CLI, jq, yq, pre-commit, trivy |
| gh auth | gh not installed → not authenticated |
| git identity | `user.name` and `user.email` **not set** |
| sudo | needs a password; the user allowed Claude to run sudo on this VM |
| Where Claude runs | on the same VM that will host k3s → build and deploy from here |

## Plan (approved by the user 2026-12-15: "do it all alone" = go with the recommendations)
- **Repo:** `asimag-bot/securenotes-devsecops` (name free as of 2026-12-15), public.
  Image: `ghcr.io/asimag-bot/securenotes-devsecops` (owner already lowercase).
- **Hostname:** `securenotes.192.168.0.104.sslip.io` (IP kept in one variable in scripts; a DHCP
  reservation for the VM is recommended so the IP does not change).
- **HTTPS:** not publicly reachable → no Let's Encrypt. A script creates a small local CA + server
  certificate with openssl; the TLS secret goes into git only as a SealedSecret; Traefik terminates
  TLS. Optional: import the CA into the browser for a clean padlock. No cert-manager (saves RAM).
- **Resource profile:** lite unless the VM gets ≥ 8 GB RAM (see decision below).
- **Docker:** keep Kali's `docker.io` (already current); add Kali's `docker-compose` v2 plugin.
  (Brief says "install from Docker's official repo if missing" — it is not missing, and replacing
  it would mean uninstalling packages.)
- **Repo root:** this folder (`~/securenotes`) is the repository root (the brief's layout calls it
  `securenotes-devsecops/`; the GitHub name is what matters).

## Decisions
1. Plan above: approved.
2. VM RAM: raised by the user to 8 GB (`free -h`: 7.7 GiB usable) → **full profile** (brief's
   recommended size). Fallback: switch to lite if available RAM stays < 1 GiB once Phase 6 runs.
3. Docker access: `kali` added to the `docker` group (root-equivalent; accepted for a single-user
   lab VM). Active since the reboot (verified: `docker info` works as kali without sudo).
4. The unrelated service on port 80 is not running after the reboot (it was started by hand) →
   ports 80/443/6443 free. It must not be started again while k3s runs (Traefik needs 80/443).
5. Build brief stays local only (listed in `.git/info/exclude`, not in the public repo).
6. Claude Code must run as the normal user `kali`, not root (least privilege; the brief's model is
   "root steps go into scripts the user runs"; kali owns the repo, the gh login and git identity).
   2026-12-15 one session was started from a root `su` shell: it only ran read-only checks and
   wrote files as kali (`sudo -u kali`), then asked the user to restart as kali.
7. **No DAST (user decision, 2026-12-16):** "I do not need anything related to DAST". The ZAP
   job, `scripts/dast.sh`, `.zap/rules.tsv`, the ZAP image pin and screenshot 16 were removed
   (a last local run before removal: 0 FAIL / 5 WARN / 66 PASS). Remaining pipeline = SAST
   (Semgrep, CodeQL, Gitleaks, Checkov/Hadolint/kubeconform/zizmor/actionlint/Kyverno CLI) +
   SCA (pip-audit, Trivy fs + image, Syft SBOM) + unit tests. The final acceptance checklist
   marks the brief's DAST items as "removed by decision".
8. **Scope cut to SAST + SCA (user, 2026-12-16):** only 1 hour left including the report
   ("make it very small, just basic situations and SAST, SCA scenarios"). Phases 5–6 dropped
   (k3s, Argo CD, Kyverno admission, Sealed Secrets, TLS, Prometheus/Grafana, Falco);
   `deploy/` stays and is validated by CI only. Phase 7 = demo PRs #2 (SAST) and #3 (SCA);
   Phase 8 = `docs/report.md` + reduced screenshot list.
9. **Unused parts removed (user, 2026-12-16):** "delete DAST related things and unused things …
   don't break anything". Removed `deploy/` (Kubernetes manifests, Kyverno policies + tests), the
   GitOps job, the Kubernetes check steps (kustomize, Checkov k8s, kubeconform, Kyverno CLI), their
   image pins and the `gitops` part of `scripts/github-rulesets.sh`. Verified before merging:
   check-pins, actionlint, zizmor (0 findings, 0 suppressions), pre-commit, the full PR pipeline.
   The `gitops` branch and its ruleset still exist on GitHub (deleting them needs the user's OK).
10. **Screenshot set for the presentation (user, 2026-12-16):** "delete unnecessary screenshots" +
    "are these enough?". Two independent read-only checks agreed to delete 33 (gh login), 34 (host
    check) and 37 (compose smoke test) — not used by the report; 32 and 35 stay (the report cites
    them). Added 24 (app UI), 25 (security headers), 43/44 (each demo PR in one view, via
    `scripts/evidence/pr-findings.sh`); re-took 01, 03 (✔ instead of emoji boxes), 31 (57 tests)
    and 39/40 (fresh demo-PR runs on the simplified pipeline). Repo About text updated to the real
    scope (it still listed GitOps/k3s/Kyverno/Falco).
    An independent examiner + presenter review then found inconsistencies an examiner would
    catch; all fixed: 13/14/15 now verify the image of main run #7 (the run in 02/03; digest read
    from the run's log, `scripts/evidence/verify-image.sh`); 41 is a read-only API read-back
    (`scripts/evidence/ruleset.sh`: active, no bypass actors); 38 re-taken with VERIFY_ONLY=1;
    25 shows the production `__Host-` cookie (compose now accepts `SESSION_COOKIE_SECURE=true`,
    default unchanged); 35 also proves "no pip, 0 setuid/setgid files"; 43/44 add the required
    checks and file names; new 00 (architecture diagram rendered by a digest-pinned mermaid-cli,
    `docs/architecture.mmd`) and 45 (fail-closed gate of PR #1's first run); 01 one screen, 02
    with the artifacts list; stale report text fixed (deploy job, checkov-k8s, Kubernetes-based
    AR-02/AR-05, run links, digest). GitHub-UI screenshots needing the owner's login (04, 05, 06,
    08, 09, 42) are now optional extras: the report no longer depends on them.
11. **Presentation (user, 2026-12-16):** "give me very detailed prompt which i will give to claude
    chat … create a zip file which all the necessary files inside it". `docs/presentation-prompt.md`
    (slide-by-slide plan, every screenshot mapped, speaker notes, Q&A) +
    `scripts/package-presentation.sh` (zip = prompt + tracked files except CLAUDE.md/PROGRESS.md +
    the user's own screenshots; default `~/securenotes-presentation.zip`).

## User actions
- [x] `gh auth login` done 2026-12-15: account `asimag-bot`, scopes gist, read:org, repo, workflow.
- [x] Git identity set by Claude: `asimag-bot` / `352487200+asimag-bot@users.noreply.github.com`.
- [x] VM RAM raised to 8 GB and rebooted (verified 2026-12-15, `scripts/host-check.sh`).
- [x] Claude Code restarted as kali (verified 2026-12-15: uid 1000, docker group active).
- [ ] Optional screenshots that need your GitHub login (docs/SCREENSHOTS.md has the click paths):
      most useful 04 and 42 (merge box "Merging is blocked"); also 05, 06, 08, 09. Then run
      `scripts/package-presentation.sh` again.
- [ ] Fill in your name in `docs/report.md` (⟪Your name⟫).

## Done
- CLAUDE.md, PROGRESS.md, .gitignore, docs/versions.md created; git repo initialised (branch `main`,
  no commit yet — waiting for git identity).
- `scripts/host-setup.sh` run (2026-12-15): gh 2.107.0 from the official repo (key fingerprints
  verified), jq 1.8.2, docker compose 2.40.3, `kali` added to the docker group.
- After the reboot (2026-12-15): `scripts/host-check.sh` (read-only) re-checked the host — 8 GB RAM,
  docker without sudo, ports free, gh logged in as kali. Evidence 33 (`gh auth status`, token
  masked) and 34 (host check) captured. `capture.sh` now also strips OSC terminal queries.

## In progress
- Nothing. Demo PRs #2/#3 stay open (red, blocked) as evidence — never merge them.

## Phase 4 summary (2026-12-16)
- CI/CD pipeline. Written and validated locally (actionlint 0, zizmor pedantic 0,
  Checkov 80+384 passed, kubeconform 21/21, Kyverno CLI 52/52 + rendered manifests pass,
  Semgrep 0, pip-audit 0, Trivy 0 fixable). Pulled forward from Phase 5 because the pipeline
  scans/deploys them: `deploy/k8s` (kustomize base + prod overlay) and `deploy/policies`.
  Checkov's GHA schema (3.4.15) rejects `permissions: attestations` and silently skips such
  files → the CI step scans a copy with that one line commented out + a guard (no check reads it).

- PR #1: first run red only because Syft could not write `/tmp` (the gate blocked it — fail
  closed); fixed with a private tmpfs; second run fully green (6 scanning jobs + Security gate +
  CodeQL python/actions) → squash-merged.
- `scripts/github-rulesets.sh`: `main` = PR required (0 approvals, squash only), required checks
  "Security gate", "CodeQL (python)", "CodeQL (actions)" from the GitHub Actions app (15368), no
  force push/deletion. (The `gitops` ruleset created at first is left on GitHub; decision 9.)

## Next
- User: put your name in `docs/report.md` and the prompt's fill-in block; optionally take 04/42
  (and 05, 06, 08, 09); re-run `scripts/package-presentation.sh`; attach the zip + paste
  `docs/presentation-prompt.md` into Claude chat.
- Optional, needs the user's OK: delete the unused `gitops` branch and its ruleset on GitHub.

## Phase 1 summary (2026-12-15)
- Flask app in `app/` (factory `app:create_app()`): register/login/logout, notes CRUD + search,
  per-user 404 authorisation, Argon2id (OWASP params m=19MiB,t=2,p=1), Flask-WTF CSRF everywhere,
  Flask-Limiter (login 5/min + 20/h, register 10/h, default 300/min), strict headers (CSP
  default-src 'none', no inline), `__Host-` Secure cookie in production, server-side session
  revocation on logout (`session_version`), JSON security logs, /healthz + /readyz,
  Prometheus metrics on internal port 9200 served by the gunicorn master (multiprocess mode).
- Plain SQLAlchemy 2.1 (no Flask-SQLAlchemy). Schema via `python -m app.initdb` (init container,
  advisory lock). Production config needs DB_HOST/DB_USER/DB_PASSWORD/DB_NAME + SECRET_KEY.
- gunicorn 27: 1 worker × 8 threads (exact per-pod rate limit), control socket disabled.
- Tests: 54 passing, 98 % coverage (gate 80 %), ruff clean. `scripts/smoke-test.sh` = 24 live
  checks (passed against gunicorn in production mode with SQLite).
- Dev env: `scripts/dev-setup.sh` (python3.15 venv, pip bootstrapped from sha256-pinned wheel).
- Evidence tooling: `scripts/evidence/capture.sh` + `term2png.py` (Pillow, own venv
  `.venv-evidence`, hash-pinned). Screenshot status in `docs/SCREENSHOTS.md` (31, 32 done).
- Decisions: Referrer-Policy `same-origin` (not `no-referrer`) because Flask-WTF requires a
  same-origin Referer on HTTPS POSTs; ruff `target-version = py313` so the formatter does not
  emit PEP 758 syntax that SAST parsers may not support.

## Phase 2 summary (2026-12-15)
- `Dockerfile`: builder venv from hashed requirements (`--require-hashes --only-binary=:all:`, venv
  without pip); runtime python:3.15.3-slim-trixie by digest, pip removed, uid/gid 10001
  (`--no-log-init`), setuid bits stripped, code owned by root, HEALTHCHECK `python -m
  app.healthcheck`, OCI labels (source, revision via build-arg). Syntax frontend pinned too.
- `.dockerignore` is an allowlist (only requirements.txt, gunicorn.conf.py, app/).
- `docker-compose.yml`: db (postgres 19 alpine by digest, user 70, PGDATA subdir of the volume),
  db-init (one-shot `python -m app.initdb`), app; all read-only, cap_drop ALL,
  no-new-privileges, memory/cpu/pids limits, tmpfs for /tmp and /run/metrics, backend network
  `internal: true`, ports on 127.0.0.1 only. Secrets as files (`.secrets/`, compose `secrets:`).
- App changes: `*_FILE` secret support (`SECRET_KEY_FILE`, `DB_PASSWORD_FILE`); `app/__init__.py`
  imports web modules lazily so `python -m app.initdb` loads only config/db/models (it failed
  writing Prometheus files on a read-only FS before). 57 tests, 97.9 % coverage.
- Scanners (`scripts/scan-local.sh`, pinned images in `scripts/lib/images.env`): Hadolint clean,
  Checkov 80 passed/0 failed, Trivy 0.77.0 (signature verified with cosign against the exact
  release workflow) → 0 fixable HIGH/CRITICAL; 48 unfixed HIGH in Debian base → AR-07.
- `scripts/check-pins.sh` (every image by digest, copies agree), `scripts/install-tools.sh`
  (cosign v3.1.6: sha256 + `gh release verify-asset`), `scripts/gen-env.sh`.
- Evidence 35–37 captured.

## Phase 3 summary (2026-12-15)
- Public repo `asimag-bot/securenotes-devsecops` created with `gh repo create` (wiki off), `main`
  pushed. README (mermaid pipeline diagram, controls table), MIT LICENSE, SECURITY.md (private
  reporting), `.github/dependabot.yml` (pip ×2 dirs, docker, docker-compose, github-actions,
  pre-commit; weekly, grouped, 7-day cooldown — security updates are not delayed).
- `.pre-commit-config.yaml`: pre-commit-hooks, Ruff, ShellCheck, zizmor frozen to commit SHAs;
  Gitleaks + Hadolint as local `docker_image` hooks using the CI digests; `check-pins.sh` hook.
  `.gitleaks.toml` = default rules + custom rule for hard-coded SECRET_KEY/DB passwords.
  `.gitleaksignore` = 3 exact fingerprints of dummy test keys in old commits (AR-08).
- `scripts/github-settings.sh` (idempotent, apply + verify via REST): Dependabot alerts and
  security updates, secret scanning + push protection, private vulnerability reporting, Actions
  allow-list (GitHub-owned + `docker/*` + `sigstore/cosign-installer`) with **SHA pinning
  required**, read-only GITHUB_TOKEN, Actions cannot create/approve PRs, fork PR approval for all
  outside contributors, CodeQL default setup not configured, squash-only merges. 16/16 ✔.
- Done-when checks: repo public ✔, settings verified (evidence 38) ✔, pre-commit installed and
  blocks a fake secret (evidence 17: `github-pat` + custom rule, HEAD unchanged) ✔.

## Problems / deviations from the brief
- RAM 1.9 GiB < 4 GB minimum (see decisions).
- Port 80 was occupied by an unrelated service (gone after the reboot).
- Kali's python3.15 `ensurepip` fails (bundled pip 25.1.1 wheel too old) → venv created
  `--without-pip` and pip bootstrapped from a sha256-pinned wheel (`scripts/dev-setup.sh`).
- Brief: "credentials from `.env`". Compose cannot mount environment-sourced secrets into
  read-only containers, and env-var secrets show in `docker inspect`; so `scripts/gen-env.sh`
  writes the CSPRNG credentials to `.secrets/` files (mounted via compose `secrets:`) and `.env`
  holds only non-secret settings.
- cosign installed in Phase 2 (brief: Phase 5) because it is needed to verify the Trivy image.
- Gitleaks' own pre-commit hook builds from source, and its v8.30.1 tag is on a release branch
  (autoupdate --freeze picks v8.30.0) → local docker_image hook with the CI image digest instead.
- Beyond the brief: Actions allow-list ("selected" actions), fork-PR approval for all outside
  contributors, squash-only merges. Secret-scanning non-provider patterns / validity checks were
  requested but GitHub keeps them disabled for this free public repo (optional extras).
- Earlier commits' PROGRESS.md named the unrelated program that held port 80 (now removed from
  the current text; history left as is — no rewrite without the user's OK).
- SCA demo: gunicorn 22.0.0 was tried first, but neither PyPI nor OSV lists a vulnerability for
  it → Jinja2 3.1.4 (CVE-2024-56201, CVE-2024-56326, CVE-2025-27516; fixed 3.1.5/3.1.6) instead.
- Brief says "ask the user to fix git identity himself"; the user asked Claude to do as much as
  possible alone, so Claude sets it from the GitHub profile (noreply email) after gh login.
