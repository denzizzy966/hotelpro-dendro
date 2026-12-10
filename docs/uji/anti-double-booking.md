# Hasil Uji Anti Double Booking — Hotel Sulawesi Surabaya (LIK-02)

- **Modul:** `addons/hotel` (Odoo 18.0 Community)
- **Varian LIK-01 terkait:** **Varian A — Minimal 2 malam di akhir pekan** (mencakup malam Sabtu wajib minimal 2 malam)
- **Unit acuan:** `J.620100.033.02` Melaksanakan Pengujian Unit Program, `J.620100.021.02` Menerapkan Akses Basis Data

---

## 1. Aturan yang Diuji (Dikutip dari `docs/PRD.md`)

- **Aturan 11 (Anti Double Booking — Stok per tipe kamar per malam):** Jumlah reservasi yang memegang stok untuk satu tipe kamar pada setiap malam (`check_in` s/d sehari sebelum `check_out`) tidak boleh melebihi jumlah kamar fisik yang dapat dijual pada tipe tersebut. Jika penuh, penyimpanan wajib ditolak dengan `ValidationError` berbahasa Indonesia. Dua rentang malam beririsan jika dan hanya jika `baru.check_in < lama.check_out` dan `baru.check_out > lama.check_in` (kasus menempel pada tanggal check-out/check-in diperbolehkan).
- **Aturan 12 (Daftar status yang memegang stok vs tidak):**
  - Memegang stok: `confirmed`, `checked_in`, `checked_out`, serta `pending` dengan `hold_until` masih aktif (`hold_until > sekarang`).
  - Tidak memegang stok: `cancelled`, `no_show`, serta `pending` tanpa `hold_until` atau `hold_until` sudah kedaluwarsa.
- **Aturan 13 (Kamar fisik ganda & kamar tidak dijual):** Satu kamar fisik tidak boleh ditetapkan pada dua reservasi yang memegang stok pada malam yang beririsan. Kamar berstatus `maintenance` (Perbaikan) atau `blocked` (Diblokir) tidak dihitung dalam stok yang dapat dijual.
- **Aturan 14 (Kunci database & aksi ubah):** Pengecekan wajib di model server pada `create()` dan `write()` dengan mengunci `hotel_room_type` memakai `SELECT id FROM hotel_room_type WHERE id IN %s FOR UPDATE`. Perubahan tanggal, tipe kamar, kamar fisik, atau status menjadi memegang stok wajib memicu cek ulang tanpa bentrok dengan dirinya sendiri.
- **Aturan 10 (Varian A — Minimal 2 malam di akhir pekan):** Reservasi yang mencakup malam Sabtu wajib minimal 2 malam.

---

## 2. Data Uji (Kecil dan Sengaja)

- **Tipe `Deluxe Uji (DLX-UJI)`:** 1 kamar fisik (`U101`, status `Tersedia`), kapasitas 2–4, rate plan BAR Rp850.000.
- **Tipe `Superior Uji (SUP-UJI)`:** 2 kamar fisik (`U201` status `Tersedia`, `U202` status `Perbaikan` → stok efektif = 1), kapasitas 2–3, rate plan BAR Rp600.000.
- **Tipe `Suite Uji (STE-UJI)`:** 2 kamar fisik (`U301` dan `U302`, keduanya `Tersedia` → stok = 2, untuk menguji bentrok kamar fisik yang sama), kapasitas 2–4, rate plan BAR Rp1.450.000.
- **Tamu dummy:** `Tamu Uji Anti-Overbooking`.
- **Rentang tanggal jauh di masa depan:** Desember 2030 (`10–12 Des 2030` = Selasa–Kamis, tidak menyentuh malam Sabtu untuk partisi standar; serta akhir pekan `13–17 Des 2030` dengan malam Sabtu `14 Des 2030` untuk skenario interaksi Varian A).

---

## 3. Daftar Skenario Uji (Diketahui – Ketika – Maka)

### A. Partisi Tanggal (dibanding reservasi Confirmed `10–12 Des 2030` pada `Deluxe Uji` 1 kamar)

1. **Partisi 1 — Sepenuhnya sebelum (`7–9 Des 2030`):**
   - **Diketahui:** `Deluxe Uji` punya 1 kamar dan ada reservasi Confirmed `10–12 Des 2030`.
   - **Ketika:** Resepsionis membuat dan mengonfirmasi reservasi `Deluxe Uji` tanggal `7–9 Des 2030`.
   - **Maka:** Reservasi tersimpan dengan status `Confirmed` (total 2 reservasi Confirmed).

2. **Partisi 2 — Menempel di depan / kasus batas (`8–10 Des 2030`):**
   - **Diketahui:** `Deluxe Uji` punya 1 kamar dan ada reservasi Confirmed `10–12 Des 2030`.
   - **Ketika:** Resepsionis membuat dan mengonfirmasi reservasi `Deluxe Uji` tanggal `8–10 Des 2030` (check-out 10 pagi sebelum tamu berikutnya check-in 10 siang).
   - **Maka:** Reservasi tersimpan dengan status `Confirmed`.

3. **Partisi 3 — Beririsan sebagian di depan (`9–11 Des 2030`):**
   - **Diketahui:** `Deluxe Uji` punya 1 kamar dan ada reservasi Confirmed `10–12 Des 2030`.
   - **Ketika:** Resepsionis membuat dan mengonfirmasi reservasi `Deluxe Uji` tanggal `9–11 Des 2030` (malam 10 Des bentrok).
   - **Maka:** Ditolak dengan `ValidationError` berisi pesan bahwa tipe kamar penuh pada tanggal 10 Des 2030.

4. **Partisi 4 — Sama persis (`10–12 Des 2030`):**
   - **Diketahui:** `Deluxe Uji` punya 1 kamar dan ada reservasi Confirmed `10–12 Des 2030`.
   - **Ketika:** Resepsionis membuat dan mengonfirmasi reservasi `Deluxe Uji` tanggal `10–12 Des 2030`.
   - **Maka:** Ditolak dengan `ValidationError` dan jumlah reservasi Confirmed tetap 1.

5. **Partisi 5 — Di dalam (`10–11 Des 2030`):**
   - **Diketahui:** `Deluxe Uji` punya 1 kamar dan ada reservasi Confirmed `10–12 Des 2030`.
   - **Ketika:** Resepsionis membuat dan mengonfirmasi reservasi `Deluxe Uji` tanggal `10–11 Des 2030`.
   - **Maka:** Ditolak dengan `ValidationError`.

6. **Partisi 6 — Beririsan sebagian di belakang (`11–13 Des 2030`):**
   - **Diketahui:** `Deluxe Uji` punya 1 kamar dan ada reservasi Confirmed `10–12 Des 2030`.
   - **Ketika:** Resepsionis membuat dan mengonfirmasi reservasi `Deluxe Uji` tanggal `11–13 Des 2030` (malam 11 Des bentrok).
   - **Maka:** Ditolak dengan `ValidationError`.

7. **Partisi 7 — Menempel di belakang / kasus batas (`12–14 Des 2030`):**
   - **Diketahui:** `Deluxe Uji` punya 1 kamar dan ada reservasi Confirmed `10–12 Des 2030`.
   - **Ketika:** Resepsionis membuat dan mengonfirmasi reservasi `Deluxe Uji` tanggal `12–14 Des 2030` (check-in 12 siang setelah tamu sebelumnya check-out 12 pagi).
   - **Maka:** Reservasi tersimpan dengan status `Confirmed`.

8. **Partisi 8 — Sepenuhnya sesudah (`13–15 Des 2030`):**
   - **Diketahui:** `Deluxe Uji` punya 1 kamar dan ada reservasi Confirmed `10–12 Des 2030`.
   - **Ketika:** Resepsionis membuat dan mengonfirmasi reservasi `Deluxe Uji` tanggal `13–15 Des 2030`.
   - **Maka:** Reservasi tersimpan dengan status `Confirmed`.

### B. Status yang Tidak Memegang Stok & Hold Pending

9. **Reservasi lama Dibatalkan:**
   - **Diketahui:** `Deluxe Uji` punya 1 kamar; ada reservasi `10–12 Des 2030` yang sudah **Dibatalkan** (`cancelled`).
   - **Ketika:** Resepsionis membuat dan mengonfirmasi reservasi baru `10–12 Des 2030`.
   - **Maka:** Reservasi baru tersimpan dengan status `Confirmed` karena reservasi dibatalkan tidak memegang stok.

10. **Reservasi lama No-show:**
    - **Diketahui:** `Deluxe Uji` punya 1 kamar; ada reservasi `10–12 Des 2030` berstatus **No-show** (`no_show`).
    - **Ketika:** Resepsionis membuat dan mengonfirmasi reservasi baru `10–12 Des 2030`.
    - **Maka:** Reservasi baru tersimpan dengan status `Confirmed` karena No-show tidak memegang stok.

11. **Pending dengan hold kedaluwarsa vs hold aktif:**
    - **Diketahui:** `Deluxe Uji` punya 1 kamar.
    - **Ketika:** (a) Ada reservasi `Pending` `10–12 Des 2030` dengan `hold_until` di masa lalu (kedaluwarsa), lalu tamu lain mengonfirmasi `10–12 Des 2030`; (b) Ada reservasi `Pending` `10–12 Des 2030` dengan `hold_until` masih aktif di masa depan, lalu tamu lain mengonfirmasi `10–12 Des 2030`.
    - **Maka:** Pada kasus (a) lolos; pada kasus (b) ditolak dengan `ValidationError` karena stok masih ditahan oleh hold aktif.

### C. Kamar Tidak Dijual & Kamar Fisik Ganda

12. **Kamar Perbaikan/Diblokir tidak dihitung sebagai stok:**
    - **Diketahui:** `Superior Uji` punya 2 kamar fisik (`U201` Tersedia, `U202` Perbaikan → stok efektif = 1) dan sudah ada 1 reservasi Confirmed `10–12 Des 2030`.
    - **Ketika:** Resepsionis membuat dan mengonfirmasi reservasi kedua `Superior Uji` pada `10–12 Des 2030`.
    - **Maka:** Ditolak dengan `ValidationError` karena kamar `U202` yang sedang Perbaikan tidak dihitung sebagai stok (demikian juga jika statusnya `Diblokir`).

13. **Kamar fisik yang sama untuk dua reservasi beririsan:**
    - **Diketahui:** `Suite Uji` punya 2 kamar fisik (`U301`, `U302`) sehingga stok tipe cukup untuk 2 tamu; reservasi pertama Confirmed `10–12 Des 2030` ditetapkan ke kamar fisik `U301`.
    - **Ketika:** Reservasi kedua Confirmed `11–13 Des 2030` juga memilih kamar fisik `U301`.
    - **Maka:** Ditolak dengan `ValidationError` karena kamar fisik `U301` sudah dipakai reservasi lain pada malam yang beririsan (sedangkan memilih `U302` lolos).

### D. Aksi Ubah Reservasi (`write`)

14. **Perpanjang tanggal menyebabkan bentrok (dan ubah non-bentrok tetap lolos):**
    - **Diketahui:** `Deluxe Uji` punya 1 kamar; reservasi A Confirmed `10–12 Des 2030` dan reservasi B Confirmed `12–14 Des 2030`.
    - **Ketika:** Resepsionis memperpanjang reservasi A menjadi `10–13 Des 2030` (malam 12 Des bentrok dengan B).
    - **Maka:** Ditolak dengan `ValidationError`; sebaliknya memendekkan reservasi A menjadi `10–11 Des 2030` tetap lolos (tidak bentrok dengan dirinya sendiri).

15. **Ganti tipe kamar ke tipe yang sudah penuh:**
    - **Diketahui:** `Deluxe Uji` (1 kamar) sudah penuh oleh reservasi Confirmed `10–12 Des 2030`; reservasi lain Confirmed `10–12 Des 2030` berada di `Superior Uji`.
    - **Ketika:** Resepsionis mengganti tipe kamar reservasi `Superior Uji` tersebut menjadi `Deluxe Uji`.
    - **Maka:** Ditolak dengan `ValidationError` karena `Deluxe Uji` penuh pada `10–12 Des 2030`.

### E. Kaitan dengan Varian LIK-01 (Varian A — Minimal 2 Malam di Akhir Pekan)

16. **Interaksi Varian A + Anti Double Booking pada akhir pekan (`Sabtu 14 Des 2030`):**
    - **Diketahui:** `Deluxe Uji` punya 1 kamar; ada reservasi Confirmed Minggu–Selasa (`15–17 Des 2030`).
    - **Ketika:**
      - (a) Tamu memesan Sabtu `14 Des` – Minggu `15 Des 2030` (1 malam, menempel di depan).
      - (b) Tamu memesan Sabtu `14 Des` – Senin `16 Des 2030` (2 malam agar lolos Varian A, tetapi malam Minggu 15 Des beririsan dengan `15–17 Des`).
      - (c) Tamu memesan Jumat `13 Des` – Minggu `15 Des 2030` (2 malam, mencakup malam Sabtu dan menempel di depan `15–17 Des`).
    - **Maka:** (a) ditolak oleh aturan **Varian A**; (b) ditolak oleh aturan **Anti Double Booking**; (c) **lolos** keduanya dengan status `Confirmed`.

---

## 4. Hasil Pengujian

- **Tanggal dijalankan:** 10 Desember 2026
- **Database uji terpisah:** `hotel_test` (tanpa data demo)
- **Perintah yang dijalankan:**

```bash
docker compose run --rm odoo odoo --db_host=db -r odoo -w odoo \
  -d hotel_test --test-tags /hotel --stop-after-init --without-demo=all --log-level=test
```

### Ringkasan per Skenario (`addons/hotel/tests/test_overbooking.py`)

| No | Nama Unit Test | Cakupan Skenario | Hasil |
| :---: | :--- | :--- | :---: |
| 1 | `test_01_before` | Partisi 1: sepenuhnya sebelum (`7–9 Des`) | ✅ LULUS |
| 2 | `test_02_touching_before` | Partisi 2: menempel di depan (`8–10 Des`) | ✅ LULUS |
| 3 | `test_03_overlap_front` | Partisi 3: irisan di depan (`9–11 Des`) | ✅ LULUS |
| 4 | `test_04_exact_same` | Partisi 4: sama persis (`10–12 Des`) | ✅ LULUS |
| 5 | `test_05_inside` | Partisi 5: di dalam (`10–11 Des`) | ✅ LULUS |
| 6 | `test_06_overlap_back` | Partisi 6: irisan di belakang (`11–13 Des`) | ✅ LULUS |
| 7 | `test_07_touching_after` | Partisi 7: menempel di belakang (`12–14 Des`) | ✅ LULUS |
| 8 | `test_08_after` | Partisi 8: sepenuhnya sesudah (`13–15 Des`) | ✅ LULUS |
| 9 | `test_09_cancelled_holds_nothing` | Status `Dibatalkan` tidak memegang stok | ✅ LULUS |
| 10 | `test_10_no_show_holds_nothing` | Status `No-show` tidak memegang stok | ✅ LULUS |
| 11 | `test_11_expired_and_active_hold` | `Pending` hold kedaluwarsa (boleh) vs aktif (ditolak) | ✅ LULUS |
| 12 | `test_12_unsellable_room_not_counted` | Kamar `Perbaikan` & `Diblokir` tidak dihitung stok | ✅ LULUS |
| 13 | `test_13_same_physical_room` | Kamar fisik `U301` tidak boleh dipakai ganda beririsan | ✅ LULUS |
| 14 | `test_14_extend_and_shorten` | Aksi ubah: perpanjang bentrok (ditolak) & pendekkan (lolos) | ✅ LULUS |
| 15 | `test_15_change_to_full_room_type` | Aksi ubah: ganti tipe kamar ke tipe penuh (ditolak) | ✅ LULUS |
| 16 | `test_16_weekend_with_variant_a` | Interaksi Varian A (malam Sabtu ≥ 2 malam) + Anti Double Booking | ✅ LULUS |
| 17 | `test_touching_stays_in_same_physical_room` | Batas menempel belakang di kamar fisik sama (`10–12`, `12–14`) | ✅ LULUS |
| 18 | `test_touching_before_in_same_physical_room` | Batas menempel depan di kamar fisik sama (`10–12`, `8–10`) | ✅ LULUS |
| 19 | `test_room_type_row_locked_for_update` | Verifikasi SQL `SELECT ... FROM hotel_room_type ... FOR UPDATE` dipanggil | ✅ LULUS |

### Potongan Log Odoo Test (`hotel_test`)

```text
2026-12-10 13:24:01,500 1 INFO hotel_test odoo.service.server: 66 post-tests in 1.68s, 3022 queries
2026-12-10 13:24:01,500 1 INFO hotel_test odoo.tests.stats: hotel: 74 tests 1.65s 3022 queries
2026-12-10 13:24:01,500 1 INFO hotel_test odoo.tests.result: 0 failed, 0 error(s) of 66 tests when loading database 'hotel_test'
```

*(Total seluruh suite `addons/hotel/tests/`: **66 post-tests** / 74 subtest — terdiri dari 7 test master data, 12 test kalkulasi tarif, 28 test aturan reservasi & Varian A, dan 19 test anti double booking — seluruhnya **LULUS, 0 failed, 0 errors**.)*

---

## 5. Eksperimen Menguji Test (`<` diubah sementara menjadi `<=`)

Dilakukan setelah commit `0100c69` (`Anti overbooking + unit test`) untuk membuktikan unit test benar-benar mendeteksi kesalahan batas tanggal.

### Eksperimen 1 — Mutasi sisi depan: `('check_in', '<', self.check_out)` → `('check_in', '<=', self.check_out)` (baris 164 `hotel_reservation.py`)
1. **Percobaan awal (18 test):** Menjalankan `TestOverbooking` menghasilkan **`0 failed, 0 error(s) of 18 tests`**.
   - **Analisis mengapa tidak ada yang gagal:** Loop per malam di `_check_room_type_stock` (`o.check_in <= night < o.check_out`) ikut menyaring ulang tanggal sehingga `test_02_touching_before` tetap lolos, **sedangkan untuk `_check_physical_room`, test buatan Claude (`test_touching_stays_in_same_physical_room`) hanya menguji menempel di belakang (`10–12` lalu `12–14`) dan lupa menguji menempel di depan (`10–12` lalu `8–10`)!**
2. **Tindakan sesuai langkah 5 LIK-02:** Menambahkan test batas `test_touching_before_in_same_physical_room` (`10–12` lalu `8–10` di kamar fisik `U301`), lalu menjalankan ulang mutasi yang sama.
3. **Hasil setelah penambahan test (19 test):** **`0 failed, 1 error(s) of 19 tests`** — gagal tepat di test baru:
   ```text
   ERROR: TestOverbooking.test_touching_before_in_same_physical_room
   odoo.exceptions.ValidationError: Kamar U301 sudah dipakai reservasi RSV-202612-0001 pada malam yang beririsan.
   ```

### Eksperimen 2 — Mutasi sisi belakang: `('check_out', '>', self.check_in)` → `('check_out', '>=', self.check_in)` & `night < o.check_out` → `night <= o.check_out`
- **Hasil (19 test):** **`0 failed, 3 error(s) of 19 tests`**, gagal pada:
  1. `TestOverbooking.test_07_touching_after` → `ValidationError: Tipe kamar Deluxe Uji penuh pada tanggal 12 Des 2030.`
  2. `TestOverbooking.test_14_extend_and_shorten` → `ValidationError: Tipe kamar Deluxe Uji penuh pada tanggal 12 Des 2030.`
  3. `TestOverbooking.test_touching_stays_in_same_physical_room` → `ValidationError: Kamar U301 sudah dipakai reservasi RSV-202612-0001 pada malam yang beririsan.`

### Pemulihan
- Kode dikembalikan dengan `git checkout -- addons/hotel/models/hotel_reservation.py`.
- Pengujian ulang di `hotel_test` menghasilkan **`0 failed, 0 error(s) of 66 tests`**.

---

## 6. Temuan

1. **Celah cakupan unit test batas depan pada kamar fisik (ditemukan lewat Eksperimen Mutasi #1):**
   - **Kesalahan:** Pada commit awal `0100c69`, `test_overbooking.py` hanya menguji reservasi menempel di belakang (`10–12` lalu `12–14`) untuk kamar fisik yang sama, sehingga mutasi `('check_in', '<', self.check_out)` → `<=` lolos 100% tanpa satupun test gagal.
   - **Penyebab:** `_check_room_type_stock` punya pemeriksaan per malam ketat (`o.check_in <= night < o.check_out`) yang menutupi bug domain di test tipe kamar, sementara `_check_physical_room` bergantung penuh pada domain `_get_overlapping_domain()` dan belum punya test menempel di depan.
   - **Perbaikan:** Menambahkan `test_touching_before_in_same_physical_room` di `addons/hotel/tests/test_overbooking.py` sehingga kedua sisi batas (`8–10` dan `12–14`) pada tipe kamar maupun kamar fisik sama-sama teruji dan langsung gagal bila operator `<` / `>` diubah menjadi `<=` / `>=`.

2. **Penguncian database untuk mencegah race condition (`_lock_for_booking()`):**
   - Pengecekan stok berada di model server (`hotel.reservation._check_availability()` yang dipanggil di `create()` dan `write()`, bukan di `onchange` atau view).
   - Sebelum menghitung stok, `hotel.room.type._lock_for_booking()` memanggil `self.env.flush_all()` lalu `SELECT id FROM hotel_room_type WHERE id IN %s FOR UPDATE` dengan ID terurut (`sorted(self.ids)`) agar transaksi serentak mengantre tanpa deadlock.
   - Dipastikan lewat `test_room_type_row_locked_for_update` bahwa query `FOR UPDATE` benar-benar dieksekusi sebelum penghitungan stok. *(Catatan arsitektur: bila di masa depan transaksi berjalan pada isolasi `REPEATABLE READ`, dapat ditambahkan `UPDATE hotel_room_type SET write_date = write_date WHERE id IN %s` agar PostgreSQL memicu serialization retry otomatis.)*

3. **Risiko jika pengecekan bentrok ditaruh di form (`onchange` / view):**
   - Validasi di form hanya berjalan pada antarmuka web Odoo saat pengguna mengubah field secara interaktif. Data yang masuk melalui REST API (app Flutter/OTA), impor CSV, skrip, atau cron akan langsung melewati pengecekan tersebut. Selain itu, form/browser tidak bisa mengunci baris database PostgreSQL (`SELECT ... FOR UPDATE`), sehingga dua resepsionis atau tamu online yang menekan Simpan bersamaan untuk kamar terakhir akan sama-sama melihat sisa 1 dan menyebabkan double booking.
