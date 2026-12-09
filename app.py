from datetime import datetime, timedelta
import json
import os
import re
import secrets
import urllib.error
import urllib.request

from flask import Flask, jsonify, redirect, render_template, request, session, url_for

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


def _wants_html():
    """Mengecek apakah client adalah browser yang meminta halaman HTML."""
    best = request.accept_mimetypes.best_match(["application/json", "text/html"])
    return best == "text/html" and request.accept_mimetypes[best] > request.accept_mimetypes["application/json"]


@app.route("/")
def home():
    uid = _current_user_id()
    if _wants_html():
        if uid:
            return redirect(url_for("dashboard_page"))
        return render_template("index.html")
    if uid:
        return jsonify({
            "status": "logged_in",
            "username": session.get("username"),
            "profile": db.get_profile(uid),
            "unread_notifications": db.count_unread_notifications(uid),
        })
    return jsonify({
        "status": "guest",
        "message": "Selamat datang di API Teman Belajar. Silakan /register atau /login.",
    })


@app.route("/dashboard")
def dashboard_page():
    uid = _current_user_id()
    if not uid:
        return redirect(url_for("home"))
    return render_template(
        "dashboard.html",
        active_page="dashboard",
        username=session.get("username"),
    )


@app.route("/chat")
def chat_page():
    uid = _current_user_id()
    if not uid:
        return redirect(url_for("home"))
    return render_template(
        "chat.html",
        active_page="chat",
        current_user_id=uid,
        username=session.get("username"),
    )


@app.route("/partners")
def partners_page():
    uid = _current_user_id()
    if not uid:
        return redirect(url_for("home"))
    return render_template(
        "partners.html",
        active_page="partners",
        username=session.get("username"),
    )


@app.route("/sessions")
def sessions_page():
    uid = _current_user_id()
    if not uid:
        return redirect(url_for("home"))
    return render_template(
        "sessions.html",
        active_page="sessions",
        username=session.get("username"),
    )


@app.route("/quiz")
def quiz_page():
    uid = _current_user_id()
    if not uid:
        return redirect(url_for("home"))
    return render_template(
        "quiz.html",
        active_page="quiz",
        username=session.get("username"),
    )


@app.route("/api/quiz/chat", methods=["POST"])
def api_quiz_chat():
    if not _current_user_id():
        return jsonify({"error": "Harap login terlebih dahulu."}), 401

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return jsonify({"error": "GEMINI_API_KEY belum diatur di terminal."}), 500

    data = request.get_json(silent=True) or {}
    mata_kuliah = data.get("mata_kuliah", "Umum")
    quiz_context = data.get("quiz_context", "")
    history = data.get("history", [])
    user_message = (data.get("message") or "").strip()

    if not user_message:
        return jsonify({"error": "Pertanyaan tidak boleh kosong."}), 400

    system_prompt = (
        f"Kamu adalah tutor mahasiswa yang ramah untuk mata kuliah {mata_kuliah}.\n"
        "Berikut adalah daftar soal dan jawaban yang baru saja dikerjakan mahasiswa:\n"
        f"{quiz_context}\n\n"
        "Tugasmu: Jawab pertanyaan mahasiswa terkait soal-soal di atas dengan jelas, runtut, "
        "dan mudah dipahami dalam bahasa Indonesia."
    )

    contents = [{"role": "user", "parts": [{"text": system_prompt}]}]
    contents.append({"role": "model", "parts": [{"text": "Siap! Silakan tanyakan soal mana yang ingin dibahas."}]})

    for msg in history:
        role = "user" if msg.get("role") == "user" else "model"
        contents.append({"role": role, "parts": [{"text": msg.get("text", "")}]})

    contents.append({"role": "user", "parts": [{"text": user_message}]})

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={api_key}"
    payload = json.dumps({"contents": contents}).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            result = json.loads(resp.read().decode("utf-8"))
            reply = result["candidates"][0]["content"]["parts"][0]["text"]
            return jsonify({"reply": reply}), 200
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="ignore")
        return jsonify({"error": f"HTTP {e.code}: {detail}"}), 502
    except Exception as e:
        return jsonify({"error": f"Terjadi kesalahan: {str(e)}"}), 500


@app.route("/api/quiz/explain", methods=["POST"])
def api_quiz_explain():
    if not _current_user_id():
        return jsonify({"error": "Harap login terlebih dahulu."}), 401

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return jsonify({"error": "GEMINI_API_KEY belum diatur di terminal."}), 500

    data = request.get_json(silent=True) or {}
    pertanyaan = data.get("pertanyaan", "")
    jawaban_user = data.get("jawaban_user", "")
    mata_kuliah = data.get("mata_kuliah", "Umum")

    prompt = (
        f"Kamu adalah tutor mahasiswa yang ramah untuk mata kuliah {mata_kuliah}.\n"
        f"Soal: {pertanyaan}\n"
        f"Jawaban mahasiswa: {jawaban_user}\n\n"
        "Jelaskan apakah jawaban tersebut tepat atau kurang tepat, berikan jawaban yang benar, "
        "dan jelaskan konsepnya secara singkat, runtut, dan mudah dipahami dalam bahasa Indonesia."
    )

    if api_key.startswith("AQ."):
        url = f"https://aiplatform.googleapis.com/v1/publishers/google/models/gemini-3.5-flash-lite:generateContent?key={api_key}"
    else:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={api_key}"
    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}]
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            result = json.loads(resp.read().decode("utf-8"))
            explanation = result["candidates"][0]["content"]["parts"][0]["text"]
            return jsonify({"explanation": explanation}), 200
    except urllib.error.HTTPError as e:
        return jsonify({"error": f"Gagal menghubungi AI (HTTP {e.code})."}), 502
    except Exception as e:
        return jsonify({"error": f"Terjadi kesalahan: {str(e)}"}), 500


@app.route("/progress-hub")
def progress_page():
    uid = _current_user_id()
    if not uid:
        return redirect(url_for("home"))
    return render_template(
        "progress.html",
        active_page="progress",
        username=session.get("username"),
    )


@app.route("/api/chat/users", methods=["GET"])
def api_chat_users():
    uid = _current_user_id()
    if not uid:
        return jsonify({"error": "Harap login terlebih dahulu."}), 401
    return jsonify({"users": db.get_all_other_users(uid)}), 200


@app.route("/api/messages/<int:partner_id>", methods=["GET", "POST"])
def api_messages(partner_id):
    uid = _current_user_id()
    if not uid:
        return jsonify({"error": "Harap login terlebih dahulu."}), 401

    if request.method == "GET":
        msgs = db.get_conversation(uid, partner_id)
        return jsonify({"messages": msgs, "current_user_id": uid}), 200

    data = request.get_json(silent=True) or {}
    content = (data.get("content") or "").strip()
    if not content:
        return jsonify({"error": "Pesan tidak boleh kosong."}), 400

    db.send_message(uid, partner_id, content)
    return jsonify({"message": "Terkirim"}), 201


@app.route("/profile/import-ics", methods=["POST"])
def import_ics_schedule():
    """Membaca file .ics dari Google Calendar dan menghitung slot jadwal kosong."""
    if not _current_user_id():
        return jsonify({"error": "Harap login terlebih dahulu."}), 401

    file = request.files.get("file")
    if not file or not file.filename.lower().endswith(".ics"):
        return jsonify({"error": "Harap unggah file kalender berformat .ics"}), 400

    content = file.read().decode("utf-8", errors="ignore")
    hari_list = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu"]
    sesi_list = ["Pagi", "Siang", "Sore", "Malam"]
    semua_slot = [f"{h} {s}" for h in hari_list for s in sesi_list]
    slot_sibuk = set()

    for match in re.finditer(r"DTSTART[^:]*:(\d{8})T(\d{6})(Z?)", content):
        tgl_str, jam_str, is_utc = match.groups()
        try:
            dt = datetime.strptime(tgl_str + jam_str, "%Y%m%d%H%M%S")
            if is_utc:
                dt += timedelta(hours=7)  # Konversi UTC ke WIB
        except ValueError:
            continue

        if dt.weekday() >= 6:  # Abaikan hari Minggu
            continue

        hari = hari_list[dt.weekday()]
        jam = dt.hour
        if 7 <= jam < 12:
            sesi = "Pagi"
        elif 12 <= jam < 15:
            sesi = "Siang"
        elif 15 <= jam < 18:
            sesi = "Sore"
        elif 18 <= jam < 22:
            sesi = "Malam"
        else:
            continue

        slot_sibuk.add(f"{hari} {sesi}")

    jadwal_kosong = [slot for slot in semua_slot if slot not in slot_sibuk]
    return jsonify({
        "message": f"Berhasil membaca kalender! Ditemukan {len(slot_sibuk)} slot sibuk.",
        "jadwal_kosong": jadwal_kosong,
    }), 200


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
    topik = str(data.get("topik") or data.get("catatan") or "Diskusi Materi").strip()
    waktu_belajar = str(
        data.get("waktu_belajar")
        or data.get("jadwal")
        or data.get("jadwal_belajar")
        or data.get("waktu")
        or ""
    ).strip()
    if not mata_kuliah or not waktu_belajar:
        return jsonify({"error": "mata_kuliah dan waktu_belajar wajib diisi."}), 400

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


@app.route("/notifications", methods=["GET"])
def notifications():
    user_id = _current_user_id()
    if not user_id:
        return jsonify({"error": "Harap login terlebih dahulu."}), 401

    unread_only = request.args.get("unread_only", "false").lower() == "true"
    daftar = db.get_user_notifications(user_id, unread_only=unread_only)
    return jsonify({
        "unread_count": db.count_unread_notifications(user_id),
        "notifications": daftar,
    }), 200


@app.route("/notifications/<int:notification_id>/read", methods=["PATCH"])
def read_notification(notification_id):
    user_id = _current_user_id()
    if not user_id:
        return jsonify({"error": "Harap login terlebih dahulu."}), 401

    ok, msg = db.mark_notification_read(notification_id, user_id)
    if not ok:
        status_code = 403 if "akses" in msg.lower() else 404
        return jsonify({"error": msg}), status_code
    return jsonify({"message": msg}), 200


@app.route("/notifications/read-all", methods=["PATCH"])
def read_all_notifications():
    user_id = _current_user_id()
    if not user_id:
        return jsonify({"error": "Harap login terlebih dahulu."}), 401

    updated = db.mark_all_notifications_read(user_id)
    return jsonify({"message": "Semua notifikasi ditandai sudah dibaca.", "updated": updated}), 200


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true")
