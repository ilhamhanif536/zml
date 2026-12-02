#!/usr/bin/env bash
# ============================================================
# Diagnosa kredensial Cloudflare TANPA membocorkan token.
#   ./scripts/16-diagnosa-kredensial.sh
# Menampilkan: panjang, kelas karakter, bentuk Account ID,
# dan status tiga endpoint Cloudflare. Aman untuk ditempel ke chat.
# ============================================================
set -uo pipefail
SIMPAN="$HOME/.zml-kredensial"

bersihkan() {   # buang spasi, kutip, backslash, awalan "Bearer"
  printf '%s' "$1" | tr -d '[:space:]\\' | sed -e 's/^["'"'"']//' -e 's/["'"'"']$//' -e 's/^[Bb]earer//'
}

if [ -f "$SIMPAN" ]; then
  . "$SIMPAN"
  echo "sumber: berkas tersimpan ($SIMPAN)"
else
  echo "berkas $SIMPAN tidak ada — memakai nilai dari lingkungan"
fi

T=$(bersihkan "${CLOUDFLARE_API_TOKEN:-}")
A=$(bersihkan "${CF_ACCOUNT_ID:-}")

echo
echo "---- BENTUK NILAI (bukan isinya) ----"
printf 'panjang token  : %s karakter\n' "${#T}"

# kelas karakter token
huruf=$(printf '%s' "$T" | tr -cd 'A-Za-z' | wc -c)
angka=$(printf '%s' "$T" | tr -cd '0-9' | wc -c)
simbol=$(printf '%s' "$T" | tr -cd -c 'A-Za-z0-9' | wc -c)
printf 'penyusun token : %s huruf, %s angka, %s simbol\n' "$huruf" "$angka" "$simbol"

case "$T" in
  "") echo "  -> KOSONG: token tidak masuk sama sekali" ;;
  *" "*) echo "  -> masih ada spasi di dalam token" ;;
esac
[ "${#T}" -lt 20 ] && echo "  -> terlalu pendek: kemungkinan Token ID, bukan token value"
[ "$simbol" -gt 0 ] && echo "  -> ada karakter simbol: biasanya token murni huruf+angka"

printf 'panjang account: %s karakter\n' "${#A}"
if printf '%s' "$A" | grep -Eq '^[0-9a-f]{32}$'; then
  echo "  -> bentuk BENAR (32 heksadesimal)"
elif printf '%s' "$A" | grep -Eq '^[A-Za-z0-9_-]{32}$'; then
  echo "  -> panjang 32 tapi ada huruf non-hex; masih mungkin, tapi periksa lagi"
else
  echo "  -> bentuk TIDAK seperti Account ID (harus 32 huruf/angka)"
fi
[ "${#A}" -gt 45 ] && echo "  -> terlalu panjang: mungkin tertukar dengan token"

echo
echo "---- UJI KE CLOUDFLARE (hanya kode status) ----"
uji() {
  kode=$(curl -s -o /tmp/.diag.json -w '%{http_code}' -m 25 \
        -H "Authorization: Bearer $T" "https://api.cloudflare.com/client/v4$1" || echo 000)
  pesan=$(head -c 200 /tmp/.diag.json 2>/dev/null | tr -d '\n')
  printf '%-34s HTTP %s\n' "$1" "$kode"
  case "$pesan" in
    *'"success":true'*) echo "    -> BERHASIL ✔" ;;
    *"Invalid API Token"*) echo "    -> token ditolak" ;;
    *"Could not route"*|*"object identifier"*) echo "    -> Account ID tidak dikenal" ;;
    *"Authentication error"*) echo "    -> token tidak punya izin untuk ini" ;;
    "") : ;;
    *) echo "    -> $(printf '%s' "$pesan" | head -c 120)" ;;
  esac
}
uji "/accounts/$A/tokens/verify"
uji "/accounts/$A"
uji "/accounts/$A/r2/buckets"

rm -f /tmp/.diag.json
echo
echo "---- LANGKAH BERIKUT ----"
echo "Tempel seluruh keluaran ini ke chat (aman: tidak memuat token)."
