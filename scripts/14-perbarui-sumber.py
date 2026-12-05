#!/usr/bin/env python3
"""
Perbarui sites/kitab/sumber.json berdasarkan berkas yang BENAR-BENAR ada.

    python3 scripts/14-perbarui-sumber.py              # cek $HOME/_pustaka
    python3 scripts/14-perbarui-sumber.py /path/arsip

Setelah dijalankan dan di-push, panel di halaman kitab menampilkan angka yang akurat.
"""
import json, os, sys

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARSIP = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/_pustaka")

data = json.load(open(os.path.join(AKAR, "data", "sumber.json")))
hasil = {"dibuat": None, "catatan": data.get("catatan", ""), "kitab": {}}
total = ada = 0

for kunci, b in data["kitab"].items():
    berkas = []
    for f in b["berkas"]:
        path = os.path.join(ARSIP, f["simpan"])
        ok = os.path.exists(path) and os.path.getsize(path) > 50000
        berkas.append({"nama": os.path.basename(f["simpan"]), "sumber": f["url"], "tersedia": ok})
        total += 1
        ada += ok
    hasil["kitab"][b["slug"]] = {
        "judul": b["judul"], "penulis": b["penulis"], "arab": b["arab"],
        "catatan": b.get("catatan", ""), "sumber_item": b["item_url"], "berkas": berkas,
    }
hasil["ringkasan"] = {"total_berkas": total, "berkas_lokal": ada, "judul": len(data["kitab"])}

tujuan = os.path.join(AKAR, "sites", "kitab", "sumber.json")
json.dump(hasil, open(tujuan, "w"), ensure_ascii=False, indent=1)
print(f"tersimpan: {ada}/{total} berkas  ->  {tujuan}")
print("lanjut: git add -A && git commit -m 'sumber.json: status terkini' && git push")
