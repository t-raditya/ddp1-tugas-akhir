import database as db


def seed_all():
    db.init_db()

    # 1. Data Contoh Akun & Profil Mahasiswa (untuk tes Smart Matching Tugas B)
    dummy_students = [
        {
            "username": "budi123",
            "email": "budi@mail.ac.id",
            "password": "password123",
            "nama_lengkap": "Budi Santoso",
            "mata_kuliah": "DDP1,Kalkulus,Matematika Diskrit",
            "jadwal_kosong": "Senin Pagi,Rabu Siang,Jumat Sore",
            "tujuan_belajar": "Persiapan UTS",
            "metode_belajar": "diskusi",
        },
        {
            "username": "siti_a",
            "email": "siti@mail.ac.id",
            "password": "password123",
            "nama_lengkap": "Siti Aisyah",
            "mata_kuliah": "DDP1,Kalkulus",
            "jadwal_kosong": "Senin Pagi,Rabu Siang",
            "tujuan_belajar": "Persiapan UTS",
            "metode_belajar": "diskusi",
        },
        {
            "username": "andi_p",
            "email": "andi@mail.ac.id",
            "password": "password123",
            "nama_lengkap": "Andi Pratama",
            "mata_kuliah": "DDP1,Matematika Diskrit",
            "jadwal_kosong": "Rabu Siang,Kamis Malam",
            "tujuan_belajar": "Mengerjakan Tugas",
            "metode_belajar": "latihan soal",
        },
        {
            "username": "rina_k",
            "email": "rina@mail.ac.id",
            "password": "password123",
            "nama_lengkap": "Rina Kusuma",
            "mata_kuliah": "Kalkulus,PSD",
            "jadwal_kosong": "Selasa Siang,Kamis Pagi",
            "tujuan_belajar": "Persiapan UAS",
            "metode_belajar": "belajar individu",
        },
        {
            "username": "dimas_r",
            "email": "dimas@mail.ac.id",
            "password": "password123",
            "nama_lengkap": "Dimas Ramadhan",
            "mata_kuliah": "DDP1,Kalkulus,PSD",
            "jadwal_kosong": "Senin Pagi,Jumat Sore",
            "tujuan_belajar": "Persiapan UTS",
            "metode_belajar": "latihan soal",
        },
    ]

    user_ids = {}
    for mhs in dummy_students:
        db.register_user(mhs["username"], mhs["email"], mhs["password"])
        user = db.login_user(mhs["username"], mhs["password"])
        if user:
            user_ids[mhs["username"]] = user["id"]
            db.save_or_update_profile(
                user_id=user["id"],
                nama_lengkap=mhs["nama_lengkap"],
                mata_kuliah=mhs["mata_kuliah"],
                jadwal_kosong=mhs["jadwal_kosong"],
                tujuan_belajar=mhs["tujuan_belajar"],
                metode_belajar=mhs["metode_belajar"],
            )
    print(f"Berhasil mengisi {len(user_ids)} akun & profil mahasiswa.")

    # 2. Data Contoh Bank Soal (untuk tes Question Bank & Kuis Tugas C)
    if not db.get_questions():
        dummy_questions = [
            (
                "DDP1", "Variabel dan Tipe Data", "Mudah",
                "Manakah tipe data di Python yang digunakan untuk menyimpan angka desimal?",
                "int", "float", "str", "bool",
                "B", "Tipe data float digunakan untuk bilangan berkoma/desimal, sedangkan int untuk bilangan bulat."
            ),
            (
                "DDP1", "Perulangan", "Mudah",
                "Berapa kali loop `for i in range(5):` akan dijalankan?",
                "4 kali", "5 kali", "6 kali", "Tidak terbatas",
                "B", "range(5) menghasilkan angka 0, 1, 2, 3, 4 sehingga perulangan berjalan tepat 5 kali."
            ),
            (
                "DDP1", "Fungsi", "Sedang",
                "Kata kunci apa yang digunakan di Python untuk mengembalikan nilai dari sebuah fungsi?",
                "break", "pass", "return", "yield",
                "C", "Kata kunci return mengakhiri eksekusi fungsi sekaligus mengembalikan nilai ke pemanggilnya."
            ),
            (
                "Kalkulus", "Turunan", "Mudah",
                "Berapakah turunan pertama dari f(x) = 3x^2 + 5x - 2?",
                "6x + 5", "3x + 5", "6x - 2", "6x^2 + 5",
                "A", "Dengan aturan pangkat: d/dx(3x^2) = 6x, d/dx(5x) = 5, dan turunan konstanta -2 adalah 0."
            ),
            (
                "Matematika Diskrit", "Logika Proposisi", "Sedang",
                "Jika p bernilai Benar dan q bernilai Salah, maka nilai kebenaran dari implikasi (p -> q) adalah...",
                "Benar", "Salah", "Tautologi", "Tidak dapat ditentukan",
                "B", "Implikasi p -> q hanya bernilai Salah ketika premis (p) Benar dan kesimpulan (q) Salah."
            ),
        ]
        for q in dummy_questions:
            db.add_question(*q)
        print(f"Berhasil mengisi {len(dummy_questions)} soal ke bank soal.")
    else:
        print("Bank soal sudah terisi, melewati penambahan soal.")

    # 3. Data Contoh Riwayat Kuis (untuk tes Learning Progress Tracker Tugas C)
    budi_id = user_ids.get("budi123")
    if budi_id and not db.get_user_progress(budi_id):
        db.save_quiz_result(budi_id, "DDP1", "Perulangan", 80.0, 4, 5)
        db.save_quiz_result(budi_id, "Kalkulus", "Turunan", 90.0, 9, 10)
        print("Berhasil mengisi contoh riwayat kuis untuk Budi.")

    # 4. Data Contoh Sesi Belajar (untuk tes Study Session)
    siti_id = user_ids.get("siti_a")
    if budi_id and siti_id and not db.get_user_study_sessions(budi_id):
        db.create_study_session(
            creator_id=budi_id,
            partner_id=siti_id,
            mata_kuliah="DDP1",
            topik="Latihan Soal Perulangan & Fungsi",
            waktu_belajar="Senin Pagi (09:00 - 11:00)"
        )
        print("Berhasil mengisi contoh sesi belajar bersama.")

    print("\nSeeding selesai! Database siap digunakan oleh seluruh tim.")


if __name__ == "__main__":
    seed_all()