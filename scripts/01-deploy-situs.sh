#!/usr/bin/env bash
# Deploy situs + Pages Function ke Cloudflare Pages.
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/00-variabel.sh
# Tanpa `wrangler login`: cukup CLOUDFLARE_API_TOKEN + CF_ACCOUNT_ID (lihat scripts/00-variabel.sh)
if [ -z "${CLOUDFLARE_API_TOKEN:-}" ]; then
  echo "!! CLOUDFLARE_API_TOKEN belum diisi (docs/LOGIN-TANPA-BROWSER.md)"; exit 1
fi
export CLOUDFLARE_ACCOUNT_ID="${CLOUDFLARE_ACCOUNT_ID:-$CF_ACCOUNT_ID}"
if command -v wrangler >/dev/null 2>&1; then WR="wrangler"; else WR="npx --yes wrangler@4"; fi

echo "==> 1/2 deploy Pages: $PAGES_PROJECT"
$WR pages deploy sites/kitab --project-name="$PAGES_PROJECT" --branch=main

echo "==> 2/2 verifikasi"
echo "    web   : https://$PAGES_PROJECT.pages.dev/"
echo "    pdf   : https://$PAGES_PROJECT.pages.dev/pustaka/kitab/   (listing folder)"
echo "    domain: tambahkan Custom domain $SITUS di dashboard Pages"
echo
echo "PENTING: Pages Function butuh binding R2 -> sudah ada di wrangler.toml."
echo "Bila project dibuat lewat dashboard: Settings -> Functions -> R2 binding:"
echo "    variable name = PUSTAKA, bucket = $R2_BUCKET"
