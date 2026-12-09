import os
import tempfile
import unittest

import database as db
import matching
import seed_data


class TestTemanBelajar(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.old_db = db.DB_NAME
        db.DB_NAME = os.path.join(self.temp_dir.name, "test.db")
        seed_data.seed_all()

    def tearDown(self):
        db.DB_NAME = self.old_db
        self.temp_dir.cleanup()

    def test_akun_dan_profil(self):
        self.assertTrue(db.register_user("citra", "Citra@UI.AC.ID", "rahasia123"))
        self.assertFalse(db.register_user("citra", "lain@ui.ac.id", "rahasia123"))
        user = db.login_user("citra", "rahasia123")
        self.assertIsNotNone(user)
        self.assertNotIn("password", user)

        db.save_or_update_profile(user["id"], "Citra", ["DDP1", "Kalkulus"], "Senin Pagi", "Persiapan UTS", "diskusi")
        profil = db.get_profile(user["id"])
        self.assertEqual(profil["mata_kuliah"], "DDP1,Kalkulus")

    def test_matching_dan_akurasi(self):
        budi = db.login_user("budi123", "password123")
        rekom = matching.cari_rekomendasi_partner(budi["id"])
        self.assertEqual([r["nama_lengkap"] for r in rekom], ["Siti Aisyah", "Dimas Ramadhan", "Andi Pratama", "Rina Kusuma"])

        uji = matching.uji_akurasi(budi["id"], ["Siti Aisyah", "Dimas Ramadhan", "Andi Pratama", "Rina Kusuma"])
        self.assertEqual(uji["akurasi_urutan"], 100.0)
        self.assertTrue(uji["top1_benar"])

        identik = matching.hitung_skor_kecocokan(
            {"user_id": 1, "nama_lengkap": "A", "mata_kuliah": "DDP1", "jadwal_kosong": "Senin Pagi", "tujuan_belajar": "UTS", "metode_belajar": "diskusi"},
            {"user_id": 2, "nama_lengkap": "B", "mata_kuliah": "ddp1", "jadwal_kosong": "senin pagi", "tujuan_belajar": "uts", "metode_belajar": "diskusi"},
        )
        self.assertEqual(identik["total_skor"], 100.0)

    def test_kuis_dan_progress(self):
        budi = db.login_user("budi123", "password123")
        soal_kuis = db.get_questions(mata_kuliah="DDP1", include_answers=False)
        self.assertNotIn("jawaban_benar", soal_kuis[0])

        soal_kunci = db.get_questions(mata_kuliah="DDP1", include_answers=True)[:2]
        hasil = db.evaluate_quiz(
            budi["id"],
            [
                {"question_id": soal_kunci[0]["id"], "jawaban": soal_kunci[0]["jawaban_benar"]},
                {"question_id": soal_kunci[1]["id"], "jawaban": "D" if soal_kunci[1]["jawaban_benar"] != "D" else "A"},
            ],
        )
        self.assertEqual(hasil["skor"], 50.0)
        self.assertEqual(len(hasil["detail_jawaban"]), 2)

        summary = db.get_progress_summary(budi["id"])
        self.assertEqual(summary["total_latihan"], 4)
        self.assertGreater(summary["persentase_benar"], 0)

    def test_study_session_dan_notifikasi(self):
        budi = db.login_user("budi123", "password123")
        siti = db.login_user("siti_a", "password123")
        andi = db.login_user("andi_p", "password123")

        unread_awal = db.count_unread_notifications(siti["id"])
        sid = db.create_study_session(budi["id"], siti["id"], "Kalkulus", "Turunan", "Rabu Siang")

        # Partner menerima notifikasi undangan baru
        self.assertEqual(db.count_unread_notifications(siti["id"]), unread_awal + 1)
        notif_siti = db.get_user_notifications(siti["id"], unread_only=True)
        self.assertEqual(notif_siti[0]["session_id"], sid)
        self.assertEqual(notif_siti[0]["sender_id"], budi["id"])

        # User lain tidak boleh menandai notifikasi Siti
        self.assertFalse(db.mark_notification_read(notif_siti[0]["id"], andi["id"])[0])
        # Siti menandai notifikasi sebagai sudah dibaca
        self.assertTrue(db.mark_notification_read(notif_siti[0]["id"], siti["id"])[0])
        self.assertEqual(db.count_unread_notifications(siti["id"]), unread_awal)
        db.mark_all_notifications_read(siti["id"])
        self.assertEqual(db.count_unread_notifications(siti["id"]), 0)

        self.assertFalse(db.update_study_session_status(sid, andi["id"], "diterima")[0])
        self.assertTrue(db.update_study_session_status(sid, siti["id"], "diterima")[0])
        self.assertTrue(db.update_study_session_status(sid, budi["id"], "selesai")[0])

        # Pastikan menerima undangan otomatis menandai notifikasi terkait sudah dibaca
        sid2 = db.create_study_session(budi["id"], siti["id"], "DDP1", "Rekursi", "Kamis Sore")
        self.assertEqual(db.count_unread_notifications(siti["id"]), 1)
        self.assertTrue(db.update_study_session_status(sid2, siti["id"], "diterima")[0])
        self.assertEqual(db.count_unread_notifications(siti["id"]), 0)

    def test_chat_messages(self):
        budi = db.login_user("budi123", "password123")
        siti = db.login_user("siti_a", "password123")
        others = db.get_all_other_users(budi["id"])
        self.assertTrue(any(u["id"] == siti["id"] for u in others))

        db.send_message(budi["id"], siti["id"], "Halo Siti, jadi belajar jam 9?")
        conv = db.get_conversation(budi["id"], siti["id"])
        self.assertEqual(len(conv), 1)
        self.assertEqual(conv[0]["content"], "Halo Siti, jadi belajar jam 9?")


if __name__ == "__main__":
    unittest.main(verbosity=2)
