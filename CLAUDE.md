# CLAUDE.md — SecureNotes DevSecOps final project

**Read PROGRESS.md first.** Then re-read the section of the current phase in
`DevSecOps-Final-Project-Prompt.md` (the full build brief) before starting it.

## What this project is
A student's academy final project: a Flask + PostgreSQL app ("SecureNotes") delivered through a
secure-by-design pipeline (pre-commit → PR → GitHub Actions security pipeline → security gate →
signed + attested image in GHCR → `gitops` branch → Argo CD on k3s → Kyverno → hardened app +
NetworkPolicies → Prometheus/Grafana + Falco). No live demo: evidence = screenshots + reports.
The student must be able to explain every part, so explain decisions in plain English.

**Scope decisions by the user (override the brief):** 2026-12-16 — **no DAST**: the brief's ZAP
job, `.zap/rules.tsv` and screenshot 16 are intentionally dropped; the pipeline is SAST (Semgrep,
CodeQL, Gitleaks, IaC/workflow checks) + SCA (pip-audit, Trivy fs/image, SBOM) + tests. Do not
re-add DAST. 2026-12-16 — **scope cut to SAST + SCA** (1 hour left incl. the report): Phases 5–6
(k3s, Argo CD, Kyverno admission, Sealed Secrets, TLS, monitoring, Falco) are dropped; `deploy/`
stays, validated in CI only; Phase 7 = demo PRs #2 (SAST) / #3 (SCA); Phase 8 = `docs/report.md`.

## How to work
- Work through the phases (brief §6) in order, with a todo list. End of each phase: run its
  "Done when" checks, commit, update PROGRESS.md, give the user 3–5 plain-English lines
  (what was built, why it matters, what they must do).
- Stop only for: sudo/firewall changes, GitHub setting changes, or decisions only the user can make.
- Root steps go into idempotent scripts in `scripts/` (`set -euo pipefail`) that the user can review.
  The user has allowed Claude to run sudo on this lab VM; they give the password in chat when needed.
  **Never write any password, token or key into a file, commit, log or memory.**
- Never run destructive commands (delete data/volumes, uninstall, force-push, rewrite history)
  without asking first. Stop only processes Claude started.
- Check current versions/syntax in official docs at build time; if the brief conflicts with the
  docs, follow the docs and note it in PROGRESS.md. Record every tool version in `docs/versions.md`.
- Never weaken a check to go green (no disabled rules, raised thresholds, blanket ignores). Single,
  dated, reasoned suppressions only, listed in `docs/accepted-risks.md`.
- Everything reproducible: scripts in `scripts/`, all config in git. Manual user steps documented
  with exact click paths.
- Keep PROGRESS.md current (done / in progress / next / problems); update before context fills.

## Security rules (non-negotiable, brief §3)
1. Never ask for secrets in chat (GitHub: user runs `gh auth login`). Never print or commit secrets.
   `.env` is gitignored, `.env.example` committed. K8s secrets in git only as SealedSecrets.
2. Pin every GitHub Action to a full 40-char commit SHA + `# vX.Y.Z` comment, resolved with `gh api`
   from the official repo. Pin every container image by digest. Python deps pinned with hashes.
3. Minimal third-party actions (actions/*, github/codeql-action, docker/*, Sigstore installer).
   Scanners run as official images pinned by digest, or checksum-verified binaries.
4. Workflows: top-level `permissions: contents: read`; extra perms per job only;
   `persist-credentials: false` except the one pushing job; never `pull_request_target`.
5. No long-lived CI credentials: GITHUB_TOKEN for GHCR, keyless cosign (OIDC), pull-based deploy.
   Zero stored repository secrets.
6. Admin UIs only via `kubectl port-forward`/SSH tunnel. Only the app via ingress. Never expose 6443.
7. Every scanner: report as artifact; SARIF upload with its own `category` and `if: always()`;
   gate fails only after uploading.
8. Deploy images by digest only — no tags, never `latest`.

## Known gotchas (brief §4 — verify again at build time)
Trivy March-2026 compromise (avoid v0.69.4–0.69.6, trivy-action/setup-trivy tags; see
GHSA-69fq-xp46-6x23) · Kyverno ≥1.20: only `policies.kyverno.io/v1` ValidatingPolicy /
ImageValidatingPolicy · Cosign 3.x new bundle format — test Kyverno verification · Argo CD 3.3+
server-side apply · CodeQL Action v4, default setup off · SHA-pinning setting blocks composite
actions with tag refs · GHCR package must be made public; lowercase names · pushing workflows needs
`workflow` scope · Falco on k3s: `/run/k3s/containerd/containerd.sock`,
modern eBPF · gunicorn multiprocess Prometheus metrics · Postgres non-root: PGDATA subdir +
emptyDirs · no `bitnamicharts/*` · amd64 host (no multi-arch needed).

## Host facts (Phase 0)
Kali Rolling, x86_64, 4 vCPU (VMware VM), cgroup v2, BTF present, private LAN IP 192.168.0.104
behind NAT (not publicly reachable). See PROGRESS.md for current status and decisions.
