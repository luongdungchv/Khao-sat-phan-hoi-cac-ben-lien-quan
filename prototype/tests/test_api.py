"""Chạy thử đầu-cuối qua API (TestClient, CSDL SQLite tạm): mẫu phiếu → mẫu Excel → nhập → tính → PDF."""

import io
import time
import zipfile

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from pypdf import PdfReader

from tests.fixtures.sinh_du_lieu import sinh_tep
from ung_dung.app import tao_app
from ung_dung.cau_hinh import ThuMuc
from ung_dung.core.dinh_dang import lam_tron
from ung_dung.core.du_lieu import doc_du_lieu
from ung_dung.core.mau_phieu import mau_phieu_tu_dict
from ung_dung.core.tinh_diem import TBC, tinh_diem


@pytest.fixture
def ung_dung(tmp_path):
    app = tao_app(ThuMuc(tmp_path / "du_lieu"))
    app.state.cho_phep_tat = False
    with TestClient(app) as c:
        yield c, tmp_path


def _mau(c, ma):
    return next(m for m in c.get("/api/mau-phieu").json() if m["ma"] == ma)


def _tao_dot(c, pb_id, **kw):
    r = c.post(
        "/api/dot", json={"ten": "Đợt thử", "nam_hoc": "2025-2026", "hoc_ky": "I", "phien_ban_mau_id": pb_id, **kw}
    )
    assert r.status_code == 200, r.text
    return r.json()


def _tai_len(c, dot_id, f):
    with open(f, "rb") as fh:
        r = c.post(f"/api/dot/{dot_id}/tep-du-lieu/kiem-tra-cot", files={"tep": ("du_lieu.xlsx", fh)})
    assert r.status_code == 200, r.text
    return r.json()


def _cho_viec(c, viec_id):
    for _ in range(300):
        v = c.get(f"/api/viec/{viec_id}").json()
        if v["trang_thai"] in ("xong", "loi", "da_huy"):
            return v
        time.sleep(0.1)
    raise AssertionError("Việc nền không xong")


def test_suc_khoe_va_nap_san(ung_dung):
    c, _ = ung_dung
    assert c.get("/api/suc-khoe").json()["ok"]
    assert {m["ma"] for m in c.get("/api/mau-phieu").json()} == {"GV_THPTChuyen", "GVCN_THPTChuyen", "GiangVien_DH"}


def test_dau_cuoi(ung_dung):
    c, tmp = ung_dung
    m = _mau(c, "GV_THPTChuyen")
    pb_id = m["phien_ban_moi"]["id"]
    dot = _tao_dot(c, pb_id, cach_tinh={"Số phiếu tối thiểu của một dòng": 2})

    # Mẫu Excel của đợt → điền dữ liệu giả lập → tải lên: khớp 100%.
    r = c.get(f"/api/dot/{dot['id']}/mau-excel.xlsx")
    assert r.status_code == 200 and load_workbook(io.BytesIO(r.content))["_CauHinh"]["B2"].value == "GV_THPTChuyen"
    pb = c.get(f"/api/phien-ban-mau/{pb_id}").json()
    mp = mau_phieu_tu_dict(pb["dinh_nghia"], {"Số phiếu tối thiểu của một dòng": 2})
    f = sinh_tep(mp, tmp / "dl.xlsx", so_nguoi=6, ma_mau="GV_THPTChuyen", phien_ban=pb["so"])
    kt = _tai_len(c, dot["id"], f)
    assert kt["nhan_dien"]["tu_mau"] and not kt["nhan_dien"]["chan"]
    assert kt["duoc_nhap"] and all(x["trang_thai"] == "khop" for x in kt["doi_chieu"]["cot"])
    r = c.post(
        f"/api/dot/{dot['id']}/tep-du-lieu/xac-nhan", json={"tai_len_id": kt["tai_len_id"], "sheet": kt["sheet"]}
    )
    assert r.status_code == 200, r.text
    assert c.get(f"/api/phien-ban-mau/{pb_id}").json()["khoa"]  # phiên bản đã dùng thì khóa

    # Tính điểm: khớp tính trực tiếp bằng lõi.
    assert c.post(f"/api/dot/{dot['id']}/tinh-diem").status_code == 200
    kq = c.get(f"/api/dot/{dot['id']}/ket-qua").json()
    goc = tinh_diem(doc_du_lieu(mp, f), mp)
    assert kq["truong"]["TBC"] == pytest.approx(goc.truong[TBC])
    for r_ in kq["ca_nhan"]:
        assert r_["TBC"] == pytest.approx(goc.ca_nhan.at[r_["ten"], TBC], nan_ok=True)

    # Ẩn một ý kiến → không xuất hiện trong PDF.
    yk = [y for y in c.get(f"/api/dot/{dot['id']}/y-kien").json()]
    assert yk
    an = yk[0]
    assert c.patch(f"/api/y-kien/{an['id']}", json={"an": True}).json()["an"]
    ten = an["ca_nhan"]
    pdf = c.get(f"/api/dot/{dot['id']}/xem-truoc.pdf", params={"ten": ten})
    assert pdf.status_code == 200
    van_ban = "".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf.content)).pages)
    assert ten.upper() in van_ban and "BẢN NHÁP" in van_ban
    con_lai = [y for y in yk if y["ca_nhan"] == ten and y["noi_dung"] == an["noi_dung"] and y["id"] != an["id"]]
    if not con_lai:
        assert an["noi_dung"] not in van_ban

    # Tệp đính kèm cuối mỗi báo cáo; duyệt đợt → hết dấu chìm; xuất hàng loạt → ZIP.
    with open(f, "rb"):
        pass
    tep_dk = c.post(
        "/api/tep-dinh-kem",
        files={"tep": ("phu_luc.pdf", c.get(f"/api/phien-ban-mau/{pb_id}/xem-truoc.pdf").content)},
        data={"nhan": "Phụ lục"},
    ).json()
    assert c.put(f"/api/dot/{dot['id']}/dinh-kem", json=[{"tep_id": tep_dk["id"], "vi_tri": "cuoi"}]).status_code == 200
    assert c.post(f"/api/dot/{dot['id']}/duyet", json={"duyet": True}).status_code == 200
    viec = _cho_viec(c, c.post(f"/api/dot/{dot['id']}/xuat-pdf").json()["viec_id"])
    assert viec["trang_thai"] == "xong", viec
    z = c.get(f"/api/lan-xuat/{viec['ket_qua']['lan_xuat_id']}/tai.zip")
    ten_tep = zipfile.ZipFile(io.BytesIO(z.content)).namelist()
    assert sum(1 for x in ten_tep if x.endswith(".pdf")) == len(kq["ca_nhan"])
    assert any(x.startswith("TongHop_") for x in ten_tep)
    mot = zipfile.ZipFile(io.BytesIO(z.content)).read(next(x for x in ten_tep if x.endswith(".pdf")))
    assert "BẢN NHÁP" not in "".join(p.extract_text() for p in PdfReader(io.BytesIO(mot)).pages)

    # Đợt đã duyệt: không cho tính lại.
    assert c.post(f"/api/dot/{dot['id']}/tinh-diem").status_code == 409


def test_sai_phien_ban_bi_chan(ung_dung):
    c, tmp = ung_dung
    m = _mau(c, "GVCN_THPTChuyen")
    pb1 = c.get(f"/api/phien-ban-mau/{m['phien_ban_moi']['id']}").json()
    dot1 = _tao_dot(c, pb1["id"])
    f1 = sinh_tep(mau_phieu_tu_dict(pb1["dinh_nghia"]), tmp / "v1.xlsx", ma_mau=m["ma"], phien_ban=pb1["so"])
    kt = _tai_len(c, dot1["id"], f1)
    c.post(f"/api/dot/{dot1['id']}/tep-du-lieu/xac-nhan", json={"tai_len_id": kt["tai_len_id"], "sheet": kt["sheet"]})

    # Phiên bản 1 đã khóa → sửa sẽ tạo phiên bản 2 (thêm TC19).
    dn = pb1["dinh_nghia"]
    dn["tieu_chi"].append(
        {
            "stt": 19,
            "ma": "TC19",
            "noi_dung": "Tiêu chí mới",
            "nhom": dn["nhom"][0]["ma"],
            "trong_so": 1,
            "cot_du_lieu": "TC19",
        }
    )
    pb2 = c.put(f"/api/mau-phieu/{m['id']}/dinh-nghia", json={"dinh_nghia": dn}).json()
    assert pb2["so"] == 2 and pb2["ma_cau_truc"] != pb1["ma_cau_truc"]
    dot2 = _tao_dot(c, pb2["id"])
    kt2 = _tai_len(c, dot2["id"], f1)
    assert kt2["nhan_dien"]["chan"] and "TC19" in kt2["nhan_dien"]["thong_bao"]
    assert not kt2["duoc_nhap"]
    r = c.post(
        f"/api/dot/{dot2['id']}/tep-du-lieu/xac-nhan", json={"tai_len_id": kt2["tai_len_id"], "sheet": kt2["sheet"]}
    )
    assert r.status_code == 409


def test_tep_ngoai_mau_phai_ghep_tay(ung_dung):
    c, tmp = ung_dung
    m = _mau(c, "GV_THPTChuyen")
    pb = c.get(f"/api/phien-ban-mau/{m['phien_ban_moi']['id']}").json()
    dot = _tao_dot(c, pb["id"])
    f = sinh_tep(mau_phieu_tu_dict(pb["dinh_nghia"]), tmp / "gf.xlsx")
    wb = load_workbook(f)
    del wb["_CauHinh"]
    ws = wb.worksheets[0]
    ws.protection.sheet = False
    ws.cell(row=1, column=4).value = "Câu 1"  # đổi tên TC1 như tệp Google Forms
    wb.save(f)
    kt = _tai_len(c, dot["id"], f)
    assert not kt["nhan_dien"]["tu_mau"] and not kt["duoc_nhap"]
    r = c.post(
        f"/api/dot/{dot['id']}/tep-du-lieu/xac-nhan", json={"tai_len_id": kt["tai_len_id"], "sheet": kt["sheet"]}
    )
    assert r.status_code == 409
    kt2 = c.post(
        f"/api/dot/{dot['id']}/tep-du-lieu/kiem-tra-lai",
        json={"tai_len_id": kt["tai_len_id"], "sheet": kt["sheet"], "bo_ghep": {"TC1": "Câu 1"}},
    ).json()
    assert kt2["duoc_nhap"]
    r = c.post(
        f"/api/dot/{dot['id']}/tep-du-lieu/xac-nhan",
        json={
            "tai_len_id": kt["tai_len_id"],
            "sheet": kt["sheet"],
            "bo_ghep": {"TC1": "Câu 1"},
            "ten_bo_ghep": "Google Forms HK1",
        },
    )
    assert r.status_code == 200, r.text
    assert c.get(f"/api/phien-ban-mau/{pb['id']}/bo-ghep-cot").json()[0]["anh_xa"] == {"TC1": "Câu 1"}
    tep_id = r.json()["id"]
    loi = c.get(f"/api/tep-du-lieu/{tep_id}/tep-loi.xlsx")
    assert loi.status_code == 200 and "_CauHinh" not in load_workbook(io.BytesIO(loi.content)).sheetnames
    assert lam_tron(1.25, 1) == "1.3"
