import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

DB_NAME = "teman_belajar.db"


def get_connection():
    """Membuka koneksi ke database SQLite dengan hasil berbentuk dictionary-like."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Membuat seluruh tabel database jika belum tersedia."""
    conn = get_connection()
    cursor = conn.cursor()

    # 1. Tabel Akun (Registrasi & Login)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    # 2. Tabel Profil Mahasiswa, Mata Kuliah, & Jadwal Kosong
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL,
            nama_lengkap TEXT NOT NULL,
            mata_kuliah TEXT DEFAULT '',
            jadwal_kosong TEXT DEFAULT '',
            tujuan_belajar TEXT DEFAULT '',
            metode_belajar TEXT DEFAULT '',
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)

    # 3. Tabel Bank Soal (untuk fitur Centralized Question Bank)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            mata_kuliah TEXT NOT NULL,
            topik TEXT NOT NULL,
            tingkat_kesulitan TEXT NOT NULL,
            pertanyaan TEXT NOT NULL,
            opsi_a TEXT NOT NULL,
            opsi_b TEXT NOT NULL,
            opsi_c TEXT NOT NULL,
            opsi_d TEXT NOT NULL,
            jawaban_benar TEXT NOT NULL,
            pembahasan TEXT NOT NULL
        )
    """)

    # 4. Tabel Riwayat Kuis (untuk fitur Learning Progress Tracker)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quiz_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            mata_kuliah TEXT NOT NULL,
            topik TEXT NOT NULL,
            skor REAL NOT NULL,
            jumlah_benar INTEGER NOT NULL,
            total_soal INTEGER NOT NULL,
            tanggal TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)

    # 5. Tabel Sesi Belajar Bersama (untuk fitur Study Session)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS study_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            creator_id INTEGER NOT NULL,
            partner_id INTEGER NOT NULL,
            mata_kuliah TEXT NOT NULL,
            topik TEXT NOT NULL,
            waktu_belajar TEXT NOT NULL,
            status TEXT DEFAULT 'terjadwal',
            FOREIGN KEY (creator_id) REFERENCES users (id),
            FOREIGN KEY (partner_id) REFERENCES users (id)
        )
    """)

    conn.commit()
    conn.close()


# ==========================================
# FUNGSI SISTEM AKUN (REGISTRASI & LOGIN)
# ==========================================

def register_user(username, email, password):
    """Mendaftarkan akun baru. Mengembalikan True jika sukses, False jika duplikat."""
    conn = get_connection()
    cursor = conn.cursor()
    hashed_pw = generate_password_hash(password)
    try:
        cursor.execute(
            "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
            (username, email, hashed_pw)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def login_user(username, password):
    """Verifikasi login. Mengembalikan dict data user jika valid, None jika gagal."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()
    conn.close()

    if user and check_password_hash(user["password"], password):
        return dict(user)
    return None


def get_user_by_id(user_id):
    """Mengambil data akun berdasarkan ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, email FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    conn.close()
    return dict(user) if user else None


# ==========================================
# FUNGSI PROFIL, MATA KULIAH, & JADWAL
# ==========================================

def save_or_update_profile(user_id, nama_lengkap, mata_kuliah, jadwal_kosong, tujuan_belajar, metode_belajar):
    """Menyimpan profil baru atau memperbarui profil yang sudah ada."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO profiles (user_id, nama_lengkap, mata_kuliah, jadwal_kosong, tujuan_belajar, metode_belajar)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            nama_lengkap = excluded.nama_lengkap,
            mata_kuliah = excluded.mata_kuliah,
            jadwal_kosong = excluded.jadwal_kosong,
            tujuan_belajar = excluded.tujuan_belajar,
            metode_belajar = excluded.metode_belajar
    """, (user_id, nama_lengkap, mata_kuliah, jadwal_kosong, tujuan_belajar, metode_belajar))
    conn.commit()
    conn.close()


def get_profile(user_id):
    """Mengambil profil satu mahasiswa berdasarkan user_id."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM profiles WHERE user_id = ?", (user_id,))
    profile = cursor.fetchone()
    conn.close()
    return dict(profile) if profile else None


def get_all_profiles(exclude_user_id=None):
    """
    Mengambil semua profil mahasiswa untuk dipakai algoritma matching (Tugas B).
    Jika exclude_user_id diisi, profil user tersebut tidak ikut ditampilkan.
    """
    conn = get_connection()
    cursor = conn.cursor()
    if exclude_user_id is not None:
        cursor.execute("SELECT * FROM profiles WHERE user_id != ?", (exclude_user_id,))
    else:
        cursor.execute("SELECT * FROM profiles")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


# ==========================================
# FUNGSI BANK SOAL & LEARNING PROGRESS (SIAP UNTUK TUGAS C)
# ==========================================

def add_question(mata_kuliah, topik, tingkat_kesulitan, pertanyaan, opsi_a, opsi_b, opsi_c, opsi_d, jawaban_benar, pembahasan):
    """Menambahkan satu soal pilihan ganda ke bank soal."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO questions (
            mata_kuliah, topik, tingkat_kesulitan, pertanyaan,
            opsi_a, opsi_b, opsi_c, opsi_d, jawaban_benar, pembahasan
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (mata_kuliah, topik, tingkat_kesulitan, pertanyaan, opsi_a, opsi_b, opsi_c, opsi_d, jawaban_benar, pembahasan))
    conn.commit()
    conn.close()


def get_questions(mata_kuliah=None, topik=None, tingkat_kesulitan=None):
    """Mengambil daftar soal dengan filter opsional."""
    conn = get_connection()
    cursor = conn.cursor()
    query = "SELECT * FROM questions WHERE 1=1"
    params = []

    if mata_kuliah:
        query += " AND mata_kuliah = ?"
        params.append(mata_kuliah)
    if topik:
        query += " AND topik = ?"
        params.append(topik)
    if tingkat_kesulitan:
        query += " AND tingkat_kesulitan = ?"
        params.append(tingkat_kesulitan)

    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def save_quiz_result(user_id, mata_kuliah, topik, skor, jumlah_benar, total_soal):
    """Menyimpan riwayat hasil kuis mahasiswa."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO quiz_results (user_id, mata_kuliah, topik, skor, jumlah_benar, total_soal)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (user_id, mata_kuliah, topik, skor, jumlah_benar, total_soal))
    conn.commit()
    conn.close()


def get_user_progress(user_id):
    """Mengambil seluruh riwayat nilai latihan satu mahasiswa."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM quiz_results WHERE user_id = ? ORDER BY tanggal DESC",
        (user_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


# ==========================================
# FUNGSI STUDY SESSION
# ==========================================

def create_study_session(creator_id, partner_id, mata_kuliah, topik, waktu_belajar):
    """Membuat jadwal sesi belajar bersama."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO study_sessions (creator_id, partner_id, mata_kuliah, topik, waktu_belajar)
        VALUES (?, ?, ?, ?, ?)
    """, (creator_id, partner_id, mata_kuliah, topik, waktu_belajar))
    conn.commit()
    conn.close()


def get_user_study_sessions(user_id):
    """Mengambil daftar sesi belajar yang dibuat atau diikuti mahasiswa."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM study_sessions
        WHERE creator_id = ? OR partner_id = ?
        ORDER BY id DESC
    """, (user_id, user_id))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]