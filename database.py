import hashlib
import hmac
import secrets
import sqlite3

try:
    from werkzeug.security import check_password_hash, generate_password_hash
except ImportError:  # Fallback stdlib jika werkzeug belum terpasang
    def generate_password_hash(password):
        salt = secrets.token_hex(16)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 600_000)
        return f"pbkdf2:sha256:600000${salt}${dk.hex()}"

    def check_password_hash(pwhash, password):
        try:
            method, salt, expected = pwhash.split("$", 2)
            iters = int(method.split(":")[2])
        except ValueError:
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), iters)
        return hmac.compare_digest(dk.hex(), expected)


DB_NAME = "teman_belajar.db"
VALID_STATUS = {"terjadwal", "diterima", "ditolak", "selesai", "dibatalkan"}


def get_connection():
    """Membuka koneksi ke database SQLite."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Membuat seluruh tabel database jika belum tersedia."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL,
            nama_lengkap TEXT NOT NULL,
            mata_kuliah TEXT DEFAULT '',
            jadwal_kosong TEXT DEFAULT '',
            tujuan_belajar TEXT DEFAULT '',
            metode_belajar TEXT DEFAULT '',
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        )
    """)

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
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS study_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            creator_id INTEGER NOT NULL,
            partner_id INTEGER NOT NULL,
            mata_kuliah TEXT NOT NULL,
            topik TEXT NOT NULL,
            waktu_belajar TEXT NOT NULL,
            status TEXT DEFAULT 'terjadwal',
            FOREIGN KEY (creator_id) REFERENCES users (id) ON DELETE CASCADE,
            FOREIGN KEY (partner_id) REFERENCES users (id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            sender_id INTEGER NOT NULL,
            session_id INTEGER NOT NULL,
            pesan TEXT NOT NULL,
            is_read INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
            FOREIGN KEY (sender_id) REFERENCES users (id) ON DELETE CASCADE,
            FOREIGN KEY (session_id) REFERENCES study_sessions (id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_id INTEGER NOT NULL,
            receiver_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (sender_id) REFERENCES users (id),
            FOREIGN KEY (receiver_id) REFERENCES users (id)
        )
    """)

    conn.commit()
    conn.close()


def to_csv(value):
    """Mengubah list atau teks koma menjadi string dipisah koma yang rapi."""
    if not value:
        return ""
    items = value if isinstance(value, (list, tuple, set)) else str(value).split(",")
    hasil = []
    sudah = set()
    for item in items:
        teks = str(item).strip()
        if teks and teks.lower() not in sudah:
            sudah.add(teks.lower())
            hasil.append(teks)
    return ",".join(hasil)


# ==========================================
# AKUN (REGISTRASI & LOGIN)
# ==========================================

def register_user(username, email, password):
    """Mendaftarkan akun baru. Mengembalikan True jika sukses, False jika duplikat."""
    if not username or not email or not password:
        return False
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
            (username.strip(), email.strip().lower(), generate_password_hash(password)),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def login_user(username, password):
    """Verifikasi login. Mengembalikan dict user (tanpa password) jika valid."""
    if not username or not password:
        return None
    conn = get_connection()
    user = conn.execute(
        "SELECT id, username, email, password FROM users WHERE username = ?",
        (username.strip(),),
    ).fetchone()
    conn.close()

    if user and check_password_hash(user["password"], password):
        return {"id": user["id"], "username": user["username"], "email": user["email"]}
    return None


def get_user_by_id(user_id):
    """Mengambil data akun berdasarkan ID."""
    conn = get_connection()
    user = conn.execute(
        "SELECT id, username, email FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    conn.close()
    return dict(user) if user else None


# ==========================================
# PROFIL, MATA KULIAH, & JADWAL
# ==========================================

def save_or_update_profile(user_id, nama_lengkap, mata_kuliah, jadwal_kosong, tujuan_belajar, metode_belajar):
    """Menyimpan profil baru atau memperbarui profil yang sudah ada."""
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO profiles (user_id, nama_lengkap, mata_kuliah, jadwal_kosong, tujuan_belajar, metode_belajar)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            nama_lengkap = excluded.nama_lengkap,
            mata_kuliah = excluded.mata_kuliah,
            jadwal_kosong = excluded.jadwal_kosong,
            tujuan_belajar = excluded.tujuan_belajar,
            metode_belajar = excluded.metode_belajar
        """,
        (
            user_id,
            nama_lengkap.strip(),
            to_csv(mata_kuliah),
            to_csv(jadwal_kosong),
            (tujuan_belajar or "").strip(),
            (metode_belajar or "").strip(),
        ),
    )
    conn.commit()
    conn.close()


def get_profile(user_id):
    """Mengambil profil satu mahasiswa berdasarkan user_id."""
    conn = get_connection()
    row = conn.execute("SELECT * FROM profiles WHERE user_id = ?", (user_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_all_profiles(exclude_user_id=None):
    """Mengambil semua profil mahasiswa untuk algoritma matching."""
    conn = get_connection()
    if exclude_user_id is not None:
        rows = conn.execute("SELECT * FROM profiles WHERE user_id != ?", (exclude_user_id,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM profiles").fetchall()
    conn.close()
    return [dict(row) for row in rows]


# ==========================================
# BANK SOAL & PENILAIAN OTOMATIS
# ==========================================

def add_question(mata_kuliah, topik, tingkat_kesulitan, pertanyaan, opsi_a, opsi_b, opsi_c, opsi_d, jawaban_benar, pembahasan):
    """Menambahkan satu soal pilihan ganda ke bank soal."""
    conn = get_connection()
    cursor = conn.execute(
        """
        INSERT INTO questions (
            mata_kuliah, topik, tingkat_kesulitan, pertanyaan,
            opsi_a, opsi_b, opsi_c, opsi_d, jawaban_benar, pembahasan
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            mata_kuliah.strip(),
            topik.strip(),
            tingkat_kesulitan.strip(),
            pertanyaan.strip(),
            opsi_a.strip(),
            opsi_b.strip(),
            opsi_c.strip(),
            opsi_d.strip(),
            jawaban_benar.strip().upper(),
            pembahasan.strip(),
        ),
    )
    qid = cursor.lastrowid
    conn.commit()
    conn.close()
    return qid


def get_questions(mata_kuliah=None, topik=None, tingkat_kesulitan=None, include_answers=True):
    """Mengambil daftar soal dengan filter opsional."""
    cols = "*" if include_answers else "id, mata_kuliah, topik, tingkat_kesulitan, pertanyaan, opsi_a, opsi_b, opsi_c, opsi_d"
    query = f"SELECT {cols} FROM questions WHERE 1=1"
    params = []

    if mata_kuliah:
        query += " AND LOWER(mata_kuliah) = LOWER(?)"
        params.append(mata_kuliah.strip())
    if topik:
        query += " AND LOWER(topik) = LOWER(?)"
        params.append(topik.strip())
    if tingkat_kesulitan:
        query += " AND LOWER(tingkat_kesulitan) = LOWER(?)"
        params.append(tingkat_kesulitan.strip())

    conn = get_connection()
    rows = conn.execute(query + " ORDER BY id ASC", params).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def save_quiz_result(user_id, mata_kuliah, topik, skor, jumlah_benar, total_soal):
    """Menyimpan riwayat hasil kuis mahasiswa."""
    conn = get_connection()
    cursor = conn.execute(
        """
        INSERT INTO quiz_results (user_id, mata_kuliah, topik, skor, jumlah_benar, total_soal)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (user_id, mata_kuliah, topik, skor, jumlah_benar, total_soal),
    )
    rid = cursor.lastrowid
    conn.commit()
    conn.close()
    return rid


def evaluate_quiz(user_id, answers, mata_kuliah=None, topik=None):
    """Menilai jawaban pilihan ganda secara otomatis, menyimpan hasil, dan mengembalikan pembahasan."""
    if not isinstance(answers, list) or not answers:
        raise ValueError("Daftar jawaban harus berupa list dan tidak boleh kosong.")

    conn = get_connection()
    jumlah_benar = 0
    detail = []
    daftar_matkul = set()
    daftar_topik = set()

    for item in answers:
        qid = int(item.get("question_id"))
        jawaban_user = str(item.get("jawaban") or "").strip().upper()
        if jawaban_user not in {"A", "B", "C", "D", ""}:
            conn.close()
            raise ValueError(f"Pilihan jawaban tidak valid untuk soal {qid}.")

        soal = conn.execute("SELECT * FROM questions WHERE id = ?", (qid,)).fetchone()
        if not soal:
            conn.close()
            raise ValueError(f"Soal dengan id {qid} tidak ditemukan.")

        daftar_matkul.add(soal["mata_kuliah"])
        daftar_topik.add(soal["topik"])
        benar = jawaban_user == soal["jawaban_benar"].upper()
        if benar:
            jumlah_benar += 1

        detail.append({
            "question_id": soal["id"],
            "pertanyaan": soal["pertanyaan"],
            "jawaban_user": jawaban_user,
            "jawaban_benar": soal["jawaban_benar"],
            "benar": benar,
            "pembahasan": soal["pembahasan"],
        })

    conn.close()
    total_soal = len(detail)
    skor = round((jumlah_benar / total_soal) * 100, 2)
    mk_final = mata_kuliah or (next(iter(daftar_matkul)) if len(daftar_matkul) == 1 else "Campuran")
    topik_final = topik or (next(iter(daftar_topik)) if len(daftar_topik) == 1 else "Campuran")

    save_quiz_result(user_id, mk_final, topik_final, skor, jumlah_benar, total_soal)
    return {
        "mata_kuliah": mk_final,
        "topik": topik_final,
        "skor": skor,
        "jumlah_benar": jumlah_benar,
        "total_soal": total_soal,
        "persentase_benar": skor,
        "detail_jawaban": detail,
    }


def get_user_progress(user_id):
    """Mengambil seluruh riwayat nilai latihan satu mahasiswa."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM quiz_results WHERE user_id = ? ORDER BY tanggal DESC, id DESC",
        (user_id,),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_progress_summary(user_id):
    """Menghitung ringkasan progres, persentase benar, dan perkembangan per topik."""
    riwayat = get_user_progress(user_id)
    if not riwayat:
        return {
            "total_latihan": 0,
            "rata_rata_skor": 0.0,
            "persentase_benar": 0.0,
            "riwayat": [],
            "per_topik": [],
            "kelebihan": [],
            "kelemahan": [],
        }

    total_soal = sum(r["total_soal"] for r in riwayat)
    total_benar = sum(r["jumlah_benar"] for r in riwayat)
    grup_topik = {}
    for r in reversed(riwayat):
        kunci = (r["mata_kuliah"], r["topik"])
        grup_topik.setdefault(kunci, []).append(r["skor"])

    per_topik = []
    for (mk, tp), daftar_skor in grup_topik.items():
        rata = round(sum(daftar_skor) / len(daftar_skor), 2)
        per_topik.append({
            "mata_kuliah": mk,
            "topik": tp,
            "jumlah_latihan": len(daftar_skor),
            "rata_rata_skor": rata,
            "skor_terakhir": daftar_skor[-1],
            "skor_tertinggi": max(daftar_skor),
        })

    per_topik.sort(key=lambda x: -x["rata_rata_skor"])
    return {
        "total_latihan": len(riwayat),
        "rata_rata_skor": round(sum(r["skor"] for r in riwayat) / len(riwayat), 2),
        "persentase_benar": round((total_benar / total_soal) * 100, 2) if total_soal else 0.0,
        "riwayat": riwayat,
        "per_topik": per_topik,
        "kelebihan": [t for t in per_topik if t["rata_rata_skor"] >= 75],
        "kelemahan": sorted([t for t in per_topik if t["rata_rata_skor"] < 75], key=lambda x: x["rata_rata_skor"]),
    }


# ==========================================
# STUDY SESSION
# ==========================================

def create_study_session(creator_id, partner_id, mata_kuliah, topik, waktu_belajar):
    """Membuat jadwal sesi belajar bersama sekaligus mengirim notifikasi invite ke partner."""
    mk = mata_kuliah.strip()
    tp = topik.strip()
    wk = waktu_belajar.strip()

    conn = get_connection()
    cursor = conn.execute(
        """
        INSERT INTO study_sessions (creator_id, partner_id, mata_kuliah, topik, waktu_belajar)
        VALUES (?, ?, ?, ?, ?)
        """,
        (creator_id, partner_id, mk, tp, wk),
    )
    sid = cursor.lastrowid

    pengirim = conn.execute(
        """
        SELECT COALESCE(p.nama_lengkap, u.username) AS nama
        FROM users u
        LEFT JOIN profiles p ON p.user_id = u.id
        WHERE u.id = ?
        """,
        (creator_id,),
    ).fetchone()
    nama_pengirim = pengirim["nama"] if pengirim else "Seseorang"
    pesan = f"{nama_pengirim} mengundang Anda ke sesi belajar {mk} ({tp}) pada {wk}."

    conn.execute(
        """
        INSERT INTO notifications (user_id, sender_id, session_id, pesan)
        VALUES (?, ?, ?, ?)
        """,
        (partner_id, creator_id, sid, pesan),
    )
    conn.commit()
    conn.close()
    return sid


def get_user_study_sessions(user_id):
    """Mengambil daftar sesi belajar yang dibuat atau diikuti mahasiswa."""
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT s.*, uc.username AS creator_username, up.username AS partner_username
        FROM study_sessions s
        JOIN users uc ON uc.id = s.creator_id
        JOIN users up ON up.id = s.partner_id
        WHERE s.creator_id = ? OR s.partner_id = ?
        ORDER BY s.id DESC
        """,
        (user_id, user_id),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def update_study_session_status(session_id, user_id, status_baru):
    """Memperbarui status sesi belajar jika user adalah peserta yang berhak."""
    status_clean = (status_baru or "").strip().lower()
    if status_clean not in VALID_STATUS:
        return False, "Status sesi tidak valid."

    conn = get_connection()
    sess = conn.execute("SELECT * FROM study_sessions WHERE id = ?", (session_id,)).fetchone()
    if not sess:
        conn.close()
        return False, "Sesi belajar tidak ditemukan."

    if user_id not in (sess["creator_id"], sess["partner_id"]):
        conn.close()
        return False, "Anda tidak memiliki akses ke sesi ini."

    if status_clean in {"diterima", "ditolak"} and user_id != sess["partner_id"]:
        conn.close()
        return False, "Hanya partner yang diundang yang dapat menerima atau menolak."

    if status_clean == "dibatalkan" and user_id != sess["creator_id"]:
        conn.close()
        return False, "Hanya pembuat sesi yang dapat membatalkan sesi."

    conn.execute("UPDATE study_sessions SET status = ? WHERE id = ?", (status_clean, session_id))
    if status_clean in {"diterima", "ditolak"}:
        conn.execute(
            "UPDATE notifications SET is_read = 1 WHERE session_id = ? AND user_id = ?",
            (session_id, user_id),
        )
    conn.commit()
    conn.close()
    return True, "Status sesi berhasil diperbarui."


# ==========================================
# NOTIFIKASI INVITE SESI BELAJAR
# ==========================================

def get_user_notifications(user_id, unread_only=False):
    """Mengambil daftar notifikasi undangan sesi belajar untuk user."""
    query = """
        SELECT
            n.id,
            n.user_id,
            n.sender_id,
            n.session_id,
            n.pesan,
            n.is_read,
            n.created_at,
            u.username AS sender_username,
            s.mata_kuliah,
            s.topik,
            s.waktu_belajar,
            s.status AS session_status
        FROM notifications n
        JOIN users u ON u.id = n.sender_id
        JOIN study_sessions s ON s.id = n.session_id
        WHERE n.user_id = ?
    """
    if unread_only:
        query += " AND n.is_read = 0"
    query += " ORDER BY n.id DESC"

    conn = get_connection()
    rows = conn.execute(query, (user_id,)).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def count_unread_notifications(user_id):
    """Menghitung jumlah notifikasi yang belum dibaca oleh user."""
    conn = get_connection()
    row = conn.execute(
        "SELECT COUNT(*) AS total FROM notifications WHERE user_id = ? AND is_read = 0",
        (user_id,),
    ).fetchone()
    conn.close()
    return row["total"] if row else 0


def mark_notification_read(notification_id, user_id):
    """Menandai satu notifikasi sebagai sudah dibaca dengan validasi kepemilikan."""
    conn = get_connection()
    notif = conn.execute(
        "SELECT id, user_id FROM notifications WHERE id = ?",
        (notification_id,),
    ).fetchone()
    if not notif:
        conn.close()
        return False, "Notifikasi tidak ditemukan."
    if notif["user_id"] != user_id:
        conn.close()
        return False, "Anda tidak memiliki akses ke notifikasi ini."

    conn.execute("UPDATE notifications SET is_read = 1 WHERE id = ?", (notification_id,))
    conn.commit()
    conn.close()
    return True, "Notifikasi ditandai sudah dibaca."


def mark_all_notifications_read(user_id):
    """Menandai seluruh notifikasi milik user sebagai sudah dibaca."""
    conn = get_connection()
    cursor = conn.execute(
        "UPDATE notifications SET is_read = 1 WHERE user_id = ? AND is_read = 0",
        (user_id,),
    )
    updated = cursor.rowcount
    conn.commit()
    conn.close()
    return updated


# ==========================================
# PRIVATE CHAT ANTAR MAHASISWA
# ==========================================

def get_all_other_users(current_user_id):
    """Mengambil daftar semua user lain untuk dipilih di menu chat."""
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT u.id, u.username, COALESCE(p.nama_lengkap, u.username) AS nama_lengkap
        FROM users u
        LEFT JOIN profiles p ON u.id = p.user_id
        WHERE u.id != ?
        ORDER BY nama_lengkap ASC
        """,
        (current_user_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def send_message(sender_id, receiver_id, content):
    """Menyimpan pesan private baru ke database."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO messages (sender_id, receiver_id, content) VALUES (?, ?, ?)",
        (sender_id, receiver_id, content.strip()),
    )
    conn.commit()
    msg_id = cursor.lastrowid
    conn.close()
    return msg_id


def get_conversation(user1_id, user2_id):
    """Mengambil riwayat chat private antara 2 user."""
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT id, sender_id, receiver_id, content, created_at
        FROM messages
        WHERE (sender_id = ? AND receiver_id = ?)
           OR (sender_id = ? AND receiver_id = ?)
        ORDER BY created_at ASC, id ASC
        """,
        (user1_id, user2_id, user2_id, user1_id),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
