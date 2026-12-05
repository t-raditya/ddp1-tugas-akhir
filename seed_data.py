import database as db


def seed_all():
    db.init_db()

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
                user["id"],
                mhs["nama_lengkap"],
                mhs["mata_kuliah"],
                mhs["jadwal_kosong"],
                mhs["tujuan_belajar"],
                mhs["metode_belajar"],
            )
    print(f"Berhasil mengisi {len(user_ids)} akun & profil mahasiswa.")

    if not db.get_questions():
        dummy_questions = [
            (
                "DDP1", "Variabel dan Tipe Data", "Mudah",
                "Manakah tipe data di Python yang digunakan untuk menyimpan angka desimal?",
                "int", "float", "str", "bool",
                "B", "Tipe data float digunakan untuk bilangan desimal, sedangkan int untuk bilangan bulat.",
            ),
            (
                "DDP1", "Perulangan", "Mudah",
                "Berapa kali loop `for i in range(5):` akan dijalankan?",
                "4 kali", "5 kali", "6 kali", "Tidak terbatas",
                "B", "range(5) menghasilkan 0, 1, 2, 3, 4 sehingga berjalan tepat 5 kali.",
            ),
            (
                "DDP1", "Fungsi", "Sedang",
                "Kata kunci apa yang digunakan di Python untuk mengembalikan nilai dari fungsi?",
                "break", "pass", "return", "yield",
                "C", "Kata kunci return mengakhiri fungsi sekaligus mengembalikan nilai.",
            ),
            (
                "DDP1", "Rekursi", "Sulit",
                "Komponen apa yang wajib ada pada fungsi rekursif agar tidak infinite loop?",
                "Global variable", "Base case", "Lambda", "Try-except",
                "B", "Base case menentukan kondisi berhenti pada pemanggilan rekursif.",
            ),
            (
                "Kalkulus", "Turunan", "Mudah",
                "Berapakah turunan pertama dari f(x) = 3x^2 + 5x - 2?",
                "6x + 5", "3x + 5", "6x - 2", "6x^2 + 5",
                "A", "Dengan aturan pangkat: d/dx(3x^2)=6x, d/dx(5x)=5, dan turunan -2 adalah 0.",
            ),
            (
                "Kalkulus", "Limit", "Sedang",
                "Berapakah nilai limit x -> 0 dari sin(x) / x?",
                "0", "1", "Tak hingga", "Tidak ada",
                "B", "Limit trigonometri standar lim_{x->0} sin(x)/x bernilai 1.",
            ),
            (
                "Matematika Diskrit", "Logika Proposisi", "Sedang",
                "Jika p Benar dan q Salah, maka nilai kebenaran implikasi (p -> q) adalah...",
                "Benar", "Salah", "Tautologi", "Tidak dapat ditentukan",
                "B", "Implikasi p -> q bernilai Salah hanya jika p Benar dan q Salah.",
            ),
            (
                "Matematika Diskrit", "Himpunan", "Mudah",
                "Jika A = {1, 2, 3} dan B = {3, 4, 5}, berapakah irisan A dan B?",
                "{1, 2}", "{3}", "{1, 2, 3, 4, 5}", "{4, 5}",
                "B", "Irisan himpunan berisi elemen yang sama pada kedua himpunan, yaitu {3}.",
            ),
            (
                "PSD", "Gerbang Logika", "Mudah",
                "Gerbang logika yang menghasilkan output 1 hanya jika semua inputnya 1 adalah...",
                "OR", "XOR", "AND", "NAND",
                "C", "Gerbang AND bernilai 1 hanya ketika seluruh masukan bernilai 1.",
            ),
            (
                "PSD", "Sistem Bilangan", "Sedang",
                "Berapakah representasi biner dari bilangan desimal 13?",
                "1011", "1100", "1101", "1110",
                "C", "13 = 8 + 4 + 0 + 1 dalam biner menjadi 1101.",
            ),
        ]
        for q in dummy_questions:
            db.add_question(*q)
        print(f"Berhasil mengisi {len(dummy_questions)} soal ke bank soal.")

    budi_id = user_ids.get("budi123")
    if budi_id and not db.get_user_progress(budi_id):
        db.save_quiz_result(budi_id, "DDP1", "Perulangan", 80.0, 4, 5)
        db.save_quiz_result(budi_id, "Kalkulus", "Turunan", 90.0, 9, 10)
        db.save_quiz_result(budi_id, "Matematika Diskrit", "Logika Proposisi", 60.0, 3, 5)

    siti_id = user_ids.get("siti_a")
    if budi_id and siti_id and not db.get_user_study_sessions(budi_id):
        db.create_study_session(budi_id, siti_id, "DDP1", "Perulangan & Fungsi", "Senin Pagi (09:00 - 11:00)")

    print("Seeding selesai!")


if __name__ == "__main__":
    seed_all()
