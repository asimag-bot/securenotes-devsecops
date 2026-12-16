# Prompt for Claude chat: build my final-project presentation

> **How to use this.** Attach `securenotes-presentation.zip`, then paste everything below the
> line into Claude chat. Turn on **Settings → Capabilities → Code execution and file creation**
> first; Claude needs it to unzip the files and build the `.pptx`. Fill in the block first.

---

## 0. Fill in before you send
- **Presenter:** ⟪your name⟫
- **Course / academy:** ⟪course name⟫
- **Date of the defence:** ⟪date⟫
- **Talk length:** 15 minutes + Q&A *(change if different; section 9 says what to cut for 10 minutes)*
- **Language:** English
- **Theme wish (optional):** clean, light background, dark text, one accent colour; green = pass, red = blocked

## 1. Your role and what I need
You are an expert technical presentation designer and DevSecOps engineer. I am a student defending
my academy **DevSecOps final project**, "SecureNotes", in front of examiners.
- There is **no live demo**. The evidence is the screenshots and the report in the attached zip.
- The examiners know DevSecOps. They will check that every claim on a slide is backed by evidence.

**Deliverables:**
1. **One PowerPoint file**, `SecureNotes-DevSecOps-presentation.pptx`, 16:9:
   - every slide has **speaker notes**, written in the first person, as I will say them;
   - every screenshot from the zip is placed (see the mapping in section 5).
2. **In the chat:**
   - a slide-by-slide outline (title + one-line message per slide);
   - a table **screenshot file → slide number**;
   - the result of the self-check in section 8.

If you cannot open the zip or create files, stop and tell me to enable code execution. Do not guess
the content.

## 2. How to use the zip
The zip has a top folder `securenotes-presentation/`. Work in this order:
1. Unzip it. Read **`docs/report.md` completely**. It is the primary source and has the story,
   numbers and decisions.
2. Read **`docs/SCREENSHOTS.md`**. It says what every screenshot shows.
3. For exact numbers, read **`docs/evidence/NN-name.txt`**. That is the plain-text copy of each
   terminal screenshot.
4. **Open and look at every PNG** in `docs/screenshots/` before placing it: check what is on it,
   its size, and where the key line is.
5. Only if you need a detail, look at:
   - `docs/accepted-risks.md`, `docs/versions.md`, `README.md`, `SECURITY.md`;
   - `.github/workflows/devsecops.yml` and `codeql.yml`, `.pre-commit-config.yaml`;
   - `Dockerfile`, `docker-compose.yml`, `app/`, `tests/`, `scripts/`, and `PROGRESS.md` (the build
     log).

## 3. Hard rules
1. **Only facts from the files.** Never invent numbers, tool names, versions, results or features.
   Quote numbers exactly as in `docs/evidence/*.txt` and `docs/report.md`. If two sources differ,
   use the evidence file and tell me in the chat.
2. **Scope.** The delivered scope is a **SAST + SCA pipeline** plus a hardened container and a
   signed image.
   - **DAST**, the **Kubernetes/GitOps runtime** (k3s, Argo CD, Kyverno, Sealed Secrets) and
     **monitoring** (Prometheus/Grafana, Falco) were *deliberately left out* because of the time
     available.
   - They appear **only** on the scope slide and the future-work slide, framed as decisions, never
     as done.
3. **Every PNG in `docs/screenshots/` must appear on at least one slide**, in the main deck or the
   appendix.
   - Optional screenshots (04, 05, 06, 07, 08, 09, 42) may or may not be in the zip. If one is
     present, use it on the slide named in section 5. If not, skip it silently.
4. **Readability.**
   - Body text ≥ 18 pt, titles ≥ 28 pt, at most ~6 short bullets per slide. Use one idea per slide.
   - Keep the aspect ratio of every image; never stretch.
   - Crop or zoom tall screenshots to the part that matters (section 5 says which part) and put the
     full image in the appendix.
5. **Highlights.** On every evidence screenshot, add a thin coloured box or arrow around the
   **key line** named in section 5: red for "blocked/failed", green for "passed/verified".
6. **Consistency.** Use one colour code (green = pass, red = blocked, amber = decision/gate),
   slide numbers, and a small footer: "SecureNotes · DevSecOps final project · ⟪presenter⟫".
7. Nothing in the files is secret; keep redactions exactly as they are (e.g. `<redacted>` cookie
   values).

## 4. The project in one page (from the report; verify details there)
- **App:** SecureNotes, a small Flask + PostgreSQL notes app.
  - Security controls built in: Argon2id password hashing, CSRF on every form, strict CSP and
    security headers, a `__Host-` session cookie (Secure, HttpOnly, SameSite=Lax), login rate
    limiting, per-user authorization (no IDOR), parameterised SQL (ORM), autoescaping, and JSON
    security logs.
  - 57 tests (18 of them security tests); coverage 97.9 % counting lines + branches (99 % lines
    only, as in the CI summary); gate ≥ 80 %.
- **Container:** multi-stage build, base image pinned by digest, non-root uid 10001, read-only root
  filesystem, all capabilities dropped, no-new-privileges, no pip, 0 setuid/setgid files, health
  check, secrets as files.
- **Flow (diagram `00`):** pre-commit hooks → pull request → DevSecOps Pipeline + CodeQL → one
  **Security gate** job → **ruleset on `main`** (gate + CodeQL must pass, no bypass) → squash
  merge → on `main` the **exact scanned image** is pushed to GHCR by digest, **keyless-signed**
  (cosign), and attested with an **SBOM** (CycloneDX) and **SLSA provenance**.
- **Pipeline jobs and thresholds:**
  - **Secrets scan:** Gitleaks over the full history.
  - **SAST:** Semgrep `p/python`, `p/flask`, `p/owasp-top-ten`, `p/secrets`; gate on ERROR.
    CodeQL Python + Actions (security-extended) runs as its own workflow.
  - **SCA:** pip-audit fails on any vulnerability that has a fix; Trivy filesystem fails on fixable
    HIGH/CRITICAL.
  - **IaC & workflow scan:** 5 checks — pin check, Hadolint, Checkov (Dockerfile + GitHub
    Actions), zizmor, actionlint.
  - **Unit tests:** Ruff (incl. security rules `S`) + format, pytest with coverage ≥ 80 %.
  - **Build & image scan:** Docker buildx, Trivy image (fixable HIGH/CRITICAL), Syft SBOM (SPDX +
    CycloneDX).
  - **Security gate:** needs the 6 jobs; **fail-closed**, so a crashed scanner counts as a failure.
  - **Publish, sign & attest:** runs on `main` only, never for pull requests.
- **Findings:** every scanner except pip-audit, actionlint and the pin check uploads **SARIF** to
  GitHub code scanning with its own category, even when the job fails.
- **Securing the pipeline itself:**
  - every Action pinned to a full commit SHA, and the repo setting *requires* it;
  - scanners run as official images pinned by digest; the Trivy signature is verified (lesson of
    the March-2026 Trivy supply-chain compromise);
  - the default token is read-only, `persist-credentials: false`, no `pull_request_target`;
  - minimal third-party actions (allow-list: GitHub-owned + `docker/*` +
    `sigstore/cosign-installer`);
  - **0 stored secrets** (GITHUB_TOKEN for GHCR, OIDC for signing).
- **Four scenarios:**
  1. A clean change passes. Main run #7 is all green and publishes, signs and attests the image
     `sha256:424d6e23…`, which is verified locally. Fail-closed is shown by PR #1's first run.
  2. A secret is blocked before the commit (pre-commit Gitleaks).
  3. SAST: SQL injection in PR #2 is blocked (Semgrep 2 ERROR, Ruff S608, CodeQL
     `py/sql-injection` high; merge state BLOCKED).
  4. SCA: vulnerable Jinja2 3.1.4 in PR #3 is blocked (pip-audit: 3 advisories, fixed in
     3.1.5/3.1.6; merge state BLOCKED).

## 5. Slide-by-slide plan (main deck ≈ 23 slides, then the appendix)
For each slide: **title — key message**, content, images (with crop + highlight), speaker notes
(write 4–8 natural sentences that explain *why*, not only *what*), and time. Times assume
15 minutes.

1. **Title.** "SecureNotes — a secure-by-design DevSecOps pipeline (SAST + SCA)"
   - Content: presenter, course, date.
   - Image: `01-repo-home.png`, cropped to the repo name, the About text and the README title with
     the green "passing" badges. Highlight the two badges in green.
   - Notes: one sentence on what the project is; there is no live demo, everything is proven with
     screenshots from the real repository. *(0:20)*
2. **Agenda.** Problem → scope → architecture → app & container → pipeline & gate → supply chain →
   4 scenarios → results, risks, lessons. *(0:15)*
3. **Problem and goal.** "Find security problems before they ship, automatically, on every change."
   - Shift-left: catching problems is cheaper earlier.
   - The goal: every change is scanned, one gate decides, and only the scanned image ships.
     *(0:40)*
4. **Scope — what I built and what I left out on purpose.**
   - A two-column table, "In scope / Out of scope (decided)". Take both lists from report §1.
   - Notes: the time limit; I chose depth (SAST + SCA done properly, with evidence) over breadth.
     *(0:40)*
5. **Architecture — how a change flows.**
   - Image: `00-architecture.png`, full width.
   - Walk left to right; amber = decisions (gate, ruleset), green = publish. *(1:00)*
6. **The app and its built-in security.**
   - Image: `24-app-ui.png` (small).
   - A table *threat → control* from report §2: stolen passwords → Argon2id; CSRF → tokens;
     XSS → autoescape + CSP; SQLi → ORM parameters; IDOR → per-user checks; brute force → rate
     limit; session theft → `__Host-` cookie. *(0:50)*
7. **Proof: headers, security tests, coverage.**
   - `25-security-headers.png`: highlight `Content-Security-Policy` and the `Set-Cookie:
     __Host-securenotes=<redacted>; Secure; HttpOnly; …` line.
   - `32-security-tests.png`: crop to the list of test names and "18 passed"; highlight 2–3 names
     (IDOR, SQL injection, CSRF).
   - `31-unit-tests-coverage.png`: crop to the TOTAL line with 97.9 %.
   - Notes:
     - 25 was taken over local HTTP with the production cookie setting; HSTS is only sent over
       HTTPS, which a test proves.
     - `X-RateLimit-Limit: 300` is the general per-IP limit; login has its own 5/min + 20/h.
       *(0:50)*
8. **Hardened container.**
   - `35-compose-hardening.png`: crop to the user/read-only/cap-drop lines, "CapEff 0",
     "NOT writable: /", "pip module: not installed", "setuid/setgid files: 0".
   - `36-container-scans.png`: crop to the PASS lines and "Trivy signature verified".
   - Notes: why each control limits what an attacker can do after a breach. *(0:50)*
9. **Shift-left: pre-commit hooks.**
   - Table of the hooks from `.pre-commit-config.yaml`, grouped:
     - secrets — Gitleaks, detect-private-key;
     - code — Ruff check + format;
     - containers — Hadolint, pin check;
     - workflows — zizmor;
     - scripts — ShellCheck;
     - hygiene — file checks.
   - Notes: same pinned tools as CI, so local = server. *(0:40)*
10. **The pipeline — jobs, tools, thresholds.**
    - A table with columns Job | Tools | Fails when…, split visually into **SAST** and **SCA**.
    - Notes:
      - why two SCA thresholds — pip-audit: any fixable; Trivy: fixable HIGH/CRITICAL, so that
        unfixable OS findings don't block every build (AR-07);
      - Semgrep gates on ERROR. *(1:00)*
11. **One Security gate, fail-closed.**
    - `03-security-gate-summary.png`: highlight "Gate: ✔ PASS" (green).
    - `45-fail-closed-gate.png`: highlight "Build & image scan ✘" and "Gate: ✘ BLOCKED" (red).
    - Notes:
      - one required check instead of many;
      - in PR #1's first run the SBOM tool crashed, and the gate turned red, not green;
      - that run was the earlier, larger pipeline (9 IaC checks then, 5 now). *(0:50)*
12. **Findings land in GitHub (SARIF).**
    - The SARIF categories from report §5.
    - Use `06-code-scanning-by-tool.png` if present, else the alert lines of
      `43-sast-pr-detail.png` / `44-sca-pr-detail.png` (section "Code-scanning alerts that are NEW
      in this PR").
    - Notes: uploads run with `if: always()` before the job fails, so findings are never lost.
      *(0:40)*
13. **Securing the pipeline itself.**
    - `38-github-settings-api.png`: crop to the ✔ lines; highlight "require full-length commit SHA
      pins", "Default GITHUB_TOKEN permissions read", "repository secrets stored: 0".
    - `41-branch-ruleset.png`: highlight "bypass actors: none" and the three required checks.
    - Add `08-…`/`09-…` if present.
    - Bullets: SHA pinning, digest pinning, read-only token, `persist-credentials: false`, no
      `pull_request_target`, allow-list, 0 secrets. *(1:00)*
14. **Scenario 1 — a clean change passes.**
    - `02-pipeline-green.png`: crop to the job graph; highlight "Publish, sign & attest" (green).
      Optionally show the artifacts list small.
    - Notes: main run #7; the push to `main` re-runs everything, then publishes. *(0:40)*
15. **Supply chain — publish exactly what was scanned.**
    - `13-cosign-verify.png`: highlight the identity/issuer lines and "→ 1 valid signature(s)".
    - `14-gh-attestation-verify.png`: highlight the SLSA predicate line and the success line.
    - `15-sbom-excerpt.png`: highlight "CycloneDX 1.7 components: 2831".
    - `11-ghcr-package.png`: the public package; highlight `sha256-424d6e23…`.
    - `12-attestations.png`: 3 provenance attestations, "by devsecops.yml@refs/heads/main".
    - Use a 2×2 or 3+2 layout, or split into two slides (15a verification, 15b GHCR). The digest is
      read from run #7's own log, so 02 → 13/14/15 is one chain.
    - Notes: keyless = no key to steal. *(1:15)*
16. **Scenario 2 — a secret is blocked before it enters git.**
    - `17-precommit-blocks-secret.png`: crop to the Gitleaks "Failed" block (RuleID `github-pat`
      and `securenotes-hardcoded-app-secret`, "leaks found") and the final "BLOCKED … HEAD
      unchanged" line; highlight red.
    - Notes: two more layers follow — push protection and the CI secrets scan. *(0:40)*
17. **Scenario 3 — SAST: SQL injection (PR #2) is blocked.**
    - Show the vulnerable f-string and the safe ORM version (both in report §7).
    - `43-sast-pr-detail.png`: highlight "Merge state reported by GitHub: BLOCKED", "Security gate
      ✘ fail" and the `py/sql-injection high` line.
    - `39-sast-pr-findings.png`: crop to the job graph with SAST ✘, Unit tests ✘, Security gate ✘.
    - Add `04-…`/`05-…` if present.
    - Notes: the developer skipped the hooks with `--no-verify`, and CI still caught it three ways
      (Semgrep, Ruff S608, CodeQL). *(1:15)*
18. **Scenario 4 — SCA: a vulnerable dependency (PR #3) is blocked.**
    - `44-sca-pr-detail.png`: highlight BLOCKED, the `jinja2==3.1.4` lines and the three pip-audit
      lines "→ fixed in 3.1.5/3.1.6".
    - `40-sca-pr-findings.png`: crop to SCA ✘ and Security gate ✘.
    - Add `42-…` if present.
    - Notes:
      - the unit tests stayed green, because old versions still *work*; that's why SCA matters;
      - Trivy labels these CVEs MEDIUM while GitHub shows two as "high" (CVSS); pip-audit's
        stricter rule blocked it;
      - side lesson: gunicorn 22.0.0 had no advisory, so always check demos against real
        databases. *(1:15)*
19. **Results checklist.** The table from report §8, with ✅/➖ and screenshot numbers. *(0:40)*
20. **Accepted risks.** The AR-01…AR-08 table from report §9, shortened.
    - Explain AR-07: 48 HIGH findings without a fix in the Debian base image; the gate is "fixable
      HIGH/CRITICAL", and the hardening limits the impact.
    - Explain AR-08: dummy test keys in old commits, ignored by exact fingerprint.
    - Rule: no check was weakened; every exception is dated and reasoned. *(0:40)*
21. **Lessons learned.** 5–6 bullets from the report:
    - fail-closed gates;
    - defence in depth (hooks can be skipped, CI cannot);
    - pin everything and verify signatures (Trivy 2026 incident);
    - publish by digest exactly what was scanned;
    - verify demos against real databases;
    - evidence must be reproducible (scripts). *(0:40)*
22. **Limitations and future work.** From report §10: DAST (ZAP), the Kubernetes runtime with
    admission control for signed images, monitoring/runtime security. *(0:30)*
23. **Thank you — questions?** Repo URL + QR code: `https://github.com/asimag-bot/securenotes-devsecops`. *(0:10)*

**Appendix (after "Questions"):**
- A1–A6: full-size `01`, `31`, `32`, `35`, `36`, `38`, one per slide, titled.
- A7: tools & versions, a compact table from `docs/versions.md`.
- A8–A10: backup Q&A slides with the 6–8 hardest questions from section 6 (question as title,
  3-bullet answer).
- Any optional screenshot that did not fit the main deck (e.g. `07-dependabot.png`) goes here.

**Screenshot → slide map (every file must be used):**
- 00→5
- 01→1, A1
- 02→14
- 03→11
- 11→15
- 12→15
- 13→15
- 14→15
- 15→15
- 17→16
- 24→6
- 25→7
- 31→7, A2
- 32→7, A3
- 35→8, A4
- 36→8, A5
- 38→13, A6
- 39→17
- 40→18
- 41→13
- 43→17 (+12)
- 44→18 (+12)
- 45→11
- Optional: 04→17, 05→17, 06→12, 07→appendix, 08→13, 09→13, 42→18.

## 6. Q&A preparation (put these in the speaker notes of the matching slides and on the backup slides)
Answer each in 2–4 sentences, using only the files. Starting points:
1. **Why only SAST + SCA?** It was a time-boxed decision. A smaller scope done properly, with
   evidence, beats a broad scope done half-way. DAST, Kubernetes admission control and monitoring
   are the next steps (report §10).
2. **SAST vs SCA?**
   - SAST reads *our* code for vulnerable patterns: Semgrep, CodeQL, plus secrets and IaC
     checks.
   - SCA checks *third-party* components against vulnerability databases: pip-audit, Trivy fs and
     image.
3. **Why both pip-audit and Trivy?**
   - They use different databases and thresholds.
   - pip-audit (PyPI advisories) fails on any fixable Python vulnerability.
   - Trivy also covers OS packages in the image and fails on fixable HIGH/CRITICAL.
4. **GitHub shows two Jinja2 CVEs as "high", Trivy says MEDIUM — which is right, and what
   blocked PR #3?**
   - GitHub uses the CVSS score; Trivy uses its vendor severity.
   - Trivy's HIGH/CRITICAL gate didn't fire; pip-audit (any fixable) blocked the PR.
5. **Why are there 200 open Trivy alerts / 48 HIGH on `main`?**
   - They are Debian base-image packages with **no fix available** (AR-07).
   - The gate is "fixable HIGH/CRITICAL" (0 here).
   - The hardening limits the impact; switch to a hardened base image when that changes.
6. **Why one Security gate job?** The ruleset needs one stable required check. The gate needs all
   6 jobs and is fail-closed: a skipped or crashed job counts as failure (screenshot 45).
7. **What if a developer skips the hooks (`--no-verify`)?** PR #2 did exactly that. CI caught it
   with Semgrep, Ruff S608 and CodeQL, and the ruleset blocked the merge.
8. **How does keyless signing work?**
   - The workflow gets a short-lived GitHub OIDC token.
   - Sigstore Fulcio issues a short-lived certificate bound to the workflow identity
     (`devsecops.yml@refs/heads/main`).
   - The signature is logged in the Rekor transparency log.
   - Verifiers check the identity + issuer. There is no long-lived key to steal and no stored
     secret.
9. **What are an SBOM and SLSA provenance?**
   - The SBOM lists every component in the image: CycloneDX, 2831 components.
   - Provenance says which workflow, commit and repo built it.
   - Both are signed attestations that anyone can verify (13–15, 12).
10. **Why pin Actions to commit SHAs and images to digests?**
    - Tags can be moved. The Trivy compromise of March 2026 (noted in the project) did exactly
      this; the tj-actions/changed-files incident of March 2025 is a well-known public example.
    - A SHA or digest is immutable. Dependabot updates the pins through PRs that run the full
      pipeline.
11. **`persist-credentials: false`, no `pull_request_target`, read-only token — why?**
    - Least privilege: a compromised step can't push with a leftover token.
    - `pull_request_target` would run fork code with write permissions.
12. **How is "zero stored secrets" possible?** GHCR uses the built-in GITHUB_TOKEN, and signing uses
    OIDC. Screenshot 38 shows "repository secrets stored: 0".
13. **Could the admin merge a red PR?** No. The ruleset has no bypass actors (41), and the merge
    state is BLOCKED (43/44).
14. **Why are required checks tied to the GitHub Actions app (id 15368)?** So that a status with the
    same name posted by anything else (e.g. via the API) cannot satisfy the rule.
15. **97.9 % or 99 % coverage?** 97.9 % counts lines + branches (31). The CI summary's 99 % counts
    lines only. Both are above the 80 % gate.
16. **The secret files in 35 look world-readable — is that a problem?**
    - Compose file secrets are read-only bind mounts that keep the host file mode.
    - The only process runs as uid 10001 with no capabilities.
    - In production use a secrets manager.
17. **How does the app normally prevent SQLi, IDOR, XSS, CSRF and brute force?** Use report §2 and
    the 18 security tests in 32, by name.
18. **How are exceptions handled?** Single, dated, reasoned suppressions in
    `docs/accepted-risks.md`; never a disabled rule or a raised threshold.
19. **Why does Semgrep gate only on ERROR?** ERROR rules are high-confidence. Lower severities are
    reported in code scanning without blocking every PR.
20. **Why are PR #2 and PR #3 still open?** They are evidence. They must stay red and blocked and
    are never merged.
21. **On the PR page some checks named "CodeQL", "Semgrep OSS", "Trivy" are red while
    "CodeQL (python)" is green — why?**
    - The first ones are code-scanning *result* checks, one per uploaded tool.
    - The ruleset requires the *jobs* "Security gate", "CodeQL (python)", "CodeQL (actions)".
22. **What happens after a merge?** On `main` the pipeline runs again. Only then does *Publish, sign
    & attest* push the scanned image by digest and sign/attest it.
23. **Why did the first PR #1 run fail?** Syft (the SBOM tool) could not write `/tmp` in its
    container, so the gate turned red (fail-closed). It was fixed with a private tmpfs.

## 7. Design guidance
- Clean layout with a light background. Put the screenshots large and keep text short, with the
  details in the speaker notes.
- Show each evidence slide as a claim in the title plus its proof: one screenshot with one
  highlight.
- Recreate the tables (scope, threats → controls, pipeline jobs, results checklist, accepted risks)
  as **native PowerPoint tables**, not images.
- If `00-architecture.png` is too small to read on a slide, you may redraw it with native shapes.
  Use the same boxes, labels and colours, and keep the PNG in the appendix.
- Use a consistent icon or colour for SAST vs SCA throughout.

## 8. Self-check before you deliver (print the results in the chat)
1. Table of **every PNG in `docs/screenshots/` → slide number(s)**, with none missing.
2. Every number on a slide has been checked against `docs/evidence/*.txt` or `docs/report.md`. List
   any you could not verify.
3. Nothing out of scope (DAST, Kubernetes, Argo CD, Kyverno, Falco, monitoring) is presented as
   done.
4. Every slide has speaker notes. The total speaking time fits the talk length.
5. Images keep their aspect ratio; text is ≥ 18 pt; the highlights sit on the right lines.
6. The file is named `SecureNotes-DevSecOps-presentation.pptx` and is offered for download.

## 9. If the talk must be 10 minutes
- Move slides 2, 9, 12, 19 and 22 to the appendix.
- Merge 6 + 7 into one slide (24 + 25) and 14 + 15 into one (02 + 13 + 14).
- Keep the four scenarios, the gate, and supply chain: they are the core of the defence.
