# Hasil Uji Fitur Reservasi — Hotel Sulawesi Surabaya (LIK-01)

- **Modul:** `addons/hotel` (Odoo 18.0 Community, database `hotel`)
- **Varian LIK-01:** **Varian A — Minimal 2 malam di akhir pekan** (reservasi yang mencakup malam Sabtu wajib minimal 2 malam)
- **Tanggal Uji:** 9 Desember 2026
- **Hasil Unit Test Otomatis (`--test-tags /hotel`):** **47 post-tests, 0 failed, 0 errors** (0,97 detik)

---

## Data Contoh Uji (Master Data)

- **Tipe Kamar:**
  - `Standard Twin (STD)` — kapasitas dasar 2, maks 3, tarif dasar Rp450.000, extra dewasa Rp150.000, extra anak Rp75.000 (kamar `101`, `102`)
  - `Superior Double (SUP)` — kapasitas dasar 2, maks 3, tarif dasar Rp600.000, extra dewasa Rp150.000, extra anak Rp75.000 (kamar `201`, `202`)
  - `Deluxe King (DLX)` — kapasitas dasar 2, maks 4, tarif dasar Rp850.000, extra dewasa Rp200.000, extra anak Rp100.000 (kamar `301`, `302`)
- **Rate Plan Deluxe King (`Best Available Rate / BAR`, Default, Room Only, Rp850.000):**
  - Musim **Akhir Pekan**: Jumat & Sabtu **+15%** (Rp977.500), prioritas `0` (`01/01/2025 – 31/12/2027`)
  - Musim **Natal & Tahun Baru**: 20 Des 2026 – 3 Jan 2027, semua hari **+40%** (Rp1.190.000), prioritas `10`
  - Override **31 Des 2026**: **Rp1.700.000** (*Malam Tahun Baru*)

---

## Skenario Uji (Format Diketahui – Ketika – Maka)

### Skenario 1 — Jum–Min Deluxe 2 dewasa (LOLOS + Varian A)
- **Diketahui:** Tipe Deluxe King (BAR, Akhir Pekan +15% = Rp977.500), tamu Budi Santoso.
- **Ketika:** Membuat reservasi Check-in Jumat `15/01/2027`, Check-out Minggu `17/01/2027`, 2 dewasa, 0 anak.
- **Maka:** Reservasi tersimpan (`RSV-202612-0001`), menghasilkan 2 baris malam (`15/01` & `16/01`) masing-masing Rp977.500 + extra Rp0, total **Rp1.955.000**.
- **Hasil Aktual:** Sesuai (2 baris malam @Rp977.500, total Rp1.955.000). **LULUS.**

### Skenario 2 — Kam–Sen Deluxe 3 dewasa (LOLOS + Extra Dewasa)
- **Diketahui:** Tipe Deluxe King (kapasitas dasar 2, maks 4, extra dewasa Rp200.000/malam), tamu Lestari Pratama.
- **Ketika:** Membuat reservasi Check-in Kamis `14/01/2027`, Check-out Senin `18/01/2027`, 3 dewasa, 0 anak.
- **Maka:** Menghasilkan 4 baris malam: Kam Rp1.050.000, Jum Rp1.177.500, Sab Rp1.177.500, Min Rp1.050.000; total extra Rp800.000; total akhir **Rp4.455.000**.
- **Hasil Aktual:** Sesuai (`RSV-202612-0002`, 4 baris malam, total Rp4.455.000). **LULUS.**

### Skenario 3 — Prioritas Override vs Musim (LOLOS)
- **Diketahui:** BAR Deluxe King memiliki Override `31/12/2026` = Rp1.700.000, Musim Natal +40% (prioritas 10), dan Musim Akhir Pekan +15% (prioritas 0).
- **Ketika:** Membuat reservasi Check-in Kamis `31/12/2026`, Check-out Sabtu `02/01/2027`, 2 dewasa.
- **Maka:** Malam `31/12/2026` memakai Override **Rp1.700.000** (mengalahkan Natal); malam `01/01/2027` memakai Natal **Rp1.190.000** (prioritas 10 mengalahkan Akhir Pekan prioritas 0); total **Rp2.890.000**.
- **Hasil Aktual:** Sesuai (`[1700000, 1190000]`, total Rp2.890.000). **LULUS.**

### Skenario 4 — Check-out = Check-in (DITOLAK)
- **Diketahui:** Tipe Deluxe King.
- **Ketika:** Membuat reservasi dengan Check-in `14/01/2027` dan Check-out `14/01/2027`.
- **Maka:** Penyimpanan dibatalkan dengan `ValidationError`: *"Tanggal check-out harus setelah tanggal check-in (minimal 1 malam)."*
- **Hasil Aktual:** Ditolak sesuai pesan. **LULUS.**

### Skenario 5 — 5 dewasa di Deluxe King (DITOLAK)
- **Diketahui:** Tipe Deluxe King memiliki `max_occupancy = 4`.
- **Ketika:** Membuat reservasi dengan 5 dewasa.
- **Maka:** Ditolak dengan `ValidationError` berbahasa Indonesia karena total tamu (5) melebihi kapasitas maksimal (4).
- **Hasil Aktual:** Ditolak sesuai pesan. **LULUS.**

### Skenario 6 — Check-in dari status Pending (DITOLAK di Method)
- **Diketahui:** Reservasi berstatus `Pending` (sudah memiliki kamar fisik `301`).
- **Ketika:** Memanggil `action_check_in()` langsung lewat method / shell (melewati UI).
- **Maka:** Ditolak oleh `_assert_state` dengan `UserError` berbahasa Indonesia bahwa aksi Check-in hanya untuk status Confirmed.
- **Hasil Aktual:** Ditolak oleh `_assert_state`. **LULUS.**

### Skenario 7 — Check-in tanpa kamar fisik (DITOLAK)
- **Diketahui:** Reservasi sudah berstatus `Confirmed`, tetapi field `Kamar Fisik` masih kosong.
- **Ketika:** Menekan tombol **Check-in** (`action_check_in()`).
- **Maka:** Ditolak dengan `UserError`: *"Pilih kamar fisik terlebih dahulu sebelum check-in..."*
- **Hasil Aktual:** Ditolak sesuai pesan. **LULUS.**

### Skenario 8 — Kamar fisik beda tipe (DITOLAK)
- **Diketahui:** Kamar `201` milik tipe `Superior Double`, reservasi memakai tipe `Deluxe King`.
- **Ketika:** Memilih kamar `201` pada reservasi `Deluxe King` lalu simpan.
- **Maka:** Ditolak dengan `ValidationError`: *"Kamar 201 bukan kamar bertipe Deluxe King."*
- **Hasil Aktual:** Ditolak sesuai pesan. **LULUS.**

### Skenario 9 — Tarif musim diubah setelah reservasi dibuat (LOLOS + Regresi No-op Write)
- **Diketahui:** Reservasi Jum–Min Deluxe tersimpan dengan tarif @Rp977.500 (total Rp1.955.000).
- **Ketika:** Mengubah musim Akhir Pekan di master rate plan dari `+15%` menjadi `+50%` (serta melakukan `write` tanpa mengubah nilai field trigger, mis. `write({'adults': 2})`).
- **Maka:** Baris malam reservasi lama tetap @Rp977.500 (total tetap Rp1.955.000) dan tidak terhitung ulang.
- **Hasil Aktual:** Sesuai — tarif malam lama tetap Rp977.500 & total Rp1.955.000. **LULUS.**

### Skenario 10 — Varian A: 1 malam Sabtu–Minggu (DITOLAK)
- **Diketahui:** Aturan Varian A aktif (reservasi yang mencakup malam Sabtu wajib minimal 2 malam).
- **Ketika:** Membuat reservasi Check-in **Sabtu `16/01/2027`**, Check-out **Minggu `17/01/2027`** (1 malam, mencakup malam Sabtu).
- **Maka:** Ditolak dengan `ValidationError`: *"Reservasi yang mencakup malam Sabtu wajib menginap minimal 2 malam."*
- **Hasil Aktual:** Ditolak sesuai pesan. **LULUS.**

### Skenario 11 — Varian A: 2 malam Sabtu–Senin (LOLOS)
- **Diketahui:** Aturan Varian A aktif.
- **Ketika:** Membuat reservasi Check-in **Sabtu `16/01/2027`**, Check-out **Senin `18/01/2027`** (2 malam: Sabtu + Minggu).
- **Maka:** Reservasi lolos validasi dan tersimpan dengan 2 baris malam (Sabtu Rp977.500 + Minggu Rp850.000 = Rp1.827.500).
- **Hasil Aktual:** Lolos dan tersimpan dengan benar. **LULUS.**

### Skenario 12 — Varian A: 1 malam hari kerja Rabu–Kamis (LOLOS)
- **Diketahui:** Aturan Varian A aktif.
- **Ketika:** Membuat reservasi Check-in **Rabu `13/01/2027`**, Check-out **Kamis `14/01/2027`** (1 malam, bukan malam Sabtu).
- **Maka:** Reservasi lolos validasi dan tersimpan (1 baris malam Rp850.000).
- **Hasil Aktual:** Lolos dan tersimpan dengan benar. **LULUS.**

### Skenario 13 — Siklus Lengkap & Kamar Jadi Kotor saat Check-out (LOLOS)
- **Diketahui:** Reservasi `Pending` untuk Deluxe King dengan kamar `301` (`Tersedia`, `Bersih`).
- **Ketika:** Menjalankan urutan `Konfirmasi → Check-in → Check-out`.
- **Maka:** Saat Check-in kamar `301` berubah menjadi `Terisi`; saat Check-out kamar `301` kembali `Tersedia` dan status housekeeping menjadi `Kotor`, serta tanggal reservasi terkunci tidak bisa diubah lagi.
- **Hasil Aktual:** Sesuai di seluruh tahap. **LULUS.**

---

## Kesalahan Claude Code yang Ditemukan & Perbaikannya

Selama verifikasi kode dan pengujian di Odoo 18, ditemukan **3 kesalahan nyata** pada kode awal yang dihasilkan Claude Code (commit `83bc1c7`):

1. **Harga malam bisa terhitung ulang diam-diam saat `write()` dengan nilai sama (`addons/hotel/models/hotel_reservation.py`)**
   - **Kesalahan Claude:** Di rencananya Claude berjanji hanya menghitung ulang malam jika nilai field trigger benar-benar berubah, tetapi di implementasi `write()` Claude hanya mengecek `if NIGHT_TRIGGER_FIELDS & vals.keys():`. Jika terjadi `write({'adults': res.adults})` (nilai tetap sama) setelah tarif musim master diubah, `_generate_nights()` tetap terpanggil dan menimpa harga lama yang sudah disepakati!
   - **Perbaikan:** Menyimpan snapshot nilai lama field trigger sebelum `super().write(vals)`, lalu memanggil `_generate_nights()` hanya pada record yang nilainya benar-benar berubah, ditambah unit test regresi `test_noop_write_does_not_overwrite_stored_rates`.

2. **Constraint `hotel.rate.plan` lupa diimplementasikan (`addons/hotel/models/hotel_rate_plan.py`)**
   - **Kesalahan Claude:** Di rencana awal Claude mencantumkan constraint tarif dasar tidak boleh negatif dan maksimal 1 rate plan `is_default` per tipe kamar, tetapi saat menulis `hotel_rate_plan.py` kedua `@api.constrains` tersebut terlewat.
   - **Perbaikan:** Menambahkan `@api.constrains('base_rate')` (`_check_base_rate`) dan `@api.constrains('is_default', 'room_type_id')` (`_check_single_default`) beserta unit test-nya di `test_master_data.py`.

3. **Test grup keamanan gagal membaca `base.user_root` (`addons/hotel/tests/test_master_data.py`)**
   - **Kesalahan Claude:** Test `self.assertIn(self.env.ref('base.user_root'), manager.users)` gagal (`AssertionError: res.users(1,) not found in res.users(2,)`) karena `base.user_root` (`OdooBot`) berstatus `active=False` sehingga tersaring otomatis oleh Odoo saat membaca `manager.users`.
   - **Perbaikan:** Menggunakan `manager.with_context(active_test=False).users` pada test keamanan.
