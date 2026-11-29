#!/usr/bin/env bash
# Buat manifest.json (daftar berkas + ukuran + SHA-256) dari folder PDF.
# Dipakai untuk verifikasi setelah unggah ke R2.
set -euo pipefail
SRC="${1:?pakai: ./06-manifest.sh /path/ke/_PUSTAKA}"
OUT="${2:-manifest.json}"
cd "$SRC"
{
  echo '{'
  echo '  "dibuat": "'"$(date -u +%Y-%m-%dT%H:%M:%SZ)"'",'
  echo '  "jumlah": '"$(find . -name '*.pdf' | wc -l)"','
  echo '  "berkas": ['
  first=1
  find . -name '*.pdf' | sort | while IFS= read -r f; do
    key="${f#./}"
    size=$(stat -c%s "$f")
    sum=$(sha256sum "$f" | cut -d' ' -f1)
    [ $first -eq 1 ] || echo ','
    first=0
    printf '    {"path":"%s","size":%s,"sha256":"%s"}' "$key" "$size" "$sum"
  done
  echo
  echo '  ]'
  echo '}'
} > "$OUT"
echo "manifest: $OUT ($(grep -c sha256 "$OUT") berkas)"
