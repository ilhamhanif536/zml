#!/usr/bin/env bash
# Kemas PDF menjadi beberapa ZIP yang BERDIRI SENDIRI (bisa diekstrak terpisah),
# masing-masing <= BATAS_MB. Plus manifest.json + index-berkas.csv + README.
#
# Pakai:
#   ./scripts/10-paket-zip.sh /path/ke/_PUSTAKA [folder-keluaran]
#   BATAS_MB=450 (default)
set -euo pipefail
SRC="${1:?pakai: ./scripts/10-paket-zip.sh /path/ke/_PUSTAKA [folder-keluaran]}"
OUT="${2:-./keluaran}"
BATAS_MB="${BATAS_MB:-450}"
NAMA="${NAMA:-kitab-pustaka}"
cd "$(dirname "$0")/.."
SUMBER="data/sumber.json"
mkdir -p "$OUT"
OUT="$(cd "$OUT" && pwd)"

echo "==> 1/3 manifest (path + ukuran + SHA-256 + sumber)"
python3 - "$SRC" "$OUT" "$SUMBER" <<'PY'
import json, os, sys, hashlib, csv, datetime
src, out, sumber = sys.argv[1], sys.argv[2], sys.argv[3]
data = json.load(open(sumber))
url_of = {}
for k, v in data['kitab'].items():
    for b in v['berkas']:
        url_of[b['simpan']] = (v['judul'], v['penulis'], b['url'], v['item_url'])

rows, total = [], 0
for root, _, files in os.walk(src):
    for f in sorted(files):
        if not f.lower().endswith('.pdf'):
            continue
        p = os.path.join(root, f); rel = os.path.relpath(p, src)
        size = os.path.getsize(p); total += size
        h = hashlib.sha256()
        with open(p, 'rb') as fh:
            for c in iter(lambda: fh.read(1 << 20), b''): h.update(c)
        j, pen, url, item = url_of.get(rel, ('', '', '', ''))
        rows.append(dict(path=rel, size=size, sha256=h.hexdigest(),
                         judul=j, penulis=pen, sumber=url, item=item))
rows.sort(key=lambda r: r['path'])
man = {"dibuat": datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
       "jumlah": len(rows), "total_byte": total, "total_mb": round(total / 1048576, 1),
       "berkas": rows}
json.dump(man, open(os.path.join(out, 'manifest.json'), 'w'), ensure_ascii=False, indent=1)
with open(os.path.join(out, 'index-berkas.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.DictWriter(fh, fieldnames=['path','size','sha256','judul','penulis','sumber','item'])
    w.writeheader(); w.writerows(rows)
print(f"    {len(rows)} berkas · {total/1048576:.0f} MB")
PY

echo "==> 2/3 membagi ke ZIP berdiri sendiri (<= ${BATAS_MB} MB)"
rm -f "$OUT/$NAMA"-[0-9][0-9].zip
python3 - "$SRC" "$OUT" "$NAMA" "$BATAS_MB" <<'PY'
import os, sys, zipfile, json
src, out, nama, batas = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) * 1048576

# kelompokkan per folder kitab; satu folder besar boleh jadi ZIP sendiri
folders = sorted(d for d in os.listdir(src) if os.path.isdir(os.path.join(src, d)))
def ukuran(d):
    t = 0
    for root, _, fs in os.walk(os.path.join(src, d)):
        for f in fs:
            if f.lower().endswith('.pdf'): t += os.path.getsize(os.path.join(root, f))
    return t

grup, kini, kini_isi = [], 0, []
for d in folders:
    u = ukuran(d)
    if kini and kini + u > batas:
        grup.append(kini_isi); kini, kini_isi = 0, []
    kini_isi.append(d); kini += u
if kini_isi: grup.append(kini_isi)

peta = []
for i, isi in enumerate(grup, 1):
    zpath = os.path.join(out, f"{nama}-{i:02d}.zip")
    n = 0; tot = 0
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_STORED) as z:
        for d in isi:
            for root, _, fs in os.walk(os.path.join(src, d)):
                for f in sorted(fs):
                    if not f.lower().endswith('.pdf'): continue
                    p = os.path.join(root, f)
                    z.write(p, os.path.relpath(p, src)); n += 1; tot += os.path.getsize(p)
        daftar = "\n".join(f"- {d}/" for d in isi)
        z.writestr('DAFTAR-ISI.txt', f"{nama}-{i:02d}.zip\n\nFolder dalam arsip ini:\n{daftar}\n\n"
                                    "Ekstrak ZIP ini secara mandiri; tidak perlu bagian lain.\n")
    mb = os.path.getsize(zpath) / 1048576
    peta.append(dict(zip=os.path.basename(zpath), folder=isi, berkas=n, mb=round(mb, 1)))
    print(f"    {os.path.basename(zpath):26s} {n:3d} berkas  {mb:7.1f} MB  ({', '.join(x.split('_')[0] for x in isi)})")
json.dump({"dibuat_utc": __import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(timespec='seconds'),
           "batas_mb": batas // 1048576, "arsip": peta},
          open(os.path.join(out, 'peta-arsip.json'), 'w'), ensure_ascii=False, indent=1)
PY

echo "==> 3/3 README paket"
TOTAL=$(python3 -c "import json;d=json.load(open('$OUT/manifest.json'));print(d['jumlah'],d['total_mb'])")
python3 - "$OUT" "$NAMA" < scripts/tulis_readme.py

echo "==> selesai"
ls -lh "$OUT" | awk 'NR>1{print "    "$9"  "$5}'
