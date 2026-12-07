#!/usr/bin/env python3
"""Pulihkan berkas sumber kajian yang hilang dari situs.

    python3 scripts/23-pulihkan-sumber.py --cek     # lihat saja
    python3 scripts/23-pulihkan-sumber.py           # pulihkan

Latar: commit 91f627a ("kajian: hasil susunan") menghapus 51 PDF dan 13 ZIP
dari sites/kajian/<sub>/ karena skrip 17 dijalankan tanpa --statis di
Codespace berupa repo baru (kajian-zip/ sudah tidak dilacak git, jadi
"sumber" dianggap kosong).

Skrip ini:
  1. Mencari PDF yang masih ada di riwayat git (commit sebelum penghapusan).
     Untuk setiap sub, diambil berkas dari commit TERAKHIR yang masih punya.
  2. Menaruhnya kembali di sites/kajian/<sub>/berkas/
  3. Menjalankan skrip 17 --statis supaya halaman sumber dibuat ulang
     lengkap dengan tautan PDF + tombol ZIP.

Bila riwayat git tidak bisa dibaca (riwayat sudah dipangkas), skrip
melaporkannya dan memberi tahu apa yang masih bisa dilakukan.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITUS = os.path.join(AKAR, "sites", "kajian")
CEK = "--cek" in sys.argv

# commit yang menghapus berkas sumber
COMMIT_HAPUS = sys.argv[sys.argv.index("--commit") + 1] \
    if "--commit" in sys.argv else "91f627a"


def git(*arg):
    r = subprocess.run(["git", "-C", AKAR, *arg], capture_output=True, text=True)
    return r.returncode == 0, r.stdout


def sub_dir():
    return [x for x in sorted(os.listdir(SITUS))
            if os.path.isdir(os.path.join(SITUS, x))
            and x not in ("data", "assets")]


def pdf_di_commit(commit):
    """{sub: [(path, sha), ...]} untuk semua PDF di commit tertentu."""
    ok, out = git("ls-tree", "-r", commit, "sites/kajian/")
    if not ok:
        return None
    hasil = {}
    for baris in out.splitlines():
        meta, path = baris.split("\t", 1)
        if not path.lower().endswith(".pdf"):
            continue
        bagian = path.split("/")
        if len(bagian) < 5 or bagian[3] != "berkas":
            continue
        # hanya PDF sumber (bukan hasil susunan di tulis/.../berkas/)
        sha = meta.split()[2]
        hasil.setdefault(bagian[2], []).append((path, sha))
    return hasil


def main():
    if not os.path.isdir(SITUS):
        sys.exit("!! jalankan dari folder repo (sites/kajian/ tidak ditemukan)")

    ok, _ = git("rev-parse", "--git-dir")
    if not ok:
        sys.exit("!! folder ini bukan repo git — tidak bisa memulihkan "
                 "dari riwayat. Jalankan skrip 17 --statis dari komputer "
                 "yang masih punya kajian-zip/.")

    print(f"==> mencari PDF sumber di riwayat git (commit sebelum {COMMIT_HAPUS})")
    semua = pdf_di_commit(COMMIT_HAPUS + "^")
    if semua is None:
        sys.exit(f"!! commit {COMMIT_HAPUS} tidak ditemukan di riwayat.\n"
                 "   Riwayat mungkin sudah dipangkas. Jalankan skrip 17 "
                 "--statis dari komputer yang masih punya kajian-zip/.")

    kurang = {}
    for sub in sub_dir():
        ada = set()
        folder = os.path.join(SITUS, sub, "berkas")
        if os.path.isdir(folder):
            ada = {x for x in os.listdir(folder) if x.lower().endswith(".pdf")}
        perlu = [(p, sha) for p, sha in semua.get(sub, [])
                 if os.path.basename(p) not in ada]
        if perlu:
            kurang[sub] = perlu
            print(f"  {sub}: {len(perlu)} PDF perlu dipulihkan "
                  f"(sudah ada {len(ada)})")

    if not kurang:
        print("  semua berkas sudah lengkap.")
        print("\n  Catatan: kalau kajian-zip/ masih lengkap, Anda TIDAK perlu skrip ini.")
        print("  Cukup:  python3 scripts/17-bangun-kajian.py --statis")
        print("          python3 scripts/20-tulis.py")
    else:
        total_mb = 0
        for sub, perlu in kurang.items():
            tujuan = os.path.join(SITUS, sub, "berkas")
            print(f"\n  memulihkan {sub}:")
            if not CEK:
                os.makedirs(tujuan, exist_ok=True)
            for path, sha in perlu:
                nama = os.path.basename(path)
                ok2, isi = (False, b"")
                if not CEK:
                    r = subprocess.run(["git", "-C", AKAR, "cat-file", "-p", sha],
                                       capture_output=True)
                    ok2 = r.returncode == 0
                    isi = r.stdout
                if CEK:
                    print(f"     (cek) {nama}")
                    continue
                if not ok2:
                    print(f"     !! {nama} tidak bisa dibaca dari git")
                    continue
                with open(os.path.join(tujuan, nama), "wb") as f:
                    f.write(isi)
                total_mb += len(isi) / 1048576
                print(f"     + {nama} ({len(isi)/1048576:.1f} MB)")
        if CEK:
            print(f"\n  {sum(len(x) for x in kurang.values())} PDF siap dipulihkan.")
            print("  (mode --cek tidak menulis apa pun — itu sebabnya '0.0 MB')")
        else:
            print(f"\n  total dipulihkan: {total_mb:.1f} MB")

    if CEK:
        print("\n  (mode --cek: tidak ada yang diubah)")
        return

    # bangun ulang halaman sumber
    skrip17 = os.path.join(AKAR, "scripts", "17-bangun-kajian.py")
    print("\n==> membangun ulang halaman sumber (skrip 17 --statis)")
    r = subprocess.run([sys.executable, skrip17, "--statis"], cwd=AKAR)
    if r.returncode != 0:
        print("\n!! skrip 17 gagal. Periksa pesan di atas.")
        print("   Kalau karena kajian-zip/ kosong, itu memang wajar: skrip 17")
        print("   memakai PDF di sites/kajian/<sub>/berkas/ yang baru dipulihkan.")
        return

    print("\n==> catatan")
    print("  Halaman hasil susunan (tulis/) tidak disentuh skrip ini.")
    print("  Lanjutkan dengan:  git add -A && git commit -m 'kajian: pulihkan sumber' && git push")


if __name__ == "__main__":
    main()
