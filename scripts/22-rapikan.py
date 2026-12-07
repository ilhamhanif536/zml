#!/usr/bin/env python3
"""Rapikan sisa nama lama SEBELUM menjalankan skrip 17 & 20.

    python3 scripts/22-rapikan.py --cek     # lihat saja, tidak mengubah apa pun
    python3 scripts/22-rapikan.py           # jalankan

Yang dilakukan:
  1. Kalau ada folder  sites/kajian/konsumsi/  DAN  sites/kajian/konsumsi-halal/,
     isi /konsumsi/ dibuang (halaman sumber akan dibuat ulang oleh skrip 17,
     hasil susunan dibuat ulang oleh skrip 20).
  2. Kalau DOCX ada di  tulisan/konsumsi/  padahal alamatnya /konsumsi-halal/,
     DOCX dipindah ke  tulisan/konsumsi-halal/  dan folder kosongnya dihapus.
  3. Melaporkan ZIP di kajian-zip/ yang namanya berbeda dari sub-bahasan/*.txt
     (hanya laporan; tidak mengubah berkas).

Aman dijalankan berulang: kalau sudah rapi, tidak ada yang dikerjakan.
"""
import os
import shutil
import sys

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITUS = os.path.join(AKAR, "sites", "kajian")
TULISAN = os.path.join(AKAR, "tulisan")
Cek = "--cek" in sys.argv


def baca_peta_sub():
    peta = {}
    folder = os.path.join(AKAR, "sub-bahasan")
    if not os.path.isdir(folder):
        return peta
    for nama in sorted(os.listdir(folder)):
        if not nama.lower().endswith(".txt"):
            continue
        data = {}
        for baris in open(os.path.join(folder, nama), encoding="utf-8"):
            if ":" in baris:
                k, v = baris.split(":", 1)
                data[k.strip().lower()] = v.strip()
        alamat = data.get("alamat", "").strip("/")
        if alamat:
            peta[alamat] = {"zip": data.get("zip", ""), "judul": data.get("judul", "")}
    return peta


def main():
    peta = baca_peta_sub()
    if not peta:
        sys.exit("!! folder sub-bahasan/ tidak ditemukan — tidak ada yang dilakukan")

    kerja = 0

    # ---- 1. folder situs dengan nama lama ----
    for alamat in peta:
        asal = os.path.join(SITUS, alamat)
        if not os.path.isdir(asal):
            continue
        for lain in sorted(os.listdir(SITUS)):
            kandidat = os.path.join(SITUS, lain)
            if lain == alamat or not os.path.isdir(kandidat):
                continue
            if lain in ("data", "assets"):
                continue
            if not os.path.exists(os.path.join(kandidat, "index.html")):
                continue
            # apakah 'lain' ini nama lama dari 'alamat'?
            zip_alamat = os.path.splitext(peta[alamat]["zip"])[0].lower()
            if lain.lower() not in (zip_alamat,):
                continue
            pdf = sum(1 for _, _, fs in os.walk(kandidat) for f in fs if f.lower().endswith(".pdf"))
            print(f"  sites/kajian/{lain}/  -> nama lama dari /{alamat}/ ({pdf} PDF)")
            if not Cek:
                shutil.rmtree(kandidat)
                print(f"     dihapus; akan dibuat ulang sebagai /{alamat}/")
            kerja += 1

    # ---- 2. DOCX di folder bernama lama ----
    for alamat in peta:
        zip_alamat = os.path.splitext(peta[alamat]["zip"])[0].lower()
        asal = os.path.join(TULISAN, zip_alamat)
        if not os.path.isdir(asal) or zip_alamat == alamat:
            continue
        docx = [f for f in os.listdir(asal) if f.lower().endswith(".docx")]
        if not docx:
            continue
        tujuan = os.path.join(TULISAN, alamat)
        print(f"  tulisan/{zip_alamat}/  -> tulisan/{alamat}/  ({', '.join(docx)})")
        if not Cek:
            os.makedirs(tujuan, exist_ok=True)
            for f in docx:
                if os.path.exists(os.path.join(tujuan, f)):
                    print(f"     !! {f} sudah ada di tulisan/{alamat}/ — dilewati")
                    continue
                os.replace(os.path.join(asal, f), os.path.join(tujuan, f))
            sisa = [x for x in os.listdir(asal) if not x.startswith(".")]
            if not sisa:
                os.rmdir(asal)
                print(f"     folder tulisan/{zip_alamat}/ dihapus (kosong)")
        kerja += 1

    # ---- 3. laporan ZIP ----
    folder_zip = os.path.join(AKAR, "kajian-zip")
    if os.path.isdir(folder_zip):
        ada = {f for f in os.listdir(folder_zip) if f.lower().endswith(".zip")}
        dipakai = {info["zip"] for info in peta.values() if info["zip"]}
        kurang = [info["zip"] for info in peta.values() if info["zip"] and info["zip"] not in ada]
        if kurang:
            print(f"  info: ZIP ini belum ada di kajian-zip/: {', '.join(kurang)}")
            print("         (tidak masalah kalau sub itu memang belum disiapkan)")
        lain = ada - dipakai
        if lain:
            print(f"  catatan: ZIP ini tidak dipetakan di sub-bahasan/: {', '.join(sorted(lain))}")

    if not kerja:
        print("  sudah rapi — tidak ada yang perlu diubah.")
    elif Cek:
        print("\n  (mode --cek: tidak ada yang diubah. Jalankan tanpa --cek untuk menerapkan.)")


if __name__ == "__main__":
    main()
