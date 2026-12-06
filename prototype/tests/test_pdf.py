"""Báo cáo PDF bằng ReportLab: đủ trang, đúng tên, đúng điểm, tiếng Việt trích ra được."""

import io
from pathlib import Path

from PIL import Image
from pypdf import PdfReader

from tests.fixtures.sinh_du_lieu import sinh_tep
from ung_dung.core.dinh_dang import bien_bao_cao, lam_tron
from ung_dung.core.du_lieu import doc_du_lieu, lay_y_kien
from ung_dung.core.mau_phieu import doc_mau_phieu
from ung_dung.core.pdf import TuyChonIn, dung_bao_cao_ca_nhan
from ung_dung.core.pdf.trang import trang_mau_phieu
from ung_dung.core.tinh_diem import TBC, tinh_diem

MAC_DINH = Path(__file__).resolve().parents[1] / "ung_dung" / "mau_phieu_mac_dinh"


def _chuan_bi(tmp_path, ma="GV_THPTChuyen"):
    mp = doc_mau_phieu(MAC_DINH / f"{ma}.xlsx")
    dl = doc_du_lieu(mp, sinh_tep(mp, tmp_path / "dl.xlsx"))
    return mp, dl, tinh_diem(dl, mp), lay_y_kien(dl, mp)


def _van_ban(pdf: bytes) -> list[str]:
    return [p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages]


def test_bao_cao_ca_nhan(tmp_path):
    mp, dl, kq, yk = _chuan_bi(tmp_path)
    ten = kq.ca_nhan.index[0]
    dv = kq.don_vi_cua(ten)
    pdf = dung_bao_cao_ca_nhan(mp, dl, kq, yk, ten, bien_bao_cao(mp, "2025-2026", "I", ten, dv))
    trang = _van_ban(pdf)
    assert ten.upper() in trang[0]  # tiêu đề bảng điểm có tên in hoa
    assert lam_tron(kq.ca_nhan.at[ten, TBC], 1) in trang[1]  # biểu đồ có TBC cá nhân
    assert lam_tron(kq.truong[TBC], 1) in trang[1]
    assert "Việc học tập" in "".join(trang)  # mẫu phiếu, tiếng Việt có dấu
    assert PdfReader(io.BytesIO(pdf)).pages[0].mediabox.width > PdfReader(io.BytesIO(pdf)).pages[-1].mediabox.width


def test_dinh_kem_va_dau_chim(tmp_path):
    mp, dl, kq, yk = _chuan_bi(tmp_path, "GVCN_THPTChuyen")
    anh = tmp_path / "a.png"
    Image.new("RGB", (400, 300), "white").save(anh)
    ten = kq.ca_nhan.index[0]
    co_ban = dung_bao_cao_ca_nhan(mp, dl, kq, yk, ten, bien_bao_cao(mp, "2025-2026", "", ten))
    n = len(PdfReader(io.BytesIO(co_ban)).pages)
    mau = trang_mau_phieu(mp)
    pdf = dung_bao_cao_ca_nhan(
        mp,
        dl,
        kq,
        yk,
        ten,
        bien_bao_cao(mp, "2025-2026", "", ten),
        TuyChonIn(dau_chim="BẢN NHÁP", danh_so_trang=True, mau_phieu_pdf=mau, dinh_kem=[("dau", anh), ("cuoi", mau)]),
    )
    trang = _van_ban(pdf)
    assert len(trang) == n + 1 + len(PdfReader(io.BytesIO(mau)).pages)
    assert "BẢN NHÁP" in trang[1] and f"Trang 1/{len(trang)}" in trang[0]
