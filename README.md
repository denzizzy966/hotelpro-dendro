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

Di perangkat ini, Docker Engine (`docker.io`) dan Docker Compose v2 (`docker-compose-v2`) dijalankan di dalam **WSL 2 (Ubuntu 24.04)** dengan `systemd=true` dan `networkingMode=mirrored`.

Jalankan perintah berikut di terminal WSL 2 (dari folder repo ini, `/mnt/c/Workspace/jagoflutter/hotelpro-dendro`):

```bash
# Menjalankan PostgreSQL 16 dan Odoo 18 di background
docker compose up -d
```

Atau dari PowerShell Windows:

```powershell
wsl -d Ubuntu-24.04 -- bash -lc "cd /mnt/c/Workspace/jagoflutter/hotelpro-dendro && docker compose up -d"
```

Perintah operasional lain yang sering dipakai:

```bash
# Melihat status container
docker compose ps

# Melihat log Odoo secara live (keluar dengan Ctrl+C)
docker compose logs -f odoo

# Restart Odoo setelah mengubah kode Python
docker compose restart odoo

# Mematikan container (data database tetap aman di volume)
docker compose down

# Upgrade modul hotel setelah perubahan kode (database kerja)
docker compose exec -T odoo odoo --db_host=db -r odoo -w odoo -d hotel -u hotel --stop-after-init --no-http --without-demo=all

# Menjalankan seluruh unit test modul hotel di database uji terpisah (hotel_test)
docker compose run --rm odoo odoo --db_host=db -r odoo -w odoo -d hotel_test -i hotel --test-tags /hotel --stop-after-init --without-demo=all --log-level=test
```

### Pengaturan Database Awal

1. Buka `http://127.0.0.1:8069` (atau `http://localhost:8069`) di browser.
2. Buat database baru dengan pengaturan:
   - **Database Name:** `hotel`
   - **Language:** `Indonesian / Bahasa Indonesia` (`id_ID`)
   - **Country:** `Indonesia` (`id`)
   - **Demo data:** Tidak dicentang
3. Setelah login, pasang modul **Invoicing (`account`)** — lokalisasi Indonesia (`l10n_id`, `l10n_id_efaktur`, `l10n_id_efaktur_coretax`) otomatis ikut terpasang.

## Kendala Instalasi & Cara Mengatasinya

1. **WSL 2 gagal berjalan (`HCS_E_HYPERV_NOT_INSTALLED`)**
   - **Penyebab:** Fitur hardware virtualization di BIOS/UEFI masih nonaktif (`Virtualization Enabled In Firmware: No`).
   - **Solusi:** Restart PC ke BIOS ASUS ROG (`Del`/`F2` → `F7` Advanced Mode → `Advanced` → `CPU Configuration` → `SVM Mode` → `Enabled` → `F10` Save & Exit). Setelah restart, WSL 2 Ubuntu-24.04 langsung berjalan normal dan Docker Engine + Docker Compose v2 dipasang lewat `apt install docker.io docker-compose-v2`.

2. **Container Odoo & PostgreSQL otomatis berhenti ~15 detik setelah start**
   - **Penyebab:** WSL 2 otomatis mematikan distro jika tidak ada sesi WSL yang tetap terbuka, sehingga `dockerd` ikut berhenti.
   - **Solusi:** Menjaga satu sesi terminal WSL 2 tetap terbuka (atau menjalankan proses keepalive ringan) selama Odoo digunakan.

3. **Akses `http://localhost:8069` sempat timeout di PowerShell Windows**
   - **Penyebab:** Resolusi IPv6 `::1` untuk `localhost` berbeda dengan binding IPv4 container pada mode jaringan WSL 2 `mirrored`.
   - **Solusi:** Mengakses Odoo melalui `http://127.0.0.1:8069` yang langsung merespons `HTTP 200 OK`.

4. **Claude Code menampilkan pesan `You're out of usage credits` pada model default**
   - **Penyebab:** Limit pemakaian model default sedang tercapai.
   - **Solusi:** Menjalankan Claude Code dengan model lain, yaitu `claude --model sonnet`, sehingga Claude Code bisa membaca `CLAUDE.md` dan merespons dengan normal.
