#!/usr/bin/env python3
"""Menulis README.txt di folder paket ZIP (dipanggil oleh 10-paket-zip.sh)."""
import json, os, sys

out, nama = sys.argv[1], sys.argv[2]
man = json.load(open(os.path.join(out, 'manifest.json')))
peta = json.load(open(os.path.join(out, 'peta-arsip.json')))

arasip = "\n".join(
    "  {:24s} {:3d} berkas {:7.1f} MB  ({})".format(
        a['zip'], a['berkas'], a['mb'], ', '.join(f.split('_')[0] for f in a['folder']))
    for a in peta['arsip'])

teks = f"""PAKET ARSIP KITAB — zml.ai.id
=========================================
Berkas : {man['jumlah']} PDF · {man['total_mb']} MB · dibuat {man['dibuat']}

Isi folder ini:
  {nama}-NN.zip      arsip PDF, tiap ZIP BERDIRI SENDIRI (bisa diekstrak terpisah)
  peta-arsip.json    daftar ZIP -> folder kitab di dalamnya
  manifest.json      path + ukuran + SHA-256 + URL sumber tiap berkas
  index-berkas.csv   versi tabel (bisa dibuka di Excel/Sheets)
  README.txt         berkas ini

Daftar arsip:
{arasip}

Struktur di dalam ZIP (contoh):
  01_Ihya-Ulumuddin/Ihya-Ulumuddin_Al-Ghazali.pdf
  03_Tafsir-Al-Qurthubi/Tafsir-Al-Qurthubi_jilid-01.pdf
  ... (30 folder kitab)

--- Unggah ke Cloudflare R2 ---
1. Ekstrak semua ZIP ke satu folder kerja:
     for z in {nama}-*.zip; do unzip -q "$z" -d _PUSTAKA; done
2. Unggah:
     rclone sync ./_PUSTAKA "r2:zml-arsip/kitab" --progress --transfers 8
3. Verifikasi (tidak ada yang hilang/korup):
     ./scripts/07-verify-upload.sh manifest.json

--- Cek keutuhan arsip offline ---
     python3 -c "import json;[print(b['sha256']+'  '+b['path']) for b in json.load(open('manifest.json'))['berkas']]" > SUM.txt
     sha256sum -c SUM.txt

--- Catatan hak cipta ---
Sebagian berkas berasal dari Internet Archive dan merupakan terbitan berbayar.
Untuk pemakaian pribadi. Jika arsip ini dipublikasikan, batasi aksesnya
(mis. Cloudflare Access) atau tandai status lisensi tiap kitab.
"""
open(os.path.join(out, 'README.txt'), 'w').write(teks)
print("    README.txt ditulis")
