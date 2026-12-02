#!/usr/bin/env bash
# Unggah PDF ke R2 pada prefix proyek: s3://$R2_BUCKET/$R2_PREFIX/...
# PDF TIDAK disajikan sebagai subdomain terpisah — dibaca oleh
# Pages Function /pustaka/* di kitab.zml.ai.id (lihat site/functions/).
set -euo pipefail
SOURCE="${1:?pakai: ./02-upload-berkas.sh /path/ke/Koleksi_Kitab_Halal_Lifestyle/_PUSTAKA}"
source "$(dirname "$0")/00-variabel.sh"

command -v wrangler >/dev/null || { echo "install: npm i -g wrangler"; exit 1; }
wrangler r2 bucket create "$R2_BUCKET" 2>/dev/null || echo "bucket sudah ada"

echo "==> unggah ke r2:$R2_BUCKET/$R2_PREFIX (resumable, aman diulang)"
if command -v rclone >/dev/null; then
  rclone sync "$SOURCE" "r2:$R2_BUCKET/$R2_PREFIX" \
    --progress --transfers 8 --checkers 16 \
    --header-upload "Cache-Control: public, max-age=31536000, immutable"
else
  echo "rclone tidak ada -> fallback wrangler per berkas (lambat tapi jalan)"
  cd "$SOURCE"
  find . -name '*.pdf' -print0 | while IFS= read -r -d '' f; do
    key="$R2_PREFIX/${f#./}"
    wrangler r2 object put "$R2_BUCKET/$key" --file "$f" \
      --content-type application/pdf \
      --cache-control "public, max-age=31536000, immutable" || echo "GAGAL: $key"
  done
fi

echo
echo "==> cek cepat setelah deploy situs:"
echo "    curl -I https://$SITUS/pustaka/$R2_PREFIX/01_Ihya-Ulumuddin/Ihya-Ulumuddin_Al-Ghazali.pdf"
echo "    harus 200 application/pdf (atau 206 bila Range)"
