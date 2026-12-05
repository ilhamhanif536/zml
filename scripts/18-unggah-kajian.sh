#!/usr/bin/env bash
# ============================================================
# Unggah hasil bangun-kajian ke R2, lalu pasang binding otomatis.
#   ./scripts/18-unggah-kajian.sh              # semua sub-bahasan
#   ./scripts/18-unggah-kajian.sh konsumsi     # satu sub-bahasan
#
# Sumber: ./_kajian_unggah/<slug>/  (dibuat oleh scripts/17-bangun-kajian.py)
# Tujuan R2: zml-arsip/kajian/<slug>/<berkas>
# ============================================================
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/00-variabel.sh
SIMPAN="$HOME/.zml-kredensial"

if [ -f "$SIMPAN" ]; then . "$SIMPAN"; fi
export CLOUDFLARE_ACCOUNT_ID="${CF_ACCOUNT_ID:-}"

if [ -z "${CLOUDFLARE_API_TOKEN:-}" ] || [ -z "${CF_ACCOUNT_ID:-}" ]; then
  echo "Kredensial belum ada. Jalankan dulu: ./scripts/15-unggah-mudah.sh --hanya 04"
  echo "(skrip itu yang menyimpan token ke $SIMPAN)"
  exit 1
fi
command -v wrangler >/dev/null 2>&1 && WR="wrangler" || WR="npx --yes wrangler@4"

ARSIP="${ARSIP:-$HOME/_pustaka}"
UNGGAH="_kajian_unggah"
PREFIX_K="kajian"

[ -d "$UNGGAH" ] || { echo "!! folder $UNGGAH tidak ada. Jalankan: python3 scripts/17-bangun-kajian.py"; exit 1; }

FILTER="${1:-}"
if [ -n "$FILTER" ]; then
  DAFTAR=("$UNGGAH/$FILTER")
  [ -d "${DAFTAR[0]}" ] || { echo "!! sub-bahasan '$FILTER' tidak ada di $UNGGAH"; ls "$UNGGAH"; exit 1; }
else
  mapfile -t DAFTAR < <(find "$UNGGAH" -mindepth 1 -maxdepth 1 -type d | sort)
fi

echo "==> pastikan bucket"
$WR r2 bucket create "$R2_BUCKET" >/dev/null 2>&1 || true

GAGAL=0
for d in "${DAFTAR[@]}"; do
  slug="$(basename "$d")"
  jml=$(find "$d" -maxdepth 1 -type f | wc -l | tr -d ' ')
  echo
  echo "==> [$slug] $jml berkas"
  n=0
  for f in "$d"/*; do
    [ -f "$f" ] || continue
    n=$((n+1))
    nama="$(basename "$f")"
    kunci="$PREFIX_K/$slug/$nama"
    case "$nama" in
      *.zip) TIPE="application/zip" ;;
      *.pdf) TIPE="application/pdf" ;;
      *) TIPE="application/octet-stream" ;;
    esac
    printf '  [%d/%d] %s\n' "$n" "$jml" "$nama"
    if ! KELUAR=$($WR r2 object put "$R2_BUCKET/$kunci" --file "$f" \
          --content-type "$TIPE" \
          --cache-control "public, max-age=31536000, immutable" --remote --force 2>&1 >/dev/null); then
      PESAN=$(printf '%s' "$KELUAR" | sed -e 's/\x1b\[[0-9;]*m//g' | grep -iE 'error|not exist|denied' | head -1 | cut -c1-90)
      echo "    GAGAL: $kunci  ${PESAN:+— $PESAN}"
      GAGAL=$((GAGAL+1))
    fi
  done
done

echo
echo "==> selesai (gagal: $GAGAL)"
echo
echo "LANGKAH TERAKHIR — sekali saja, di Dashboard:"
echo "  Pages -> kajian-situs -> Settings -> Functions -> R2 bucket bindings"
echo "      Variable name: PUSTAKA      Bucket: $R2_BUCKET"
echo "  lalu Deployments -> Redeploy"
echo
echo "Uji setelah redeploy:"
echo "  curl -I https://kajian.zml.ai.id/pustaka/kajian/${FILTER:-<slug>}/_paket.zip"
[ "$GAGAL" = "0" ] || exit 1
