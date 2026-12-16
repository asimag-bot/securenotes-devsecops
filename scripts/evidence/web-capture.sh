#!/usr/bin/env bash
# web-capture.sh — screenshot a public web page into docs/screenshots/NN-name.png with headless
# Chromium from the official Playwright image (pinned by digest in scripts/lib/images.env).
# The container is the sandbox (Chromium's own sandbox is off, as in Playwright's default).
# Usage: scripts/evidence/web-capture.sh NN-name URL [WIDTHxHEIGHT]   (default 1440x900)
set -euo pipefail
cd "$(dirname "$0")/../.."
# shellcheck source=scripts/lib/images.env
source scripts/lib/images.env
name="$1"
url="$2"
size="${3:-1440x900}"
mkdir -p docs/screenshots
# shellcheck disable=SC2016  # $1..$3 are expanded by the inner bash, not here
docker run --rm --init --ipc=host --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -v "${PWD}/docs/screenshots:/out" "${PLAYWRIGHT_IMAGE}" \
  bash -c 'exec "$(ls -d /ms-playwright/chromium-*/chrome-linux*/chrome | head -1)" --headless=new \
    --no-sandbox --disable-gpu --hide-scrollbars --force-device-scale-factor=2 \
    --window-size="$1" --virtual-time-budget=15000 --screenshot="/out/$2.png" "$3" 2>/dev/null' \
  _ "${size/x/,}" "${name}" "${url}"
echo "saved docs/screenshots/${name}.png"
