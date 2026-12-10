# PRD — Sistem HotelPro (Hotel Sulawesi Surabaya)

Dokumen Spesifikasi Produk (Product Requirements Document) untuk sistem manajemen hotel di atas **Odoo 18 Community** — **Hotel Sulawesi Surabaya** (studi kasus latihan JagoFlutter Academy Batch 5).

**Varian LIK-01 yang dipilih:** **Varian A — Minimal 2 malam di akhir pekan** (reservasi yang mencakup malam Sabtu wajib minimal 2 malam).

---

## 1. Latar Belakang

**Hotel Sulawesi Surabaya** adalah hotel bintang 3 bergaya bisnis & staycation di pusat kota Surabaya (kawasan Kertajaya / Gubeng) dengan **24 kamar fisik** yang terbagi dalam **3 tipe kamar** (Standard Twin, Superior Double, dan Deluxe King). Tamu terdiri dari pelancong bisnis di hari kerja dan keluarga/tamu staycation di akhir pekan.

Masalah yang ingin diselesaikan:
- Pencatatan reservasi, penentuan tarif musiman/akhir pekan, dan status kamar masih dilakukan terpisah di spreadsheet, rawan salah hitung jumlah malam (sering kelebihan 1 malam karena menghitung tanggal check-out) dan salah menerapkan tarif akhir pekan.
- Perubahan tarif musim secara mendadak sering mengubah perhitungan reservasi lama secara tidak sengaja.
- Belum ada validasi otomatis untuk aturan bisnis hotel (kapasitas kamar, perpindahan status yang sah, dan kebijakan minimal menginap 2 malam untuk akhir pekan).
- Data reservasi belum terintegrasi dalam satu basis data ERP Odoo untuk tahap akuntansi/folio berikutnya.

---

## 2. Pengguna dan Perannya

| Peran | Tanggung Jawab & Hak Akses |
| :--- | :--- |
| **Resepsionis (Front Desk)** | Membuat dan mengelola reservasi, memilih tipe kamar & rate plan, menetapkan kamar fisik, melakukan aksi Konfirmasi, Check-in, Check-out, Batal, dan No-show. |
| **Housekeeping** | Melihat daftar kamar fisik beserta status kamar dan status housekeeping (`Bersih`, `Kotor`, `Sedang Dibersihkan`, `Inspeksi`, `Rusak`), memperbarui status kebersihan kamar setelah tamu check-out. |
| **Manajer Hotel** | Mengelola master tipe kamar, kamar fisik, rate plan, tarif musiman, dan override per tanggal; memantau seluruh reservasi dan laporan. |
| **Akuntansi** | (Tahap Pertemuan 4+) Memantau folio, invoice, jurnal akuntansi, service charge, dan PBJT. |

---

## 3. Alur Bisnis Utama

1. Tamu memesan kamar dengan menyebutkan tanggal check-in, tanggal check-out, tipe kamar, jumlah dewasa, dan jumlah anak.
2. Resepsionis membuat reservasi baru (nomor otomatis dari sequence, status awal `Pending`, rate plan default terisi otomatis).
3. Sistem menghitung baris malam (`hotel.reservation.night`) dari tanggal check-in sampai sehari sebelum check-out, dengan tarif sesuai urutan prioritas (`override > musim prioritas tertinggi > tarif dasar rate plan`) serta biaya tamu tambahan jika melebihi kapasitas dasar.
4. Resepsionis melakukan **Konfirmasi** (`Pending → Confirmed`).
5. Saat tamu datang, resepsionis menetapkan kamar fisik yang sesuai tipe kamar lalu melakukan **Check-in** (`Confirmed → Check-in`). Status kamar fisik berubah menjadi `Terisi`.
6. Saat tamu pulang, resepsionis melakukan **Check-out** (`Check-in → Check-out`). Status kamar fisik menjadi `Tersedia` dan status housekeeping menjadi `Kotor`.
7. Sebelum check-in, reservasi berstatus `Pending` atau `Confirmed` dapat diubah menjadi **Dibatalkan** atau **No-show**.

---

## 4. Data yang Dikelola

1. **`hotel.room.type` (Tipe Kamar)**
   - `name` (Nama tipe kamar, mis. Standard Twin, Superior Double, Deluxe King)
   - `code` (Kode singkat, mis. STD, SUP, DLX)
   - `base_occupancy` (Kapasitas dasar, sudah termasuk tarif kamar)
   - `max_occupancy` (Kapasitas maksimal kamar)
   - `currency_id` (Mata uang, default IDR)
   - `base_rate` (Monetary — tarif dasar per malam)
   - `extra_adult_charge` (Monetary — biaya tambahan per dewasa di atas kapasitas dasar per malam)
   - `extra_child_charge` (Monetary — biaya tambahan per anak di atas kapasitas dasar per malam)
   - `room_ids` (One2many ke `hotel.room`)
   - `rate_plan_ids` (One2many ke `hotel.rate.plan`)

2. **`hotel.room` (Kamar Fisik)**
   - `name` (Nomor kamar, mis. 101, 201, 301)
   - `floor` (Lantai, mis. Lantai 1, Lantai 2, Lantai 3)
   - `room_type_id` (Many2one ke `hotel.room.type`, wajib)
   - `status` (Selection: `available` Tersedia, `occupied` Terisi, `maintenance` Perbaikan, `blocked` Diblokir)
   - `housekeeping_status` (Selection: `clean` Bersih, `dirty` Kotor, `cleaning` Sedang Dibersihkan, `inspecting` Inspeksi, `out_of_order` Rusak)

3. **`hotel.rate.plan` (Rate Plan)**
   - `name` (Nama paket, mis. Best Available Rate, Termasuk Sarapan)
   - `code` (Kode singkat, mis. BAR, BBF)
   - `room_type_id` (Many2one ke `hotel.room.type`, wajib)
   - `meal_plan` (Selection: `room_only` Room Only, `breakfast` Termasuk Sarapan, `half_board` Half Board, `full_board` Full Board)
   - `currency_id` (Mata uang)
   - `base_rate` (Monetary — tarif dasar paket per malam)
   - `is_default` (Boolean — penanda rate plan default per tipe kamar)
   - `season_ids` (One2many ke `hotel.rate.season`)
   - `override_ids` (One2many ke `hotel.rate.override`)

4. **`hotel.rate.season` (Tarif Musiman)**
   - `name` (Nama musim, mis. Akhir Pekan, Natal & Tahun Baru)
   - `rate_plan_id` (Many2one ke `hotel.rate.plan`, wajib)
   - `date_start`, `date_end` (Date — rentang berlaku inklusif)
   - `mon`, `tue`, `wed`, `thu`, `fri`, `sat`, `sun` (Boolean — hari dalam minggu yang berlaku)
   - `adjustment_type` (Selection: `percentage` Persentase dari Dasar, `fixed` Tarif Tetap)
   - `value` (Float untuk persentase / nilai penyesuaian; atau field Monetary `fixed_rate` untuk tarif tetap)
   - `priority` (Integer — semakin besar semakin tinggi prioritasnya)
   - `active` (Boolean)

5. **`hotel.rate.override` (Override Tarif per Tanggal)**
   - `rate_plan_id` (Many2one ke `hotel.rate.plan`, wajib)
   - `date` (Date — tanggal khusus, unik per rate plan)
   - `currency_id` (Mata uang)
   - `rate` (Monetary — tarif tetap pada tanggal tersebut)
   - `note` (Char — keterangan, mis. Malam Tahun Baru)

6. **`hotel.reservation` (Reservasi)**
   - `name` (Char — nomor reservasi otomatis dari sequence, mis. `RSV-202612-0001`)
   - `partner_id` (Many2one ke `res.partner` — tamu, wajib)
   - `room_type_id` (Many2one ke `hotel.room.type`, wajib)
   - `rate_plan_id` (Many2one ke `hotel.rate.plan`, wajib, otomatis terisi rate plan default saat tipe kamar dipilih)
   - `room_id` (Many2one ke `hotel.room`, opsional saat booking, wajib saat Check-in)
   - `check_in` (Date, wajib)
   - `check_out` (Date, wajib)
   - `nights` (Integer — dihitung `check_out - check_in`)
   - `adults` (Integer, default 1)
   - `children` (Integer, default 0)
   - `state` (Selection: `pending` Pending, `confirmed` Confirmed, `checked_in` Check-in, `checked_out` Check-out, `cancelled` Dibatalkan, `no_show` No-show)
   - `hold_until` (Datetime, opsional — batas waktu hold sementara untuk status `Pending`)
   - `currency_id` (Mata uang)
   - `night_ids` (One2many ke `hotel.reservation.night`)
   - `total_room_rate` (Monetary — jumlah tarif kamar seluruh malam)
   - `total_extra_charge` (Monetary — jumlah biaya tamu tambahan seluruh malam)
   - `total_amount` (Monetary — total keseluruhan)

7. **`hotel.reservation.night` (Baris Malam Reservasi)**
   - `reservation_id` (Many2one ke `hotel.reservation`, wajib, cascade)
   - `date` (Date — tanggal malam menginap)
   - `currency_id` (Mata uang)
   - `room_rate` (Monetary — tarif kamar pada malam itu)
   - `extra_charge` (Monetary — biaya tamu tambahan pada malam itu)
   - `subtotal` (Monetary — `room_rate + extra_charge`)
   - `is_billed` (Boolean, default False — penanda malam sudah ditagihkan)

---

## 5. Spesifikasi Fitur: Reservasi Kamar (Pertemuan 2 + Varian A)

### Tujuan
Resepsionis Hotel Sulawesi Surabaya dapat mencatat pemesanan kamar berdasarkan tipe kamar dan rate plan, melihat rincian tarif per malam (termasuk tarif musiman, override tanggal khusus, dan biaya tamu tambahan), mengelola siklus status reservasi secara aman, serta menegakkan kebijakan **Varian A: minimal menginap 2 malam untuk akhir pekan (mencakup malam Sabtu)**.

### Data
Lihat bagian 4 di atas (`hotel.room.type`, `hotel.room`, `hotel.rate.plan`, `hotel.rate.season`, `hotel.rate.override`, `hotel.reservation`, `hotel.reservation.night`). Semua field nilai uang menggunakan `fields.Monetary` dengan `currency_id`, bukan `Float`.

### Aturan Bisnis (Bernomor)

1. **Validasi tanggal & jumlah malam:** Tanggal `check_out` wajib setelah `check_in` (`check_out > check_in`, minimal 1 malam). Daftar malam mencakup setiap tanggal mulai `check_in` sampai sehari sebelum `check_out` (`check_out` tidak dihitung sebagai malam).
2. **Urutan penentuan tarif satu malam:** Untuk setiap malam pada tanggal `d`, tarif kamar dicari dengan urutan prioritas:
   - (a) Jika ada `hotel.rate.override` untuk `rate_plan` pada tanggal `d` → gunakan tarif override.
   - (b) Jika tidak ada override, cari `hotel.rate.season` yang aktif, berlaku pada tanggal `d` (`date_start <= d <= date_end`), dan cocok hari dalam minggunya → gunakan musim dengan `priority` tertinggi (jika `percentage`, `base_rate * (1 + value / 100)`; jika `fixed`, pakai tarif tetap musim).
   - (c) Jika tidak ada keduanya → gunakan `base_rate` milik `rate_plan`.
3. **Biaya tamu tambahan (extra person charge):** Jika total tamu (`adults + children`) melebihi `base_occupancy` tipe kamar, tamu tambahan dihitung dengan mendahulukan dewasa masuk kuota kapasitas dasar:
   - `extra_adults = max(0, adults - base_occupancy)`
   - `sisa_kuota_dasar = max(0, base_occupancy - adults)`
   - `extra_children = max(0, children - sisa_kuota_dasar)`
   - `extra_charge` per malam = `(extra_adults * extra_adult_charge) + (extra_children * extra_child_charge)`.
4. **Kapasitas tamu:** Jumlah dewasa minimal 1 (`adults >= 1`), jumlah anak tidak boleh negatif (`children >= 0`), dan total tamu (`adults + children`) tidak boleh melebihi `max_occupancy` tipe kamar.
5. **Kesesuaian kamar fisik dan rate plan:**
   - Jika `room_id` diisi, kamar fisik harus milik `room_type_id` reservasi tersebut, dan kamar berstatus `maintenance` (Perbaikan) atau `blocked` (Diblokir) tidak boleh dipakai.
   - `rate_plan_id` wajib milik `room_type_id` reservasi tersebut.
6. **Stabilitas tarif malam tersimpan:** Baris malam (`hotel.reservation.night`) dibuat saat reservasi dibuat dan hanya dihitung ulang jika `check_in`, `check_out`, `room_type_id`, `rate_plan_id`, `adults`, atau `children` pada reservasi diubah. Perubahan tarif musim/override di master `hotel.rate.plan` di kemudian hari **tidak boleh mengubah** baris malam pada reservasi yang sudah ada.
7. **Perlindungan malam yang sudah ditagihkan:** Baris malam dengan `is_billed = True` tidak boleh dihapus (`unlink` harus raise `UserError`).
8. **Siklus status reservasi (dicek di method `_assert_state`, bukan hanya di view):**
   - `action_confirm`: hanya dari `pending` → `confirmed`.
   - `action_check_in`: hanya dari `confirmed` → `checked_in`, **wajib** sudah memilih kamar fisik (`room_id`), dan mengubah `room_id.status = 'occupied'`.
   - `action_check_out`: hanya dari `checked_in` → `checked_out`, mengubah `room_id.status = 'available'` dan `room_id.housekeeping_status = 'dirty'`.
   - `action_cancel`: hanya dari `pending` atau `confirmed` → `cancelled`.
   - `action_no_show`: hanya dari `pending` atau `confirmed` → `no_show`.
   - Semua perpindahan di luar daftar di atas wajib ditolak dengan `UserError` berbahasa Indonesia.
9. **Larangan ubah tanggal setelah Check-out:** Reservasi yang sudah berstatus `checked_out` tidak boleh diubah tanggal check-in/check-out, tipe kamar, atau rate plan-nya.
10. **Aturan Varian A — Minimal 2 malam di akhir pekan:** Jika rentang malam menginap (`check_in` s/d sehari sebelum `check_out`) mencakup **malam Sabtu** (`date.weekday() == 5`), maka total lama menginap wajib **minimal 2 malam** (`nights >= 2`). Jika hanya 1 malam dan malam tersebut adalah hari Sabtu (misalnya check-in Sabtu, check-out Minggu), penyimpanan wajib ditolak oleh constraint model (`ValidationError`) dengan pesan berbahasa Indonesia yang jelas.
11. **Anti Double Booking — Stok per tipe kamar per malam:** Jumlah reservasi yang memegang stok untuk satu tipe kamar pada setiap malam (`check_in` s/d sehari sebelum `check_out`) tidak boleh melebihi jumlah kamar fisik yang dapat dijual pada tipe tersebut. Jika penuh, penyimpanan wajib ditolak dengan `ValidationError` berbahasa Indonesia (mis. *"Tipe kamar Deluxe King penuh pada tanggal ..."*). Dua rentang malam beririsan jika dan hanya jika `baru.check_in < lama.check_out` dan `baru.check_out > lama.check_in` (kasus menempel pada tanggal check-out/check-in diperbolehkan).
12. **Daftar status yang memegang stok vs tidak memegang stok:**
    - **Memegang stok:** `confirmed`, `checked_in`, `checked_out`, serta `pending` yang memiliki `hold_until` masih aktif (`hold_until > sekarang`).
    - **Tidak memegang stok:** `cancelled`, `no_show`, serta `pending` tanpa `hold_until` atau `hold_until` yang sudah kedaluwarsa (`hold_until <= sekarang`).
13. **Kamar fisik tidak boleh dipakai ganda & kamar tidak dijual tidak dihitung sebagai stok:**
    - Satu kamar fisik (`room_id`) tidak boleh ditetapkan pada dua reservasi yang sama-sama memegang stok pada malam yang beririsan.
    - Kamar fisik berstatus `maintenance` (Perbaikan) atau `blocked` (Diblokir) tidak dihitung dalam kapasitas stok yang dapat dijual.
14. **Pengecekan di server dengan kunci database (cegah race condition) & saat aksi ubah:**
    - Pengecekan ketersediaan wajib dijalankan di model server pada `create()` dan `write()` (bukan hanya di onchange/view), dengan mengunci baris `hotel_room_type` di PostgreSQL menggunakan `SELECT id FROM hotel_room_type WHERE id IN %s FOR UPDATE` sebelum menghitung stok.
    - Aksi ubah reservasi (perpanjang tanggal, ganti tipe kamar, tetapkan kamar fisik, atau perubahan status menjadi memegang stok) wajib memicu pengecekan ulang tanpa bentrok dengan reservasi itu sendiri.

---

## 6. Contoh Angka

### Master Data Contoh — Hotel Sulawesi Surabaya

| Tipe Kamar | Kode | Kamar Fisik | Kapasitas (Dasar–Maks) | Tarif Dasar | Extra Dewasa | Extra Anak |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: |
| Superior Double | SUP | 201, 202 | 2 – 3 | Rp600.000 | Rp150.000 | Rp75.000 |
| Deluxe King | DLX | 301, 302 | 2 – 4 | Rp850.000 | Rp200.000 | Rp100.000 |

Rate Plan **Best Available Rate (BAR — Room Only, Default)** untuk **Deluxe King**:
- Tarif dasar: **Rp850.000/malam**
- Musim **Akhir Pekan**: Jumat & Sabtu **+15%** (`Rp850.000 × 1,15 = Rp977.500`), prioritas `0`
- Musim **Natal & Tahun Baru**: 20 Des – 3 Jan, semua hari **+40%** (`Rp850.000 × 1,40 = Rp1.190.000`), prioritas `10`
- Override **31 Desember**: tarif tetap **Rp1.700.000**

### Perhitungan Skenario

1. **Deluxe King, 2 dewasa, Jumat–Minggu (2 malam: Jum 15 Jan – Min 17 Jan 2027) — LOLOS (termasuk Varian A)**
   - Malam 1 (Jum 15 Jan): Rp977.500 + extra Rp0 = Rp977.500
   - Malam 2 (Sab 16 Jan): Rp977.500 + extra Rp0 = Rp977.500
   - **Total: Rp1.955.000** (mencakup malam Sabtu dan durasi 2 malam → lolos Varian A).

2. **Deluxe King, 3 dewasa, Kamis–Senin (4 malam: Kam 14 Jan – Sen 18 Jan 2027) — LOLOS**
   - Extra dewasa = `3 - 2 = 1` → Rp200.000/malam
   - Kam 14 Jan: Rp850.000 + Rp200.000 = Rp1.050.000
   - Jum 15 Jan: Rp977.500 + Rp200.000 = Rp1.177.500
   - Sab 16 Jan: Rp977.500 + Rp200.000 = Rp1.177.500
   - Min 17 Jan: Rp850.000 + Rp200.000 = Rp1.050.000
   - **Total: Rp4.455.000**.

3. **Prioritas Override vs Musim (Kam 31 Des 2026 – Sab 2 Jan 2027, 2 malam, 2 dewasa)**
   - Kam 31 Des 2026: Override Rp1.700.000 (mengalahkan musim Natal +40%)
   - Jum 1 Jan 2027: Musim Natal +40% = Rp1.190.000 (prioritas 10 mengalahkan Akhir Pekan prioritas 0)
   - **Total: Rp2.890.000**.

4. **Varian A — Kasus Ditolak vs Lolos:**
   - **Ditolak:** Check-in **Sabtu 16 Jan 2027**, Check-out **Minggu 17 Jan 2027** (1 malam, mencakup malam Sabtu) → ditolak `ValidationError`.
   - **Lolos:** Check-in **Sabtu 16 Jan 2027**, Check-out **Senin 18 Jan 2027** (2 malam, mencakup malam Sabtu) → lolos.
   - **Lolos:** Check-in **Rabu 13 Jan 2027**, Check-out **Kamis 14 Jan 2027** (1 malam, tidak mencakup malam Sabtu) → lolos.

*(Catatan: Pajak "++" seperti service charge 10% dan PBJT 10% akan ditambahkan pada Pertemuan 4.)*

---

## 7. Di Luar Cakupan (Tahap Ini)

Agar fokus dan sesuai cakupan sampai Pertemuan 3 / LIK-02, hal berikut **sengaja belum dibangun sekarang**:
- Folio tamu, pembayaran, invoice otomatis, jurnal akuntansi, service charge 10%, dan PBJT 10% (Pertemuan 4).
- Night audit otomatis (Pertemuan 5).
- REST API dan aplikasi mobile Flutter (Pertemuan 6+).

---

## 8. Diagram

### 8.1 Diagram Status Reservasi

```mermaid
stateDiagram-v2
    [*] --> Pending : Buat Reservasi
    Pending --> Confirmed : Konfirmasi
    Pending --> Dibatalkan : Batalkan
    Pending --> No_Show : No-show
    Confirmed --> Check_in : Check-in (wajib kamar fisik)
    Confirmed --> Dibatalkan : Batalkan
    Confirmed --> No_Show : No-show
    Check_in --> Check_out : Check-out (kamar jadi Kotor)
    Check_out --> [*]
    Dibatalkan --> [*]
    No_Show --> [*]
```

> **Transisi yang tidak ada (wajib ditolak di method):**
> `Pending → Check-in`, `Pending → Check-out`, `Check-out → Check-in`, `Dibatalkan → Check-in`, `No-show → Check-in`, `Check-in → Dibatalkan`, `Check-in → No-show`.

### 8.2 Diagram Relasi Data (ERD)

```mermaid
erDiagram
    RES_PARTNER ||--o{ HOTEL_RESERVATION : "memesan (tamu)"
    HOTEL_ROOM_TYPE ||--o{ HOTEL_ROOM : "memiliki kamar fisik"
    HOTEL_ROOM_TYPE ||--o{ HOTEL_RATE_PLAN : "memiliki paket tarif"
    HOTEL_ROOM_TYPE ||--o{ HOTEL_RESERVATION : "tipe dipesan"
    HOTEL_RATE_PLAN ||--o{ HOTEL_RATE_SEASON : "aturan musiman"
    HOTEL_RATE_PLAN ||--o{ HOTEL_RATE_OVERRIDE : "override tanggal"
    HOTEL_RATE_PLAN ||--o{ HOTEL_RESERVATION : "paket dipilih"
    HOTEL_ROOM ||--o{ HOTEL_RESERVATION : "ditetapkan saat check-in"
    HOTEL_RESERVATION ||--o{ HOTEL_RESERVATION_NIGHT : "rincian per malam"

    HOTEL_ROOM_TYPE {
        string name
        string code
        int base_occupancy
        int max_occupancy
        monetary base_rate
        monetary extra_adult_charge
        monetary extra_child_charge
    }

    HOTEL_ROOM {
        string name
        string floor
        int room_type_id
        string status
        string housekeeping_status
    }

    HOTEL_RATE_PLAN {
        string name
        string code
        int room_type_id
        string meal_plan
        monetary base_rate
        bool is_default
    }

    HOTEL_RATE_SEASON {
        string name
        int rate_plan_id
        date date_start
        date date_end
        bool mon_to_sun
        string adjustment_type
        float value
        int priority
    }

    HOTEL_RATE_OVERRIDE {
        int rate_plan_id
        date date
        monetary rate
        string note
    }

    HOTEL_RESERVATION {
        string name
        int partner_id
        int room_type_id
        int rate_plan_id
        int room_id
        date check_in
        date check_out
        int adults
        int children
        string state
        monetary total_amount
    }

    HOTEL_RESERVATION_NIGHT {
        int reservation_id
        date date
        monetary room_rate
        monetary extra_charge
        monetary subtotal
        bool is_billed
    }
```

---

## 9. Kriteria Selesai (Skenario Verifikasi)

1. **Jum–Min Deluxe 2 dewasa (LOLOS):** Reservasi 15–17 Jan 2027 menghasilkan 2 baris malam @Rp977.500, total Rp1.955.000.
2. **Kam–Sen Deluxe 3 dewasa (LOLOS):** Reservasi 14–18 Jan 2027 menghasilkan 4 baris malam (Kam Rp1.050.000, Jum Rp1.177.500, Sab Rp1.177.500, Min Rp1.050.000), total Rp4.455.000.
3. **Override vs Musim (LOLOS):** Reservasi 31 Des 2026 – 2 Jan 2027 menghasilkan 31 Des = Rp1.700.000 (override menang) dan 1 Jan = Rp1.190.000 (Natal +40% menang atas Akhir Pekan +15%).
4. **Check-out = check-in (DITOLAK):** Ditolak dengan pesan Bahasa Indonesia (minimal 1 malam).
5. **5 dewasa di Deluxe King (DITOLAK):** Ditolak karena melebihi kapasitas maksimal (4).
6. **Check-in dari Pending (DITOLAK):** Memanggil `action_check_in` saat status masih `Pending` ditolak dengan pesan Bahasa Indonesia.
7. **Check-in tanpa kamar fisik (DITOLAK):** Memanggil `action_check_in` dari `Confirmed` saat `room_id` kosong ditolak dengan pesan Bahasa Indonesia.
8. **Kamar 201 (Superior) di reservasi Deluxe (DITOLAK):** Ditolak karena kamar fisik bukan milik tipe kamar reservasi.
9. **Tarif musim diubah setelah reservasi dibuat (LOLOS):** Mengubah persentase musim Akhir Pekan di master rate plan tidak mengubah baris malam pada reservasi yang sudah tersimpan.
10. **Varian A — 1 malam Sabtu–Minggu (DITOLAK):** Check-in Sabtu 16 Jan 2027, check-out Minggu 17 Jan 2027 ditolak dengan pesan Bahasa Indonesia bahwa reservasi yang mencakup malam Sabtu wajib minimal 2 malam.
11. **Varian A — 2 malam Sabtu–Senin (LOLOS):** Check-in Sabtu 16 Jan 2027, check-out Senin 18 Jan 2027 berhasil disimpan.
12. **Varian A — 1 malam hari kerja Rabu–Kamis (LOLOS):** Check-in Rabu 13 Jan 2027, check-out Kamis 14 Jan 2027 berhasil disimpan.
13. **Check-out mengubah kamar jadi Kotor (LOLOS):** Setelah `Konfirmasi → Check-in → Check-out`, status kamar fisik berubah kembali `Tersedia` dan housekeeping menjadi `Kotor`.
