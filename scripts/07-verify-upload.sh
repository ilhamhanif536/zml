#!/usr/bin/env bash
# Bandingkan isi R2 dengan manifest.json (ukuran + sha256).
set -euo pipefail
MANIFEST="${1:?pakai: ./07-verify-upload.sh manifest.json}"
source "$(dirname "$0")/00-variabel.sh"
command -v rclone >/dev/null || { echo "butuh rclone"; exit 1; }
TMP=$(mktemp -d)
rclone lsjson "r2:$R2_BUCKET/$R2_PREFIX" --files-only --hash > "$TMP/r2.json"
python3 - "$MANIFEST" "$TMP/r2.json" <<'PY'
import json,sys
m=json.load(open(sys.argv[1]))
r2={o['Path']:o for o in json.load(open(sys.argv[2]))}
hilang=[]; beda=[]
for b in m['berkas']:
    o=r2.get(b['path'])
    if not o: hilang.append(b['path'])
    elif o.get('Size')!=b['size']: beda.append((b['path'],b['size'],o.get('Size')))
print(f"manifest : {len(m['berkas'])} berkas")
print(f"di R2    : {len(r2)} berkas")
print(f"hilang   : {len(hilang)}"); [print("   -",p) for p in hilang[:20]]
print(f"beda     : {len(beda)}"); [print("   ~",p,a,"≠",c) for p,a,c in beda[:20]]
print("STATUS   :", "LENGKAP ✔" if not hilang and not beda else "BELUM LENGKAP ✘")
PY
rm -rf "$TMP"
