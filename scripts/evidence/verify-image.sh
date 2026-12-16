#!/usr/bin/env bash
# verify-image.sh — verify, from this machine, the image that a pipeline run on main published.
# The digest is read from that run's own log, so the image is exactly the one the run scanned and
# pushed. What to verify:
#   signature   cosign keyless signature (identity = the main-branch workflow, issuer = GitHub OIDC)
#   provenance  GitHub artifact attestation (SLSA build provenance), with gh attestation verify
#   sbom        the signed CycloneDX SBOM attestation, decoded (excerpt)
# Read-only. Usage: scripts/evidence/verify-image.sh <run-id> signature|provenance|sbom
set -euo pipefail
REPO="asimag-bot/securenotes-devsecops"
run="$1"
what="$2"
digest="$(gh run view "${run}" --repo "${REPO}" --log 2>/dev/null |
  grep -m1 -oE 'digest: sha256:[0-9a-f]{64}' | cut -d' ' -f2 || true)"
[[ -n "${digest}" ]] || { echo "no pushed image digest in the log of run ${run}" >&2; exit 1; }
IMG="ghcr.io/${REPO}@${digest}"
ID="https://github.com/${REPO}/.github/workflows/devsecops.yml@refs/heads/main"
ISS="https://token.actions.githubusercontent.com"
echo "Image pushed by run ${run} (digest from the run's log):"
echo "  ${IMG}"
echo
case "${what}" in
  signature)
    printf '$ cosign verify <image> \\\n    --certificate-identity %s \\\n    --certificate-oidc-issuer %s\n' "${ID}" "${ISS}"
    cosign verify "${IMG}" --certificate-identity "${ID}" --certificate-oidc-issuer "${ISS}" 2>&1 >/dev/null |
      sed '/^$/d'
    cosign verify "${IMG}" --certificate-identity "${ID}" --certificate-oidc-issuer "${ISS}" 2>/dev/null |
      jq -r '"→ \(length) valid signature(s) from the main-branch pipeline"'
    ;;
  provenance)
    printf '$ gh attestation verify oci://<image> --repo %s \\\n    --signer-workflow %s/.github/workflows/devsecops.yml\n' "${REPO}" "${REPO}"
    gh attestation verify "oci://${IMG}" --repo "${REPO}" \
      --signer-workflow "${REPO}/.github/workflows/devsecops.yml" 2>&1
    ;;
  sbom)
    echo '$ cosign verify-attestation <image> --type cyclonedx (same identity + issuer) | decode'
    cosign verify-attestation "${IMG}" --type cyclonedx --certificate-identity "${ID}" \
      --certificate-oidc-issuer "${ISS}" 2>/dev/null | head -1 | jq -r '.payload' | base64 -d |
      jq -r '"SBOM format: \(.predicate.bomFormat) \(.predicate.specVersion)   components: \(.predicate.components | length)",
             "", "Python packages in the image (excerpt):",
             (.predicate.components | map(select(.purl // "" | startswith("pkg:pypi/"))) | sort_by(.name)
               | .[:14][] | "  \(.name) \(.version)   \(.purl)")'
    ;;
  *) echo "usage: $0 <run-id> signature|provenance|sbom" >&2; exit 2 ;;
esac
