#!/usr/bin/env python3
"""
Bangun situs kajian dari kumpulan ZIP per sub-bahasan.

    python3 scripts/17-bangun-kajian.py                 # baca ./kajian-zip
    python3 scripts/17-bangun-kajian.py ./kajian-zip    # folder lain

Yang terjadi:
  1. Tiap ZIP diekstrak ke ./_kajian/<slug>/  (slug = nama ZIP, tanpa .zip)
  2. PDF di dalamnya dicatat (nama, ukuran, jumlah halaman bila bisa dibaca)
  3. Dihasilkan:
       sites/kajian/index.html            beranda: kartu semua sub-bahasan
       sites/kajian/<slug>/index.html     halaman sub-bahasan
       sites/kajian/data/kajian.json      data mentah untuk pencarian
       sites/kajian/katalog-kajian.csv    daftar berkas + sumber, bisa diunduh
  4. Berkas siap unggah disiapkan di ./_kajian_unggah/<slug>/
       <nama>.pdf ...
       _paket.zip        salinan ZIP asli, untuk tombol "Unduh ZIP"

Judul & deskripsi tiap sub-bahasan diambil dari data/kajian.json bila ada;
kalau tidak ada, dibuat otomatis dari nama ZIP.
"""
import csv
import html
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
import zipfile

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARG = [a for a in sys.argv[1:] if not a.startswith("--")]
# DIAM-DIAM statis: PDF dititipkan ke dalam situs (tanpa R2).
# R2 belum dikonfigurasi, jadi menjalankan skrip tanpa --statis pernah
# menghasilkan tautan /pustaka/... yang 404 dan menghapus berkas sumber.
# Untuk mode R2, tulis sendiri: --r2
MODE_STATIS = "--r2" not in sys.argv
BATAS_MB = 25                                  # batas berkas Cloudflare Pages
SUMBER_ZIP = ARG[0] if ARG else os.path.join(AKAR, "kajian-zip")
EKSTRAK = os.path.join(AKAR, "_kajian")
UNGGAH = os.path.join(AKAR, "_kajian_unggah")
SITUS = os.path.join(AKAR, "sites", "kajian")
DATA = os.path.join(SITUS, "data")
META = os.path.join(AKAR, "data", "kajian.json")

BASE_PDF = "/pustaka/kajian"          # hanya dipakai bila --r2 diminta

# ZIP yang lebih besar dari ini TIDAK dititipkan utuh ke situs.
# Cloudflare Pages punya batas ~25 MB per berkas dan setiap build mengunduh
# seluruh repo; menitipkan ZIP 56-62 MB membuat build lambat/tertahan.
# Sebagai gantinya dibuat <sub>-berkas.zip berisi PDF saja (tanpa gambar
# besar), cukup untuk dibuka di mana saja.
BATAS_TITIP_ZIP_MB = 20
# batas per bagian ZIP (MiB). Cloudflare Pages menolak berkas > 25 MiB,
# jadi diberi jarak aman.
BATAS_PECAH_MB = 23
if MODE_STATIS:
    BASE_PDF = ""                     # mode statis: alamat relatif per sub-bahasan


def kecilkan_pdf(jalur, batas_bytes):
    """Kecilkan PDF yang sendirian melebihi batas, pakai ghostscript.

    Mengembalikan (berhasil, ukuran_akhir, metode).
    Dicoba bertahap: /ebook lalu /screen. Bila ghostscript tidak ada,
    berkas dibiarkan dan pengguna diberi tahu.
    """
    ukuran = os.path.getsize(jalur)
    if ukuran <= batas_bytes:
        return True, ukuran, ""
    import shutil as _sh
    if not _sh.which("gs"):
        print(f"     !! {os.path.basename(jalur)} {ukuran/1048576:.1f} MB dan "
              f"ghostscript tidak terpasang.")
        print("        pasang dulu:  sudo apt-get install -y ghostscript")
        return False, ukuran, ""
    for kualitas in ("ebook", "screen"):
        sementara = jalur + ".kecil.pdf"
        hasil = subprocess.run(
            ["gs", "-sDEVICE=pdfwrite", "-dCompatibilityLevel=1.5",
             f"-dPDFSETTINGS=/{kualitas}", "-dNOPAUSE", "-dQUIET", "-dBATCH",
             f"-sOutputFile={sementara}", jalur],
            capture_output=True)
        if hasil.returncode == 0 and os.path.exists(sementara):
            baru = os.path.getsize(sementara)
            if baru < ukuran:
                os.replace(sementara, jalur)
                ukuran = baru
                print(f"     {os.path.basename(jalur)} dikecilkan "
                      f"({kualitas}): {ukuran/1048576:.1f} MB")
                if ukuran <= batas_bytes:
                    return True, ukuran, kualitas
                continue
        if os.path.exists(sementara):
            os.remove(sementara)
    return ukuran <= batas_bytes, ukuran, ""


def pecah_zip(folder_berkas, tujuan_tanpa_ext, batas_bytes):
    """Buat ZIP dari folder_berkas, dipecah bila melebihi batas_bytes.

    Kalau semua masuk:   <tujuan>.zip
    Kalau harus dipecah: <tujuan>-1.zip, <tujuan>-2.zip, ...

    Tidak ada satu berkas pun yang melewati batas, karena batas Cloudflare
    Pages (25 MiB per berkas) bersifat KERAS: satu berkas kelebihan membuat
    seluruh deployment gagal.

    Mengembalikan daftar berkas hasil (urut), atau [] bila tidak ada PDF.
    """
    if not os.path.isdir(folder_berkas):
        return []
    berkas = sorted(f for f in os.listdir(folder_berkas)
                    if os.path.isfile(os.path.join(folder_berkas, f)))
    # buang sisa pecahan lama
    for lama in os.listdir(os.path.dirname(tujuan_tanpa_ext) or "."):
        if lama.startswith(os.path.basename(tujuan_tanpa_ext)) and lama.endswith(".zip"):
            os.remove(os.path.join(os.path.dirname(tujuan_tanpa_ext) or ".", lama))
    if not berkas:
        return []

    total = sum(os.path.getsize(os.path.join(folder_berkas, f)) for f in berkas)
    if total <= batas_bytes:
        dengan_zipfile(os.path.join(tujuan_tanpa_ext + ".zip"), folder_berkas, berkas)
        return [os.path.basename(tujuan_tanpa_ext) + ".zip"]

    hasil, bagian, sekarang, ukuran = [], 1, [], 0
    for f in berkas:
        n = os.path.getsize(os.path.join(folder_berkas, f))
        if n > batas_bytes:
            print(f"     !! {f} sendiri {n/1048576:.1f} MB, melebihi batas "
                  f"{batas_bytes/1048576:.0f} MB — berkas dilewati")
            continue
        if sekarang and ukuran + n > batas_bytes:
            nama = f"{os.path.basename(tujuan_tanpa_ext)}-{bagian}.zip"
            dengan_zipfile(os.path.join(os.path.dirname(tujuan_tanpa_ext), nama),
                           folder_berkas, sekarang)
            hasil.append(nama)
            bagian, sekarang, ukuran = bagian + 1, [], 0
        sekarang.append(f)
        ukuran += n
    if sekarang:
        nama = f"{os.path.basename(tujuan_tanpa_ext)}-{bagian}.zip"
        dengan_zipfile(os.path.join(os.path.dirname(tujuan_tanpa_ext), nama),
                       folder_berkas, sekarang)
        hasil.append(nama)
    return hasil


def dengan_zipfile(tujuan, folder, daftar):
    import zipfile
    with zipfile.ZipFile(tujuan, "w", zipfile.ZIP_STORED) as z:
        for f in daftar:
            z.write(os.path.join(folder, f), arcname=f)


def baca_peta_sub():
    """Baca sub-bahasan/*.txt  ->  {alamat: {"zip": nama.zip, "judul": ...}}

    Isinya dua baris kunci-nilai, misalnya:

        Judul:   Konsumsi Halal
        Alamat:  /konsumsi-halal
        ZIP:     Konsumsi.zip

    Berguna bila nama ZIP berbeda dari alamat yang sudah tayang.
    Kalau folder sub-bahasan/ tidak ada, tidak ada yang berubah.
    """
    peta = {}
    folder = os.path.join(AKAR, "sub-bahasan")
    if not os.path.isdir(folder):
        return peta
    for nama in sorted(os.listdir(folder)):
        if not nama.lower().endswith(".txt"):
            continue
        data = {}
        for baris in open(os.path.join(folder, nama), encoding="utf-8"):
            if ":" not in baris:
                continue
            kunci, nilai = baris.split(":", 1)
            data[kunci.strip().lower()] = nilai.strip()
        alamat = data.get("alamat", "").strip("/")
        zipnya = data.get("zip", "").strip()
        if alamat:
            peta[alamat] = {"zip": zipnya, "judul": data.get("judul", "")}
    return peta


def slug_zip(zipnya, peta):
    """Slug halaman untuk sebuah berkas ZIP.

    Dicocokkan berurutan:
      1. nama berkas persis seperti di sub-bahasan/*.txt
      2. nama tanpa tanda baca ("Konsumsi-Halal" == "KonsumsiHalal")
      3. alamat yang ditulis di .txt sama dengan nama ZIP
    Kalau tidak ada yang cocok, nama ZIP dipakai apa adanya.
    """
    def kunci(x):
        x = os.path.splitext(x)[0] if x.lower().endswith(".zip") else x
        return re.sub(r"[^a-z0-9]", "", x.lower())

    for alamat, info in peta.items():
        if info["zip"] and info["zip"].lower() == zipnya.lower():
            return alamat
    for alamat, info in peta.items():
        if info["zip"] and kunci(info["zip"]) == kunci(zipnya):
            return alamat
    for alamat in peta:
        if kunci(alamat) == kunci(zipnya):
            return alamat
    return slugify(os.path.splitext(zipnya)[0])


# ---------------------------------------------------------------- utilitas
def slugify(teks: str) -> str:
    teks = unicodedata.normalize("NFKD", teks)
    teks = re.sub(r"[^\w\s-]", "", teks, flags=re.UNICODE).strip().lower()
    return re.sub(r"[\s_]+", "-", teks) or "tanpa-nama"


def judul_otomatis(slug: str) -> str:
    kata = slug.replace("-", " ").replace("_", " ").split()
    kecil = {"dan", "di", "ke", "dari", "untuk", "pada", "yang", "the", "of", "and"}
    hasil = []
    for i, k in enumerate(kata):
        hasil.append(k if (i and k.lower() in kecil) else k.capitalize())
    return " ".join(hasil)


def halaman_pdf(path: str):
    """Jumlah halaman bila ada pembaca PDF; kalau tidak, None.

    Dicoba berurutan: pypdf -> PyPDF2 -> pdfinfo (poppler-utils).
    """
    try:
        from pypdf import PdfReader  # type: ignore
        return len(PdfReader(path).pages)
    except Exception:
        pass
    try:
        import PyPDF2  # type: ignore
        return len(PyPDF2.PdfReader(path).pages)
    except Exception:
        pass
    try:
        import subprocess
        r = subprocess.run(["pdfinfo", path], capture_output=True, text=True, timeout=30)
        for baris in r.stdout.splitlines():
            if baris.lower().startswith("pages:"):
                return int(baris.split(":", 1)[1].strip())
    except Exception:
        return None
    return None


def ukuran_enak(n: int) -> str:
    for satuan in ("B", "KB", "MB", "GB"):
        if n < 1024 or satuan == "GB":
            return f"{n:.1f} {satuan}".replace(".0 ", " ")
        n /= 1024.0
    return f"{n} B"


# ---------------------------------------------------------------- gaya
CSS = """
:root{--kertas:#fbfaf7;--kartu:#fff;--garis:#e4e2db;--garis2:#eeede7;--tinta:#1f2421;
--tinta2:#4a534e;--redup:#6f776f;--hijau:#1a7f52;--hijau-muda:#eaf5ef;--hijau-garis:#bfe0cf;
--emas:#8a6a13;--emas-muda:#fdf6e3}
*{box-sizing:border-box}
body{margin:0;padding:28px 18px 70px;background:var(--kertas);color:var(--tinta);line-height:1.55;
font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;font-size:14.5px}
.wrap{max-width:1040px;margin:0 auto}
a{color:var(--hijau)}
.remah{font-size:12.5px;color:var(--redup);margin-bottom:14px}
.remah a{color:var(--redup);text-decoration:none;border-bottom:1px dotted var(--garis)}
.remah a:hover{color:var(--hijau);border-bottom-color:var(--hijau)}
h1{font-size:clamp(22px,3.6vw,29px);margin:0 0 6px;letter-spacing:-.015em;font-weight:700}
h1 .no{color:var(--hijau)}
.sub{color:var(--redup);font-size:13.5px;margin:0 0 22px;max-width:70ch}
h2{font-size:16px;margin:30px 0 10px;color:var(--tinta)}
.baris-atas{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:0 0 22px}
input[type=search]{flex:1;min-width:220px;padding:10px 13px;border:1px solid var(--garis);border-radius:10px;
background:var(--kartu);font:14px inherit;color:var(--tinta)}
input[type=search]:focus{outline:2px solid var(--hijau-garis);border-color:var(--hijau)}
.btn{display:inline-block;padding:10px 15px;border-radius:10px;font-size:13px;font-weight:500;
text-decoration:none;border:1px solid var(--hijau-garis);background:var(--kartu);color:var(--hijau)}
.btn:hover{background:var(--hijau-muda)}
.btn.isi{background:var(--hijau);color:#fff;border-color:var(--hijau)}
.btn.isi:hover{background:#166a45}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:14px}
.kartu{background:var(--kartu);border:1px solid var(--garis);border-radius:14px;padding:16px 18px;
text-decoration:none;color:inherit;display:block;transition:.16s}
.kartu:hover{border-color:var(--hijau-garis);transform:translateY(-2px);box-shadow:0 6px 18px rgba(26,127,82,.07)}
.kartu .no{font-size:11px;color:var(--hijau);font-weight:600;letter-spacing:.06em}
.kartu h3{margin:4px 0 6px;font-size:15.5px;line-height:1.35}
.kartu p{margin:0;font-size:12.5px;color:var(--redup)}
.kartu .meta{margin-top:10px;font-size:11.5px;color:var(--redup);display:flex;gap:10px;flex-wrap:wrap}
.pil{display:inline-block;font-size:10.5px;padding:2px 8px;border-radius:20px;background:var(--hijau-muda);
color:#14603e;border:1px solid var(--hijau-garis)}
.daftar{background:var(--kartu);border:1px solid var(--garis);border-radius:14px;overflow:hidden}
.baris{display:flex;gap:14px;align-items:center;padding:13px 16px;border-bottom:1px solid var(--garis2)}
.baris:last-child{border-bottom:none}
.baris:hover{background:#fafcfb}
.baris .ikon{width:34px;height:34px;flex:none;border-radius:8px;background:var(--hijau-muda);
color:var(--hijau);display:grid;place-items:center;font-size:11px;font-weight:700;border:1px solid var(--hijau-garis)}
.baris .isi{flex:1;min-width:0}
.baris .nama{font-weight:500;font-size:13.5px;word-break:break-word}
.baris .ket{font-size:11.5px;color:var(--redup);margin-top:2px}
.baris .aksi{flex:none;display:flex;gap:8px;align-items:center}
.baris .aksi a{font-size:12px;text-decoration:none;padding:7px 12px;border-radius:8px;
border:1px solid var(--hijau-garis);color:var(--hijau);background:var(--kartu);white-space:nowrap}
.baris .aksi a:hover{background:var(--hijau-muda)}
.kotak{background:var(--kartu);border:1px solid var(--garis);border-left:4px solid #d4a72c;
border-radius:10px;padding:13px 16px;font-size:12.5px;color:var(--tinta2);margin:18px 0}
.kotak.biru{border-left-color:var(--hijau);background:var(--hijau-muda)}
.kosong{padding:36px 18px;text-align:center;color:var(--redup);font-size:13px}
footer{margin:38px 0 0;padding-top:16px;border-top:1px solid var(--garis);font-size:11.5px;color:var(--redup)}
footer a{color:var(--hijau);text-decoration:none}footer i{opacity:.8}
@media(max-width:620px){
 body{padding:18px 13px 60px}
 .baris{flex-wrap:wrap}
 .baris .aksi{width:100%;padding-left:48px}
 .grid{grid-template-columns:1fr}
}
"""


def kepala(judul: str, deskripsi: str) -> str:
    return f"""<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(judul)}</title>
<meta name="description" content="{html.escape(deskripsi)}">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<style>{CSS}</style></head><body><div class="wrap">"""


def periksa_batas():
    """Pastikan tidak ada berkas > 25 MiB di sites/kajian/.

    Cloudflare Pages menolak SELURUH deployment bila satu berkas saja
    kelebihan ("Pages only supports files up to 25 MiB"). Pemeriksaan ini
    membuat masalahnya kelihatan sekarang, bukan setelah build gagal.
    """
    batas = 25 * 1024 * 1024
    besar = []
    for akar_, _, berkas in os.walk(SITUS):
        for b in berkas:
            jalur = os.path.join(akar_, b)
            ukuran = os.path.getsize(jalur)
            if ukuran > batas:
                besar.append((ukuran, os.path.relpath(jalur, SITUS)))
    if not besar:
        print("  batas ukuran : aman (tidak ada berkas > 25 MiB)")
        return
    print("\n  !! BERKAS INI AKAN MENGGAGALKAN BUILD CLOUDFLARE PAGES:")
    for ukuran, nama in sorted(besar, reverse=True):
        print(f"       {ukuran/1048576:.1f} MB  sites/kajian/{nama}")
    print("     Hapus berkas di atas, atau perkecil dulu (mis. kompres PDF),")
    print("     lalu jalankan skrip ini lagi.")


def tombol_zip(h):
    """Tombol unduh ZIP: satu tombol, atau beberapa bila ZIP dipecah."""
    bagian = h.get("zip_bagian") or []
    if len(bagian) <= 1:
        nama = bagian[0] if bagian else "_paket.zip"
        return (f'<a class="btn isi" href="{nama}" download>'
                f'Unduh semua PDF (ZIP · {h["zip_ukuran_enak"]})</a>')
    tombol = []
    for p in bagian:
        uk = ukuran_enak(os.path.getsize(os.path.join(SITUS, h["slug"], p)))
        nomor = p.rsplit("-", 1)[-1].replace(".zip", "")
        tombol.append(f'<a class="btn isi" href="{p}" download>ZIP {nomor} · {uk}</a>')
    return ("\n  ".join(tombol) +
            f'\n  <span class="pil">{len(bagian)} bagian (total {h["zip_ukuran_enak"]})</span>')


def kaki(extra: str = "") -> str:
    return f"""{extra}<footer>Bagian dari <a href="https://zml.ai.id">zml.ai.id</a> ·
<a href="https://kitab.zml.ai.id">Pustaka kitab</a><br>
Dibuat dan dirawat oleh <a href="https://byzamil.web.id" target="_blank" rel="noopener">Ainul Muzammil</a>
— <i>ruang penyimpanan digital</i>.</footer>
</div></body></html>"""


# ---------------------------------------------------------------- kumpulkan
def baca_meta():
    if os.path.exists(META):
        try:
            return json.load(open(META))
        except Exception:
            pass
    return {"sub_bahasan": []}


def main():
    os.makedirs(SITUS, exist_ok=True)
    zipnya = []
    if os.path.isdir(SUMBER_ZIP):
        zipnya = sorted(f for f in os.listdir(SUMBER_ZIP) if f.lower().endswith(".zip"))
    else:
        print(f"   catatan: folder ZIP tidak ada ({os.path.basename(SUMBER_ZIP)}/)")
        print("   itu wajar bila bahan sudah diekstrak ke sites/kajian/<sub>/berkas/.")

    # Kalau tidak ada ZIP, tapi PDF sudah dititipkan di sites/kajian/<sub>/berkas/,
    # halaman sumber tetap bisa dibangun ulang dari berkas yang ada.
    # Ini penting setelah ZIP dihapus dari git atau saat memulihkan.
    modus_pulih = False
    if not zipnya:
        ada_pdf = [nama for nama in os.listdir(SITUS)
                   if os.path.isdir(os.path.join(SITUS, nama, "berkas"))
                   and any(f.lower().endswith(".pdf")
                           for f in os.listdir(os.path.join(SITUS, nama, "berkas")))]
        if not ada_pdf:
            print(f"!! tidak ada .zip di {SUMBER_ZIP} dan tidak ada PDF di situs")
            sys.exit(1)
        modus_pulih = True
        print("==> tidak ada ZIP di kajian-zip/: membangun ulang dari PDF "
              "yang sudah ada di sites/kajian/")

    meta = baca_meta()
    peta_meta = {m["slug"]: m for m in meta.get("sub_bahasan", [])}
    peta_sub = baca_peta_sub()

    # ---- bersihkan hasil lama agar tidak menumpuk ----
    for lama in (EKSTRAK, UNGGAH):
        if os.path.isdir(lama):
            shutil.rmtree(lama)
    # Bersihkan halaman sub-bahasan lama hasil skrip ini saja.
    #
    # PENTING: hasil susunan (skrip 20) ada di <sub>/tulis/ dan TIDAK BOLEH
    # ikut terhapus. Dulu seluruh folder sub dihapus, sehingga setiap kali
    # skrip 17 dijalankan ulang, semua halaman baca + PDF + DOCX hasil
    # susunan hilang. Sekarang isi <sub>/tulis/ tidak pernah disentuh.
    #
    # Alamat yang akan dibangun ulang pada jalan kali ini:
    if modus_pulih:
        akan_dibangun = {nama for nama in os.listdir(SITUS)
                         if os.path.isdir(os.path.join(SITUS, nama, "berkas"))
                         and any(f.lower().endswith(".pdf")
                                 for f in os.listdir(os.path.join(SITUS, nama, "berkas")))}
    else:
        akan_dibangun = {slug_zip(z, peta_sub) for z in zipnya}

    for nama in os.listdir(SITUS):
        sub = os.path.join(SITUS, nama)
        if not os.path.isdir(sub):
            continue
        penanda = os.path.join(sub, ".dibuat-skrip-17")
        punya_berkas = os.path.isdir(os.path.join(sub, "berkas"))
        punya_paket = os.path.exists(os.path.join(sub, "_paket.zip"))
        if not (penanda in os.listdir(sub) or punya_berkas or punya_paket):
            continue
        # tidak ada ZIP-nya: jangan diapa-apakan (mungkin ZIP sedang dipindah)
        if nama not in akan_dibangun:
            print(f"    {nama}: tidak ada ZIP sumbernya di "
                  f"{os.path.basename(SUMBER_ZIP)}/ — dibiarkan apa adanya")
            continue
        # JANGAN menghapus seluruh folder: hasil susunan (tulis/) harus tetap ada.
        # Yang dibuang hanya hal-hal yang memang dibuat ulang oleh skrip ini.
        tulis = os.path.join(sub, "tulis")
        for isi in list(os.listdir(sub)):
            # tulis/ = hasil susunan (milik skrip 20)
            # berkas/ = SUMBER pada modus pulih — tidak boleh dihapus
            if isi == "tulis" or (modus_pulih and isi == "berkas"):
                continue
            jalur = os.path.join(sub, isi)
            shutil.rmtree(jalur) if os.path.isdir(jalur) else os.remove(jalur)
        if os.path.isdir(tulis):
            jumlah = sum(len(f) for _, _, f in os.walk(tulis))
            print(f"    hasil susunan {nama}: {jumlah} berkas dipertahankan")

    os.makedirs(DATA, exist_ok=True)
    os.makedirs(UNGGAH, exist_ok=True)
    os.makedirs(SITUS, exist_ok=True)

    print("==> membersihkan hasil sebelumnya (agar tidak menumpuk)")
    hasil, baris_csv = [], []

    if not MODE_STATIS:
        # Mode R2 belum dikonfigurasi: tautan /pustaka/... pasti 404.
        # Daripada membuat situs rusak, bangun ulang dalam mode statis.
        print("\n  !! mode R2 diminta (--r2), tetapi R2 belum dikonfigurasi.")
        print("     Halaman akan dibangun ulang dalam mode statis agar PDF tetap")
        print("     bisa dibuka dari web.")
        globals()["MODE_STATIS"] = True
        globals()["BASE_PDF"] = ""

    if modus_pulih:
        # ---- bangun ulang dari PDF yang sudah dititipkan ----
        for urut, slug in enumerate(sorted(akan_dibangun), start=1):
            folder = os.path.join(SITUS, slug, "berkas")
            if not os.path.isdir(folder):
                print(f"  {urut:>2}. {slug:<22}  (folder berkas/ tidak ada — dilewati)")
                continue
            daftar = sorted(f for f in os.listdir(folder) if f.lower().endswith(".pdf"))
            if not daftar:
                print(f"  {urut:>2}. {slug:<22}  (tidak ada PDF — dilewati)")
                continue
            m = peta_meta.get(slug, {})
            judul = ((peta_sub.get(slug) or {}).get("judul")
                     or m.get("judul") or judul_otomatis(slug))
            pdfs = []
            for b in daftar:
                ukuran = os.path.getsize(os.path.join(folder, b))
                pdfs.append({"nama": b, "rel": b, "ukuran": ukuran,
                             "ukuran_enak": ukuran_enak(ukuran),
                             "halaman": halaman_pdf(os.path.join(folder, b))})
                baris_csv.append({
                    "sub_bahasan": judul, "slug": slug, "berkas": b,
                    "ukuran": ukuran_enak(ukuran), "halaman": "",
                    "alamat": f"berkas/{b}", "sumber": m.get("sumber", ""),
                })
            paket = pecah_zip(folder, os.path.join(SITUS, slug, "_paket"),
                              BATAS_PECAH_MB * 1024 * 1024)
            total = sum(x["ukuran"] for x in pdfs)
            hal = sum(x["halaman"] or 0 for x in pdfs) or None
            hasil.append({
                "urut": urut, "slug": slug, "judul": judul,
                "deskripsi": m.get("deskripsi", ""),
                "berkas": pdfs, "jumlah": len(pdfs),
                "halaman": hal, "ukuran": total,
                "ukuran_enak": ukuran_enak(total),
                "zip": paket[0] if paket else "", "zip_ukuran": total,
                "alamat_pdf": "berkas", "alamat_zip": paket[0] if paket else "",
                "zip_ukuran_enak": ukuran_enak(
                    sum(os.path.getsize(os.path.join(SITUS, slug, p)) for p in paket)),
                "zip_bagian": paket,
                "sumber": m.get("sumber", ""),
            })
            print(f"  {urut:>2}. {slug:<22} {len(pdfs):>2} PDF  {ukuran_enak(total):>9}")

        buat_halaman(hasil, baris_csv)
        return

    for urut, nama_zip in enumerate(zipnya, start=1):
        asal = os.path.join(SUMBER_ZIP, nama_zip)
        slug = slug_zip(nama_zip, peta_sub)
        m = peta_meta.get(slug, {})
        judul = ((peta_sub.get(slug) or {}).get("judul")
                 or m.get("judul") or judul_otomatis(slug))
        deskripsi = m.get("deskripsi") or ""

        tujuan = os.path.join(EKSTRAK, slug)
        if os.path.isdir(tujuan):
            shutil.rmtree(tujuan)
        os.makedirs(tujuan, exist_ok=True)
        with zipfile.ZipFile(asal) as z:
            for info in z.infolist():
                if info.filename.startswith("__MACOSX") or info.filename.endswith("/"):
                    continue
                z.extract(info, tujuan)

        pdfs = []
        for akar_, _, berkas in os.walk(tujuan):
            for b in sorted(berkas):
                if not b.lower().endswith(".pdf"):
                    continue
                p = os.path.join(akar_, b)
                rel = os.path.relpath(p, tujuan)
                ukuran = os.path.getsize(p)
                hal = halaman_pdf(p)
                pdfs.append({
                    "nama": b, "rel": rel.replace(os.sep, "/"), "ukuran": ukuran,
                    "ukuran_enak": ukuran_enak(ukuran), "halaman": hal,
                })
                baris_csv.append({
                    "sub_bahasan": judul, "slug": slug, "berkas": b,
                    "ukuran": ukuran_enak(ukuran), "halaman": hal or "",
                    "alamat": f"{BASE_PDF}/{slug}/{b}", "sumber": m.get("sumber", ""),
                })
        pdfs.sort(key=lambda x: x["nama"].lower())

        # ---- mode statis: titipkan berkas ke dalam situs ----
        alamat_pdf = BASE_PDF
        if MODE_STATIS:
            tujuan_statis = os.path.join(SITUS, slug, "berkas")
            if os.path.isdir(tujuan_statis):
                shutil.rmtree(tujuan_statis)
            os.makedirs(tujuan_statis, exist_ok=True)
            for item in pdfs:
                src = os.path.join(tujuan, item["rel"])
                sasaran = os.path.join(tujuan_statis, item["nama"])
                shutil.copy2(src, sasaran)
                if os.path.getsize(sasaran) > BATAS_MB * 1024 * 1024:
                    ok, baru, _ = kecilkan_pdf(sasaran, BATAS_MB * 1024 * 1024)
                    item["ukuran"] = os.path.getsize(sasaran) if os.path.exists(sasaran) else 0
                    item["ukuran_enak"] = ukuran_enak(item["ukuran"])
                    if not ok:
                        print(f"     !! {item['nama']} tetap "
                              f"{item['ukuran']/1048576:.1f} MB — build akan gagal")
            # ZIP dititipkan bila muat. Kalau tidak (atau kalau hasilnya akan
            # melewati batas keras 25 MiB), dibuat ZIP PDF yang dipecah.
            tujuan_paket = os.path.join(SITUS, slug, "_paket.zip")
            if os.path.exists(tujuan_paket):
                os.remove(tujuan_paket)
            # Di mode statis, JANGAN pernah menyalin ZIP asli: isinya bisa
            # 58 MB walau PDF-nya hanya 12 MB, dan Pages menolak berkas
            # > 25 MiB. ZIP selalu dibuat ulang dari folder berkas/.
            paket = pecah_zip(os.path.join(SITUS, slug, "berkas"),
                              os.path.join(SITUS, slug, "_paket"),
                              BATAS_PECAH_MB * 1024 * 1024)
            ukuran = sum(os.path.getsize(os.path.join(SITUS, slug, p)) for p in paket)
            if len(paket) == 1:
                print(f"     ZIP dibuat dari PDF: {paket[0]} ({ukuran/1048576:.1f} MB)")
            else:
                print(f"     ZIP dipecah {len(paket)} bagian "
                      f"(total {ukuran/1048576:.1f} MB, tiap bagian < {BATAS_PECAH_MB} MB)")
            alamat_pdf = "berkas"

        # folder unggah (dipakai mode R2)
        unggah = os.path.join(UNGGAH, slug)
        if os.path.isdir(unggah):
            shutil.rmtree(unggah)
        os.makedirs(unggah, exist_ok=True)
        if not MODE_STATIS:
            for item in pdfs:
                src = os.path.join(tujuan, item["rel"])
                shutil.copy2(src, os.path.join(unggah, item["nama"]))
            shutil.copy2(asal, os.path.join(unggah, "_paket.zip"))

        total_hal = sum(p["halaman"] or 0 for p in pdfs)
        total_ukuran = sum(p["ukuran"] for p in pdfs)
        hasil.append({
            "urut": urut, "slug": slug, "judul": judul, "deskripsi": deskripsi,
            "berkas": pdfs, "jumlah": len(pdfs),
            "halaman": total_hal or None, "ukuran": total_ukuran,
            "ukuran_enak": ukuran_enak(total_ukuran),
            "zip": "_paket.zip", "zip_ukuran": os.path.getsize(asal),
            "alamat_pdf": ("berkas" if MODE_STATIS else f"{BASE_PDF}/{slug}"),
            "alamat_zip": ("_paket.zip" if MODE_STATIS else f"{BASE_PDF}/{slug}/_paket.zip"),
            "zip_ukuran_enak": ukuran_enak(
                os.path.getsize(asal) if not MODE_STATIS else
                (os.path.getsize(tujuan_paket) if os.path.exists(tujuan_paket) else
                 sum(os.path.getsize(os.path.join(SITUS, slug, p)) for p in paket))),
            "zip_bagian": (paket if MODE_STATIS else []),
            "sumber": m.get("sumber", ""),
        })
        print(f"  {urut:>2}. {slug:<22} {len(pdfs):>2} PDF  {ukuran_enak(total_ukuran):>9}"
              f"  {('±' + str(total_hal) + ' hlm') if total_hal else ''}")

    buat_halaman(hasil, baris_csv)


def buat_halaman(hasil, baris_csv):
    """Tulis data, katalog, dan semua halaman dari daftar hasil."""
    # ---------- data ----------
    json.dump({"dibuat_otomatis": True, "sub_bahasan": hasil},
              open(os.path.join(DATA, "kajian.json"), "w"), ensure_ascii=False, indent=1)

    with open(os.path.join(SITUS, "katalog-kajian.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["sub_bahasan", "slug", "berkas", "ukuran", "halaman",
                                          "alamat", "sumber"])
        w.writeheader()
        w.writerows(baris_csv)

    # ---------- halaman sub-bahasan ----------
    for h in hasil:
        kartu_berkas = []
        for i, p in enumerate(h["berkas"], start=1):
            ket = [p["ukuran_enak"]]
            if p["halaman"]:
                ket.append(f'{p["halaman"]} hlm')
            kartu_berkas.append(f"""<div class="baris">
  <div class="ikon">PDF</div>
  <div class="isi"><div class="nama">{html.escape(p['nama'])}</div>
  <div class="ket">{' · '.join(ket)}</div></div>
  <div class="aksi">
    <a href="{h.get('alamat_pdf','')}/{html.escape(p['nama'])}" target="_blank" rel="noopener">Buka ↗</a>
    <a href="{h.get('alamat_pdf','')}/{html.escape(p['nama'])}" download>Unduh</a>
  </div></div>""")
        isi = "\n".join(kartu_berkas) if kartu_berkas else \
            '<div class="kosong">Belum ada PDF di dalam paket ini.</div>'

        satu = kepala(f"{h['judul']} — Kajian zml.ai.id", h["deskripsi"] or h["judul"])
        satu += f"""<div class="remah"><a href="https://zml.ai.id">zml.ai.id</a> /
<a href="https://kajian.zml.ai.id">kajian</a> / {html.escape(h['judul'])}</div>
<h1>{html.escape(h['judul'])}</h1>
<p class="sub">{html.escape(h['deskripsi']) if h['deskripsi'] else f"{h['jumlah']} berkas PDF untuk sub-bahasan ini."}</p>
<div class="baris-atas">
  {tombol_zip(h)}
  <a class="btn" href="https://kajian.zml.ai.id">← Semua sub-bahasan</a>
  <span class="pil">{h['jumlah']} berkas</span>
  <span class="pil">{h['ukuran_enak']}</span>
  {f'<span class="pil">±{h["halaman"]} halaman</span>' if h['halaman'] else ''}
</div>
<div class="daftar">{isi}</div>
<div class="kotak biru"><b>Cara pakai.</b> Klik <b>Buka ↗</b> untuk membaca langsung di peramban
(tidak perlu mengunduh). Gunakan <b>Unduh</b> bila ingin menyimpan satu berkas, atau
<b>Unduh semua</b> untuk mengambil seluruh sub-bahasan sebagai satu ZIP.</div>"""
        if h["sumber"]:
            satu += f'<div class="kotak"><b>Sumber.</b> <a href="{html.escape(h["sumber"])}" target="_blank" rel="noopener">{html.escape(h["sumber"])}</a></div>'
        # kalau sub ini punya hasil susunan (skrip 20), beri jalan ke sana
        if os.path.isdir(os.path.join(SITUS, h["slug"], "tulis")):
            tautan = ('<div class="baris-btn" style="margin:22px 0">'
                      '<a class="btn" href="tulis/">Hasil susunan →</a></div>')
            if "</main>" in satu:
                satu = satu.replace("</main>", tautan + "\n</main>", 1)
            else:
                satu += "\n" + tautan
        satu += kaki()
        os.makedirs(os.path.join(SITUS, h["slug"]), exist_ok=True)
        open(os.path.join(SITUS, h["slug"], "index.html"), "w").write(satu)
        open(os.path.join(SITUS, h["slug"], ".dibuat-skrip-17"), "w").write("dibuat otomatis\n")

    # ---------- nama kembar: buang berkas yang isinya duplikat ----------
    # (mis. B02_al-Ghazali_X.pdf dan B-02_al-Ghazali_X.pdf)
    def kunci_rapi(nama: str) -> str:
        n = unicodedata.normalize("NFKD", nama)
        n = "".join(c for c in n if not unicodedata.combining(c))
        n = n.lower().replace("\u2019", "").replace("\u2018", "").replace("'", "")
        n = re.sub(r"[^a-z0-9]+", "", n)
        return n

    for h in hasil:
        folder = os.path.join(SITUS, h["slug"], "berkas")
        if not os.path.isdir(folder):
            continue
        lihat = {}
        for berkas in sorted(os.listdir(folder)):
            k = kunci_rapi(berkas)
            if k in lihat:
                lama = lihat[k]
                if os.path.getsize(os.path.join(folder, berkas)) <= os.path.getsize(os.path.join(folder, lama)):
                    os.remove(os.path.join(folder, berkas))
                    h["berkas"] = [x for x in h["berkas"] if x["nama"] != berkas]
                    print(f"    kembar: {berkas} = {lama} -> dibuang")
                    continue
            lihat[k] = berkas

    # ---------- beranda ----------
    kartu = []
    for h in hasil:
        ket = f"{h['jumlah']} berkas · {h['ukuran_enak']}"
        if h["halaman"]:
            ket += f" · ±{h['halaman']} hlm"
        kartu.append(f"""<a class="kartu" href="/{h['slug']}">
  <div class="no">{h['urut']:02d}</div>
  <h3>{html.escape(h['judul'])}</h3>
  <p>{html.escape(h['deskripsi']) if h['deskripsi'] else 'Buka untuk melihat daftar berkas.'}</p>
  <div class="meta"><span>{ket}</span></div>
</a>""")
    grid = "\n".join(kartu)
    total_berkas = sum(h["jumlah"] for h in hasil)
    total_ukuran = ukuran_enak(sum(h["ukuran"] for h in hasil))

    beranda = kepala("Kajian Teori — zml.ai.id",
                     "Kumpulan bahan kajian teori, dirapikan per sub-bahasan.")
    beranda += f"""<h1>Kajian <span class="no">Teori</span></h1>
<p class="sub">Bahan bacaan untuk kajian teori, disusun per sub-bahasan.
{len(hasil)} sub-bahasan · {total_berkas} berkas PDF · {total_ukuran}.
Setiap berkas bisa dibaca langsung, dan tiap sub-bahasan bisa diunduh sebagai satu paket.</p>
<div class="baris-atas">
  <input type="search" id="q" placeholder="Cari sub-bahasan… (mis. konsumsi, produksi)">
  <a class="btn" href="/katalog-kajian.csv" download>Katalog CSV</a>
</div>
<div class="grid" id="grid">
{grid}
</div>
<div class="kotak"><b>Belum menemukan yang dicari?</b> Semua berkas juga terdaftar di
<a href="/katalog-kajian.csv">katalog-kajian.csv</a> — satu baris per berkas, lengkap dengan
alamat dan sumbernya, sehingga bisa diolah dengan Excel atau dibagikan tanpa membuka situs ini.</div>
{('<div class="kotak biru"><b>Isi masih bisa bertambah.</b> Sub-bahasan baru otomatis muncul di halaman ini setelah paketnya ditambahkan.</div>' if len(hasil) < 3 else '')}
<script>
const q = document.getElementById('q');
q.addEventListener('input', () => {{
  const t = q.value.toLowerCase().trim();
  document.querySelectorAll('#grid .kartu').forEach(k => {{
    k.style.display = k.textContent.toLowerCase().includes(t) ? '' : 'none';
  }});
}});
</script>"""
    beranda += kaki()
    open(os.path.join(SITUS, "index.html"), "w").write(beranda)

    # ---------- pelengkap ----------
    open(os.path.join(SITUS, "robots.txt"), "w").write(
        "User-agent: *\nAllow: /\nSitemap: https://kajian.zml.ai.id/sitemap.xml\n")
    urls = "".join(f"<url><loc>https://kajian.zml.ai.id/{h['slug']}</loc></url>" for h in hasil)
    open(os.path.join(SITUS, "sitemap.xml"), "w").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"<url><loc>https://kajian.zml.ai.id/</loc></url>{urls}</urlset>\n")
    open(os.path.join(SITUS, "_headers"), "w").write(
        "/*\n  X-Frame-Options: DENY\n  X-Content-Type-Options: nosniff\n"
        "  Referrer-Policy: strict-origin-when-cross-origin\n"
        "  Strict-Transport-Security: max-age=31536000; includeSubDomains\n")
    open(os.path.join(SITUS, "404.html"), "w").write(
        kepala("Tidak ditemukan — Kajian", "Halaman tidak ada.")
        + '<h1>404</h1><p class="sub">Sub-bahasan ini belum ada atau namanya berubah.</p>'
          '<a class="btn isi" href="/">Semua sub-bahasan</a>' + kaki())

    print(f"\nselesai: {len(hasil)} sub-bahasan, {total_berkas} berkas, {total_ukuran}")
    print(f"  halaman : sites/kajian/  (beranda + {len(hasil)} halaman sub-bahasan)")
    print(f"  unggah  : _kajian_unggah/{'<slug>'}/  (PDF + _paket.zip)")
    print(f"  katalog : sites/kajian/katalog-kajian.csv")
    periksa_batas()
    print("\nlanjut:")
    print("  git add -A && git commit -m 'kajian: bangun halaman' && git push")
    if MODE_STATIS:
        print("  (mode statis) PDF & ZIP sudah dititipkan di sites/kajian/<slug>/")
        print("  cukup: git add -A && git commit -m 'kajian: isi' && git push")
    else:
        print("  ./scripts/18-unggah-kajian.sh          # PDF + ZIP ke R2")


if __name__ == "__main__":
    main()
