#!/usr/bin/env bash
# render-diagram.sh — render the architecture diagram docs/architecture.mmd (the report's section 3)
# to docs/screenshots/00-architecture.png with mermaid-cli, run from the official image pinned by
# digest in scripts/lib/images.env. GitHub renders Mermaid itself, but PDFs and slides need an image.
# Usage: scripts/evidence/render-diagram.sh
set -euo pipefail
cd "$(dirname "$0")/../.."
# shellcheck source=scripts/lib/images.env
source scripts/lib/images.env
docker run --rm --user "$(id -u):$(id -g)" -v "${PWD}/docs:/data" "${MERMAID_CLI_IMAGE}" \
  --input /data/architecture.mmd --output /data/screenshots/00-architecture.png \
  --scale 3 --backgroundColor white --quiet
echo "saved docs/screenshots/00-architecture.png"
