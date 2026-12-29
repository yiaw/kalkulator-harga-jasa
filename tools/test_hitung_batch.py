#!/usr/bin/env python3
"""Tes hitung_batch.py, angka contohnya diambil dari README repo ini
supaya alat batch dan versi web tidak diam-diam beda rumus.
Jalankan: python3 tools/test_hitung_batch.py"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hitung_batch as hb


class TesParseAngka(unittest.TestCase):
    def test_format_indonesia(self):
        self.assertEqual(hb.parse_angka("50.000"), 50000)
        self.assertEqual(hb.parse_angka("Rp1.500.000"), 1500000)
        self.assertEqual(hb.parse_angka("1,5"), 1.5)
        self.assertEqual(hb.parse_angka("2.5"), 2.5)

    def test_bukan_angka_nan(self):
        self.assertTrue(hb.parse_angka("abc") != hb.parse_angka("abc"))


class TesHitung(unittest.TestCase):
    def test_contoh_readme(self):
        # README: 10 jam x Rp50.000 + operasional Rp100.000, margin 20%,
        # uang muka 50% -> total Rp720.000, muka/pelunasan Rp360.000.
        h = hb.hitung({
            "nama": "Landing page UMKM", "jam": "10",
            "tarif_per_jam": "50.000", "biaya_operasional": "100.000",
            "margin_persen": "20", "uang_muka_persen": "50",
        })
        self.assertEqual(h["total_akhir"], 720000)
        self.assertEqual(h["total_ditagih"], 720000)
        self.assertEqual(h["uang_muka"], 360000)
        self.assertEqual(h["pelunasan"], 360000)

    def test_gross_up_readme(self):
        # README: mau terima bersih Rp900.000, potongan 10% ->
        # ditagih Rp1.000.000.
        h = hb.hitung({
            "jam": "9", "tarif_per_jam": "100000", "potongan_persen": "10",
        })
        self.assertEqual(h["total_akhir"], 900000)
        self.assertEqual(h["total_ditagih"], 1000000)
        self.assertEqual(h["diterima_bersih"], 900000)

    def test_pembulatan_ke_atas_readme(self):
        # README: ditagih Rp594.000 dibulatkan kelipatan Rp5.000 -> 595.000.
        h = hb.hitung({
            "jam": "1", "tarif_per_jam": "594000", "pembulatan_ke": "5000",
        })
        self.assertEqual(h["total_ditagih"], 595000)

    def test_diskon_seratus_persen(self):
        h = hb.hitung({"jam": "5", "tarif_per_jam": "10000", "diskon_persen": "100"})
        self.assertEqual(h["total_ditagih"], 0)

    def test_kolom_opsional_kosong_nol(self):
        h = hb.hitung({"jam": "2", "tarif_per_jam": "25000"})
        self.assertEqual(h["total_ditagih"], 50000)
        self.assertEqual(h["uang_muka"], 0)

    def test_ditolak(self):
        for baris in [
            {"tarif_per_jam": "10000"},  # jam wajib
            {"jam": "-1", "tarif_per_jam": "10000"},
            {"jam": "1", "tarif_per_jam": "abc"},
            {"jam": "1", "tarif_per_jam": "10000", "diskon_persen": "101"},
            {"jam": "1", "tarif_per_jam": "10000", "potongan_persen": "100"},
            {"jam": "1", "tarif_per_jam": "10000", "pembulatan_ke": "2,5"},
        ]:
            with self.assertRaises(ValueError, msg=str(baris)):
                hb.hitung(baris)


if __name__ == "__main__":
    unittest.main()
