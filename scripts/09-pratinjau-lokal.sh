#!/usr/bin/env bash
# Pratinjau lokal di Codespaces: dua situs + mock R2 untuk PDF.
# Pakai: ./scripts/09-pratinjau-lokal.sh   (Ctrl+C untuk berhenti)
set -euo pipefail
cd "$(dirname "$0")/.."
PUSTAKA="${1:-../Koleksi_Kitab_Halal_Lifestyle/_PUSTAKA}"

if [ ! -d "$PUSTAKA" ]; then
  echo "Folder PDF tidak ditemukan: $PUSTAKA"
  echo "Letakkan folder _PUSTAKA di sebelah repo ini, atau jalankan:"
  echo "  ./scripts/09-pratinjau-lokal.sh /path/ke/_PUSTAKA"
  exit 1
fi

echo "==> menyalin situs ke _pratinjau/"
rm -rf _pratinjau && mkdir -p _pratinjau
cp -r sites/utama/. _pratinjau/
mkdir -p _pratinjau/kitab && cp -r sites/kitab/. _pratinjau/kitab/

echo "==> menjalankan server"
echo "   utama : http://localhost:8080/"
echo "   kitab : http://localhost:8080/kitab/"
echo "   PDF   : http://localhost:8080/pustaka/kitab/..."
python3 scripts/pratinjau_server.py "$PUSTAKA"
