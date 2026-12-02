# CV Information Extractor

Aplikasi web untuk staf HR dan rekruter yang mengubah teks CV mentah menjadi rekap terstruktur dalam lima kategori: **nama, pendidikan, pengalaman, keahlian, dan sertifikasi**.

Backend dibangun dengan **Python + Flask**, frontend dengan **HTML/CSS/JavaScript** murni, dan inferensi dilakukan oleh **Ollama** (model lokal) sehingga tidak ada data CV yang keluar dari komputer Anda.

---

## Struktur Proyek

```
IBM-BOB/
├── backend/
│   ├── app.py              # Server Flask (API + serve frontend)
│   └── requirements.txt    # Dependensi Python
├── contoh/
│   ├── CV-01.txt           # Pelamar magang (lengkap)
│   ├── CV-02.txt           # Proyek & webinar, tanpa sertifikat
│   ├── CV-03.txt           # CV singkat, tanpa nama/pendidikan, skill duplikat
│   └── CV-04.txt           # CV berbahasa Inggris, dua pengalaman, satu kredensial
├── frontend/
│   ├── index.html          # Halaman utama
│   ├── style.css           # Styling responsif
│   └── app.js              # Logika frontend
├── prompts/
│   └── extraction_prompt.txt  # Template prompt untuk Ollama
└── README.md
```

---

## Prasyarat

| Kebutuhan | Versi minimum |
|-----------|---------------|
| Python    | 3.9+          |
| pip       | terbaru       |
| Ollama    | 0.3+          |

---

## 1 — Menyiapkan Model Lokal (Ollama)

### Instalasi Ollama

Unduh dan instal Ollama dari [https://ollama.com/download](https://ollama.com/download), lalu ikuti instruksi untuk sistem operasi Anda.

### Unduh Model

```bash
ollama pull llama3.2
```

> Model lain seperti `gemma3`, `mistral`, atau `phi4` juga dapat digunakan.  
> Sesuaikan variabel lingkungan `OLLAMA_MODEL` jika menggunakan model berbeda (lihat bagian Konfigurasi).

### Jalankan Ollama

```bash
ollama serve
```

Pastikan Ollama berjalan di `http://localhost:11434` sebelum menjalankan aplikasi.

---

## 2 — Menjalankan Aplikasi

### Siapkan lingkungan Python

```bash
# Buat virtual environment (opsional tapi direkomendasikan)
python -m venv .venv

# Aktifkan (Windows)
.venv\Scripts\activate

# Aktifkan (macOS/Linux)
source .venv/bin/activate

# Instal dependensi
pip install -r backend/requirements.txt
```

### Jalankan server Flask

```bash
python backend/app.py
```

Server akan berjalan di `http://localhost:5000`.

Buka browser dan navigasi ke `http://localhost:5000`.

---

## 3 — Mencoba CV Dummy

Empat CV fiktif tersedia di folder `contoh/`:

| File     | Deskripsi |
|----------|-----------|
| CV-01    | Pelamar magang dengan pendidikan, pengalaman magang, proyek, keterampilan, dan dua sertifikat. |
| CV-02    | Kandidat dengan proyek dan riwayat webinar/workshop, **tanpa sertifikat** yang diperoleh. |
| CV-03    | CV singkat **tanpa nama dan pendidikan**, berisi pengalaman relawan dan satu keterampilan yang ditulis dua kali. |
| CV-04    | CV berbahasa **Inggris** dengan judul bagian beragam, dua pengalaman kerja, banyak keterampilan, dan satu kredensial AWS. |

### Cara memuat CV dummy:

1. Buka `http://localhost:5000`
2. Klik salah satu tombol **CV-01 / CV-02 / CV-03 / CV-04** di atas area masukan
3. Teks CV akan otomatis dimuat ke area input
4. Tekan **"Ekstrak Informasi"**
5. Hasil akan muncul di panel kanan dalam lima kategori berlabel
6. Tekan **"Unduh JSON"** untuk menyimpan hasilnya

---

## 4 — Konfigurasi (Opsional)

Dua variabel lingkungan tersedia untuk kustomisasi:

| Variabel         | Default                    | Keterangan |
|------------------|----------------------------|------------|
| `OLLAMA_BASE_URL` | `http://localhost:11434`  | URL server Ollama |
| `OLLAMA_MODEL`    | `llama3.2`                | Nama model yang digunakan |

Contoh penggunaan model berbeda:

```bash
# Windows (PowerShell)
$env:OLLAMA_MODEL = "gemma3"
python backend/app.py

# macOS/Linux
OLLAMA_MODEL=gemma3 python backend/app.py
```

---

## 5 — API Endpoint

| Method | Path                        | Deskripsi |
|--------|-----------------------------|-----------|
| GET    | `/`                         | Halaman antarmuka utama |
| POST   | `/api/extract`              | Ekstrak CV; body: `{"cv_text": "..."}` |
| GET    | `/api/dummy-cvs`            | Daftar file CV dummy |
| GET    | `/api/dummy-cvs/<filename>` | Isi satu file CV dummy |

Contoh respons `/api/extract`:

```json
{
  "nama": "Dinda Rahayu Pratiwi",
  "pendidikan": ["S1 Teknik Informatika — Universitas Nusantara Yogyakarta (2021–sekarang)"],
  "pengalaman": [
    "Magang Back-End Developer — PT Sinar Digital (Jan–Mar 2024)",
    "Proyek: Sistem Manajemen Perpustakaan (2023)"
  ],
  "keahlian": ["Python", "JavaScript", "Node.js", "Flask", "PostgreSQL", "Git", "HTML/CSS"],
  "sertifikasi": [
    "Python for Everybody — Coursera (2023)",
    "Dicoding Back-End Developer — Dicoding Indonesia (2024)"
  ]
}
```

---

## Pemecahan Masalah

| Masalah | Solusi |
|---------|--------|
| "Tidak dapat terhubung ke Ollama" | Jalankan `ollama serve` di terminal terpisah |
| Respons kosong atau gagal parse | Coba model yang lebih besar (mis. `llama3.1:8b`) atau periksa log Ollama |
| Port 5000 sudah digunakan | Jalankan `python backend/app.py` dengan env `FLASK_RUN_PORT=5001` |
| CV dummy tidak muncul | Pastikan folder `contoh/` berisi file `.txt` dan server sudah berjalan |
