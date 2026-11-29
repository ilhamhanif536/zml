#!/usr/bin/env bash
# ============================================================
# PDF -> R2, dari Codespaces. Tanpa ZIP: unduh langsung dari archive.org.
#
#   ./scripts/13-pdf-ke-r2.sh            # unduh semua yang belum ada, lalu unggah
#   ./scripts/13-pdf-ke-r2.sh --hanya 13  # hanya kitab 13_Al-Umm
#   ./scripts/13-pdf-ke-r2.sh --unggah    # lewati unduh, unggah yang sudah ada
#
# Butuh: CLOUDFLARE_API_TOKEN (scope R2 = Edit) + CF_ACCOUNT_ID
# ============================================================
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/00-variabel.sh
export CLOUDFLARE_ACCOUNT_ID="${CLOUDFLARE_ACCOUNT_ID:-$CF_ACCOUNT_ID}"

MODE_UNGGAH=0; HANYA=""
while [ $# -gt 0 ]; do
  case "$1" in
    --unggah) MODE_UNGGAH=1; shift ;;
    --hanya) HANYA="$2"; shift 2 ;;
    *) echo "opsi tidak dikenal: $1"; exit 1 ;;
  esac
done

[ -n "${CLOUDFLARE_API_TOKEN:-}" ] || { echo "!! CLOUDFLARE_API_TOKEN belum diisi"; exit 1; }
command -v wrangler >/dev/null 2>&1 && WR="wrangler" || WR="npx --yes wrangler@4"

ARSIP="${ARSIP:-$HOME/_pustaka}"
mkdir -p "$ARSIP"

# ---------- 1. unduh ----------
if [ "$MODE_UNGGAH" = "0" ]; then
  echo "==> 1/3 unduh PDF dari archive.org ke $ARSIP"
  if [ -n "$HANYA" ]; then
    python3 scripts/11-unduh-ulang.py "$ARSIP" --hanya "$HANYA"
  else
    python3 scripts/11-unduh-ulang.py "$ARSIP"
  fi
fi

JUMLAH=$(find "$ARSIP" -name '*.pdf' | wc -l | tr -d ' ')
[ "$JUMLAH" -gt 0 ] || { echo "!! tidak ada PDF di $ARSIP"; exit 1; }
echo "==> 2/3 berkas siap: $JUMLAH PDF ($(du -sh "$ARSIP" | cut -f1))"

# ---------- 2. bucket ----------
echo "==> membuat bucket $R2_BUCKET (bila belum ada)"
$WR r2 bucket create "$R2_BUCKET" 2>/dev/null || echo "    bucket sudah ada"

# ---------- 3. unggah ----------
echo "==> 3/3 unggah ke r2:$R2_BUCKET/$R2_PREFIX (aman diulang)"
cd "$ARSIP"
GAGAL=0; N=0
find . -name '*.pdf' -print0 | while IFS= read -r -d '' f; do
  kunci="$R2_PREFIX/${f#./}"
  N=$((N+1))
  printf '  [%d/%d] %s\n' "$N" "$JUMLAH" "${f#./}"
  $WR r2 object put "$R2_BUCKET/$kunci" --file "$f" \
      --content-type application/pdf \
      --cache-control "public, max-age=31536000, immutable" --remote --force >/dev/null \
    || { echo "    GAGAL: $kunci"; GAGAL=$((GAGAL+1)); }

  # --- berkas pendamping: URL sumber asli ikut tersimpan di sebelah PDF ---
  SRC=$(python3 - "$f" <<'PY2'
import json,os,sys
rel=sys.argv[1].lstrip('./')
akar=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try:
    d=json.load(open(os.path.join(akar,'data','sumber.json')))
except Exception:
    print(''); raise SystemExit
for slug,v in d.get('kitab',{}).items():
    for b in v.get('berkas',[]):
        if b.get('simpan','').endswith(rel) or os.path.basename(b.get('simpan',''))==os.path.basename(rel):
            print(b.get('url') or b.get('sumber') or ''); raise SystemExit
print('')
PY2
)
  if [ -n "$SRC" ]; then
    TMP=$(mktemp)
    printf 'Berkas   : %s\nSumber   : %s\nHalaman  : %s\nDiunduh  : %s\nSitus    : https://%s\n' \
      "${f#./}" "$SRC" "$(dirname "$SRC")" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$SITUS" > "$TMP"
    $WR r2 object put "$R2_BUCKET/$kunci.sumber.txt" --file "$TMP" \
        --content-type "text/plain; charset=utf-8" --remote --force >/dev/null 2>&1 \
      && echo "    + sumber.txt" || echo "    (sumber.txt gagal, tidak fatal)"
    rm -f "$TMP"
  fi
done

echo
echo "==> selesai. Cek satu berkas:"
echo "    curl -I https://$SITUS/pustaka/$R2_PREFIX/04_Bidayatul-Hidayah/Bidayatul-Hidayah_Al-Ghazali.pdf"
echo "    (harus 200 application/pdf)"
[ "$GAGAL" = "0" ] || echo "!! ada $GAGAL berkas gagal — jalankan ulang, berkas yang sudah ada dilewati"
