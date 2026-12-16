# Security policy

SecureNotes is an academy final project that demonstrates a secure-by-design delivery
pipeline. It is not a hosted service, but reports are welcome and taken seriously.

## Supported versions

Only the latest commit on `main` (and the image digest published from it) is supported.

## Reporting a vulnerability

**Please do not open a public issue.** Use GitHub's private vulnerability reporting:

1. Go to the repository's **Security** tab.
2. Click **Report a vulnerability**.
3. Describe the issue, the affected file or endpoint, and steps to reproduce.

What to expect:

| Step | Target |
|---|---|
| Acknowledgement | within 3 days |
| First assessment (valid / severity) | within 7 days |
| Fix or documented risk decision | within 30 days for High/Critical |

Fixes are released as a new signed image; the advisory is published after the fix.

## Scope

In scope: the application code (`app/`), the container image and the CI/CD workflows
(`.github/`).
Out of scope: denial-of-service volume testing, social engineering, and findings in
third-party tools that should be reported to their maintainers.

## How this repository protects itself

- Secret scanning with push protection, plus a Gitleaks pre-commit hook and CI scan.
- Every GitHub Action pinned to a full commit SHA (enforced in the repository settings);
  every container image pinned by digest; Python dependencies pinned with hashes.
- A security pipeline (SAST incl. secrets and IaC, SCA incl. the container image) whose gate
  must pass before merge.
- Images are signed keylessly with Sigstore cosign and carry SBOM and provenance attestations;
  anyone can verify the signature and both attestations before running the image (`cosign verify`,
  `cosign verify-attestation --type cyclonedx`, `gh attestation verify`; commands in the
  [report](docs/report.md#11-how-to-reproduce), section 11).
- Accepted risks are listed, dated and reasoned in [`docs/accepted-risks.md`](docs/accepted-risks.md).
