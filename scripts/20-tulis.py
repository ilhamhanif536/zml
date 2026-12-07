#!/usr/bin/env python3
"""
Ubah tulisan (DOCX) menjadi halaman baca di kajian.zml.ai.id.

    python3 scripts/20-tulis.py                  # baca ./tulisan/*.docx
    python3 scripts/20-tulis.py konsumsi         # satu tulisan saja

Untuk tiap tulisan, dihasilkan:
  sites/kajian/<slug>/                       halaman sub-bahasan (tulisan + sumber)
  sites/kajian/<slug>/tulis/index.html       daftar isi + unduh PDF/DOCX
  sites/kajian/<slug>/tulis/<no>-<bab>/      satu halaman per bab
  sites/kajian/<slug>/tulis/lengkap.html     semua bab dalam satu halaman (opsional)
  sites/kajian/<slug>/tulis/berkas/          PDF + DOCX untuk diunduh

Footnote Turabian dipertahankan sebagai catatan kaki di akhir tiap bab.
Butuh: pandoc. PDF dibuat dengan soffice bila tersedia.
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUMBER = os.path.join(AKAR, "tulisan")
SITUS = os.path.join(AKAR, "sites", "kajian")


# ----------------------------------------------------------------- utilitas
def slugify(t: str) -> str:
    """Nama folder aman: tanpa spasi, tanda kutip, atau aksen.

    "Maqasid Syar'ah" -> "maqasid-syarah"
    Nama harus stabil: dipakai untuk mencocokkan folder tulisan/ dengan
    folder sites/kajian/ yang sudah tayang.
    """
    t = unicodedata.normalize("NFKD", t)
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = t.replace("'", "").replace("\u2019", "").replace("\u2018", "")
    t = re.sub(r"[^\w\s-]", "", t, flags=re.UNICODE).strip().lower()
    return re.sub(r"[\s_-]+", "-", t).strip("-") or "bab"


def baca_peta_sub():
    """Baca sub-bahasan/*.txt  ->  {alamat: {"zip": ..., "judul": ...}}"""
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
        if alamat:
            peta[alamat] = {"zip": data.get("zip", ""), "judul": data.get("judul", "")}
    return peta


def rapikan_tulisan(sub):
    """Pindahkan DOCX yang terlanjur ada di folder lain ke folder <sub>/ yang benar.

    Contoh: isi tulisan/konsumsi/ dipindah ke tulisan/konsumsi-halal/ bila
    slug kanoniknya konsumsi-halal. Mengembalikan daftar catatan.
    """
    catatan = []
    folder = SUMBER
    if not os.path.isdir(folder):
        return catatan
    tujuan = os.path.join(folder, sub)
    for lain in sorted(os.listdir(folder)):
        if lain == sub:
            continue
        asal = os.path.join(folder, lain)
        if not os.path.isdir(asal):
            continue
        if sub_kanonik(slugify(lain)) != sub:
            continue
        docx = [f for f in os.listdir(asal) if f.lower().endswith(".docx")]
        if not docx:
            continue
        os.makedirs(tujuan, exist_ok=True)
        for f in docx:
            sasaran = os.path.join(tujuan, f)
            if os.path.exists(sasaran):
                catatan.append(f"docx {f} sudah ada di tulisan/{sub}/ — yang di "
                               f"tulisan/{lain}/ dilewati")
                continue
            os.replace(os.path.join(asal, f), sasaran)
            catatan.append(f"docx {f} dipindah dari tulisan/{lain}/ ke tulisan/{sub}/")
        sisa = [x for x in os.listdir(asal) if x.lower().endswith(".docx")]
        if not sisa and not [x for x in os.listdir(asal) if not x.startswith(".")]:
            os.rmdir(asal)
            catatan.append(f"folder tulisan/{lain}/ kosong — dihapus")
    return catatan


def sub_kanonik(sub: str) -> str:
    """Samakan nama sub-bahasan dengan folder yang sudah ada di sites/kajian/.

    Folder tujuan dipilih dari isi sites/kajian/, bukan dari nama berkas.
    Jadi sub bernama "maqasid-syarah" atau "maqasid-syar'ah" sama-sama
    diarahkan ke folder yang sudah tayang, dan tidak membuat folder kembar.
    """
    if not os.path.isdir(SITUS):
        return sub
    ada = {x for x in os.listdir(SITUS)
           if os.path.isdir(os.path.join(SITUS, x))
           and x not in ("data", "assets")}
    # peta manual (sub-bahasan/*.txt) menang atas tebakan: di situlah
    # ditulis bahwa ZIP Konsumsi.zip tayang di alamat /konsumsi-halal
    peta = baca_peta_sub()

    def kunci_zip(x):
        return re.sub(r"[^a-z0-9]", "", os.path.splitext(x)[0].lower())

    for alamat, info in peta.items():
        kandidat = {alamat, slugify(os.path.splitext(info.get("zip", ""))[0])}
        if sub in kandidat or kunci_zip(sub) == kunci_zip(info.get("zip", "")):
            if alamat in ada:
                return alamat

    if sub in ada:
        return sub

    def kunci(x: str) -> str:
        return re.sub(r"[^a-z0-9]", "", x.lower())

    sama = [x for x in ada if kunci(x) == kunci(sub)]
    if len(sama) == 1:
        return sama[0]
    # cadangan: kemiripan nama
    import difflib
    dekat = difflib.get_close_matches(sub, list(ada), n=1, cutoff=0.82)
    return dekat[0] if dekat else sub


def enak(n: int) -> str:
    for s in ("B", "KB", "MB", "GB"):
        if n < 1024 or s == "GB":
            return f"{n:.1f} {s}".replace(".0 ", " ")
        n /= 1024.0


def ada(tool: str) -> bool:
    return shutil.which(tool) is not None


def jalan(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


# ----------------------------------------------------------------- gaya baca
CSS_BACA = """
:root{--kertas:#fcfbf8;--kartu:#fff;--garis:#e6e3db;--tinta:#22262a;--tinta2:#4a5157;
--redup:#6f7671;--hijau:#1a7f52;--hijau-muda:#eaf5ef;--hijau-garis:#bfe0cf;--sorot:#fdf6e3}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;padding:0;background:var(--kertas);color:var(--tinta);
font-family:Georgia,'Iowan Old Style','Times New Roman',serif;font-size:17.5px;line-height:1.75}
.wrap{max-width:720px;margin:0 auto;padding:0 22px 90px}
a{color:#14603e}
.top{position:sticky;top:0;z-index:20;background:rgba(252,251,248,.96);backdrop-filter:blur(6px);
border-bottom:1px solid var(--garis)}
.top .in{max-width:720px;margin:0 auto;padding:11px 22px;display:flex;gap:14px;align-items:center;
font-family:system-ui,-apple-system,'Segoe UI',sans-serif;font-size:12.5px}
.top a{color:var(--redup);text-decoration:none}
.top a:hover{color:var(--hijau)}
.top .kanan{margin-left:auto;display:flex;gap:14px;align-items:center}
.jejak{font-family:system-ui,sans-serif;font-size:12.5px;color:var(--redup);margin:26px 0 6px}
.jejak a{color:var(--redup);text-decoration:none;border-bottom:1px dotted var(--garis)}
.jejak a:hover{color:var(--hijau)}
h1{font-size:clamp(26px,4.4vw,34px);line-height:1.22;margin:6px 0 10px;letter-spacing:-.015em}
.meta-bab{font-family:system-ui,sans-serif;font-size:12.5px;color:var(--redup);margin-bottom:26px;
display:flex;gap:12px;flex-wrap:wrap;align-items:center}
.pil{display:inline-block;font-size:11px;padding:2px 9px;border-radius:20px;background:var(--hijau-muda);
color:#14603e;border:1px solid var(--hijau-garis);font-family:system-ui,sans-serif}
article p{margin:0 0 1.15em;text-align:justify;hyphens:auto}
article h2{font-size:22px;line-height:1.3;margin:2em 0 .6em;letter-spacing:-.01em}
article h3{font-size:18.5px;margin:1.7em 0 .5em}
article blockquote{margin:1.4em 0;padding:2px 0 2px 18px;border-left:3px solid var(--hijau-garis);
color:var(--tinta2);font-style:italic}
article ul,article ol{margin:0 0 1.1em;padding-left:1.4em}
article li{margin:.35em 0}
article table{width:100%;border-collapse:collapse;font-size:15px;margin:1.3em 0;
font-family:system-ui,sans-serif}
article th,article td{border:1px solid var(--garis);padding:8px 11px;text-align:left;vertical-align:top}
article th{background:#f6f8f6}
article img{max-width:100%;height:auto;border-radius:8px;margin:1em 0}
article figure{margin:1.4em 0}
article figcaption{font-size:13px;color:var(--redup);font-family:system-ui,sans-serif;margin-top:6px}
hr{border:none;border-top:1px solid var(--garis);margin:2.4em 0}
code{font-family:ui-monospace,monospace;font-size:.9em;background:#f2f4f2;padding:1px 5px;border-radius:4px}

/* catatan kaki */
.footnotes{margin-top:3em;padding-top:1.2em;border-top:1px solid var(--garis);
font-size:14.5px;line-height:1.6;color:var(--tinta2);font-family:system-ui,sans-serif}
.footnotes hr{display:none}
.footnotes ol{padding-left:1.3em}
.footnotes li{margin:.5em 0}
.footnotes li p{display:inline;text-align:left}
.footnotes a{text-decoration:none}
sup.footnote-ref{font-size:.72em;line-height:0}
.footnote-ref a{font-family:system-ui,sans-serif;text-decoration:none;padding:0 2px;color:#14603e}
.footnote-back{font-size:12px;text-decoration:none;color:var(--redup)!important}

/* navigasi bawah */
.nav-bab{margin:46px 0 0;padding-top:22px;border-top:1px solid var(--garis);
display:flex;gap:12px;flex-wrap:wrap;justify-content:space-between;font-family:system-ui,sans-serif}
.nav-bab a{flex:1;min-width:200px;padding:14px 16px;border:1px solid var(--garis);border-radius:12px;
background:var(--kartu);text-decoration:none;color:var(--tinta);transition:.15s}
.nav-bab a:hover{border-color:var(--hijau-garis);background:var(--hijau-muda)}
.nav-bab .ket{display:block;font-size:11px;letter-spacing:.05em;text-transform:uppercase;color:var(--redup);
margin-bottom:3px}
.nav-bab .judul{font-size:14px;font-weight:600;color:var(--hijau)}
.nav-bab a.mati{opacity:.35;pointer-events:none}
.btn{display:inline-block;padding:10px 16px;border-radius:10px;font-size:13.5px;font-weight:500;
text-decoration:none;border:1px solid var(--hijau-garis);background:var(--kartu);color:var(--hijau);
font-family:system-ui,sans-serif}
.btn:hover{background:var(--hijau-muda)}
.btn.isi{background:var(--hijau);color:#fff;border-color:var(--hijau)}
.btn.isi:hover{background:#166a45}
.baris-btn{display:flex;gap:10px;flex-wrap:wrap;margin:22px 0 0}
.progres{height:3px;background:var(--garis);position:relative;overflow:hidden}
.progres i{position:absolute;left:0;top:0;height:100%;width:0;background:var(--hijau);transition:width .1s}
footer{margin:56px 0 0;padding-top:18px;border-top:1px solid var(--garis);font-size:12px;
color:var(--redup);font-family:system-ui,sans-serif;line-height:1.7}
footer a{color:var(--hijau);text-decoration:none}
footer i{opacity:.85}

/* daftar isi */
.daftar{list-style:none;padding:0;margin:26px 0 0;font-family:system-ui,sans-serif}
.daftar li{border-bottom:1px solid var(--garis)}
.daftar li:last-child{border-bottom:none}
.daftar a{display:flex;gap:14px;align-items:baseline;padding:14px 4px;text-decoration:none;color:var(--tinta)}
.daftar a:hover{background:var(--hijau-muda)}
.daftar .no{flex:none;width:34px;font-size:12.5px;color:var(--redup);font-variant-numeric:tabular-nums}
.daftar .j{flex:1;font-size:15.5px;line-height:1.4}
.daftar .ok{flex:none;font-size:12px;color:var(--hijau)}
.daftar li.selesai .j{color:var(--redup)}
.kotak{background:var(--kartu);border:1px solid var(--garis);border-radius:12px;padding:16px 18px;
margin:24px 0;font-family:system-ui,sans-serif;font-size:13.5px;color:var(--tinta2)}
.kotak h2{font-size:15px;margin:0 0 8px;color:var(--tinta)}
@media(max-width:640px){
 body{font-size:17px}
 .wrap{padding:0 16px 70px}
 article p{text-align:left}
 .nav-bab a{min-width:100%}
}
@media print{
 .top,.nav-bab,.baris-btn,.jejak,footer,.progres{display:none}
 body{font-size:11pt;background:#fff}
 .wrap{max-width:none;padding:0}
 article p{text-align:justify}
 a{color:#000;text-decoration:none}
}
"""


def kepala(judul: str, deskripsi: str, akar: str = "") -> str:
    return f"""<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(judul)}</title>
<meta name="description" content="{html.escape(deskripsi)}">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<style>{CSS_BACA}</style></head><body>
<div class="progress" aria-hidden="true"><i id="bar"></i></div>
<div class="top"><div class="in">
  <a href="https://zml.ai.id">zml.ai.id</a>
  <span aria-hidden="true">/</span>{akar}
  <span class="kanan"><a href="#" onclick="window.print();return false">Cetak</a></span>
</div></div>
<div class="wrap">"""


def kaki(slug: str, bab: int | None = None, versi: str | None = None) -> str:
    # kunci progres per sub-bahasan + per versi, supaya v1 dan v2 tidak bertukar
    kunci = "kajian-baca:" + (slug or "") + ("/" + versi if versi else "")
    skrip = """<script>
const K=__KUNCI__;
const baca=(()=>{try{return JSON.parse(localStorage.getItem(K)||'{}')}catch(e){return {}}})();
const simpan=()=>localStorage.setItem(K,JSON.stringify(baca));
const SLUG=__SLUG__;
const BAB=__BAB__;
function tandaiSelesai(){
  if(!BAB) return;
  baca[SLUG]=baca[SLUG]||{}; baca[SLUG][BAB]=true; simpan(); paint();
}
function paint(){
  const bisa=baca[SLUG]||{};
  document.querySelectorAll('.daftar a[data-bab]').forEach(a=>{
    const b=a.dataset.bab;
    a.closest('li').classList.toggle('selesai', !!bisa[b]);
    const ok=a.querySelector('.ok'); if(ok) ok.textContent = bisa[b]?'✓ selesai':'';
  });
  const tombol=document.getElementById('lanjut');
  if(tombol){
    const semua=[...document.querySelectorAll('.daftar a[data-bab]')];
    const belum=semua.find(a=>!bisa[a.dataset.bab]);
    if(belum){ tombol.href=belum.getAttribute('href');
      tombol.textContent = semua.some(a=>bisa[a.dataset.bab]) ? 'Lanjutkan bacaan →' : 'Mulai baca →'; }
    else if(semua.length){ tombol.href=semua[0].getAttribute('href'); tombol.textContent='Baca ulang dari awal →'; }
  }
  const hitung=Object.keys(bisa).length, total=document.querySelectorAll('.daftar a[data-bab]').length;
  const teks=document.getElementById('progres-teks');
  if(teks && total) teks.textContent = hitung+' dari '+total+' bab selesai';
}
const bar=document.getElementById('bar');
if(bar){
  addEventListener('scroll',()=>{
    const h=document.documentElement;
    const p=h.scrollTop/(h.scrollHeight-h.clientHeight||1)*100;
    bar.style.width=Math.min(100,Math.max(0,p))+'%';
    if(BAB && p>85) tandaiSelesai();
  },{passive:true});
}
const btnSelesai=document.getElementById('tandai');
if(btnSelesai) btnSelesai.addEventListener('click',e=>{e.preventDefault();tandaiSelesai();btnSelesai.textContent='✓ ditandai selesai';});
paint();
// bab pendek: seluruh isi sudah terlihat tanpa menggulir -> tandai setelah sebentar
if(BAB){const d=document.documentElement;
  if(d.scrollHeight<=d.clientHeight+40) setTimeout(tandaiSelesai,5000);}
</script>"""
    skrip = (skrip
             .replace("__KUNCI__", json.dumps(kunci))
             .replace("__SLUG__", json.dumps((slug or "") + "/" + (versi or "")))
             .replace("__BAB__", json.dumps(bab)))
    return f"""{skrip}<footer>Bagian dari <a href="https://zml.ai.id">zml.ai.id</a> ·
<a href="https://kajian.zml.ai.id">kajian</a><br>
Dibuat dan dirawat oleh <a href="https://byzamil.web.id" target="_blank" rel="noopener">Ainul Muzammil</a>
— <i>ruang penyimpanan digital</i></footer>
</div></body></html>"""


# ----------------------------------------------------------------- pandoc
def docx_ke_markdown(path_docx: str, kerja: str):
    media = os.path.join(kerja, "media")
    os.makedirs(kerja, exist_ok=True)
    hasil = jalan([
        "pandoc", path_docx, "-t", "markdown-raw_html+footnotes",
        "--wrap=none", "--extract-media", media,
    ])
    if hasil.returncode != 0:
        raise RuntimeError(hasil.stderr[:400])
    md = hasil.stdout
    # rapikan rujukan media agar relatif
    md = md.replace(media + os.sep, "").replace(media, "media")
    md = re.sub(r"\]\(media/media/", "](media/", md)
    return md


def pisah_footnote(md: str):
    """Pisahkan definisi footnote dari badan tulisan.

    Mengembalikan (badan_tanpa_definisi, {id: teks}).
    Definisi yang berlanjut ke baris menjorok ikut digabung.
    """
    baris = md.splitlines()
    badan, definisi = [], {}
    sedang = None
    for b in baris:
        m = re.match(r"^\[\^([^\]]+)\]:\s?(.*)$", b)
        if m:
            sedang = m.group(1)
            definisi[sedang] = m.group(2).strip()
            continue
        if sedang is not None and (b.startswith("    ") or b.startswith("\t") or not b.strip()):
            if b.strip():
                definisi[sedang] += " " + b.strip()
            continue
        sedang = None
        badan.append(b)
    return "\n".join(badan), definisi


def sisip_footnote(md_bab: str, definisi: dict) -> str:
    """Tambahkan kembali definisi yang dirujuk oleh bab ini."""
    rujukan = re.findall(r"\[\^([^\]]+)\]", md_bab)
    unik = []
    for r in rujukan:
        if r not in unik:
            unik.append(r)
            md_bab = md_bab  # urutan tetap seperti di teks
    if not unik:
        return md_bab
    # ganti penanda menjadi nomor urut 1..n sesuai kemunculan di bab
    peta = {lama: str(i + 1) for i, lama in enumerate(unik)}
    md_bab = re.sub(r"\[\^([^\]]+)\]", lambda m: f"[^{peta.get(m.group(1), m.group(1))}]", md_bab)
    kumpulan = "\n\n".join(f"[^{peta[k]}]: {definisi[k]}" for k in unik if k in definisi)
    return md_bab + "\n\n" + kumpulan


def potong_bab(md: str):
    """Pisahkan markdown pada judul tingkat 1 (# ...)."""
    baris = md.splitlines()
    bab, judul, isi = [], "Tulisan", []
    for b in baris:
        if re.match(r"^#\s+\S", b):
            if any(x.strip() for x in isi):
                bab.append((judul, "\n".join(isi).strip()))
            judul = re.sub(r"^#\s+", "", b).strip()
            isi = []
        else:
            isi.append(b)
    if any(x.strip() for x in isi):
        bab.append((judul, "\n".join(isi).strip()))
    return [b for b in bab if b[1]]


def markdown_ke_html(md: str) -> str:
    hasil = jalan(["pandoc", "-f", "markdown-raw_html+footnotes", "-t", "html5", "--wrap=none"],
                  input=md)
    return hasil.stdout if hasil.returncode == 0 else f"<p>{html.escape(md)}</p>"


def jumlah_kata(md: str) -> int:
    bersih = re.sub(r"\[\^[^\]]+\]|\[[^\]]*\]\([^)]*\)|\s+", " ", md)
    return len(bersih.split())


# ----------------------------------------------------------------- bangun
def baca_meta():
    """data/tulisan.json -> {slug: {judul, versi:{vid:{judul,catatan,tanggal}}}}

    Bentuk yang didukung (dua-duanya boleh, isinya digabung):

      {"sub_bahasan": {"konsumsi": {"judul": "Konsumsi",
                                    "versi": {"v2": {"judul": "...",
                                                     "catatan": "...",
                                                     "tanggal": "..."}}}}}
      {"tulisan": [{"slug": "konsumsi", "judul": "Konsumsi",
                    "versi": {"v2": {...}}}]}
    """
    p = os.path.join(AKAR, "data", "tulisan.json")
    if not os.path.exists(p):
        return {}
    try:
        d = json.load(open(p))
    except Exception:
        return {}

    keluar = {}
    for slug, isi in (d.get("sub_bahasan") or {}).items():
        if isinstance(isi, dict):
            keluar[slugify(slug)] = isi
    for t in d.get("tulisan") or []:
        if isinstance(t, dict) and t.get("slug"):
            k = slugify(t["slug"])
            keluar.setdefault(k, {}).update({x: y for x, y in t.items() if x != "slug"})
    return keluar


def id_versi(nama: str, sub: str) -> str:
    """v1, v2, ... dari akhiran _v1 / -v2; kalau tidak ada, 'v1'."""
    m = re.search(r"[_-]v(\d+)$", nama, re.I)
    if m:
        return f"v{m.group(1)}"
    return "v1"


def bangun_satu(docx: str, sub: str, meta_tulisan: dict):
    """Bangun satu VERSI tulisan untuk sub-bahasan `sub`."""
    nama = os.path.splitext(os.path.basename(docx))[0]
    vid = id_versi(nama, sub)
    meta = meta_tulisan.get(sub, {})
    meta_versi = (meta.get("versi") or {}).get(vid, {})

    kerja = os.path.join(AKAR, "_tulis", sub, vid)
    if os.path.isdir(kerja):
        shutil.rmtree(kerja)
    os.makedirs(kerja, exist_ok=True)

    md = docx_ke_markdown(docx, kerja)
    md_badan, def_footnote = pisah_footnote(md)
    bab_md = potong_bab(md_badan)
    if def_footnote:
        print(f"     catatan kaki: {len(def_footnote)}")

    judul_tulisan = (meta_versi.get("judul")
                     or meta.get("judul")
                     or re.sub(r"[_-]v\d+$", "", nama, flags=re.I).replace("-", " ").replace("_", " ").title())

    versi_dir = os.path.join(SITUS, sub, "tulis", vid)
    if os.path.isdir(versi_dir):
        shutil.rmtree(versi_dir)
    os.makedirs(versi_dir, exist_ok=True)

    media = os.path.join(kerja, "media")
    if os.path.isdir(media) and os.listdir(media):
        shutil.copytree(media, os.path.join(versi_dir, "media"), dirs_exist_ok=True)

    # ---------- bab ----------
    daftar = []
    for i, (judul, isi_md) in enumerate(bab_md, start=1):
        bab_slug = f"{i:02d}-{slugify(re.sub(r'^(bab|bagian)\s+\d+[.:)]?\s*', '', judul, flags=re.I))[:48]}"
        isi_md = sisip_footnote(isi_md, def_footnote)
        html_isi = markdown_ke_html(isi_md)
        html_isi = html_isi.replace('↩︎', '').replace('↩', '')
        html_isi = re.sub(r'src="[^"]*?/?(media/)', r'src="../\1', html_isi)
        html_isi = html_isi.replace('src="media/', 'src="../media/')
        kata = jumlah_kata(isi_md)
        daftar.append({"no": i, "slug": bab_slug, "judul": judul,
                       "menit": max(1, round(kata / 200)), "kata": kata, "html": html_isi})

    # ---------- halaman tiap bab ----------
    for i, b in enumerate(daftar):
        sebelum = daftar[i - 1] if i > 0 else None
        sesudah = daftar[i + 1] if i + 1 < len(daftar) else None
        nav = ['<div class="nav-bab">']
        nav.append(f'<a class="{"mati" if not sebelum else ""}" href="{"../" + sebelum["slug"] + "/index.html" if sebelum else "#"}">'
                   f'<span class="ket">← Sebelumnya</span><span class="judul">'
                   f'{html.escape(sebelum["judul"]) if sebelum else "—"}</span></a>')
        nav.append(f'<a class="{"mati" if not sesudah else ""}" href="{"../" + sesudah["slug"] + "/index.html" if sesudah else "#"}">'
                   f'<span class="ket">Selanjutnya →</span><span class="judul">'
                   f'{html.escape(sesudah["judul"]) if sesudah else "Selesai"}</span></a>')
        nav.append("</div>")

        halaman = kepala(f'{b["judul"]} — {judul_tulisan}',
                         f'Bab {b["no"]} dari {len(daftar)}: {b["judul"]}',
                         akar='<a href="https://kajian.zml.ai.id">kajian</a> / '
                              f'<a href="../../">{html.escape(sub.replace("-", " ").title())}</a> / '
                              '<a href="../">hasil susunan</a>')
        halaman += f"""<div class="jejak"><a href="https://kajian.zml.ai.id">kajian</a> /
<a href="../../">{html.escape(sub)}</a> / <a href="../">hasil susunan</a> / bab {b['no']}</div>
<h1>{html.escape(b['judul'])}</h1>
<div class="meta-bab">
  <span class="pil">Bab {b['no']} dari {len(daftar)}</span>
  <span>{vid.upper()}</span>
  <span>± {b['menit']} menit baca</span>
  <a href="#" id="tandai" style="color:#14603e;text-decoration:none">✓ tandai selesai</a>
</div>
<article>{b['html']}</article>
{''.join(nav)}"""
        halaman += kaki(sub, b["no"], vid)
        d = os.path.join(versi_dir, b["slug"])
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w").write(halaman)

    # ---------- berkas unduhan ----------
    berkas_dir = os.path.join(versi_dir, "berkas")
    os.makedirs(berkas_dir, exist_ok=True)
    nama_berkas = f"{sub}-{vid}"
    shutil.copy2(docx, os.path.join(berkas_dir, f"{nama_berkas}.docx"))
    pdf_ada = False
    if ada("soffice"):
        jalan(["soffice", "--headless", "--convert-to", "pdf", docx, "--outdir", berkas_dir],
              timeout=300)
        calon = os.path.join(berkas_dir, nama + ".pdf")
        if os.path.exists(calon):
            shutil.move(calon, os.path.join(berkas_dir, f"{nama_berkas}.pdf"))
            pdf_ada = True
    if not pdf_ada:
        manual = os.path.splitext(docx)[0] + ".pdf"
        if os.path.exists(manual):
            shutil.copy2(manual, os.path.join(berkas_dir, f"{nama_berkas}.pdf"))
            pdf_ada = True

    total_menit = sum(b["menit"] for b in daftar)

    # ---------- daftar isi versi ----------
    li = "\n".join(
        f'<li><a href="{b["slug"]}/index.html" data-bab="{b["no"]}">'
        f'<span class="no">{b["no"]:02d}</span>'
        f'<span class="j">{html.escape(b["judul"])}</span>'
        f'<span class="ok"></span></a></li>' for b in daftar)

    catatan = meta_versi.get("catatan", "")
    tanggal = meta_versi.get("tanggal", "")
    toc = kepala(f"{judul_tulisan} ({vid.upper()})", f"Hasil susunan: {judul_tulisan}",
                 akar='<a href="https://kajian.zml.ai.id">kajian</a> / '
                      f'<a href="../../">{html.escape(sub.replace("-", " ").title())}</a> / '
                      '<a href="../">hasil susunan</a>')
    toc += f"""<div class="jejak"><a href="https://kajian.zml.ai.id">kajian</a> /
<a href="../../">{html.escape(sub)}</a> / <a href="../">hasil susunan</a> / {vid.upper()}</div>
<h1>{html.escape(judul_tulisan)}</h1>
<div class="meta-bab">
  <span class="pil">{vid.upper()}</span>
  <span class="pil">{len(daftar)} bab</span>
  <span>± {total_menit} menit total</span>
  {f'<span>{html.escape(tanggal)}</span>' if tanggal else ''}
  <span id="progres-teks"></span>
</div>
{f'<p style="font-size:16px;color:#4a5157;margin:0 0 16px">{html.escape(catatan)}</p>' if catatan else ''}
<div class="baris-btn">
  <a class="btn isi" id="lanjut" href="{daftar[0]['slug']}/index.html" style="margin-top:0">Mulai baca →</a>
  {'<a class="btn" href="berkas/' + nama_berkas + '.pdf" target="_blank" rel="noopener">PDF</a>' if pdf_ada else ''}
  <a class="btn" href="berkas/{nama_berkas}.docx" download>DOCX</a>
  <a class="btn" href="lengkap.html">Satu halaman</a>
  <a class="btn" href="../">Versi lain</a>
</div>
<ol class="daftar">{li}</ol>
<div class="kotak"><h2>Cara membaca</h2>
Klik satu bab untuk membukanya. Tanda <b>✓ selesai</b> muncul otomatis saat Anda
mencapai ujung bab, dan tersimpan di peramban — jadi bisa dilanjutkan kapan saja.
Tombol <b>Lanjutkan bacaan</b> membawa Anda ke bab berikutnya yang belum selesai.</div>"""
    toc += kaki(sub, None, vid)
    open(os.path.join(versi_dir, "index.html"), "w").write(toc)

    # ---------- satu halaman ----------
    gabung = kepala(f"{judul_tulisan} ({vid.upper()}) — satu halaman", judul_tulisan,
                    akar='<a href="https://kajian.zml.ai.id">kajian</a> / '
                         f'<a href="../../">{html.escape(sub.replace("-", " ").title())}</a> / '
                         '<a href="../">hasil susunan</a>')
    gabung += f"""<div class="jejak"><a href="https://kajian.zml.ai.id">kajian</a> /
<a href="../../">{html.escape(sub)}</a> / <a href="../">hasil susunan</a> /
<a href="./">{vid.upper()}</a> / satu halaman</div>
<h1>{html.escape(judul_tulisan)}</h1>
<div class="meta-bab"><span class="pil">{vid.upper()}</span>
<span class="pil">{len(daftar)} bab</span><span>± {total_menit} menit</span>
<a href="./">kembali ke daftar isi</a></div>"""
    for b in daftar:
        gabung += (f'<section id="bab-{b["no"]}"><h2 style="font-size:20px;color:#1a7f52;'
                   f'margin-top:2.4em">{b["no"]:02d}. {html.escape(b["judul"])}</h2>'
                   f'{b["html"]}</section>')
    gabung += kaki(sub, None, vid)
    open(os.path.join(versi_dir, "lengkap.html"), "w").write(gabung)

    return {
        "id": vid, "judul": judul_tulisan, "catatan": catatan, "tanggal": tanggal,
        "berkas_docx": f"{nama_berkas}.docx",
        "berkas_pdf": f"{nama_berkas}.pdf" if pdf_ada else None,
        "bab": [{"no": b["no"], "slug": b["slug"], "judul": b["judul"],
                 "menit": b["menit"], "kata": b["kata"]} for b in daftar],
        "total_menit": total_menit, "jumlah_bab": len(daftar),
    }


def halaman_hasil(sub: str, versi: list, meta: dict):
    """Halaman /<sub>/tulis/ — daftar semua versi."""
    judul = meta.get("judul") or sub.replace("-", " ").title()
    baris = []
    for v in versi:
        ket = [f"{v['jumlah_bab']} bab", f"± {v['total_menit']} menit"]
        if v["tanggal"]:
            ket.insert(0, v["tanggal"])
        baris.append(f"""<li><a href="{v['id']}/index.html">
  <span class="no">{html.escape(v['id'].upper())}</span>
  <span class="j">{html.escape(v['judul'])}
    {f'<div style="font-size:12.5px;color:#6f7671;margin-top:3px">{html.escape(v["catatan"])}</div>' if v['catatan'] else ''}</span>
  <span class="ok">{' · '.join(ket)}</span></a></li>""")
    terbaru = versi[-1]["id"] if versi else "v1"
    h = kepala(f"Hasil susunan — {judul}", f"Versi tulisan {judul}",
               akar='<a href="https://kajian.zml.ai.id">kajian</a> / '
                    f'<a href="../">{html.escape(judul)}</a>')
    h += f"""<div class="jejak"><a href="https://kajian.zml.ai.id">kajian</a> /
<a href="../">{html.escape(sub)}</a> / hasil susunan</div>
<h1>Hasil susunan</h1>
<div class="meta-bab"><span class="pil">{len(versi)} versi</span>
<span>versi terbaru: {terbaru.upper()}</span></div>
<p style="font-size:16.5px;color:#4a5157;margin:0 0 6px">Tulisan yang disusun dari
bahan-bahan sumber di halaman sub-bahasan ini. Setiap versi dibaca per bab.</p>
<div class="baris-btn">
  <a class="btn isi" href="{terbaru}/index.html" style="margin-top:0">Baca versi terbaru →</a>
  <a class="btn" href="../">Lihat sumber</a>
</div>
<ol class="daftar">{''.join(baris)}</ol>
<div class="kotak"><h2>Versi</h2>
Kalau ada lebih dari satu versi, semuanya disimpan — tidak ada yang tertimpa.
Label <b>V1</b>, <b>V2</b>, dan seterusnya mengikuti urutan penyusunan.</div>"""
    h += kaki(sub, None, None)
    open(os.path.join(SITUS, sub, "tulis", "index.html"), "w").write(h)

    # halaman sub-bahasan (/<sub>/) tetap halaman SUMBER — hanya diberi tautan,
    # tidak pernah ditimpa. Kalau belum ada, dibuatkan halaman sumber minimal.
    halaman_sumber(sub, judul)
    return h


def halaman_sumber(sub: str, judul: str):
    """Pastikan /<sub>/ ada dan memuat tautan ke hasil susunan.

    Halaman sumber yang sudah ada tidak diubah isinya: hanya disisipkan satu
    baris tautan sebelum </body> kalau tautan itu belum ada.
    """
    d = os.path.join(SITUS, sub)
    os.makedirs(d, exist_ok=True)
    f = os.path.join(d, "index.html")
    tautan = f'<a class="btn" href="tulis/">Hasil susunan →</a>'

    if not os.path.exists(f):
        # Jangan bikin halaman sumber palsu: kalau belum ada PDF sama sekali,
        # biarkan skrip 17 yang membuatnya (lengkap dengan daftar berkas).
        folder_berkas = os.path.join(d, "berkas")
        ada_pdf = os.path.isdir(folder_berkas) and any(
            x.lower().endswith(".pdf") for x in os.listdir(folder_berkas))
        if not ada_pdf:
            print(f"   catatan: /{sub}/ belum punya PDF sumber — halaman sumber "
                  f"tidak dibuat")
            print(f"            jalankan dulu: python3 scripts/17-bangun-kajian.py")
            return
        h = kepala(f"{judul} — sumber kajian", f"Sumber kajian {judul}",
                   akar='<a href="https://kajian.zml.ai.id">kajian</a>')
        h += f"""<div class="jejak"><a href="https://kajian.zml.ai.id">kajian</a> / {html.escape(sub)}</div>
<h1>{html.escape(judul)}</h1>
<p style="font-size:16.5px;color:#4a5157;margin:0 0 18px">Halaman sumber untuk sub-bahasan
ini. Berkas sumber ditambahkan lewat <code>scripts/17-bangun-kajian.py</code>.</p>
<div class="baris-btn">{tautan}</div>"""
        h += kaki(sub, None, None)
        open(f, "w").write(h)
        return

    s = open(f, encoding="utf-8").read()

    # PENJAGA: kalau folder berkas/ berisi PDF tetapi halaman ini tidak
    # menautkannya, berarti halaman sumber sudah tertimpa halaman kosong
    # (itu yang membuat PDF "tidak tersedia" dari web). JANGAN disunting;
    # beri tahu pengguna untuk menjalankan skrip 17.
    folder_berkas = os.path.join(d, "berkas")
    if os.path.isdir(folder_berkas):
        pdf = [x for x in os.listdir(folder_berkas) if x.lower().endswith(".pdf")]
        # tautan PDF bisa relatif ("berkas/x.pdf") atau absolut ("/kajian/.../berkas/")
        ada_tautan = ("berkas/" in s) or ("_paket" in s)
        if pdf and not ada_tautan:
            print(f"   !! sites/kajian/{sub}/index.html tidak memuat tautan berkas "
                  f"padahal ada {len(pdf)} PDF")
            print("      -> jalankan: python3 scripts/17-bangun-kajian.py --statis")
            print("         (halaman sumber akan dibuat ulang lengkap dengan tautan PDF)")
            return

    if 'href="tulis/"' in s or 'href="/' + sub + '/tulis/"' in s:
        return
    sisip = f'<div class="baris-btn" style="margin:22px 0">{tautan}</div>\n</main>'
    if "</main>" in s:
        s = s.replace("</main>", sisip, 1)
    else:
        s = s.replace("</body>", sisip.replace("</main>", "") + "\n</body>", 1)
    open(f, "w").write(s)


def perbarui_beranda(hasil):
    """Tandai sub-bahasan yang punya tulisan tersusun di beranda."""
    if not hasil:
        return
    # jalankan ulang skrip 19 bila ada, supaya beranda konsisten
    skrip19 = os.path.join(AKAR, "scripts", "19-perbaiki-beranda.py")
    if os.path.exists(skrip19):
        r = jalan([sys.executable, skrip19])
        if r.returncode == 0:
            print("   beranda diperbarui")


def main():
    if not ada("pandoc"):
        sys.exit("!! pandoc belum terpasang.\n"
                 "   Codespaces: sudo apt-get install -y pandoc libreoffice-writer")

    if not os.path.isdir(SUMBER):
        os.makedirs(SUMBER, exist_ok=True)
        sys.exit(f"!! folder {SUMBER} masih kosong.\n"
                 f"   taruh DOCX di situ, satu sub-bahasan satu folder:\n"
                 f"     tulisan/konsumsi/konsumsi-v1.docx\n"
                 f"     tulisan/konsumsi/konsumsi-v2.docx")

    arg = [x for x in sys.argv[1:] if not x.startswith("--")]
    filter_sub = arg[0] if arg else None
    meta = baca_meta()

    # DOCX yang terlanjur ada di folder bernama lain dipindah ke folder yang benar
    for nama in sorted(os.listdir(SUMBER)) if os.path.isdir(SUMBER) else []:
        jalur = os.path.join(SUMBER, nama)
        if not os.path.isdir(jalur):
            continue
        for catatan in rapikan_tulisan(sub_kanonik(slugify(nama))):
            print(f"  {catatan}")

    # kumpulkan: sub-bahasan -> daftar docx
    kelompok = {}
    for akar_, dirs, berkas in os.walk(SUMBER):
        for b in sorted(berkas):
            if not b.lower().endswith(".docx") or b.startswith("~$"):
                continue
            rel = os.path.relpath(akar_, SUMBER)
            # sub-bahasan = folder pertama di bawah tulisan/ (atau nama berkas)
            sub = rel.split(os.sep)[0] if rel != "." else os.path.splitext(b)[0].split("-v")[0]
            sub = sub_kanonik(slugify(sub))
            kelompok.setdefault(sub, []).append(os.path.join(akar_, b))

    # ---- opsi --rapikan: buang folder yang slug-nya sudah dipetakan ke alamat lain
    # Misal /konsumsi yang sudah dipindah ke /konsumsi-halal.
    # Folder yang slug-nya tetap (mis. fikih-konsumsi-al-ghazali) TIDAK disentuh.
    if "--rapikan" in sys.argv and os.path.isdir(SITUS):
        for nama in sorted(os.listdir(SITUS)):
            jalur = os.path.join(SITUS, nama)
            if not os.path.isdir(jalur) or nama in ("data", "assets"):
                continue
            if sub_kanonik(slugify(nama)) != nama:
                shutil.rmtree(jalur)
                print(f"  dibuang: sites/kajian/{nama}/ (alamatnya sudah pindah)")

    if filter_sub:
        kunci = slugify(filter_sub)
        kelompok = {k: v for k, v in kelompok.items() if k == kunci}
    if not kelompok:
        sys.exit(f"!! tidak ada DOCX yang cocok di {SUMBER}")

    hasil = []
    print(f"==> {len(kelompok)} sub-bahasan")
    for sub, berkas in sorted(kelompok.items()):
        print(f"  {sub}: {len(berkas)} versi")
        if berkas:
            nama_sumber = slugify(os.path.basename(os.path.dirname(berkas[0])))
            if nama_sumber and nama_sumber != sub:
                print(f"     catatan: folder tulisan/{nama_sumber}/ diarahkan ke "
                      f"/{sub}/ (folder yang sudah tayang)")
        versi = []
        for docx in berkas:
            print(f"   - {os.path.basename(docx)}")
            try:
                versi.append(bangun_satu(docx, sub, meta))
            except Exception as e:
                print(f"     GAGAL: {e}")
        if not versi:
            continue
        # urutkan menurut id versi (v1, v2, ...)
        versi.sort(key=lambda v: int(re.sub(r"\D", "", v["id"]) or 0))
        # bersihkan folder versi yang DOCX-nya sudah tidak ada
        folder = os.path.join(SITUS, sub, "tulis")
        if os.path.isdir(folder):
            sah = {v["id"] for v in versi}
            for x in sorted(os.listdir(folder)):
                if x.startswith("v") and x[1:].isdigit() and x not in sah:
                    shutil.rmtree(os.path.join(folder, x))
                    print(f"   versi lama dibersihkan: {x}")
        halaman_hasil(sub, versi, meta.get(sub, {}))
        hasil.append({"slug": sub, "judul": meta.get(sub, {}).get("judul")
                      or sub.replace("-", " ").title(), "versi": versi})

    os.makedirs(os.path.join(SITUS, "data"), exist_ok=True)
    json.dump({"sub_bahasan": hasil},
              open(os.path.join(SITUS, "data", "tulisan.json"), "w"),
              ensure_ascii=False, indent=1)

    perbarui_beranda(hasil)

    print("\nselesai:")
    for h in hasil:
        print(f"  /{h['slug']}/tulis/            {len(h['versi'])} versi")
        for v in h["versi"]:
            print(f"     {v['id']:>3}  {v['jumlah_bab']} bab  ±{v['total_menit']} menit"
                  f"  PDF {'ada' if v['berkas_pdf'] else '-'}")
    print("\nlanjut:")
    print("  git add -A && git commit -m 'kajian: hasil susunan' && git push")


if __name__ == "__main__":
    main()
