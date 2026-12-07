#!/usr/bin/env python3
"""SATU PERINTAH untuk memperbarui kajian.zml.ai.id.

    python3 scripts/21-jalan-sekali.py

Menjalankan berurutan, berhenti kalau ada yang gagal:

    1. 22-rapikan.py        buang sisa folder bernama lama (/konsumsi)
    2. 17-bangun-kajian.py  SUMBER: PDF dari kajian-zip/  (mode statis, baku)
    3. 20-tulis.py          HASIL SUSUNAN: DOCX dari tulisan/
    4. 19-perbaiki-beranda  beranda + sitemap

Sesudah itu cukup:
    git add -A && git commit -m "kajian: perbarui bahan" && git push

Tidak ada unggah manual, token, atau R2 binding.
"""
import os
import subprocess
import sys

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKRIP = os.path.join(AKAR, "scripts")
PY = sys.executable

URUTAN = [
    ("22-rapikan.py", []),
    ("17-bangun-kajian.py", []),
    ("20-tulis.py", []),
    ("19-perbaiki-beranda.py", []),
]


def jalan(nama, arg):
    path = os.path.join(SKRIP, nama)
    if not os.path.exists(path):
        print(f"\n  !! skrip tidak ada: scripts/{nama}")
        print("     Pastikan ZIP perbaikan sudah di-unzip di folder repo ini.")
        return False
    print(f"\n{'=' * 66}")
    print(f"==> scripts/{nama} {' '.join(arg)}".rstrip(), flush=True)
    print("=" * 66, flush=True)
    r = subprocess.run([PY, path, *arg], cwd=AKAR)
    return r.returncode == 0


def main():
    if not os.path.isdir(os.path.join(AKAR, "sites", "kajian")):
        sys.exit("!! jalankan dari folder repo (sites/kajian/ tidak ditemukan)")

    print("MEMPERBARUI KAJIAN — satu jalan", flush=True)
    for nama, arg in URUTAN:
        if not jalan(nama, arg):
            print(f"\n!! berhenti: scripts/{nama} gagal.")
            if nama == "17-bangun-kajian.py":
                print("   Penyebab tersering: folder kajian-zip/ kosong.")
                print("   Taruh ZIP sub-bahasan di kajian-zip/, lalu jalankan lagi:")
                print("       python3 scripts/21-jalan-sekali.py")
            else:
                print("   Perbaiki pesan di atas, lalu jalankan perintah ini lagi.")
            sys.exit(1)

    print(f"\n{'=' * 66}")
    print("SELESAI. Satu langkah lagi:\n", flush=True)
    print('    git add -A && git commit -m "kajian: perbarui bahan" && git push\n')
    print("Lalu tunggu Cloudflare Pages selesai, dan cek:")
    print("    https://kajian.zml.ai.id/")
    print("    https://kajian.zml.ai.id/konsumsi-halal/berkas/  (daftar PDF)")
    print("=" * 66)


if __name__ == "__main__":
    main()
