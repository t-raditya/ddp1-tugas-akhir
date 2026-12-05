# Teman Belajar (`ddp1-tugas-akhir`)

Proyek Kelompok Dasar-Dasar Pemrograman 1 — Kelas A — Kelompok SIS 1.

Platform digital yang mengintegrasikan pencarian partner belajar berbasis algoritma (*Smart Study Partner Matching*), bank soal terpusat (*Centralized Question Bank*), pelacak progres belajar (*Learning Progress Tracker*), serta sesi belajar kolaboratif (*Study Session*).

## Struktur Modul Backend & Logika

- `database.py` — Skema SQLite (`users`, `profiles`, `questions`, `quiz_results`, `quiz_answers`, `study_sessions`) dan fungsi CRUD/agregasi data terparameterisasi (Tugas 1).
- `matching.py` — Algoritma pencocokan partner belajar menggunakan *Jaccard Similarity* dan *Weighted Scoring System* (Mata Kuliah 40%, Jadwal 30%, Tujuan 15%, Metode 15%) beserta fungsi pengujian akurasi (Tugas 2).
- `app.py` — REST API Flask untuk autentikasi, manajemen profil/matkul/jadwal, rekomendasi partner, bank soal & penilaian otomatis, progres belajar, dan sesi belajar (Tugas 1).
- `seed_data.py` — Data awal mahasiswa, soal latihan multi-mata kuliah, riwayat kuis, dan sesi belajar.
- `test_teman_belajar.py` — Pengujian unit, integrasi database, alur API, serta uji akurasi algoritma pencocokan.

## Menjalankan Secara Lokal

```bash
pip install -r requirements.txt
python seed_data.py
python matching.py
python -m unittest test_teman_belajar.py -v
python app.py
```
