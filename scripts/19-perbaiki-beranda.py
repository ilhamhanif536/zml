#!/usr/bin/env python3
"""
Perbaiki beranda kajian dari folder sub-bahasan yang SUDAH ADA.
Tidak perlu kajian-zip. Tidak menghapus apa pun.

    python3 scripts/19-perbaiki-beranda.py

Dipakai bila beranda tertimpa placeholder / daftar kartu hilang.
"""
import csv
import html
import json
import os
import re
import sys

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITUS = os.path.join(AKAR, "sites", "kajian")
DATA = os.path.join(SITUS, "data", "kajian.json")

CSS = """<style>:root{--kertas:#fbfaf7;--kartu:#fff;--garis:#e4e2db;--garis2:#eeede7;--tinta:#1f2421;
--redup:#6f776f;--hijau:#1a7f52;--hijau-muda:#eaf5ef;--hijau-garis:#bfe0cf}
*{box-sizing:border-box}body{margin:0;padding:28px 18px 70px;background:var(--kertas);color:var(--tinta);
line-height:1.55;font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;font-size:14.5px}
.wrap{max-width:1040px;margin:0 auto}a{color:var(--hijau)}
h1{font-size:clamp(22px,3.6vw,29px);margin:0 0 6px;letter-spacing:-.015em}
h1 .no{color:var(--hijau)}.sub{color:var(--redup);font-size:13.5px;margin:0 0 22px;max-width:70ch}
.baris-atas{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:0 0 22px}
input[type=search]{flex:1;min-width:220px;padding:10px 13px;border:1px solid var(--garis);border-radius:10px;
background:var(--kartu);font:14px inherit;color:var(--tinta)}
input[type=search]:focus{outline:2px solid var(--hijau-garis);border-color:var(--hijau)}
.btn{display:inline-block;padding:10px 15px;border-radius:10px;font-size:13px;font-weight:500;
text-decoration:none;border:1px solid var(--hijau-garis);background:var(--kartu);color:var(--hijau)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:14px}
.kartu{background:var(--kartu);border:1px solid var(--garis);border-radius:14px;padding:16px 18px;
text-decoration:none;color:inherit;display:block;transition:.16s}
.kartu:hover{border-color:var(--hijau-garis);transform:translateY(-2px);box-shadow:0 6px 18px rgba(26,127,82,.07)}
.kartu .no{font-size:11px;color:var(--hijau);font-weight:600;letter-spacing:.06em}
.kartu h3{margin:4px 0 6px;font-size:15.5px;line-height:1.35}
.kartu p{margin:0;font-size:12.5px;color:var(--redup)}
.kartu .meta{margin-top:10px;font-size:11.5px;color:var(--redup)}
.kotak{background:var(--kartu);border:1px solid var(--garis);border-left:4px solid #d4a72c;
border-radius:10px;padding:13px 16px;font-size:12.5px;color:#4a534e;margin:18px 0}
footer{margin:38px 0 0;padding-top:16px;border-top:1px solid var(--garis);font-size:11.5px;color:var(--redup)}
footer a{color:var(--hijau);text-decoration:none}footer i{opacity:.8}
.kartu .tanda{display:inline-block;margin-top:9px;padding:2px 8px;border-radius:999px;font-size:11px;font-weight:600;color:var(--hijau);background:#eaf5ef;border:1px solid #cfe8dc}
@media(max-width:620px){body{padding:18px 13px 60px}.grid{grid-template-columns:1fr}}</style>"""


def judul_dari_slug(slug: str) -> str:
    kecil = {"dan", "di", "ke", "dari", "untuk", "pada", "yang"}
    kata = slug.replace("-", " ").split()
    return " ".join(k if (i and k.lower() in kecil) else k.capitalize() for i, k in enumerate(kata))


def main():
    if not os.path.isdir(SITUS):
        sys.exit(f"!! folder situs tidak ada: {SITUS}")

    # data yang pernah dibuat skrip 17 (kalau ada)
    lama = {}
    if os.path.exists(DATA):
        try:
            for h in json.load(open(DATA)).get("sub_bahasan", []):
                lama[h["slug"]] = h
        except Exception:
            pass

    # manifest hasil susunan (skrip 20), kalau ada
    tulisan = {}
    f_tulisan = os.path.join(SITUS, "data", "tulisan.json")
    if os.path.exists(f_tulisan):
        try:
            for x in json.load(open(f_tulisan)).get("sub_bahasan", []):
                tulisan[x["slug"]] = x
        except Exception:
            pass

    subs = []
    for nama in sorted(os.listdir(SITUS)):
        d = os.path.join(SITUS, nama)
        if not os.path.isdir(d) or nama in ("data", "assets"):
            continue
        if not os.path.exists(os.path.join(d, "index.html")):
            continue
        # hitung berkas
        pdf = zip_ = 0
        ukuran = 0
        for akar_, _, berkas in os.walk(d):
            for b in berkas:
                if b.lower().endswith(".pdf"):
                    pdf += 1
                    ukuran += os.path.getsize(os.path.join(akar_, b))
                elif b.lower().endswith(".zip"):
                    zip_ += 1
        # apakah sub ini sudah punya hasil susunan (manifest skrip 20)?
        versi_tulis = 0
        if os.path.isdir(os.path.join(d, "tulis")):
            for v in (tulisan.get(nama) or {}).get("versi", []):
                versi_tulis += 1
            versi_tulis = versi_tulis or 1

        info = lama.get(nama, {})
        # sumber PDF hanya dihitung dari <sub>/berkas/ (bukan dari hasil susunan)
        pdf_sumber = 0
        folder_berkas = os.path.join(d, "berkas")
        if os.path.isdir(folder_berkas):
            pdf_sumber = sum(1 for b in os.listdir(folder_berkas)
                             if b.lower().endswith(".pdf"))
        subs.append({
            "slug": nama,
            "judul": info.get("judul") or judul_dari_slug(nama),
            "deskripsi": info.get("deskripsi", ""),
            "jumlah": pdf, "zip": zip_, "ukuran": ukuran,
            "pdf_sumber": pdf_sumber,
            # tanpa sumber, kartu langsung membuka hasil susunan
            "alamat": (f"/{nama}" if pdf_sumber else
                       (f"/{nama}/tulis/" if os.path.isdir(os.path.join(d, "tulis"))
                        else f"/{nama}")),
            "tulis": versi_tulis,
        })

    if not subs:
        sys.exit("!! tidak ada folder sub-bahasan di sites/kajian/ — tidak ada yang bisa dipulihkan")

    def enak(n):
        for s in ("B", "KB", "MB", "GB"):
            if n < 1024 or s == "GB":
                return f"{n:.1f} {s}".replace(".0 ", " ")
            n /= 1024.0

    kartu = []
    for i, h in enumerate(subs, start=1):
        ket = f"{h['jumlah']} berkas"
        if h["ukuran"]:
            ket += f" · {enak(h['ukuran'])}"
        tanda = ""
        if h["tulis"]:
            n_versi = h["tulis"]
            tanda = (f'<div class="tanda">Hasil susunan · {n_versi} versi</div>')
        kartu.append(f"""<a class="kartu" href="{h['alamat']}">
  <div class="no">{i:02d}</div>
  <h3>{html.escape(h['judul'])}</h3>
  <p>{html.escape(h['deskripsi']) if h['deskripsi'] else 'Buka untuk melihat daftar berkas.'}</p>
  <div class="meta">{ket}</div>{tanda}
</a>""")

    total_berkas = sum(h["jumlah"] for h in subs)
    total_ukuran = enak(sum(h["ukuran"] for h in subs))
    html_out = f"""<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Kajian Teori — zml.ai.id</title>
<meta name="description" content="Kumpulan bahan kajian teori, dirapikan per sub-bahasan.">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
{CSS}</head><body><div class="wrap">
<h1>Kajian <span class="no">Teori</span></h1>
<p class="sub">Bahan bacaan untuk kajian teori, disusun per sub-bahasan.
{len(subs)} sub-bahasan · {total_berkas} berkas · {total_ukuran}.</p>
<div class="baris-atas">
  <input type="search" id="q" placeholder="Cari sub-bahasan…">
  <a class="btn" href="/katalog-kajian.csv" download>Katalog CSV</a>
</div>
<div class="grid" id="grid">
{chr(10).join(kartu)}
</div>
<div class="kotak"><b>Daftar berkas.</b> Semua berkas juga terdaftar di
<a href="/katalog-kajian.csv">katalog-kajian.csv</a> — satu baris per berkas.</div>
<script>
const q=document.getElementById('q');
q.addEventListener('input',()=>{{const t=q.value.toLowerCase().trim();
document.querySelectorAll('#grid .kartu').forEach(k=>{{k.style.display=k.textContent.toLowerCase().includes(t)?'':'none';}});}});
</script>
<footer>Bagian dari <a href="https://zml.ai.id">zml.ai.id</a> ·
<a href="https://kitab.zml.ai.id">Pustaka kitab</a><br>
Dibuat dan dirawat oleh <a href="https://byzamil.web.id" target="_blank" rel="noopener">Ainul Muzammil</a>
— <i>ruang penyimpanan digital</i></footer>
</div></body></html>"""
    open(os.path.join(SITUS, "index.html"), "w").write(html_out)

    # sitemap ikut diperbarui
    urls = "".join(f"<url><loc>https://kajian.zml.ai.id/{h['slug']}</loc></url>" for h in subs)
    open(os.path.join(SITUS, "sitemap.xml"), "w").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"<url><loc>https://kajian.zml.ai.id/</loc></url>{urls}</urlset>\n")

    print(f"beranda dipulihkan: {len(subs)} sub-bahasan")
    for h in subs:
        print(f"  - /{h['slug']:<34} {h['jumlah']:>2} berkas")
    print("\nlanjut: git add -A && git commit -m 'kajian: pulihkan beranda' && git push")


if __name__ == "__main__":
    main()
