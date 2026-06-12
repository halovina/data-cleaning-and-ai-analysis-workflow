# Data Cleaning & Business Analysis AI Agent

Proyek ini adalah implementasi **Agentic AI** menggunakan Google ADK (Agent Development Kit) yang dirancang untuk mengotomatisasi alur kerja pembersihan data transaksi keuangan dan menghasilkan analisis bisnis strategis secara cerdas.

## 1. Bisnis Proses

Proyek ini mensimulasikan departemen analisis data otomatis:

1. **Ingestion & Validation**: Sistem membaca data transaksi (CSV) dan mendeteksi kualitas data (apakah ada nilai `NULL`, `UNKNOWN`, atau anomali pada catatan status).
2. **Automated Cleaning**: Jika data terdeteksi "kotor" (`dirty`), agen melakukan imputasi otomatis (seperti *forward-fill* pada tanggal, perbaikan kalkulasi finansial, dan pengisian nilai default).
3. **Iterative Verification**: Data yang sudah dibersihkan divalidasi ulang untuk memastikan kualitasnya sebelum dianalisis.
4. **Strategic Analysis**: Setelah data bersih, AI (Gemini) bertindak sebagai Senior Business Analyst untuk merangkum pendapatan per cabang dan memberikan rekomendasi strategis.

## 2. Arsitektur & Workflow

Alur kerja dibangun menggunakan struktur *Directed Acyclic Graph (DAG)* dengan kemampuan *looping* dan *conditional routing*.

### Visualisasi Alur:

`START` -> `Read & Validate` -> `Router`

* Jika **Dirty**: -> `Data Imputation` -> (Kembali ke `Read & Validate`)
* Jika **Clean**: -> `Prepare Analysis Input` -> `Business Analyst Agent` -> `END`

### Komponen Utama:

- **Node**: Fungsi Python untuk pemrosesan data (`read_and_validate_data`, `data_imputation`, `prepare_analysis_input`).
- **Router**: Logika percabangan untuk menentukan jalur berdasarkan status data.
- **Agent**: LLM (gemini-flash-latest) yang memberikan output akhir berbasis teks.

## 3. Penjelasan Struktur `root_agent`

Di dalam file `agent/agent.py`, `root_agent` didefinisikan menggunakan objek `Workflow`. Berikut adalah bedah strukturnya:

```python
root_agent = Workflow(
    name="data_cleaning_and_ai_analysis_workflow",
    edges=[
        ("START", read_and_validate_data),             # Titik masuk utama
        (read_and_validate_data, router),              # Hasil validasi dikirim ke router
        (router, {
            "clean": prepare_analysis_input,           # Jalur jika data siap
            "dirty": data_imputation                   # Jalur jika data butuh perbaikan
        }),
        (data_imputation, read_and_validate_data),     # LOOP: Cek ulang setelah dibersihkan
        (prepare_analysis_input, business_analyst_agent) # Penyerahan ke AI
    ]
)
```

* **Conditional Routing**: Router memungkinkan alur kerja menjadi dinamis, tidak hanya linear.
* **Looping Mechanism**: Garis dari `data_imputation` kembali ke `read_and_validate_data` menjamin integritas data (data tidak akan dianalisis kecuali benar-benar lolos sensor validasi).

## 4. Cara Menjalankan Project

Untuk menjalankan proyek ini menggunakan antarmuka web ADK, ikuti langkah berikut:

1. **Persyaratan**: Pastikan Anda sudah menginstal ADK dan memiliki API Key Gemini yang terkonfigurasi.
2. **Instalasi Dependensi**:
   ```bash
   pip install pandas google-adk
   ```
3. **Menjalankan ADK Web**:
   Buka terminal di direktori proyek dan jalankan perintah:
   ```bash
   adk web
   ```
4. **Akses UI**: Buka browser di alamat yang muncul (biasanya `http://localhost:8080`) untuk berinteraksi dengan agen melalui chat interface.

## 5. Contoh Prompt Pengujian

Anda dapat menggunakan prompt berikut di dalam interface `adk web` untuk menguji berbagai skenario:

### A. Skenario Standar

* *"Jalankan pipeline validasi dan pembersihan data untuk dataset transaksi saat ini."*
* *"Mulai agen. Periksa apakah ada nilai missing atau anomali pada file CSV yang terlampir."*

### B. Skenario Mekanisme Routing (Graph Logic)

* *"Uji mekanisme conditional routing. Jika data mengandung NULL atau UNKNOWN, otomatis lakukan imputasi sebelum melanjutkan ke tahap analisis."*
* *"Jalankan looping route pembersihan data. Pastikan agen kembali ke node validasi setelah metode forward-fill diterapkan pada kolom tanggal."*

### C. Skenario Analisis Finansial

* *"Analisis tren total pendapatan (Total Payment) per cabang dari data transaksi yang sudah terverifikasi bersih."*
* *"Kalkulasi agregasi performa finansial di setiap cabang berdasarkan dataset terbaru. Lakukan pembersihan data otomatis jika diperlukan sebelum perhitungan."*

---

*Dibuat untuk demonstrasi Agentic Workflow menggunakan Google ADK.*
