#!/usr/bin/env bash
# Cek kesiapan domain setelah Pages dipasang: DNS, HTTPS, PDF, header.
# Pakai: ./scripts/12-cek-domain.sh
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/00-variabel.sh

OK="  ✔"; NO="  ✘"
gagal=0
cek(){ printf "%-58s" "$1"; }

echo "== Domain ============================================================"
for h in "$DOMAIN_UTAMA" "$SITUS"; do
  cek "DNS $h"
  ip=$(dig +short "$h" A 2>/dev/null | head -1 || true)
  if [ -z "$ip" ]; then ip=$(getent hosts "$h" | awk '{print $1}' | head -1); fi
  if [ -n "$ip" ]; then echo "$OK ($ip)"; else echo "$NO belum ada A/CNAME"; gagal=$((gagal+1)); fi
done

echo
echo "== Halaman ============================================================"
for u in "https://$SITUS_UTAMA/" "https://$SITUS/"; do
  cek "$u"
  code=$(curl -s -o /dev/null -m 20 -w '%{http_code}' "$u" || echo 000)
  if [ "$code" = "200" ]; then echo "$OK 200"; else echo "$NO $code"; gagal=$((gagal+1)); fi
done

echo
echo "== Berkas PDF (R2) ==================================================="
uji="https://$SITUS/pustaka/$R2_PREFIX/02_Al-Muwafaqat/Al-Muwafaqat_Asy-Syatibi.pdf"
cek "HEAD PDF contoh"
hdr=$(curl -s -o /dev/null -m 25 -w '%{http_code} %{content_type}' -I "$uji" || echo "000 -")
echo "$hdr" | grep -q "200" && echo "$OK $hdr" || echo "$NO $hdr (normal bila data belum diunggah)"
cek "Range request (206)"
r=$(curl -s -o /dev/null -m 25 -w '%{http_code}' -H 'Range: bytes=0-1023' "$uji" || echo 000)
[ "$r" = "206" ] && echo "$OK 206" || echo "$NO $r (butuh berkas terunggah)"

echo
echo "== Header keamanan ==================================================="
h=$(curl -s -D- -o /dev/null -m 20 "https://$SITUS_UTAMA/" || true)
for k in strict-transport-security x-content-type-options referrer-policy; do
  cek "$k"
  echo "$h" | grep -qi "^$k" && echo "$OK ada" || echo "$NO belum (pasang _headers)"
done

echo
echo "======================================================================"
if [ "$gagal" -eq 0 ]; then echo "STATUS: SIAP ✔"; else echo "STATUS: $gagal item belum beres (lihat ✘ di atas)"; fi
cat <<'TXT'

Urutan bila masih ✘:
  1. deploy    : ./scripts/08-deploy-utama.sh  &&  ./scripts/01-deploy-situs.sh
  2. domain    : wrangler pages domain add zml-utama    --domain zml.ai.id
                 wrangler pages domain add kitab-situs  --domain kitab.zml.ai.id
  3. R2 binding: Dashboard -> Pages -> kitab-situs -> Settings -> Functions
                 name=PUSTAKA  bucket=zml-arsip
  4. data      : ./scripts/02-upload-berkas.sh ./_PUSTAKA
TXT
