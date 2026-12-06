"""Kiểm thử cách tính điểm với số liệu tính tay.

Chạy:  venv\\Scripts\\python.exe -m unittest discover -s tests -v
"""

import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from khaosat.dinh_dang import lam_tron  # noqa: E402
from khaosat.du_lieu import doc_du_lieu, lay_y_kien  # noqa: E402
from khaosat.mau_phieu import LoiMauPhieu, doc_mau_phieu, ghi_mau_phieu  # noqa: E402
from khaosat.tinh_diem import TBC, tinh_diem  # noqa: E402

# Mẫu thử: VĐ1 = TC1 (trọng số 1) + TC2 (trọng số 3), trọng số nhóm 2; VĐ2 = TC3, trọng số nhóm 1.
DINH_NGHIA = {
    "thong_tin": {"ma_phieu": "THU", "ten_phieu": "Phiếu thử", "cot_ca_nhan": "GV", "cot_don_vi": "Tổ",
                  "cot_dinh_danh": "Lớp", "cot_y_kien": "Ý kiến", "sheet_du_lieu": "TongHop"},
    "thang": [(1, "Rất kém", 1), (2, "Kém", 2), (3, "TB", 3), (4, "Tốt", 4), (5, "Rất tốt", 5)],
    "nhom": [{"ma": "VĐ1", "ten": "Nhóm 1", "trong_so": 2}, {"ma": "VĐ2", "ten": "Nhóm 2", "trong_so": 1}],
    "tieu_chi": [{"stt": 1, "noi_dung": "a", "nhom": "VĐ1", "trong_so": 1},
                 {"stt": 2, "noi_dung": "b", "nhom": "VĐ1", "trong_so": 3},
                 {"stt": 3, "noi_dung": "c", "nhom": "VĐ2", "trong_so": 1}],
}

# A/L1: 3 phiếu → TC = (4, 10/3, 4); A/L2: 1 phiếu → (2, 3, 1); B/L3: 2 phiếu → (4.5, 4.5, 3.5)
PHIEU = [
    ("A", "X", "L1", 5, 4, 3, "Tốt"), ("A", "X", "L1", 4, 4, 5, "không"), ("A", "X", "L1", 3, 2, 4, ""),
    ("A", "X", "L2", 2, 3, 1, "."),
    ("B", "Y", "L3", 4, 5, 3, "Cần cải thiện"), ("B", "Y", "L3", 5, 4, 4, None),
]


class CoSo(unittest.TestCase):
    def setUp(self):
        self.tam = tempfile.TemporaryDirectory()
        self.goc = Path(self.tam.name)
        self.file_mau = self.goc / "THU.xlsx"
        self.file_dl = self.goc / "dl.xlsx"

    def tearDown(self):
        self.tam.cleanup()

    def chay(self, phieu=PHIEU, cach_tinh=None, dinh_nghia=DINH_NGHIA):
        ghi_mau_phieu(dinh_nghia, self.file_mau)
        pd.DataFrame(phieu, columns=["GV", "Tổ", "Lớp", "TC1", "TC2", "TC3", "Ý kiến"]).to_excel(
            self.file_dl, sheet_name="TongHop", index=False)
        mp = doc_mau_phieu(str(self.file_mau), cach_tinh)
        dl = doc_du_lieu(mp, self.file_dl)
        return mp, dl, tinh_diem(dl, mp)


class TestTinhDiem(CoSo):
    def dong(self, kq, lop):
        return kq.dong[kq.dong["Lớp"] == lop].iloc[0]

    def test_diem_dong_va_trong_so_tieu_chi(self):
        _, _, kq = self.chay()
        l1 = self.dong(kq, "L1")
        self.assertEqual(l1["Số phiếu"], 3)
        self.assertAlmostEqual(l1["TC2"], 10 / 3)
        self.assertAlmostEqual(l1["TB VĐ1"], 3.5)       # (1·4 + 3·10/3) / 4
        self.assertAlmostEqual(l1["TB VĐ2"], 4.0)
        self.assertAlmostEqual(l1[TBC], 3.6)            # (4 + 10 + 4) / 5

    def test_tbc_theo_van_de(self):
        _, _, kq = self.chay(cach_tinh={"Cách tính TBC": "Theo vấn đề"})
        self.assertAlmostEqual(self.dong(kq, "L1")[TBC], 11 / 3)   # (2·3.5 + 1·4) / 3
        self.assertAlmostEqual(self.dong(kq, "L3")[TBC], 12.5 / 3)  # (2·4.5 + 1·3.5) / 3

    def test_gop_theo_so_phieu(self):
        _, _, kq = self.chay()
        self.assertAlmostEqual(kq.ca_nhan.at["A", TBC], 3.3)        # (3·3.6 + 1·2.4) / 4
        self.assertAlmostEqual(kq.truong[TBC], 21.8 / 6)             # (3·3.6 + 2.4 + 2·4.3) / 6
        self.assertAlmostEqual(kq.don_vi.at["X", TBC], 3.3)

    def test_gop_deu_nhau(self):
        _, _, kq = self.chay(cach_tinh={"Trọng số khi gộp các dòng": "Đều nhau"})
        self.assertAlmostEqual(kq.ca_nhan.at["A", TBC], 3.0)        # (3.6 + 2.4) / 2
        self.assertAlmostEqual(kq.truong[TBC], (3.6 + 2.4 + 4.3) / 3)

    def test_tap_the_tu_ca_nhan(self):
        _, _, kq = self.chay(cach_tinh={"TB đơn vị và trường tính từ": "Các cá nhân"})
        self.assertAlmostEqual(kq.truong[TBC], (3.3 + 4.3) / 2)

    def test_so_phieu_toi_thieu(self):
        _, _, kq = self.chay(cach_tinh={"Số phiếu tối thiểu của một dòng": 2})
        self.assertFalse(bool(self.dong(kq, "L2")["_du_dieu_kien"]))
        self.assertAlmostEqual(kq.ca_nhan.at["A", TBC], 3.6)        # bỏ L2
        self.assertAlmostEqual(kq.truong[TBC], (3 * 3.6 + 2 * 4.3) / 5)

    def test_loai_phieu_dong_loat(self):
        phieu = PHIEU + [("B", "Y", "L3", 1, 1, 1, "")]
        _, dl, kq = self.chay(phieu, {"Loại phiếu chấm đồng loạt": "Có"})
        self.assertEqual(dl.thong_ke["Phiếu bị loại: chấm đồng loạt"], 1)
        self.assertEqual(self.dong(kq, "L3")["Số phiếu"], 2)
        _, _, kq2 = self.chay(phieu)
        self.assertEqual(self.dong(kq2, "L3")["Số phiếu"], 3)

    def test_quy_doi_thang_diem(self):
        dn = {**DINH_NGHIA, "thang": [(m, "", (m - 1) * 25) for m in range(1, 6)]}
        mp, _, kq = self.chay(dinh_nghia=dn)
        self.assertEqual(mp.diem_toi_da, 100)
        self.assertAlmostEqual(self.dong(kq, "L1")[TBC], (3.6 - 1) * 25)

    def test_nhom_khong_tinh_tbc(self):
        dn = {**DINH_NGHIA, "nhom": [DINH_NGHIA["nhom"][0], {**DINH_NGHIA["nhom"][1], "tinh_tbc": False}]}
        _, _, kq = self.chay(dinh_nghia=dn)
        self.assertAlmostEqual(self.dong(kq, "L1")[TBC], 3.5)      # chỉ còn VĐ1
        self.assertAlmostEqual(self.dong(kq, "L1")["TB VĐ2"], 4.0)  # VĐ2 vẫn được tổng hợp

    def test_o_ngoai_thang_bi_bo_qua(self):
        phieu = [list(p) for p in PHIEU]
        phieu[0][3] = 9                                              # TC1 = 9: bỏ ô, giữ phiếu
        _, dl, kq = self.chay([tuple(p) for p in phieu])
        self.assertEqual(dl.thong_ke["Số ô điểm không hợp lệ (bỏ qua)"], 1)
        self.assertAlmostEqual(self.dong(kq, "L1")["TC1"], 3.5)     # (4 + 3) / 2
        self.assertEqual(self.dong(kq, "L1")["Số phiếu"], 3)

    def test_y_kien_bo_qua_vo_nghia(self):
        mp, dl, _ = self.chay()
        yk = lay_y_kien(dl, mp)
        self.assertEqual(sorted(yk["Ý kiến"]), ["Cần cải thiện", "Tốt"])


class TestMauPhieu(CoSo):
    def test_nhom_khong_ton_tai(self):
        dn = {**DINH_NGHIA, "tieu_chi": DINH_NGHIA["tieu_chi"] + [{"stt": 4, "noi_dung": "d", "nhom": "VĐ9"}]}
        with self.assertRaises(LoiMauPhieu) as e:
            self.chay(dinh_nghia=dn)
        self.assertTrue(any("VĐ9" in x for x in e.exception.loi))

    def test_tham_so_sai(self):
        with self.assertRaises(LoiMauPhieu):
            self.chay(cach_tinh={"Cách tính TBC": "Trung vị"})


class TestLamTron(unittest.TestCase):
    def test_lam_tron_thong_thuong(self):
        self.assertEqual(lam_tron(4.25), "4.3")
        self.assertEqual(lam_tron(4.35), "4.4")
        self.assertEqual(lam_tron(2.45), "2.5")
        self.assertEqual(lam_tron(float("nan")), "")
        self.assertEqual(lam_tron(3.333, 2), "3.33")


if __name__ == "__main__":
    unittest.main()
