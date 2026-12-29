#!/usr/bin/env python3
"""Hitung banyak penawaran sekaligus dari file CSV.

Versi web menghitung satu penawaran per kali. Alat ini untuk freelancer
yang mau membandingkan beberapa skenario sekaligus (misalnya tarif atau
margin berbeda) tanpa klik satu-satu: tulis baris-barisnya di CSV,
jalankan alat ini, dapat tabel ringkasnya.

Kolom CSV (baris pertama judul kolom):
  nama,jam,tarif_per_jam,biaya_operasional,margin_persen,diskon_persen,
  potongan_persen,uang_muka_persen,pembulatan_ke

Kolom selain nama/jam/tarif_per_jam boleh dikosongkan (dianggap 0).
Angka boleh format Indonesia: 50.000, Rp1.500.000, 1,5 (desimal koma;
di CSV pakai tanda kutip: "1,5").

Rumusnya sama persis dengan calc.js, termasuk gross-up potongan dan
pembulatan total ditagih ke atas. Baris yang tidak valid dilaporkan
dengan nomor barisnya dan alat keluar kode 1, baris lain tetap dihitung.

Pakai:  python3 tools/hitung_batch.py contoh.csv
Contoh isi ada di tools/contoh-batch.csv.
"""

import csv
import math
import re
import sys


def parse_angka(teks):
    """Sama seperti parseAngka di calc.js; teks tak dikenal -> NaN."""
    if teks is None:
        return float("nan")
    bersih = re.sub(r"\s+", "", str(teks).strip())
    bersih = re.sub(r"^rp", "", bersih, flags=re.IGNORECASE)
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+(,\d+)?", bersih):
        return float(bersih.replace(".", "").replace(",", "."))
    if re.fullmatch(r"-?\d+(,\d+)?", bersih):
        return float(bersih.replace(",", "."))
    if re.fullmatch(r"-?\d+\.\d+", bersih):
        return float(bersih)
    return float("nan")


def bulatkan(nilai):
    """Math.round JavaScript untuk nilai positif: setengah ke atas."""
    return math.floor(nilai + 0.5)


def format_rupiah(nilai):
    return "Rp" + f"{bulatkan(nilai):,}".replace(",", ".")


def hitung(baris):
    """Hitung satu baris dict; lempar ValueError dengan pesan awam."""
    def ambil(kolom, nama, wajib=False, maks=None):
        mentah = (baris.get(kolom) or "").strip()
        if mentah == "":
            if wajib:
                raise ValueError(f"{nama} wajib diisi")
            return 0.0
        nilai = parse_angka(mentah)
        if math.isnan(nilai):
            raise ValueError(f"{nama} bukan angka: {mentah!r}")
        if nilai < 0:
            raise ValueError(f"{nama} tidak boleh negatif")
        if maks is not None and nilai > maks:
            raise ValueError(f"{nama} tidak boleh lebih dari {maks}%")
        return nilai

    jam = ambil("jam", "Estimasi jam", wajib=True)
    tarif = ambil("tarif_per_jam", "Tarif per jam", wajib=True)
    operasional = ambil("biaya_operasional", "Biaya operasional")
    margin_p = ambil("margin_persen", "Margin")
    diskon_p = ambil("diskon_persen", "Diskon", maks=100)
    potongan_p = ambil("potongan_persen", "Potongan")
    if potongan_p >= 100:
        raise ValueError("Potongan tidak boleh 100% atau lebih")
    uang_muka_p = ambil("uang_muka_persen", "Uang muka", maks=100)
    pembulatan = ambil("pembulatan_ke", "Pembulatan")
    if pembulatan != int(pembulatan):
        raise ValueError("Pembulatan harus bilangan bulat rupiah")

    subtotal = jam * tarif + operasional
    total_sebelum_diskon = subtotal + subtotal * margin_p / 100
    total_akhir = bulatkan(total_sebelum_diskon * (1 - diskon_p / 100))
    if potongan_p == 0:
        ditagih = total_akhir
    else:
        ditagih = bulatkan(total_akhir / (1 - potongan_p / 100))
    if pembulatan > 0:
        ditagih = math.ceil(ditagih / pembulatan) * int(pembulatan)
    diterima = ditagih if potongan_p == 0 else bulatkan(ditagih * (1 - potongan_p / 100))
    uang_muka = bulatkan(ditagih * uang_muka_p / 100)
    return {
        "nama": (baris.get("nama") or "").strip() or "(tanpa nama)",
        "total_akhir": total_akhir,
        "total_ditagih": ditagih,
        "diterima_bersih": diterima,
        "uang_muka": uang_muka,
        "pelunasan": ditagih - uang_muka,
    }


def main(argv):
    if len(argv) < 2:
        print(__doc__.strip().splitlines()[-2])
        return 2
    try:
        with open(argv[1], newline="", encoding="utf-8-sig") as f:
            baris_list = list(csv.DictReader(f))
    except OSError as e:
        print(f"tidak bisa membaca {argv[1]}: {e}")
        return 2
    gagal = 0
    for i, baris in enumerate(baris_list, start=2):  # baris 1 judul kolom
        if not any((v or "").strip() for v in baris.values()):
            continue
        try:
            h = hitung(baris)
        except ValueError as e:
            print(f"Baris {i}: {e}")
            gagal += 1
            continue
        print(
            f"{h['nama']}: total {format_rupiah(h['total_akhir'])}, "
            f"ditagih {format_rupiah(h['total_ditagih'])}, "
            f"diterima bersih {format_rupiah(h['diterima_bersih'])}, "
            f"uang muka {format_rupiah(h['uang_muka'])}, "
            f"pelunasan {format_rupiah(h['pelunasan'])}"
        )
    return 1 if gagal else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
