# SOMAT Release Log

## Pembaruan 2026-12-23 (+07:00): tema SEKAR, perbaikan demo malam, uji peran, uji demo dua jendela

- **Commit utama:** 3ad62c0 (perbaikan demo malam), bf86932 (tes peran DB), 274d3f3 (perbaikan pengaman tes), 9fc3a19 (merge ke main). Tema SEKAR dirilis lebih awal (commit 1ee9e48 dan sebelumnya), dikonfirmasi pemilik proyek di web dan ponsel.
- **Isi perubahan aplikasi:** tema SEKAR (halaman login, banner, latar dalam dashboard terang/gelap, perbaikan tampilan ponsel); perbaikan kegagalan demo pada WIB 20:00-00:59 (varian hujan malam TODAY_HEAVY_LATE agar RAIN_HOLD DEMO-P03 tetap terbentuk). Perilaku fitur lain tidak diubah.

### Bukti tes

| Bukti | Hasil | Lingkungan / catatan |
|---|---|---|
| Seluruh suite, tanpa TEST_DATABASE_URL (sebelum merge) | 422 passed, 18 skipped | Komputer pemilik proyek |
| test_demo_jam_malam.py | 9 tes (WIB 19,20,21,22,23,0,1) | Sapuan 48 jam-acuan: kode lama 10 galat, kode baru 0 galat, 0 hasil OK berubah (dijalankan di sandbox) |
| test_two_operator_roles_db.py | 8 passed (39 detik) | Neon, database uji somat_test1. BUKAN produksi |
| Uji mutasi pada rights.py (3 perusakan sengaja) | Ketiganya tertangkap tes | Postgres lokal sementara di sandbox; rights.py dikembalikan tanpa diff |
| Seluruh suite dengan TEST_DATABASE_URL (main hasil merge) | 448 passed, 0 gagal, 0 error, 0 skip (7 mnt 48 dtk) | Komputer pemilik proyek, Neon somat_test1 |

Yang terbukti pada Postgres sungguhan (DB uji): viewer tidak bisa mencatat keputusan; actor palsu ditolak; operator kedua yang terlambat mendapat already_handled tanpa mengubah data; operator tidak bisa mengoreksi keputusan operator lain; operator bisa mengoreksi miliknya; admin bisa mengoreksi dan VOID; operator tidak bisa VOID; jejak audit mencatat aktor.

### Uji demo di browser (lokal, mode DEMO, tanpa database)

- Terlihat langsung pada screenshot: koreksi oleh admin pada DEMO-P01 membuat catatan baru (MODIFY) dan catatan lama tetap ada berlabel SUPERSEDED (tidak ada yang ditimpa); banner "A newer h observation exists since this recommendation. Recalculate first." muncul di halaman Operator Decision.
- Dilaporkan pemilik proyek (tanpa screenshot, pengulangan setelah urutan langkah diatur ulang): kolom OPERATOR pada keputusan yang dibuat akun Operator tertulis operator (bukan admin); Pengamat tidak bisa memutuskan; setelah Operator 1 menekan MODIFY, Operator 2 tidak bisa mengedit lagi; setelah itu Operator tidak bisa mengedit/menghapus catatan tersebut. Admin berhasil VOID/mengubah keputusan, dan setelah itu tombol Edit di tab Operator hilang untuk catatan tersebut.
- Pesan penolakan di jendela Operator 2 yang dilihat: "A newer h observation exists since this recommendation. Recalculate first." (penjaga rekomendasi basi), muncul saat jumlah diisi berbeda. Pesan "sudah ditangani" (aturan pertama menang, already_handled) TIDAK terlihat di UI pada uji ini; aturan itu hanya terbukti oleh tes database.
- Catatan: dua jendela "Demo sebagai Operator" memakai akun demo yang sama (aktor sama), jadi kepemilikan lintas-operator hanya dibuktikan oleh tes DB di atas, bukan oleh uji demo ini.

### Belum diuji / belum terbukti

- Alur UI dengan akun asli di produksi (mode OPS), dan dua operator berbeda lewat UI OPS. Keputusan di OPS memang terblokir selama parameter plot asli berstatus PENDING (MANUAL_REQUIRED)
- Alur ponsel dengan login akun asli
- Migrasi produksi: schema_version = 3 dilaporkan dari Neon SQL Editor (db neondb) oleh pemilik proyek; ini bukti versi skema, bukan bukti seluruh alur
- Kesesuaian aturan konflik dengan Handbook v1.3

### Keamanan

- Beberapa potongan string koneksi sempat tertempel di percakapan (dengan password tersamar). Pemilik proyek diminta mereset password Neon dan memperbarui GitHub Secret, Streamlit Secrets, dan env lokal bila ada bagian asli yang bocor; penyelesaiannya belum dikonfirmasi di catatan ini
- Rotasi kunci sensor: ditunda, WAJIB sebelum sensor fisik dipasang

### Catatan data

- Data DEMO/DUMMY tetap berlabel dan terpisah dari data riset/operasional, tidak untuk pelatihan
- Spesifikasi pipa AWD masih PENDING

---

## Pembaruan 2026-11-24 08:59 (+07:00): uji konflik dua operator

- **Commit:** 4b58100 (menambah test_two_operator_conflict.py)
- **Lingkungan:** Neon branch uji, database somat_test, koneksi direct. BUKAN produksi.

### Bukti tes

| Tes | Hasil | Catatan |
|---|---|---|
| test_two_operator_conflict.py | 2 passed (20 detik) | 5 putaran per tes |
| Seluruh tes dengan TEST_DATABASE_URL terpasang | 394 passed, 0 skipped (152 detik) | Dijalankan langsung, keluaran pytest dilihat |

Yang terbukti pada SQL sungguhan: dua permintaan serentak dengan kunci idempotensi berbeda menghasilkan tepat satu keputusan (yang kalah mendapat already_handled), status akhir DECIDED; klik ganda serentak dengan kunci sama tidak menggandakan keputusan.

Batas tes: kedua permintaan memakai user admin, jadi bukan uji dua peran berbeda (peran dicakup test_rights.py). Lima putaran bukan bukti mutlak tanpa balapan. Kesesuaian dengan Handbook v1.3 (aturan konflik) BELUM diverifikasi.

### Keamanan

- Password Neon direset ulang pada 2026-11-24 di branch production dan branch uji. GitHub Secret, Streamlit Secrets, dan env lokal diperbarui, dan SOMAT ingest hijau setelahnya (dilaporkan pemilik proyek).

### Belum diuji / belum terbukti

- Migrasi di database produksi (branch production, db neondb)
- Alur lewat browser dan ponsel
- Dua operator dengan peran berbeda; kesesuaian aturan konflik dengan Handbook v1.3

### Catatan data

- Data DEMO/DUMMY berlabel dan terpisah dari data riset/operasional; dummy lama sudah di-VOID (append-only)
- Spesifikasi pipa AWD masih PENDING
- Rotasi kunci sensor: ditunda, WAJIB sebelum sensor fisik dipasang

---

## Rilis 2026-11-24 08:09 (+07:00)

- **Commit:** 0b8ef27 (sebelumnya b4856a7)
- **Isi perubahan:** panel "Catat h simulasi sekarang" di tab Prediksi (demo_service.py, views/demo_panels.py, views/prediction.py, test_demo_fresh_h.py)
- **Bukti tes:** 392 passed, 0 skipped (lokal, dengan DB uji); 21 tes DB lulus di branch uji yang lama (sudah kedaluwarsa dan dihapus)
- **Dikonfirmasi pemilik proyek:** ingest GitHub Actions hijau; demo DEMO-P01 kartu prediksi terisi tepat (laporan pemilik, tanpa bukti terlampir di repo)

---

## Catatan keputusan desain 2026-11-24: konflik dua operator

- **Aturan:** jika dua operator memutuskan rekomendasi yang sama, yang pertama tercatat menang dan yang kedua ditolak (already_handled). Kekeliruan dikoreksi lewat jalur koreksi (supersede) atau VOID, bukan lewat keputusan kedua.
- **Sumber aturan:** keputusan pemilik proyek. Kesesuaian dengan bunyi Handbook v1.3 belum diverifikasi; jika belum tercantum, tambahkan pada revisi Handbook berikutnya.
- **Bukti:** perilaku kode sesuai aturan ini pada SQL sungguhan di branch uji (test_two_operator_conflict.py, 2 passed).
- **Belum diuji:** jalur koreksi setelah konflik (operator yang kalah memperbaiki lewat supersede), dan dua peran berbeda.

---

## Pembaruan 2026-11-24: uji koreksi setelah konflik

- **Lingkungan:** Neon branch uji, database somat_test, koneksi direct. BUKAN produksi.
- **Hasil:** test_two_operator_conflict.py = 5 passed (47 detik), keluaran pytest dilihat langsung.
- **Terbukti pada SQL sungguhan:** setelah konflik, koreksi lewat supersede_decision menyisakan riwayat utuh (lama SUPERSEDED, baru ACTIVE, supersedes_id benar, tepat satu aktif); dua koreksi serentak menghasilkan satu pemenang dan satu not_active; keputusan VOID tidak bisa dikoreksi dan tidak bisa di-VOID dua kali.
- **Batas:** semua permintaan memakai user admin, sehingga hak akses per peran tidak diuji di sini (dicakup test_rights.py). Lima putaran bukan bukti mutlak tanpa balapan. Seluruh tes dijalankan ulang dengan TEST_DATABASE_URL terpasang: 397 passed, 0 skipped (196 detik), keluaran pytest dilihat langsung.
- **Belum diuji:** migrasi produksi; alur browser dan ponsel; dua operator dengan peran berbeda.

