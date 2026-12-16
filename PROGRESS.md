# PROGRESS — SecureNotes DevSecOps

> New session? Read `CLAUDE.md`, then this file, then the current phase in
> `DevSecOps-Final-Project-Prompt.md`.

## Status at a glance
| Phase | Status |
|---|---|
| 0 Environment check & plan | done |
| 1 Application | done (2026-12-15) |
| 2 Container | **next** (RAM raised + reboot done 2026-12-15) |
| 3 GitHub repository | not started |
| 4 CI/CD pipeline | not started |
| 5 Kubernetes platform | not started |
| 6 Monitoring & runtime security | not started |
| 7 Vulnerable PR demo | not started |
| 8 Documentation & evidence | not started |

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
| Port 80 | **in use by `gophish` (root, started manually from a terminal; admin UI on 127.0.0.1:3333). Conflicts with k3s Traefik (ServiceLB binds host 80/443). Must be stopped before Phase 5** |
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
4. Gophish on port 80: not running after the reboot (it was started by hand) → ports 80/443/6443
   free. It must not be started again while k3s runs (Traefik needs 80/443).
5. Build brief stays local only (listed in `.git/info/exclude`, not in the public repo).
6. Claude Code must run as the normal user `kali`, not root (least privilege; the brief's model is
   "root steps go into scripts the user runs"; kali owns the repo, the gh login and git identity).
   2026-12-15 one session was started from a root `su` shell: it only ran read-only checks and
   wrote files as kali (`sudo -u kali`), then asked the user to restart as kali.

## User actions
- [x] `gh auth login` done 2026-12-15: account `asimag-bot`, scopes gist, read:org, repo, workflow.
- [x] Git identity set by Claude: `asimag-bot` / `352487200+asimag-bot@users.noreply.github.com`.
- [x] VM RAM raised to 8 GB and rebooted (verified 2026-12-15, `scripts/host-check.sh`).
- [ ] Restart Claude Code **as kali** (not from a root/`su` shell) in `~/securenotes` and say:
      "Continue the project. Read CLAUDE.md and PROGRESS.md first."

## Done
- CLAUDE.md, PROGRESS.md, .gitignore, docs/versions.md created; git repo initialised (branch `main`,
  no commit yet — waiting for git identity).
- `scripts/host-setup.sh` run (2026-12-15): gh 2.107.0 from the official repo (key fingerprints
  verified), jq 1.8.2, docker compose 2.40.3, `kali` added to the docker group.
- After the reboot (2026-12-15): `scripts/host-check.sh` (read-only) re-checked the host — 8 GB RAM,
  docker without sudo, ports free, gh logged in as kali. Evidence 33 (`gh auth status`, token
  masked) and 34 (host check) captured. `capture.sh` now also strips OSC terminal queries.

## In progress
- Waiting for the user to restart Claude Code as kali.

## Next
- Phase 2 (Dockerfile, compose with postgres, Hadolint/Checkov/Trivy locally). Profile: full.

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

## Problems / deviations from the brief
- RAM 1.9 GiB < 4 GB minimum (see decisions).
- Port 80 occupied by gophish.
- Kali's python3.15 `ensurepip` fails (bundled pip 25.1.1 wheel too old) → venv created
  `--without-pip` and pip bootstrapped from a sha256-pinned wheel (`scripts/dev-setup.sh`).
- Brief says "ask the user to fix git identity himself"; the user asked Claude to do as much as
  possible alone, so Claude sets it from the GitHub profile (noreply email) after gh login.
