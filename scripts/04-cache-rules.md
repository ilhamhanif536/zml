# Cache & Keamanan — satu subdomain (kitab.zml.ai.id)

## A. Cache Rules (zona zml.ai.id)
Rule 1 — `PDF immutable`
- Jika: `hostname eq "kitab.zml.ai.id" AND starts_with(http.request.uri.path, "/pustaka/")`
- Then: Cache eligibility **Eligible**, Edge TTL **1 year**, Browser TTL **1 year**
  (Function sudah mengirim `cache-control: immutable`, rule ini mengamankan di edge)

Rule 2 — `HTML revalidate`
- Jika: `hostname eq "kitab.zml.ai.id" AND (http.request.uri.path eq "/" OR ends_with(..., ".html"))`
- Then: Edge TTL **2 hours**, Browser TTL **no-cache**

Rule 3 (opsional) — `Blokir unduhan massal`
- Jika: `starts_with(http.request.uri.path, "/pustaka/") AND cf.threat_score gt 10`
- Then: Block

## B. Privat (opsional, disarankan karena PDF terbitan berbayar)
Cloudflare **Access → Applications → Self-hosted**:
- Application domain: `kitab.zml.ai.id`
- Path: `pustaka` (hanya folder PDF yang dilindungi; dashboard tetap publik)
- Policy: `Allow` → Emails → email Anda (One-time PIN). Gratis s.d. 50 pengguna.
- Hasil: PDF perlu verifikasi email; tautan di dashboard otomatis ikut terlindungi.

## C. Kuota (perlu konfirmasi ulang di dashboard)
- R2: 10 GB-bulan gratis, Class A 1 jt/bln, Class B 10 jt/bln, **egress gratis**.
  Koleksi ini 1,6 GB → aman.
- Pages: build 500/bulan, bandwidth aset statis tak dibatasi; Functions gratis 100 rb request/hari.
