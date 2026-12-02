#!/usr/bin/env python3
"""
Unduh ulang SEMUA PDF dari sumber tercatat (data/sumber.json).

Jalankan di komputer Anda sendiri — tidak bergantung pada siapa pun:
    python3 scripts/11-unduh-ulang.py                 # ke ./_PUSTAKA
    python3 scripts/11-unduh-ulang.py /path/tujuan     # folder lain
    python3 scripts/11-unduh-ulang.py . --hanya 03     # hanya kitab 03_*

Sifat: idempoten & resumable — berkas yang sudah ada dan utuh dilewati.
Setelah selesai, jalankan: ./scripts/10-paket-zip.sh ./_PUSTAKA ./keluaran
"""
import json, os, sys, time, urllib.request, urllib.parse, argparse

parser = argparse.ArgumentParser()
parser.add_argument("tujuan", nargs="?", default="./_PUSTAKA")
parser.add_argument("--hanya", default=None, help="filter awalan folder, mis. 03 atau 13_")
parser.add_argument("--ulang", action="store_true", help="unduh ulang walau berkas sudah ada")
parser.add_argument("--jeda", type=float, default=1.0, help="jeda antar berkas (detik)")
args = parser.parse_args()

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sumber = json.load(open(os.path.join(AKAR, "data", "sumber.json")))

def ukuran_ok(path):
    return os.path.exists(path) and os.path.getsize(path) > 50000

def ambil(url, path, coba=3):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for n in range(1, coba + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (zml-arsip)"})
            with urllib.request.urlopen(req, timeout=300) as r, open(path, "wb") as f:
                while True:
                    c = r.read(1 << 20)
                    if not c:
                        break
                    f.write(c)
            if ukuran_ok(path):
                return True
        except Exception as e:
            print(f"    percobaan {n}/{coba} gagal: {e}")
            time.sleep(3 * n)
    return False

total = sudah = baru = gagal = 0
for key, info in sumber["kitab"].items():
    berkas = info["berkas"]
    if not berkas:
        continue
    if args.hanya and not info["slug"].startswith(args.hanya):
        continue
    print(f"[{info['slug']}] {info['judul']} — {len(berkas)} berkas")
    for b in berkas:
        total += 1
        tujuan = os.path.join(args.tujuan, b["simpan"])
        if ukuran_ok(tujuan) and not args.ulang:
            sudah += 1
            continue
        ok = ambil(b["url"], tujuan)
        if ok:
            baru += 1
            mb = os.path.getsize(tujuan) / 1048576
            print(f"    ✔ {os.path.basename(b['simpan'])}  {mb:.1f} MB")
        else:
            gagal += 1
            print(f"    ✘ GAGAL {b['simpan']}")
        time.sleep(args.jeda)

print()
print(f"Selesai. sudah ada: {sudah} | baru diunduh: {baru} | gagal: {gagal} | total: {total}")
if gagal:
    print("Jalankan ulang perintah yang sama — hanya berkas gagal yang diambil lagi.")
    sys.exit(1)
