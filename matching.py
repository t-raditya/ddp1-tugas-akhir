import database as db

# Bobot penilaian (total = 100)
BOBOT_MATKUL = 40
BOBOT_JADWAL = 30
BOBOT_TUJUAN = 15
BOBOT_METODE = 15


def parse_ke_set(teks):
    """Mengubah string dipisah koma ('DDP1, Kalkulus') menjadi set huruf kecil yang rapi."""
    if not teks:
        return set()
    return {item.strip().lower() for item in teks.split(",") if item.strip()}


def hitung_kesamaan_set(teks1, teks2):
    """
    Menghitung kesamaan dua data daftar (mata kuliah atau jadwal) dengan Jaccard Similarity.
    Mengembalikan tuple: (rasio 0.0 - 1.0, daftar item yang sama).
    """
    set1 = parse_ke_set(teks1)
    set2 = parse_ke_set(teks2)

    if not set1 or not set2:
        return 0.0, []

    irisan = set1.intersection(set2)
    gabungan = set1.union(set2)

    rasio = len(irisan) / len(gabungan)
    return rasio, sorted(list(irisan))


def hitung_skor_kecocokan(profil_user, profil_kandidat):
    """Menghitung total skor Weighted Scoring System (0 - 100) beserta rinciannya."""
    # 1. Hitung kesamaan mata kuliah (40%)
    rasio_matkul, matkul_sama = hitung_kesamaan_set(
        profil_user.get("mata_kuliah", ""),
        profil_kandidat.get("mata_kuliah", "")
    )
    skor_matkul = rasio_matkul * BOBOT_MATKUL

    # 2. Hitung kecocokan jadwal kosong (30%)
    rasio_jadwal, jadwal_sama = hitung_kesamaan_set(
        profil_user.get("jadwal_kosong", ""),
        profil_kandidat.get("jadwal_kosong", "")
    )
    skor_jadwal = rasio_jadwal * BOBOT_JADWAL

    # 3. Hitung kecocokan tujuan belajar (15%)
    tujuan1 = (profil_user.get("tujuan_belajar") or "").strip().lower()
    tujuan2 = (profil_kandidat.get("tujuan_belajar") or "").strip().lower()
    tujuan_cocok = bool(tujuan1 and tujuan1 == tujuan2)
    skor_tujuan = BOBOT_TUJUAN if tujuan_cocok else 0.0

    # 4. Hitung kecocokan metode belajar (15%)
    metode1 = (profil_user.get("metode_belajar") or "").strip().lower()
    metode2 = (profil_kandidat.get("metode_belajar") or "").strip().lower()
    metode_cocok = bool(metode1 and metode1 == metode2)
    skor_metode = BOBOT_METODE if metode_cocok else 0.0

    # Total skor dibulatkan 2 angka di belakang koma
    total_skor = round(skor_matkul + skor_jadwal + skor_tujuan + skor_metode, 2)

    return {
        "user_id": profil_kandidat["user_id"],
        "nama_lengkap": profil_kandidat["nama_lengkap"],
        "mata_kuliah": profil_kandidat["mata_kuliah"],
        "jadwal_kosong": profil_kandidat["jadwal_kosong"],
        "tujuan_belajar": profil_kandidat["tujuan_belajar"],
        "metode_belajar": profil_kandidat["metode_belajar"],
        "total_skor": total_skor,
        "detail": {
            "skor_matkul": round(skor_matkul, 2),
            "skor_jadwal": round(skor_jadwal, 2),
            "skor_tujuan": skor_tujuan,
            "skor_metode": skor_metode,
            "matkul_sama": matkul_sama,
            "jadwal_sama": jadwal_sama,
            "tujuan_cocok": tujuan_cocok,
            "metode_cocok": metode_cocok,
        }
    }


def cari_rekomendasi_partner(user_id):
    """Mengambil profil user, membandingkan dengan semua kandidat, lalu mengurutkan dari skor tertinggi."""
    profil_user = db.get_profile(user_id)
    if not profil_user:
        return []

    semua_kandidat = db.get_all_profiles(exclude_user_id=user_id)
    hasil_rekomendasi = []

    for kandidat in semua_kandidat:
        hasil = hitung_skor_kecocokan(profil_user, kandidat)
        hasil_rekomendasi.append(hasil)

    # Urutkan dari skor kecocokan tertinggi ke terendah
    hasil_rekomendasi.sort(key=lambda item: item["total_skor"], reverse=True)
    return hasil_rekomendasi


# ==========================================
# PENGUJIAN AKURASI ALGORITMA (TES LOKAL)
# ==========================================
if __name__ == "__main__":
    # Kita tes mencari partner belajar untuk akun "budi123"
    user_budi = db.login_user("budi123", "password123")

    if not user_budi:
        print("Data dummy belum ada! Jalankan 'python seed_data.py' terlebih dahulu.")
    else:
        profil_budi = db.get_profile(user_budi["id"])
        print("=== PROFIL PENGGUNA ===")
        print(f"Nama   : {profil_budi['nama_lengkap']}")
        print(f"Matkul : {profil_budi['mata_kuliah']}")
        print(f"Jadwal : {profil_budi['jadwal_kosong']}")
        print(f"Tujuan : {profil_budi['tujuan_belajar']} | Metode: {profil_budi['metode_belajar']}\n")

        rekomendasi = cari_rekomendasi_partner(user_budi["id"])
        print("=== HASIL REKOMENDASI PARTNER (TERTINGGI -> TERENDAH) ===")
        for idx, rec in enumerate(rekomendasi, start=1):
            d = rec["detail"]
            print(f"{idx}. {rec['nama_lengkap']} — Skor Kecocokan: {rec['total_skor']}%")
            print(f"   - Matkul sama ({d['skor_matkul']}/40) : {', '.join(d['matkul_sama']) or '-'}")
            print(f"   - Jadwal sama ({d['skor_jadwal']}/30) : {', '.join(d['jadwal_sama']) or '-'}")
            print(f"   - Tujuan ({d['skor_tujuan']}/15) | Metode ({d['skor_metode']}/15)\n")