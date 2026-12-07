# zml — situs & pustaka

Situs: [zml.ai.id](https://zml.ai.id) · [kitab.zml.ai.id](https://kitab.zml.ai.id) · [kajian.zml.ai.id](https://kajian.zml.ai.id)

## Memperbarui kajian — satu perintah

```bash
python3 scripts/21-jalan-sekali.py
git add -A && git commit -m "kajian: perbarui bahan" && git push
```

Skrip itu menjalankan berurutan:

| langkah | skrip | isi |
|---|---|---|
| 1 | `scripts/22-rapikan.py` | buang sisa folder bernama lama |
| 2 | `scripts/17-bangun-kajian.py` | **sumber**: PDF dari `kajian-zip/` |
| 3 | `scripts/20-tulis.py` | **hasil susunan**: DOCX dari `tulisan/` |
| 4 | `scripts/19-perbaiki-beranda.py` | beranda + sitemap |

Cloudflare Pages membangun sendiri setiap push. Tidak ada unggah manual,
token, atau R2 binding.

## Tempat menaruh bahan

```
kajian-zip/<Nama>.zip                 bahan sumber (PDF) per sub-bahasan
tulisan/<sub>/<sub>-v<N>.docx         tulisan tersusun, satu berkas satu versi
sub-bahasan/<alamat>.txt              pemetaan nama ZIP -> alamat tayang
```

## Panduan

| berkas | isi |
|---|---|
| `BACA-DULU.txt` | satu perintah, dan aturan yang tidak boleh dilupakan |
| `CARA.txt` | versi tersingkat |
| `CARA-KAJIAN.txt` | sumber PDF, nama alamat, masalah umum |
| `CARA-TULISAN.txt` | DOCX → halaman baca per bab, banyak versi |
| `CARA-PASANG.txt` | pemasangan awal, batas ukuran, pemulihan berkas |

## Struktur situs kajian

```
sites/kajian/<sub>/                     SUMBER: daftar PDF
sites/kajian/<sub>/berkas/*.pdf         PDF (dibuka di peramban)
sites/kajian/<sub>/tulis/v<N>/          HASIL SUSUNAN: satu halaman per bab
```
