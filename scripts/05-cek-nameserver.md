# Menunggu propagasi nameserver (status: "Waiting for your registrar to propagate")

Ini normal. Registrar perlu mengumumkan NS baru; biasanya **15 menit – 2 jam**, kadang sampai 24 jam.

## Cara memantau
```bash
dig +short NS zml.ai.id            # harus muncul *.ns.cloudflare.com
dig +short A  kitab.zml.ai.id      # setelah Pages custom domain dipasang
watch -n 60 'dig +short NS zml.ai.id'
```
Atau pakai https://dnschecker.org (tipe NS / A, cek global), dan Cloudflare Dashboard akan
berubah dari *Pending* → *Active*.

## Yang BISA dikerjakan sekarang (tanpa menunggu DNS)
1. Buat bucket R2 + unggah PDF  → `./scripts/03-setup-rclone.sh` lalu `./scripts/02-upload-berkas.sh /path/_PUSTAKA`
2. Deploy situs ke Pages        → `./scripts/01-deploy-situs.sh`
3. Uji di domain sementara      → `https://kitab-situs.pages.dev` (sudah termasuk PDF via Function)
4. Siapkan repo GitHub & workflow auto-deploy (lihat GIT-WORKFLOW.md)

## Setelah status Active
5. Pages → Custom domains → tambahkan `kitab.zml.ai.id`
   (Cloudflare membuat CNAME otomatis bila zona sudah aktif)
6. Tunggu status custom domain "Active" (±1–5 menit), lalu uji:
```bash
curl -I https://kitab.zml.ai.id/
curl -I https://kitab.zml.ai.id/pustaka/kitab/01_Ihya-Ulumuddin/Ihya-Ulumuddin_Al-Ghazali.pdf
```
7. Pasang cache rules + (opsional) Cloudflare Access — lihat `04-cache-rules.md`.

## Catatan
- Custom domain **tidak bisa** dipasang sebelum zona Active.
- Jangan hapus nameserver lama sampai Cloudflare bilang Active.
- Pages dev domain (`*.pages.dev`) tetap jalan sebagai cadangan permanen.
