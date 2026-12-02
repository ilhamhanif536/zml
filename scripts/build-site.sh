#!/usr/bin/env bash
# Satukan sites/<proyek>/ + functions/ -> dist/ (output Pages). Tanpa dependencies.
set -euo pipefail
cd "$(dirname "$0")/.."
PROYEK="${1:-kitab}"
rm -rf dist && mkdir -p dist
cp -r "sites/$PROYEK/." dist/
# Pages Functions diletakkan di root output agar otomatis aktif
[ -d functions ] && cp -r functions dist/ 2>/dev/null || true
# setiap proyek punya prefix sendiri di R2; inject SITE_BASE ke index.html
if [ -n "${R2_PREFIX:-}" ]; then
  sed -i "s#window.SITE_BASE = window.SITE_BASE || '/pustaka/kitab';#window.SITE_BASE = window.SITE_BASE || '/pustaka/${R2_PREFIX}';#" dist/index.html || true
fi
echo "dist/ siap ($(du -sh dist | cut -f1)) untuk proyek: $PROYEK"
