# Deploy halaman utama ke zml.ai.id (root domain)

Zona `zml.ai.id` akan aktif setelah propagasi NS selesai. Halaman utama harus dilayani
dari **root** (`zml.ai.id`), bukan subdomain.

## Langkah
1. Buat project Pages khusus (supaya pemisahan jelas):
   ```bash
   wrangler pages project create zml-utama
   mkdir -p /tmp/dist-utama && cp sites/utama/index.html /tmp/dist-utama/index.html
   wrangler pages deploy /tmp/dist-utama --project-name=zml-utama --branch=main
   ```
2. Cloudflare Dashboard → **Pages → zml-utama → Custom domains → Set up a domain**
   → tulis `zml.ai.id` (root). Cloudflare otomatis membuat record **CNAME flattening**.
3. (Opsional) tambahkan juga `www.zml.ai.id` → project yang sama, lalu buat
   **Redirect Rule**: `www.zml.ai.id/*` → `https://zml.ai.id/$1` (301).
4. Setelah propagasi selesai, verifikasi:
   ```bash
   curl -I https://zml.ai.id/
   curl -I https://kitab.zml.ai.id/
   ```

## Catatan
- Root domain di Cloudflare Pages memakai CNAME flattening — tidak perlu A record manual.
- Jangan pasang `zml.ai.id` di project `kitab-situs`; pisahkan agar tiap situs bisa
  di-deploy sendiri tanpa saling menimpa.
- Selama NS belum aktif, pratinjau tetap bisa dilihat di `https://zml-utama.pages.dev`.
