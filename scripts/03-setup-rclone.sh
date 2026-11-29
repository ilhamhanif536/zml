#!/usr/bin/env bash
# Konfigurasi rclone untuk R2 (jalankan sekali).
set -euo pipefail
source "$(dirname "$0")/00-variabel.sh"
read -rp "Access Key ID R2: " AK
read -rsp "Secret Access Key R2: " SK; echo
rclone config create r2 s3 provider=Cloudflare \
  access_key_id="$AK" secret_access_key="$SK" \
  endpoint="https://$CF_ACCOUNT_ID.r2.cloudflarestorage.com" \
  acl=private region=auto
echo "selesai. uji: rclone lsd r2:"
