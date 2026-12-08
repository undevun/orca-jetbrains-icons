#!/bin/sh
# Render assets/cover.html to assets/cover.png (1600x1000) with Playwright's headless Chromium.
set -e
cd "$(dirname "$0")/.."
CHROME="${CHROME:-$(ls -d "$HOME"/Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-mac-*/chrome-headless-shell | tail -1)}"
"$CHROME" --headless --disable-gpu --allow-file-access-from-files --hide-scrollbars \
  --window-size=1600,1000 --screenshot="$PWD/assets/cover.png" "file://$PWD/assets/cover.html"
