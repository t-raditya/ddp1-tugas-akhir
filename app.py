from flask import Flask, request, session, jsonify
import database as db
import matching

app = Flask(__name__)
app.secret_key = "kunci_rahasia_teman_belajar_ddp1"

# Otomatis membuat file database & seluruh tabel saat server dinyalakan
db.init_db()


@app.route("/")
def home():
    if "user_id" in session:
        profil = db.get_profile(session["user_id"])
        return jsonify({
            "status": "logged_in",
            "username": session["username"],
            "profile": profil
        })
    return jsonify({
        "status": "guest",
        "message": "Selamat datang di API Teman Belajar. Silakan /register atau /login."
    })


@app.route("/register", methods=["POST"])
def register():
    data = request.form if request.form else (request.get_json(silent=True) or {})
    username = data.get("username")
    email = data.get("email")
    password = data.get("password")

    if not username or not email or not password:
        return jsonify({"error": "Username, email, dan password wajib diisi."}), 400

    if db.register_user(username, email, password):
        return jsonify({"message": "Registrasi berhasil!"}), 201
    return jsonify({"error": "Username atau email sudah terdaftar."}), 409


@app.route("/login", methods=["POST"])
def login():
    data = request.form if request.form else (request.get_json(silent=True) or {})
    username = data.get("username")
    password = data.get("password")

    user = db.login_user(username, password)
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
    if "user_id" not in session:
        return jsonify({"error": "Harap login terlebih dahulu."}), 401

    user_id = session["user_id"]

    if request.method == "GET":
        profil = db.get_profile(user_id)
        if profil:
            return jsonify(profil), 200
        return jsonify({"message": "Profil belum dilengkapi."}), 404

    # POST: Simpan atau perbarui profil, mata kuliah, dan jadwal
    if request.form:
        nama_lengkap = request.form.get("nama_lengkap", "")
        mata_kuliah = ",".join(request.form.getlist("mata_kuliah"))
        jadwal_kosong = ",".join(request.form.getlist("jadwal_kosong"))
        tujuan_belajar = request.form.get("tujuan_belajar", "")
        metode_belajar = request.form.get("metode_belajar", "")
    else:
        data = request.get_json(silent=True) or {}
        nama_lengkap = data.get("nama_lengkap", "")
        mata_kuliah = data.get("mata_kuliah", "")
        jadwal_kosong = data.get("jadwal_kosong", "")
        tujuan_belajar = data.get("tujuan_belajar", "")
        metode_belajar = data.get("metode_belajar", "")

    if not nama_lengkap:
        return jsonify({"error": "Nama lengkap wajib diisi."}), 400

    db.save_or_update_profile(
        user_id, nama_lengkap, mata_kuliah, jadwal_kosong, tujuan_belajar, metode_belajar
    )
    return jsonify({
        "message": "Profil berhasil disimpan!",
        "profile": db.get_profile(user_id)
    }), 200

@app.route("/recommendations", methods=["GET"])
def recommendations():
    if "user_id" not in session:
        return jsonify({"error": "Harap login terlebih dahulu."}), 401

    hasil = matching.cari_rekomendasi_partner(session["user_id"])
    return jsonify({"recommendations": hasil}), 200
if __name__ == "__main__":
    app.run(debug=True)