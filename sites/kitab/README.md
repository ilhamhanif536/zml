# Koleksi Kitab — Halal Lifestyle Keluarga

Koleksi **30 judul kitab** (75 sitasi, 15 tema) hasil penelusuran dari `daftar kitab.pdf`, disusun agar mudah di-*tracking*.

| Ringkasan | Nilai |
|---|---|
| Judul tersedia | **28 / 30**
| File PDF | **122**
| Total halaman | **57.378**
| Ukuran total | **±1.629 MB**

## Struktur folder

```
Koleksi_Kitab_Halal_Lifestyle/
├── 00_START-HERE.md          ← panduan singkat (ini file-nya ada di root)
├── DASHBOARD.html            ← dashboard interaktif + centang progres (buka di browser)
├── TRACKING.xlsx             ← spreadsheet tracking (Dashboard, Tracking, Ketersediaan, Peta Folder)
├── CHECKLIST.md              ← checklist centang per tema
├── 01_Tema-Mayor-1/          ← tiap tema: 00_README-TEMA.md + _TAUTAN/ (shortcut ke kitab)
├── 02_Tema-Mayor-2/
│   …
├── 15_Metodologi-5/
└── _PUSTAKA/                 ← berkas PDF asli, 1 folder per judul kitab (tanpa duplikasi)
```

**Prinsip:** berkas asli disimpan satu kali di `_PUSTAKA/`; setiap tema hanya berisi *shortcut* ke kitab yang dibutuhkan. Jadi tidak ada duplikasi 1 GB, dan menambah tema baru cukup menambah shortcut.

## Cara tracking (3 pilihan)

1. **Cepat & visual** → buka `DASHBOARD.html`, centang kitab yang sudah dibaca. Progres tersimpan otomatis di browser; tombol *Ekspor progres (JSON)* untuk cadangan.
2. **Untuk laporan/skripsi** → buka `TRACKING.xlsx`, sheet **Tracking**: isi Status (dropdown), tanggal, halaman, rencana output, dan kutipan penting. Sheet **Dashboard** menghitung progres per tema otomatis.
3. **Cetak/offline** → `CHECKLIST.md` (centang `[ ]` → `[x]`).

## Konvensi penamaan

- Folder kitab: `NN_Judul-Kitab` (bernomor agar urut sesuai daftar).
- Biji file: `Judul-Penulis_jilid-NN.pdf` untuk kitab multi-jilid.
- Shortcut tema: `[kode sitasi] Judul - Bagian yang dibutuhkan`, mis. `[03] Tafsir Al-Qurthubi … - Tafsir QS. Al-Baqarah 168`.
- Kode sitasi mengikuti dokumen asli: `01–05` (Mayor 1), `11–15` (Mayor 2), … `141–145` (Metodologi 5).

## Peta tema → folder

| Tema | Folder | Kode sitasi |
|---|---|---|
| 01. Konsep Dasar dan Filosofi Halal dalam Keluarga Muslim | `01_Tema-Mayor-1/` | [01]–[05] |
| 02. Peran Literasi Halal Keluarga dalam Pengambilan Keputusan Konsumsi | `02_Tema-Mayor-2/` | [11]–[15] |
| 03. Implementasi Kepatuhan Syariah & Halal Lifestyle dalam Rumah Tangga | `03_Tema-Mayor-3/` | [21]–[25] |
| 04. Dinamika Fiqih Kontemporer dan Fatwa Ulama Terkait Produk Halal | `04_Tema-Mayor-4/` | [31]–[35] |
| 05. Halal Lifestyle sebagai Pembentuk Karakter dan Etika Keluarga Muslim | `05_Tema-Mayor-5/` | [41]–[45] |
| 06. Analisis Kritis Konsep Thayyib (Goodness) dalam Konsumsi Keluarga | `06_Tema-Minor-1/` | [51]–[55] |
| 07. Analisis Konsep Wara' dalam Memilih Produk Syubhat | `07_Tema-Minor-2/` | [61]–[65] |
| 08. Peran Ayah dan Ibu dalam Edukasi Halal & Pembentukan Halal Lifestyle Anak | `08_Tema-Minor-3/` | [71]–[75] |
| 09. Tinjauan Fiqih terhadap BTP dan PRG dalam Perspektif Halal | `09_Tema-Minor-4/` | [81]–[85] |
| 10. Dampak Konsumsi Produk Halal terhadap Kesehatan Fisik dan Spiritual | `10_Tema-Minor-5/` | [91]–[95] |
| 11. Pendekatan Maqasid Syariah dalam Analisis Komitmen Halal Keluarga | `11_Metodologi-1/` | [101]–[105] |
| 12. Metode Ijtihad Kontemporer dalam Menetapkan Status Halal Produk Baru | `12_Metodologi-2/` | [111]–[115] |
| 13. Pendekatan Interdisipliner (Fiqih, Sains, Sosiologi) dalam Sertifikasi Halal | `13_Metodologi-3/` | [121]–[125] |
| 14. Metode Penelitian Kualitatif: Pendapat Ulama Fiqih Lokal & Komitmen Keluarga | `14_Metodologi-4/` | [131]–[135] |
| 15. Metode Penelitian Kuantitatif: Mengukur Tingkat Literasi Halal & Komitmen | `15_Metodologi-5/` | [141]–[145] |

## Catatan ketersediaan

- ❌ **[132] Al-Madkhal ila Dirasat Ushul Fiqh al-Islami — Mohd. Fuad Md. Sawari**: tidak ada PDF publik (IIUM Press, cetak saja; ISBN 9789674910853).
- ❌ **[134] Al-Madkhal ila Dirasat al-Fiqh al-Islami — Ali asy-Syarbaji**: tidak ditemukan; alternatif `05_Al-Fiqh-al-Manhaji` & `28_Al-Madkhal-Zaidan`.
- ⚠️ **[14]**: file publik = edisi **Yusuf Al-Qardhawi** (judul sama), bukan Khallaf — sudah ditandai pada nama file.
- ⚠️ **[16]**: PDF karya **Wahbah az-Zuhaili** belum tersedia; dipakai karya setema `Ad-Darurah asy-Syar'iyyah wa Tathbiqatuha al-Mu'ashirah`.
- ✅ **Tafsir Al-Jawahir**: kini **26 juz lengkap** (edisi modern, berlapis teks sehingga bisa dicari).

## Tips pencarian teks Arab

> **Penting:** seluruh PDF adalah hasil **pindai tanpa lapisan teks (belum OCR)**, sehingga `Ctrl+F` *tidak* menemukan kata Arab. Gunakan **daftar isi / fihris** di awal-akhir jilid, lalu lompat ke halaman yang dituju. Kolom *Kata kunci* di dashboard tetap berguna sebagai penunjuk istilah yang dicari pada indeks cetak (mis. `الأطعمة`, `الورع`, `الاستحالة`, `حلالا طيبا`).

Jika Anda butuh PDF yang bisa dicari, saya bisa jalankan **OCR** pada kitab prioritas (mis. `07_Minhajul-Abidin`, `11_Al-Asybah-wa-an-Nazhair`, `17_Bidayatul-Mujtahid`) — cukup sebutkan judulnya.

> Berkas untuk kajian pribadi; perhatikan hak cipta penerbit masing-masing.
