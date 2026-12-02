#!/usr/bin/env bash
# ============================================================
# Unggah PDF ke R2 tanpa setting apa pun.
#   ./scripts/15-unggah-mudah.sh            -> tanya token sekali, lalu unggah semua
#   ./scripts/15-unggah-mudah.sh --hanya 13 -> satu kitab saja
#
# Token disimpan di ~/.zml-kredensial (izin 600), jadi tidak ditanya lagi
# selama codespace hidup.
# ============================================================
set -uo pipefail
cd "$(dirname "$0")/.."
SIMPAN="$HOME/.zml-kredensial"

ARGS=("$@")                       # diteruskan ke skrip 13
MUDAH_JUDUL="Unggah PDF ke R2"

echo "=============================================="
echo " $MUDAH_JUDUL"
echo "=============================================="

# ---------- 1. ambil kredensial ----------
if [ -f "$SIMPAN" ]; then
  # shellcheck disable=SC1090
  . "$SIMPAN"
  echo "memakai kredensial tersimpan ($SIMPAN)"
else
  echo "Token Cloudflare diminta sekali saja, lalu disimpan di $SIMPAN"
  echo "(kalau ingin ganti token: hapus berkas itu)"
  echo
  read -rsp "1) Tempel API Token lalu Enter : " CLOUDFLARE_API_TOKEN; echo
  read -rp  "2) Tempel Account ID lalu Enter : " CF_ACCOUNT_ID
  if [ -z "${CLOUDFLARE_API_TOKEN:-}" ] || [ -z "${CF_ACCOUNT_ID:-}" ]; then
    echo "!! keduanya harus diisi. Ulangi."; exit 1
  fi
  umask 077
  printf 'export CLOUDFLARE_API_TOKEN=%q\nexport CF_ACCOUNT_ID=%q\n' \
    "$CLOUDFLARE_API_TOKEN" "$CF_ACCOUNT_ID" > "$SIMPAN"
  chmod 600 "$SIMPAN"
  echo "tersimpan."
fi
export CLOUDFLARE_ACCOUNT_ID="$CF_ACCOUNT_ID"

# ---------- 2. cek token ----------
echo
echo "==> memeriksa token ke Cloudflare"
HASIL=$(curl -s -m 25 -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
  "https://api.cloudflare.com/client/v4/accounts/$CF_ACCOUNT_ID/tokens/verify" || true)

case "$HASIL" in
  *'"status":"active"'*)
      echo "    token AKTIF ✔" ;;
  *"Invalid API Token"*)
      echo "    ✘ token ditolak. Hapus $SIMPAN lalu ulangi dengan token yang benar."
      exit 1 ;;
  *"Invalid account"*|*"Invalid account ID"*|*"1001"*)
      echo "    ✘ Account ID ditolak. Hapus $SIMPAN lalu ulangi."
      exit 1 ;;
  "")
      echo "    (tidak bisa menghubungi Cloudflare — lanjut saja, mungkin jaringan lambat)" ;;
  *"Could not route"*|*"object identifier is invalid"*)
      echo "    ✘ Account ID tidak dikenal Cloudflare. Ambil 32 karakter dari Dashboard -> Overview (panel kanan bawah)."
      echo "      Hapus $SIMPAN lalu ulangi."
      exit 1 ;;
  *)
      echo "    tanggapan: $(printf '%s' "$HASIL" | head -c 180)"
      echo "    lanjut saja; kalau izin kurang, akan terlihat saat unggah." ;;
esac

# ---------- 3. jalankan unggahan ----------
echo
echo "==> mulai unggah ${ARGS[*]:-(semua)}"
bash scripts/13-pdf-ke-r2.sh "${ARGS[@]}"
