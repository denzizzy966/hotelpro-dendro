# HotelPro — Odoo 18 + Claude Code

Repository kerja untuk kelas **JagoFlutter Academy Batch 5 — HotelPro** (LIK-00: Setup Lingkungan Kerja Odoo 18 + Claude Code).

## Struktur Folder

- `docker-compose.yml` — Konfigurasi Docker Compose untuk PostgreSQL 16 dan Odoo 18.0 Community.
- `addons/` — Folder untuk modul custom HotelPro (di-mount ke `/mnt/extra-addons`).
- `CLAUDE.md` — Aturan main project yang dibaca Claude Code sebelum bekerja.
- `README.md` — Dokumentasi cara menjalankan Odoo, spesifikasi perangkat, dan kendala instalasi.

## Spesifikasi Perangkat

- **Sistem Operasi:** Microsoft Windows 11 Pro (Build 26300)
- **Prosesor:** AMD Ryzen 7 5700X3D (8-Core)
- **Motherboard:** ASUS ROG Crosshair VIII Hero (Wi-Fi)
- **RAM:** 64 GB (63,89 GB usable)

## Cara Menjalankan Odoo 18

Pastikan **Docker Desktop** sudah terpasang dan berstatus `Running`, lalu jalankan perintah berikut di folder repo ini:

```bash
# Menjalankan PostgreSQL 16 dan Odoo 18 di background
docker compose up -d
```

Perintah operasional lain yang sering dipakai:

```bash
# Melihat log Odoo secara live (keluar dengan Ctrl+C)
docker compose logs -f odoo

# Restart Odoo setelah mengubah kode Python
docker compose restart odoo

# Mematikan container (data database tetap aman di volume)
docker compose down
```

### Pengaturan Database Awal

1. Buka `http://localhost:8069` di browser.
2. Buat database baru dengan pengaturan:
   - **Database Name:** `hotel`
   - **Language:** `Indonesian / Bahasa Indonesia`
   - **Country:** `Indonesia`
   - **Demo data:** Tidak dicentang
3. Setelah login, buka menu **Apps** lalu pasang modul **Invoicing**.

## Kendala Instalasi & Cara Mengatasinya

1. **WSL 2 gagal berjalan (`HCS_E_HYPERV_NOT_INSTALLED`) & Docker Desktop belum bisa dijalankan**
   - **Penyebab:** Fitur hardware virtualization di BIOS/UEFI masih nonaktif (`Virtualization Enabled In Firmware: No`).
   - **Solusi:** Restart PC ke BIOS ASUS ROG (`Del`/`F2` -> `F7` Advanced Mode -> `Advanced` -> `CPU Configuration` -> `SVM Mode` -> `Enabled` -> `F10` Save & Exit), lalu install & jalankan Docker Desktop dengan backend WSL 2.

2. **Claude Code menampilkan pesan `You're out of usage credits` pada model default**
   - **Penyebab:** Limit pemakaian model default sedang tercapai.
   - **Solusi:** Menjalankan Claude Code dengan model lain, yaitu `claude --model sonnet`, sehingga Claude Code bisa membaca `CLAUDE.md` dan merespons dengan normal.
