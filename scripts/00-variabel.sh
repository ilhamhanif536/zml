#!/usr/bin/env bash
# ============================================================
# Konfigurasi tunggal. Isi 2 nilai di bawah, sisanya aman.
# Saat di Codespaces, nilai bisa datang dari Codespaces Secrets
# (Settings -> Secrets) sehingga tidak perlu ditulis di file ini.
# ============================================================

# --- wajib (dari Cloudflare Dashboard -> Overview, panel kanan bawah) ---
export CF_ACCOUNT_ID="${CF_ACCOUNT_ID:-xxxxxxxxxxxxxxxxxxxxxxxx}"

# --- opsional: biarkan begini kecuali ingin ganti nama ---
export DOMAIN_UTAMA="${DOMAIN_UTAMA:-zml.ai.id}"
export SUB_SITUS="${SUB_SITUS:-kitab}"
export R2_BUCKET="${R2_BUCKET:-zml-arsip}"
export R2_PREFIX="${R2_PREFIX:-kitab}"
export PAGES_PROJECT="${PAGES_PROJECT:-kitab-situs}"
export PAGES_PROJECT_UTAMA="${PAGES_PROJECT_UTAMA:-zml-utama}"

# --- turunan ---
export SITUS="$SUB_SITUS.$DOMAIN_UTAMA"
export SITUS_UTAMA="$DOMAIN_UTAMA"

# --- cek cepat: peringatkan bila masih placeholder ---
case "$CF_ACCOUNT_ID" in
  x*) echo "[peringatan] CF_ACCOUNT_ID belum diisi (lihat scripts/00-variabel.sh atau Codespaces Secrets)" >&2 ;;
esac
