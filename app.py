import os
import re
import secrets
from flask import Flask, jsonify, request, session

import database as db
import matching

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")

db.init_db()


def _data():
    """Mengambil payload form atau JSON dalam bentuk dict."""
    if request.form:
        return request.form, True
    body = request.get_json(silent=True)
    return (body if isinstance(body, dict) else {}), False


def _current_user_id():
    """Mengembalikan user_id yang sedang login jika valid, atau None."""
    uid = session.get("user_id")
    if uid and db.get_user_by_id(uid):
        return uid
    return None


@app.route("/")
def home():
    uid = _current_user_id()
    if uid:
        return jsonify({
            "status": "logged_in",
            "username": session.get("username"),
            "profile": db.get_profile(uid),
        })
    return jsonify({
        "status": "guest",
        "message": "Selamat datang di API Teman Belajar. Silakan /register atau /login.",
    })


@app.route("/register", methods=["POST"])
def register():
    data, _ = _data()
    username = data.get("username")
    email = data.get("email")
    password = data.get("password")

    if not isinstance(username, str) or not isinstance(email, str) or not isinstance(password, str):
        return jsonify({"error": "Username, email, dan password wajib diisi."}), 400
    if len(username.strip()) < 3 or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email.strip()) or len(password) < 6:
        return jsonify({"error": "Format username, email, atau password (min 6 karakter) tidak valid."}), 400

    if db.register_user(username, email, password):
        return jsonify({"message": "Registrasi berhasil!"}), 201
    return jsonify({"error": "Username atau email sudah terdaftar."}), 409


@app.route("/login", methods=["POST"])
def login():
    data, _ = _data()
    user = db.login_user(data.get("username"), data.get("password"))
    if user:
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        return jsonify({"message": "Login berhasil!", "user_id": user["id"]}), 200
    return jsonify({"error": "Username atau password salah."}), 401


@app.route("/logout", methods=["GET", "POST"])
def logout():
    session.clear()
    return jsonify({"message": "Berhasil logout."}), 200


@app.route("/profile", methods=["GET", "POST"])
def profile():
    user_id = _current_user_id()
    if not user_id:
        return jsonify({"error": "Harap login terlebih dahulu."}), 401

    if request.method == "GET":
        profil = db.get_profile(user_id)
        if profil:
            return jsonify(profil), 200
        return jsonify({"message": "Profil belum dilengkapi."}), 404

    data, is_form = _data()
    nama_lengkap = data.get("nama_lengkap", "")
    if not isinstance(nama_lengkap, str) or not nama_lengkap.strip():
        return jsonify({"error": "Nama lengkap wajib diisi."}), 400

    mata_kuliah = data.getlist("mata_kuliah") if is_form else data.get("mata_kuliah", "")
    jadwal_kosong = data.getlist("jadwal_kosong") if is_form else data.get("jadwal_kosong", "")

    db.save_or_update_profile(
        user_id,
        nama_lengkap,
        mata_kuliah,
        jadwal_kosong,
        data.get("tujuan_belajar", ""),
        data.get("metode_belajar", ""),
    )
    return jsonify({
        "message": "Profil berhasil disimpan!",
        "profile": db.get_profile(user_id),
    }), 200


@app.route("/recommendations", methods=["GET"])
def recommendations():
    user_id = _current_user_id()
    if not user_id:
        return jsonify({"error": "Harap login terlebih dahulu."}), 401
    if not db.get_profile(user_id):
        return jsonify({"error": "Lengkapi profil terlebih dahulu.", "recommendations": []}), 400

    filter_matkul = request.args.get("mata_kuliah")
    try:
        min_skor = float(request.args.get("min_skor", 0))
        limit_raw = request.args.get("limit")
        limit = int(limit_raw) if limit_raw else None
    except ValueError:
        return jsonify({"error": "Parameter min_skor atau limit tidak valid."}), 400

    hasil = matching.cari_rekomendasi_partner(user_id, filter_matkul, min_skor, limit)
    return jsonify({"recommendations": hasil}), 200


@app.route("/questions", methods=["GET", "POST"])
def questions():
    if not _current_user_id():
        return jsonify({"error": "Harap login terlebih dahulu."}), 401

    if request.method == "GET":
        include_answers = request.args.get("include_answers", "false").lower() == "true"
        soal = db.get_questions(
            mata_kuliah=request.args.get("mata_kuliah"),
            topik=request.args.get("topik"),
            tingkat_kesulitan=request.args.get("tingkat_kesulitan"),
            include_answers=include_answers,
        )
        return jsonify({"questions": soal}), 200

    data, _ = _data()
    wajib = [
        "mata_kuliah", "topik", "tingkat_kesulitan", "pertanyaan",
        "opsi_a", "opsi_b", "opsi_c", "opsi_d", "jawaban_benar", "pembahasan",
    ]
    if any(not str(data.get(k) or "").strip() for k in wajib):
        return jsonify({"error": "Seluruh field soal wajib diisi."}), 400
    if str(data.get("jawaban_benar")).strip().upper() not in {"A", "B", "C", "D"}:
        return jsonify({"error": "jawaban_benar harus A, B, C, atau D."}), 400

    qid = db.add_question(*(data[k] for k in wajib))
    return jsonify({"message": "Soal berhasil ditambahkan.", "id": qid}), 201


@app.route("/quiz/submit", methods=["POST"])
def submit_quiz():
    user_id = _current_user_id()
    if not user_id:
        return jsonify({"error": "Harap login terlebih dahulu."}), 401

    data, _ = _data()
    try:
        hasil = db.evaluate_quiz(
            user_id,
            data.get("answers"),
            mata_kuliah=data.get("mata_kuliah"),
            topik=data.get("topik"),
        )
        return jsonify({"message": "Kuis berhasil dinilai.", "result": hasil}), 201
    except (ValueError, TypeError) as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/progress", methods=["GET"])
def progress():
    user_id = _current_user_id()
    if not user_id:
        return jsonify({"error": "Harap login terlebih dahulu."}), 401
    return jsonify(db.get_progress_summary(user_id)), 200


@app.route("/study-sessions", methods=["GET", "POST"])
def study_sessions():
    user_id = _current_user_id()
    if not user_id:
        return jsonify({"error": "Harap login terlebih dahulu."}), 401

    if request.method == "GET":
        return jsonify({"study_sessions": db.get_user_study_sessions(user_id)}), 200

    data, _ = _data()
    try:
        partner_id = int(data.get("partner_id"))
    except (TypeError, ValueError):
        return jsonify({"error": "partner_id tidak valid."}), 400

    if partner_id == user_id or not db.get_user_by_id(partner_id):
        return jsonify({"error": "Partner tidak valid."}), 400

    mata_kuliah = str(data.get("mata_kuliah") or "").strip()
    topik = str(data.get("topik") or "").strip()
    waktu_belajar = str(data.get("waktu_belajar") or "").strip()
    if not mata_kuliah or not topik or not waktu_belajar:
        return jsonify({"error": "mata_kuliah, topik, dan waktu_belajar wajib diisi."}), 400

    sid = db.create_study_session(user_id, partner_id, mata_kuliah, topik, waktu_belajar)
    return jsonify({"message": "Sesi belajar berhasil dibuat!", "id": sid}), 201


@app.route("/study-sessions/<int:session_id>", methods=["PATCH"])
def update_study_session(session_id):
    user_id = _current_user_id()
    if not user_id:
        return jsonify({"error": "Harap login terlebih dahulu."}), 401

    data, _ = _data()
    ok, msg = db.update_study_session_status(session_id, user_id, data.get("status"))
    if not ok:
        return jsonify({"error": msg}), 400
    return jsonify({"message": msg}), 200


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true")
