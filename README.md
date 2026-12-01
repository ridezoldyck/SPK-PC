# SPK Pemilihan PC Build Up Menggunakan Metode TOPSIS

Sistem Pendukung Keputusan (SPK) berbasis web untuk membantu pengguna memilih **PC Build Up** (PC bermerek seperti ASUS, HP, Lenovo, Dell, dan Acer) yang paling sesuai dengan kebutuhan dan anggaran, menggunakan metode **TOPSIS** (*Technique for Order Preference by Similarity to Ideal Solution*).

Proyek ini dibuat sebagai Tugas Akhir Program Studi Teknik Informatika, STMIK DCI Tasikmalaya.

**Judul:** Sistem Pendukung Keputusan Pemilihan Personal Computer (PC) Berdasarkan Kebutuhan Pengguna Menggunakan Metode TOPSIS Berbasis Web

**Penulis:** Redi Grandis Vinata

---

## Daftar Isi

- [Fitur](#fitur)
- [Tampilan Aplikasi](#tampilan-aplikasi)
- [Teknologi](#teknologi)
- [Struktur Proyek](#struktur-proyek)
- [Kriteria dan Bobot](#kriteria-dan-bobot)
- [Cara Kerja TOPSIS](#cara-kerja-topsis)
- [Struktur Database](#struktur-database)
- [Instalasi](#instalasi)
- [Menjalankan Aplikasi](#menjalankan-aplikasi)
- [Alur Penggunaan](#alur-penggunaan)
- [Batasan Sistem](#batasan-sistem)
- [Lisensi](#lisensi)

---

## Fitur

**Untuk pengguna umum**

- Pilih **5 kategori kebutuhan**: Perkantoran, Gaming, Editing Video, Desain Grafis, dan Streaming. Bobot kriteria terisi otomatis dari database.
- Mode **Custom**: atur bobot setiap kriteria sendiri menggunakan slider.
- **Filter budget** dalam Rupiah (aktif pada mode Custom). Sistem hanya menampilkan PC dengan harga di bawah atau sama dengan budget.
- Hasil **perangkingan TOPSIS** lengkap dengan skor, progress bar, foto produk, dan detail spesifikasi.
- **Export laporan rekomendasi ke PDF**.
- Halaman **Daftar PC** yang menampilkan seluruh data PC.

**Untuk administrator**

- Login admin dengan session.
- Dashboard ringkasan (total PC, total kriteria, total preset kebutuhan).
- **Kelola Data PC**: tambah, edit, dan hapus data PC beserta gambar dan nilai kriterianya.
- **Kelola Kriteria**: melihat kriteria, tipe (benefit/cost), dan bobot default.
- Riwayat setiap rekomendasi tersimpan di tabel `histori`.

---

## Tampilan Aplikasi


### Beranda
![Beranda](docs/screenshots/beranda.png)

### Halaman Rekomendasi (Filter Budget dan Bobot Kriteria)
![Rekomendasi](docs/screenshots/rekomendasi.png)

### Hasil Rekomendasi
![Hasil Rekomendasi](docs/screenshots/hasil.png)

### Dashboard Admin
![Dashboard Admin](docs/screenshots/dashboard-admin.png)

### Kelola Data PC
![Kelola Data PC](docs/screenshots/kelola-pc.png)

---

## Teknologi

| Komponen | Teknologi |
|---|---|
| Bahasa | Python 3.11 |
| Framework web | Flask |
| Database | MySQL 8.0 (XAMPP + phpMyAdmin) |
| Koneksi database | Flask-MySQLdb |
| Komputasi TOPSIS | NumPy |
| Export PDF | fpdf2 |
| Antarmuka | HTML, CSS, JavaScript, Bootstrap 5, Font Awesome |

---

## Struktur Proyek

```
spk-laptop/
├── app.py                  # Routing dan logika utama Flask
├── config.py               # Konfigurasi database dan secret key
├── pdf_generator.py        # Pembuat laporan PDF
├── proses/
│   └── topsis.py           # Implementasi algoritma TOPSIS (NumPy)
├── templates/
│   ├── layout.html         # Base template (navbar, footer)
│   ├── index.html          # Beranda
│   ├── rekomendasi.html    # Input kategori, budget, dan bobot
│   ├── hasil.html          # Hasil perangkingan
│   ├── daftar_laptop.html  # Daftar PC
│   └── admin/
│       ├── login.html
│       ├── dashboard.html
│       ├── kelola_laptop.html    # CRUD data PC
│       └── kelola_kriteria.html
├── static/
│   └── css/style.css
├── import_pc_buildup.sql   # Data awal PC Build Up
└── docs/
    └── screenshots/        # Screenshot untuk README
```

---

## Kriteria dan Bobot

### 8 Kriteria

| Kode | Kriteria | Tipe |
|---|---|---|
| C1 | Harga Total | Cost |
| C2 | Processor | Benefit |
| C3 | GPU/VGA | Benefit |
| C4 | RAM | Benefit |
| C5 | Storage | Benefit |
| C6 | Motherboard / Chipset | Benefit |
| C7 | PSU (Watt) | Cost |
| C8 | Ukuran Casing | Sesuai tabel `kriteria` |

Nilai setiap PC pada tiap kriteria dikonversi ke **skala 1-5** oleh administrator berdasarkan spesifikasi resmi dari website produsen. Tipe kriteria (benefit/cost) bisa dilihat dan diatur melalui menu **Kelola Kriteria**.

### Bobot Preset per Kategori

Bobot disimpan di tabel `bobot_preset` (skala 0-5, nilai 0 berarti kriteria diabaikan).

| Kategori | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 |
|---|---|---|---|---|---|---|---|---|
| Perkantoran | 5 | 1 | 0 | 1 | 1 | 1 | 5 | 1 |
| Gaming | 3 | 5 | 5 | 2 | 2 | 2 | 0 | 2 |
| Editing Video | 2 | 5 | 0 | 5 | 5 | 2 | 0 | 0 |
| Desain Grafis | 0 | 3 | 5 | 5 | 3 | 4 | 0 | 0 |
| Streaming | 2 | 5 | 3 | 4 | 3 | 2 | 0 | 0 |

Pada mode **Custom**, bobot diambil langsung dari slider pengguna dan tidak disimpan ke database. Hanya hasil rangkingnya yang dicatat di tabel `histori`.

---

## Cara Kerja TOPSIS

1. **Normalisasi bobot**: `wj = wj / Σwj`
2. **Normalisasi matriks keputusan**: `rij = xij / √(Σ xij²)`
3. **Matriks terbobot**: `vij = wj × rij`
4. **Solusi ideal**
   - `A+` = nilai maksimum untuk benefit, minimum untuk cost
   - `A-` = nilai minimum untuk benefit, maksimum untuk cost
5. **Jarak Euclidean**: `Di+ = √Σ(vij − Aj+)²` dan `Di- = √Σ(vij − Aj-)²`
6. **Nilai preferensi**: `CCi = Di- / (Di+ + Di-)`
7. **Perangkingan**: PC diurutkan dari `CCi` tertinggi ke terendah.

Implementasinya ada di `proses/topsis.py`.

---

## Struktur Database

Nama database: `spk_laptop`

| Tabel | Fungsi |
|---|---|
| `pc` | Data PC Build Up (nama, harga, spesifikasi, gambar) |
| `kriteria` | 8 kriteria beserta tipe benefit/cost |
| `nilai_pc` | Nilai skala 1-5 tiap PC pada tiap kriteria |
| `preset_kebutuhan` | 5 kategori kebutuhan |
| `bobot_preset` | Bobot kriteria untuk tiap kategori |
| `users` | Akun administrator (password MD5) |
| `histori` | Riwayat hasil rekomendasi |

Relasi utama:

- `pc` 1 : N `nilai_pc`
- `kriteria` 1 : N `nilai_pc`
- `preset_kebutuhan` 1 : N `bobot_preset`
- `kriteria` 1 : N `bobot_preset`

---

## Instalasi

### Prasyarat

- Python 3.11 atau lebih baru
- XAMPP (MySQL dan phpMyAdmin)
- Git

### 1. Clone repository

```bash
git clone https://github.com/<username>/<nama-repo>.git
cd <nama-repo>
```

### 2. Buat dan aktifkan virtual environment

```cmd
python -m venv venv
venv\Scripts\activate
```

### 3. Install dependensi

```cmd
pip install flask flask-mysqldb numpy fpdf2
```

> Jika `flask-mysqldb` gagal diinstall di Windows, pastikan Microsoft C++ Build Tools terpasang atau gunakan wheel `mysqlclient` yang sesuai versi Python.

### 4. Siapkan database

1. Jalankan **MySQL** dari XAMPP Control Panel.
2. Buka phpMyAdmin dan buat database `spk_laptop`.
3. Buat tabel sesuai struktur di atas, lalu import data awal dengan menjalankan isi `import_pc_buildup.sql` pada tab **SQL**.
4. Tambahkan akun admin, ganti `username` dan `password` sesuai keinginan:

```sql
INSERT INTO users (username, password) VALUES ('admin', MD5('ganti_password_ini'));
```

### 5. Atur konfigurasi

Buat file `config.py` di root proyek:

```python
SECRET_KEY = "ganti-dengan-kunci-rahasia"

MYSQL_HOST = "localhost"
MYSQL_USER = "root"
MYSQL_PASSWORD = ""
MYSQL_DB = "spk_laptop"
```

---

## Menjalankan Aplikasi

```cmd
venv\Scripts\activate
python app.py
```

Buka browser dan akses:

| Halaman | URL |
|---|---|
| Beranda | http://localhost:5000 |
| Rekomendasi | http://localhost:5000/rekomendasi |
| Daftar PC | http://localhost:5000/daftar-laptop |
| Login Admin | http://localhost:5000/admin/login |

Hentikan server dengan `Ctrl + C`.

### Masalah Umum

| Error | Solusi |
|---|---|
| `Can't connect to MySQL server` | Pastikan MySQL di XAMPP sudah Start |
| `ModuleNotFoundError` | Aktifkan venv lalu jalankan ulang `pip install` |
| `Address already in use` | Ganti port: `app.run(debug=True, port=5001)` |

---

## Alur Penggunaan

**Pengguna**

1. Buka halaman **Rekomendasi**.
2. Pilih salah satu kategori (bobot terisi otomatis) atau pilih **Custom**.
3. Pada mode Custom, isi budget (opsional) dan atur slider bobot.
4. Klik **Hitung Rekomendasi**.
5. Lihat hasil perangkingan, buka **Detail** untuk spesifikasi lengkap, lalu unduh **PDF** bila perlu.

**Administrator**

1. Login melalui `/admin/login`.
2. Buka **Kelola Data PC** untuk menambah, mengedit, atau menghapus PC beserta nilai kriterianya.
3. Buka **Kelola Kriteria** untuk melihat kriteria dan bobot default.

---

## Batasan Sistem

- Berjalan pada lingkungan localhost (XAMPP), belum di-deploy ke hosting publik.
- Metode pengambilan keputusan hanya TOPSIS, dengan 8 kriteria tetap dan 5 kategori kebutuhan.
- Data berupa 20 PC Build Up statis dari website resmi produsen, tidak terhubung ke e-commerce secara real-time.
- Nilai kriteria (skala 1-5) diinput manual oleh administrator.
- Filter budget hanya tersedia pada mode Custom.
- Sistem tidak mencakup transaksi pembelian.
- Pengujian dilakukan dengan Black Box Testing.
- Hasil rekomendasi bersifat referensi, keputusan akhir ada pada pengguna.

---

## Lisensi

Proyek ini dibuat untuk keperluan akademik (Tugas Akhir). Silakan hubungi penulis sebelum menggunakan ulang untuk keperluan lain.
