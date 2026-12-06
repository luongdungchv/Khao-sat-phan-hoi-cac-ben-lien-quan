"""Bộ fixture "tệp sai cột" (T1.6/T2.2): mỗi trường hợp phải chặn hoặc cho phép đúng quy tắc MAU_EXCEL.md."""

from pathlib import Path

import pytest
from openpyxl import load_workbook

from tests.fixtures.sinh_du_lieu import sinh_tep
from ung_dung.core.du_lieu import LoiDuLieu, doc_bang_tinh, doc_du_lieu
from ung_dung.core.khop_cot import (
    GHEP_TAY,
    KHOP,
    KHOP_CHUAN_HOA,
    THIEU,
    TRUNG,
    chuan_hoa_ten_cot,
    doi_chieu,
    ma_cau_truc,
)
from ung_dung.core.mau_excel import doc_cau_hinh_tep, tao_mau_excel
from ung_dung.core.mau_phieu import doc_mau_phieu, mau_phieu_sang_dict, mau_phieu_tu_dict

MAC_DINH = Path(__file__).resolve().parents[1] / "ung_dung" / "mau_phieu_mac_dinh"


@pytest.fixture(params=["GV_THPTChuyen", "GVCN_THPTChuyen", "GiangVien_DH"])
def mp(request):
    return doc_mau_phieu(MAC_DINH / f"{request.param}.xlsx")


@pytest.fixture
def gv():
    return doc_mau_phieu(MAC_DINH / "GV_THPTChuyen.xlsx")


def trang_thai(kq, ten):
    return next(d for d in kq.cot if d.ten == ten).trang_thai


def test_mau_excel_khu_hoi_khop_100(mp, tmp_path):
    """Xuất mẫu → điền fixture → đọc lại: khớp 100% cột và nhận đúng mẫu/phiên bản."""
    f = sinh_tep(mp, tmp_path / "dl.xlsx", ma_mau=mp.ma, phien_ban=3)
    ch = doc_cau_hinh_tep(f)
    assert ch["ma_mau_phieu"] == mp.ma and ch["phien_ban"] == 3 and ch["ma_cau_truc"] == ma_cau_truc(mp)
    bang = doc_bang_tinh(f, ch["sheet_du_lieu"])
    kq = doi_chieu(mp, bang.tieu_de)
    assert kq.cho_phep and not kq.loi
    assert all(d.trang_thai == KHOP for d in kq.cot)
    assert kq.cot_thua == []
    dl = doc_du_lieu(mp, f)
    assert dl.thong_ke["Số phiếu hợp lệ dùng để tính"] > 0


def test_mau_excel_o_diem_chi_nhan_gia_tri_trong_thang(gv, tmp_path):
    f = tmp_path / "mau.xlsx"
    tao_mau_excel(gv, f, ma_mau="GV", phien_ban=1)
    wb = load_workbook(f)
    ws = wb.worksheets[0]
    assert ws.protection.sheet  # hàng tiêu đề bị khóa
    ds = [dv for dv in ws.data_validations.dataValidation if dv.type == "list" and '"1,2,3,4,5"' == dv.formula1]
    assert ds and ds[0].showErrorMessage
    assert wb["_CauHinh"].sheet_state == "hidden"


def test_thieu_cot_bat_buoc_bi_chan(gv):
    tieu_de = ["Giáo viên", "Bộ môn", "Học kỳ"] + [f"TC{i}" for i in range(1, 16)]  # thiếu TC16
    kq = doi_chieu(gv, tieu_de)
    assert not kq.cho_phep
    assert trang_thai(kq, "TC16") == THIEU
    assert any("TC16" in x for x in kq.loi)


def test_thieu_cot_y_kien_chi_canh_bao(gv):
    tieu_de = ["Giáo viên", "Bộ môn", "Học kỳ"] + [f"TC{i}" for i in range(1, 17)]
    kq = doi_chieu(gv, tieu_de)
    assert kq.cho_phep and kq.canh_bao


def test_thua_cot_duoc_liet_ke_va_bo_qua(gv):
    tieu_de = ["Dấu thời gian", "Giáo viên", "Bộ môn", "Học kỳ"] + [f"TC{i}" for i in range(1, 17)]
    kq = doi_chieu(gv, tieu_de)
    assert kq.cho_phep
    assert [c["ten"] for c in kq.cot_thua] == ["Dấu thời gian"]
    assert kq.anh_xa["cot:Giáo viên"] == 1


def test_khac_khoang_trang_hoa_thuong_dau_hai_cham(gv):
    tieu_de = ["  giáo   VIÊN :", "Bộ môn", "Học kỳ"] + [f"TC{i}" for i in range(1, 17)]
    kq = doi_chieu(gv, tieu_de)
    assert kq.cho_phep
    assert trang_thai(kq, "Giáo viên") == KHOP_CHUAN_HOA


def test_khong_bo_dau_tieng_viet(gv):
    tieu_de = ["Giao vien", "Bộ môn", "Học kỳ"] + [f"TC{i}" for i in range(1, 17)]
    kq = doi_chieu(gv, tieu_de)
    assert not kq.cho_phep
    d = next(d for d in kq.cot if d.ten == "Giáo viên")
    assert d.trang_thai == THIEU and d.goi_y and d.goi_y[0].cot_tep == "Giao vien"  # chỉ là gợi ý


def test_trung_ten_cot_bi_chan(gv):
    tieu_de = ["Giáo viên", "Bộ môn", "Học kỳ", "TC1"] + [f"TC{i}" for i in range(1, 17)]
    kq = doi_chieu(gv, tieu_de)
    assert not kq.cho_phep
    assert trang_thai(kq, "TC1") == TRUNG


def test_khong_tu_ghep_theo_ma_tieu_chi(gv):
    """Bản CLI cũ tự nhận cột '1' thay cho 'TC1'. Quy tắc mới: chỉ gợi ý, phải xác nhận."""
    dn = mau_phieu_sang_dict(gv)
    for t in dn["tieu_chi"]:
        t["cot_du_lieu"] = f"Câu {t['stt']}"
    mp2 = mau_phieu_tu_dict(dn)
    tieu_de = ["Giáo viên", "Bộ môn", "Học kỳ"] + [str(i) for i in range(1, 17)]
    kq = doi_chieu(mp2, tieu_de)
    assert not kq.cho_phep
    d = next(d for d in kq.cot if d.ten == "Câu 1")
    assert d.trang_thai == THIEU and d.goi_y[0].cot_tep == "1" and d.goi_y[0].diem == 100
    bo_ghep = {f"TC{i}": str(i) for i in range(1, 17)}
    kq2 = doi_chieu(mp2, tieu_de, bo_ghep)
    assert kq2.cho_phep and trang_thai(kq2, "Câu 1") == GHEP_TAY


def test_tep_kieu_google_forms_goi_y_theo_noi_dung(gv):
    tieu_de = ["Dấu thời gian", "Giáo viên", "Bộ môn", "Học kỳ"] + [t.noi_dung for t in gv.tieu_chi]
    kq = doi_chieu(gv, tieu_de)
    assert not kq.cho_phep
    for t in gv.tieu_chi:
        d = next(d for d in kq.cot if d.khoa == t.khoa)
        assert d.goi_y and d.goi_y[0].cot_tep == t.noi_dung, t.ma
    bo_ghep = {d.khoa: d.goi_y[0].cot_tep for d in kq.cot if d.trang_thai == THIEU and d.bat_buoc}
    assert doi_chieu(gv, tieu_de, bo_ghep).cho_phep
    # Nhận nhầm mọi gợi ý (kể cả cột ý kiến) → một cột tệp ghép cho hai cột cấu hình → bị chặn.
    bo_ghep_sai = {d.khoa: d.goi_y[0].cot_tep for d in kq.cot if d.trang_thai == THIEU and d.goi_y}
    assert not doi_chieu(gv, tieu_de, bo_ghep_sai).cho_phep


def test_mot_cot_tep_khong_ghep_cho_hai_cot(gv):
    tieu_de = ["Giáo viên", "Bộ môn", "Học kỳ"] + [f"TC{i}" for i in range(1, 17)]
    kq = doi_chieu(gv, tieu_de, {"TC2": "TC1"})
    assert not kq.cho_phep


def test_doc_du_lieu_chan_khi_sai_cot(gv, tmp_path):
    f = sinh_tep(gv, tmp_path / "dl.xlsx")
    wb = load_workbook(f)
    wb.worksheets[0].cell(row=1, column=5).value = "TC2 (sửa)"
    wb.save(f)
    with pytest.raises(LoiDuLieu):
        doc_du_lieu(gv, f)
    assert doi_chieu(gv, doc_bang_tinh(f, "TongHop").tieu_de).cho_phep is False


def test_chuan_hoa_ten_cot_giu_dau():
    assert chuan_hoa_ten_cot(" Học  kỳ: ") == "học kỳ"
    assert chuan_hoa_ten_cot("Hoc ky") != chuan_hoa_ten_cot("Học kỳ")


def test_dict_khu_hoi(mp):
    assert mau_phieu_sang_dict(mau_phieu_tu_dict(mau_phieu_sang_dict(mp))) == mau_phieu_sang_dict(mp)
