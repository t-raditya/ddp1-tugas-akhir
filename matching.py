import database as db

# Bobot penilaian Weighted Scoring System (total = 100)
BOBOT_MATKUL = 40
BOBOT_JADWAL = 30
BOBOT_TUJUAN = 15
BOBOT_METODE = 15


def parse_ke_set(teks):
    """Mengubah string dipisah koma ('DDP1, Kalkulus') atau list menjadi set huruf kecil."""
    if not teks:
        return set()
    items = teks if isinstance(teks, (list, tuple, set)) else str(teks).split(",")
    return {" ".join(str(item).split()).lower() for item in items if str(item).strip()}


def hitung_kesamaan_set(teks1, teks2):
    """Menghitung kesamaan dua daftar dengan Jaccard Similarity: (rasio, item_sama)."""
    set1 = parse_ke_set(teks1)
    set2 = parse_ke_set(teks2)
    if not set1 or not set2:
        return 0.0, []

    irisan = set1.intersection(set2)
    gabungan = set1.union(set2)
    return len(irisan) / len(gabungan), sorted(irisan)


def hitung_skor_kecocokan(profil_user, profil_kandidat):
    """Menghitung total skor Weighted Scoring System (0 - 100) beserta rinciannya."""
    rasio_matkul, matkul_sama = hitung_kesamaan_set(
        profil_user.get("mata_kuliah", ""),
        profil_kandidat.get("mata_kuliah", ""),
    )
    skor_matkul = round(rasio_matkul * BOBOT_MATKUL, 2)

    rasio_jadwal, jadwal_sama = hitung_kesamaan_set(
        profil_user.get("jadwal_kosong", ""),
        profil_kandidat.get("jadwal_kosong", ""),
    )
    skor_jadwal = round(rasio_jadwal * BOBOT_JADWAL, 2)

    tujuan1 = " ".join((profil_user.get("tujuan_belajar") or "").split()).lower()
    tujuan2 = " ".join((profil_kandidat.get("tujuan_belajar") or "").split()).lower()
    tujuan_cocok = bool(tujuan1 and tujuan1 == tujuan2)
    skor_tujuan = float(BOBOT_TUJUAN) if tujuan_cocok else 0.0

    metode1 = " ".join((profil_user.get("metode_belajar") or "").split()).lower()
    metode2 = " ".join((profil_kandidat.get("metode_belajar") or "").split()).lower()
    metode_cocok = bool(metode1 and metode1 == metode2)
    skor_metode = float(BOBOT_METODE) if metode_cocok else 0.0

    total_skor = round(skor_matkul + skor_jadwal + skor_tujuan + skor_metode, 2)

    if total_skor >= 75:
        kategori = "Sangat Cocok"
    elif total_skor >= 50:
        kategori = "Cocok"
    elif total_skor >= 25:
        kategori = "Cukup Cocok"
    else:
        kategori = "Kurang Cocok"

    return {
        "user_id": profil_kandidat["user_id"],
        "nama_lengkap": profil_kandidat["nama_lengkap"],
        "mata_kuliah": profil_kandidat["mata_kuliah"],
        "jadwal_kosong": profil_kandidat["jadwal_kosong"],
        "tujuan_belajar": profil_kandidat["tujuan_belajar"],
        "metode_belajar": profil_kandidat["metode_belajar"],
        "total_skor": total_skor,
        "kategori": kategori,
        "detail": {
            "skor_matkul": skor_matkul,
            "skor_jadwal": skor_jadwal,
            "skor_tujuan": skor_tujuan,
            "skor_metode": skor_metode,
            "matkul_sama": matkul_sama,
            "jadwal_sama": jadwal_sama,
            "tujuan_cocok": tujuan_cocok,
            "metode_cocok": metode_cocok,
        },
    }


def cari_rekomendasi_partner(user_id, filter_matkul=None, min_skor=0.0, limit=None):
    """Mengambil kandidat partner, menghitung skor, dan mengurutkan dari tertinggi."""
    profil_user = db.get_profile(user_id)
    if not profil_user:
        return []

    filter_set = parse_ke_set(filter_matkul)
    hasil_rekomendasi = []

    for kandidat in db.get_all_profiles(exclude_user_id=user_id):
        if not parse_ke_set(kandidat.get("mata_kuliah")) and not parse_ke_set(kandidat.get("jadwal_kosong")):
            continue
        if filter_set and not filter_set.intersection(parse_ke_set(kandidat.get("mata_kuliah"))):
            continue

        hasil = hitung_skor_kecocokan(profil_user, kandidat)
        if hasil["total_skor"] >= float(min_skor or 0):
            hasil_rekomendasi.append(hasil)

    hasil_rekomendasi.sort(
        key=lambda item: (
            -item["total_skor"],
            -item["detail"]["skor_matkul"],
            -item["detail"]["skor_jadwal"],
            item["nama_lengkap"].lower(),
        )
    )
    return hasil_rekomendasi[:limit] if limit and limit > 0 else hasil_rekomendasi


def uji_akurasi(user_id, expected_top_names):
    """Menguji akurasi urutan rekomendasi terhadap urutan target."""
    hasil = [r["nama_lengkap"] for r in cari_rekomendasi_partner(user_id)]
    cocok_posisi = sum(1 for a, b in zip(hasil, expected_top_names) if a == b)
    total = len(expected_top_names)
    akurasi = round((cocok_posisi / total) * 100, 2) if total else 0.0
    return {
        "predicted": hasil,
        "expected": expected_top_names,
        "top1_benar": bool(hasil and expected_top_names and hasil[0] == expected_top_names[0]),
        "akurasi_urutan": akurasi,
    }


if __name__ == "__main__":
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
            print(f"{idx}. {rec['nama_lengkap']} — Skor: {rec['total_skor']}% ({rec['kategori']})")
            print(f"   - Matkul sama ({d['skor_matkul']}/40) : {', '.join(d['matkul_sama']) or '-'}")
            print(f"   - Jadwal sama ({d['skor_jadwal']}/30) : {', '.join(d['jadwal_sama']) or '-'}")
            print(f"   - Tujuan ({d['skor_tujuan']}/15) | Metode ({d['skor_metode']}/15)\n")

        uji = uji_akurasi(user_budi["id"], ["Siti Aisyah", "Dimas Ramadhan", "Andi Pratama", "Rina Kusuma"])
        print(f"Akurasi Urutan Rekomendasi: {uji['akurasi_urutan']}% (Top-1 Sesuai: {uji['top1_benar']})")
