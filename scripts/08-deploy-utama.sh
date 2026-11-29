#!/usr/bin/env bash
# ============================================================
# Deploy halaman utama (zml.ai.id) ke Cloudflare Pages.
# TIDAK perlu `wrangler login` — cukup CLOUDFLARE_API_TOKEN.
#
# Pakai:
#   export CLOUDFLARE_API_TOKEN="token-anda"
#   export CF_ACCOUNT_ID="32karakter"
#   ./scripts/08-deploy-utama.sh
#   ./scripts/08-deploy-utama.sh --domain      # sekalian pasang zml.ai.id
# ============================================================
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/00-variabel.sh

PASANG_DOMAIN=0
[ "${1:-}" = "--domain" ] && PASANG_DOMAIN=1

# --- 1. cek prasyarat -------------------------------------------------
if [ -z "${CLOUDFLARE_API_TOKEN:-}" ]; then
  echo "!! CLOUDFLARE_API_TOKEN belum diisi."
  echo "   Buat di https://dash.cloudflare.com/profile/api-tokens"
  echo "   scopes: Account > Cloudflare Pages = Edit ; Account > Account Settings = Read"
  echo "   lalu:   export CLOUDFLARE_API_TOKEN=\"token-anda\""
  exit 1
fi
case "$CF_ACCOUNT_ID" in
  x*) echo "!! CF_ACCOUNT_ID belum diisi. Ambil 32 karakter di Dashboard -> Overview (panel kanan)."
      echo "   lalu:   export CF_ACCOUNT_ID=\"...\""
      exit 1 ;;
esac
export CLOUDFLARE_ACCOUNT_ID="$CF_ACCOUNT_ID"

# wrangler: pakai yang global, kalau tidak ada pakai npx (tanpa install)
if command -v wrangler >/dev/null 2>&1; then
  WR="wrangler"
else
  WR="npx --yes wrangler@4"
  echo "==> wrangler global tidak ada, memakai npx (sekali unduh)"
fi

echo "==> akun"
$WR whoami || { echo "!! token ditolak. Cek scopes token (Pages = Edit)."; exit 1; }

# --- 2. siapkan folder bersih ----------------------------------------
DIST="_dist-utama"
rm -rf "$DIST" && mkdir -p "$DIST"
cp -r sites/utama/. "$DIST/"
echo "==> berkas: $(ls -1 "$DIST" | tr '\n' ' ')"

# --- 3. buat project bila belum ada ----------------------------------
if ! $WR pages project list 2>/dev/null | grep -qw "$PAGES_PROJECT_UTAMA"; then
  echo "==> project $PAGES_PROJECT_UTAMA belum ada, dibuat"
  $WR pages project create "$PAGES_PROJECT_UTAMA" --production-branch=main || true
fi

# --- 4. deploy --------------------------------------------------------
echo "==> deploy $PAGES_PROJECT_UTAMA"
$WR pages deploy "$DIST" \
  --project-name="$PAGES_PROJECT_UTAMA" \
  --branch=main \
  --commit-dirty=true

rm -rf "$DIST"

echo
echo "    pratinjau : https://$PAGES_PROJECT_UTAMA.pages.dev/"

# --- 5. domain (opsional) --------------------------------------------
if [ "$PASANG_DOMAIN" = "1" ]; then
  echo "==> pasang domain $DOMAIN_UTAMA"
  $WR pages domain add "$PAGES_PROJECT_UTAMA" --domain "$DOMAIN_UTAMA" || \
    echo "   (bila gagal: domain mungkin sudah terpasang di project lain)"
  echo
  echo "    cek 1-3 menit lagi:  curl -I https://$DOMAIN_UTAMA"
else
  echo "    domain    : ./scripts/08-deploy-utama.sh --domain"
  echo "                atau: $WR pages domain add $PAGES_PROJECT_UTAMA --domain $DOMAIN_UTAMA"
fi
