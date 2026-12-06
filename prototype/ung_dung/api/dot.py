"""API đợt khảo sát: tệp dữ liệu (đối chiếu cột, xác nhận), tính điểm, kết quả, ý kiến, báo cáo PDF."""

from __future__ import annotations

import io
import json
import os
from typing import Any, Optional

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..cau_hinh import ThuMuc
from ..core.mau_excel import tao_mau_excel
from ..core.mau_phieu import chuan_hoa_cach_tinh
from ..core.xuat_excel import xuat_excel
from ..dich_vu import bao_cao as dv_bc
from ..dich_vu import dot as dv
from ..dich_vu.mau_phieu import LoiNghiepVu, ghi_nhat_ky, lay_mau_phieu
from ..dich_vu.viec_nen import tao_viec, thong_tin_viec
from ..kho import DinhKemDot, Dot, KetQuaDot, LanXuat, PhienBanMau, TepDuLieu, ViecNen, YKien
from ..kho import MauPhieu as MauPhieuDB
from . import XLSX, lay_db, lay_tm, tra_tep

router = APIRouter(tags=["Đợt khảo sát"])


class TaoDot(BaseModel):
    ten: str
    nam_hoc: str
    hoc_ky: str = ""
    phien_ban_mau_id: int
    cach_tinh: dict[str, Any] = {}
    loc: dict[str, Any] = {}


class SuaDot(BaseModel):
    ten: Optional[str] = None
    nam_hoc: Optional[str] = None
    hoc_ky: Optional[str] = None
    cach_tinh: Optional[dict[str, Any]] = None
    loc: Optional[dict[str, Any]] = None
    dau_chim: Optional[bool] = None
    danh_so_trang: Optional[bool] = None


class DoiTrangThai(BaseModel):
    duyet: bool
    ly_do: str = ""


class XacNhanNhap(BaseModel):
    tai_len_id: str
    sheet: str
    bo_ghep: dict[str, str] = {}
    ten_bo_ghep: str = ""


class KiemTraLai(BaseModel):
    tai_len_id: str
    sheet: Optional[str] = None
    bo_ghep: dict[str, str] = {}


class DinhKemMuc(BaseModel):
    tep_id: int
    vi_tri: str = "cuoi"
    pham_vi: str = "tat_ca"
    gia_tri: list[str] = []


class SuaYKien(BaseModel):
    an: bool


def _dot(db: Session, dot_id: int) -> Dot:
    d = db.get(Dot, dot_id)
    if not d:
        raise LoiNghiepVu("Không tìm thấy đợt khảo sát.", ma=404)
    return d


def _kiem_tra_cach_tinh(ct: dict) -> dict:
    loi: list[str] = []
    kq = chuan_hoa_cach_tinh(ct or {}, loi, "Cách tính của đợt")
    if loi:
        raise LoiNghiepVu("Tham số cách tính không hợp lệ.", loi, ma=422)
    return kq


def _thong_tin_dot(db: Session, d: Dot, day_du: bool = False) -> dict:
    pb = db.get(PhienBanMau, d.phien_ban_mau_id)
    mau = db.get(MauPhieuDB, pb.mau_phieu_id)
    kq = db.get(KetQuaDot, d.id)
    tt: dict[str, Any] = {
        "id": d.id,
        "ten": d.ten,
        "nam_hoc": d.nam_hoc,
        "hoc_ky": d.hoc_ky,
        "trang_thai": d.trang_thai,
        "nhan_trang_thai": dv.TRANG_THAI_DOT.get(d.trang_thai, d.trang_thai),
        "ngay_tao": d.ngay_tao.isoformat(),
        "mau_phieu": {"id": mau.id, "ma": mau.ma, "ten": mau.ten, "phien_ban_id": pb.id, "phien_ban": pb.so},
        "cach_tinh": d.cach_tinh,
        "loc": d.loc,
        "dau_chim": d.dau_chim,
        "danh_so_trang": d.danh_so_trang,
        "ngay_tinh": kq.ngay_tinh.isoformat() if kq else None,
        "so_nguoi": len(kq.du_lieu.get("ca_nhan", [])) if kq else None,
        "tbc_truong": kq.du_lieu.get("truong", {}).get("TBC") if kq else None,
    }
    if day_du:
        mp = lay_mau_phieu(pb, d.cach_tinh)
        tt["cach_tinh_hieu_luc"] = mp.cach_tinh
        tt["tep"] = [
            {
                "id": t.id,
                "ten_goc": t.ten_goc,
                "sheet": t.sheet,
                "tu_mau": t.tu_mau,
                "ngay_tai": t.ngay_tai.isoformat(),
                "thong_ke": t.thong_ke,
                "so_loi": sum(1 for x in t.kiem_tra if x.get("Mức độ") == "Lỗi"),
                "so_canh_bao": sum(1 for x in t.kiem_tra if x.get("Mức độ") == "Cảnh báo"),
                "ghep_tay": len(t.bo_ghep or {}),
            }
            for t in db.scalars(select(TepDuLieu).where(TepDuLieu.dot_id == d.id).order_by(TepDuLieu.id))
        ]
        tt["dinh_kem"] = [
            {
                "id": c.id,
                "tep_id": c.tep_id,
                "vi_tri": c.vi_tri,
                "pham_vi": c.pham_vi,
                "gia_tri": c.gia_tri,
                "thu_tu": c.thu_tu,
            }
            for c in db.scalars(select(DinhKemDot).where(DinhKemDot.dot_id == d.id).order_by(DinhKemDot.thu_tu))
        ]
        tt["lan_xuat"] = [
            {
                "id": x.id,
                "so_tep": x.so_tep,
                "trang_thai": x.trang_thai,
                "thu_muc": x.thu_muc,
                "ngay_tao": x.ngay_tao.isoformat(),
                "viec_id": x.viec_id,
            }
            for x in db.scalars(select(LanXuat).where(LanXuat.dot_id == d.id).order_by(LanXuat.id.desc()))
        ]
    return tt


@router.get("/dot")
def danh_sach(db: Session = Depends(lay_db)):
    return [_thong_tin_dot(db, d) for d in db.scalars(select(Dot).order_by(Dot.id.desc()))]


@router.post("/dot")
def tao(body: TaoDot, db: Session = Depends(lay_db)):
    if not db.get(PhienBanMau, body.phien_ban_mau_id):
        raise LoiNghiepVu("Phiên bản mẫu phiếu không tồn tại.", ma=404)
    d = Dot(
        ten=body.ten,
        nam_hoc=body.nam_hoc,
        hoc_ky=body.hoc_ky,
        phien_ban_mau_id=body.phien_ban_mau_id,
        cach_tinh=_kiem_tra_cach_tinh(body.cach_tinh),
        loc=body.loc,
    )
    db.add(d)
    db.flush()
    ghi_nhat_ky(db, "Tạo đợt", f"Đợt {d.id}", d.ten)
    return _thong_tin_dot(db, d, True)


@router.get("/dot/{dot_id}")
def chi_tiet(dot_id: int, db: Session = Depends(lay_db)):
    return _thong_tin_dot(db, _dot(db, dot_id), True)


@router.patch("/dot/{dot_id}")
def sua(dot_id: int, body: SuaDot, db: Session = Depends(lay_db)):
    d = _dot(db, dot_id)
    thay_so_lieu = body.cach_tinh is not None or body.loc is not None
    if thay_so_lieu:
        dv.kiem_tra_chua_duyet(d)
    for k in ("ten", "nam_hoc", "hoc_ky", "dau_chim", "danh_so_trang", "loc"):
        v = getattr(body, k)
        if v is not None:
            setattr(d, k, v)
    if body.cach_tinh is not None:
        d.cach_tinh = _kiem_tra_cach_tinh(body.cach_tinh)
    if thay_so_lieu and d.trang_thai == "da_tinh":
        d.trang_thai = "da_nhap"  # cần tính lại
    dv.bo_nho_xoa(d.id)
    ghi_nhat_ky(db, "Sửa đợt", f"Đợt {d.id}", json.dumps(body.model_dump(exclude_none=True), ensure_ascii=False))
    return _thong_tin_dot(db, d, True)


@router.post("/dot/{dot_id}/duyet")
def duyet(dot_id: int, body: DoiTrangThai, db: Session = Depends(lay_db)):
    d = _dot(db, dot_id)
    if body.duyet:
        if d.trang_thai != "da_tinh":
            raise LoiNghiepVu("Chỉ duyệt được đợt đã tính điểm.", ma=409)
        d.trang_thai = "da_duyet"
        ghi_nhat_ky(db, "Duyệt đợt", f"Đợt {d.id}", body.ly_do)
    else:
        if not body.ly_do.strip():
            raise LoiNghiepVu("Bỏ duyệt phải ghi lý do.", ma=422)
        d.trang_thai = "da_tinh"
        ghi_nhat_ky(db, "Bỏ duyệt đợt", f"Đợt {d.id}", body.ly_do)
    dv.bo_nho_xoa(d.id)
    return _thong_tin_dot(db, d, True)


@router.delete("/dot/{dot_id}")
def xoa(dot_id: int, db: Session = Depends(lay_db)):
    d = _dot(db, dot_id)
    dv.kiem_tra_chua_duyet(d)
    for t in db.scalars(select(TepDuLieu).where(TepDuLieu.dot_id == d.id)):
        dv.xoa_tep(db, d, t)
    for x in db.scalars(select(LanXuat).where(LanXuat.dot_id == d.id)):
        dv_bc.xoa_lan_xuat(x)
    for bang in (YKien, KetQuaDot, DinhKemDot, LanXuat):
        db.execute(delete(bang).where(bang.dot_id == d.id))
    db.execute(delete(ViecNen).where(ViecNen.dot_id == d.id))
    db.delete(d)
    ghi_nhat_ky(db, "Xóa đợt", f"Đợt {dot_id}", d.ten)
    return {"ok": True}


@router.get("/dot/{dot_id}/mau-excel.xlsx")
def mau_excel_cua_dot(dot_id: int, db: Session = Depends(lay_db)):
    """Mẫu Excel nhập liệu đúng phiên bản của đợt; điền sẵn danh mục từ dữ liệu đã nhập (nếu có)."""
    d = _dot(db, dot_id)
    mp, pb, mau = dv.mau_phieu_cua_dot(db, d)
    danh_muc = None
    kq = db.get(KetQuaDot, d.id)
    if kq:
        danh_muc = {
            "ca_nhan": [r["ten"] for r in kq.du_lieu.get("ca_nhan", [])],
            "don_vi": [r["ten"] for r in kq.du_lieu.get("don_vi", [])],
        }
    buf = io.BytesIO()
    tao_mau_excel(mp, buf, ma_mau=mau.ma, phien_ban=pb.so, danh_muc=danh_muc)
    return tra_tep(buf.getvalue(), f"MauNhapLieu_{mau.ma}_v{pb.so}.xlsx", XLSX)


# --- Tệp dữ liệu ----------------------------------------------------------------


@router.post("/dot/{dot_id}/tep-du-lieu/kiem-tra-cot")
async def kiem_tra_cot(
    dot_id: int,
    tep: UploadFile = File(...),
    sheet: str = Form(""),
    db: Session = Depends(lay_db),
    tm: ThuMuc = Depends(lay_tm),
):
    """Bước 1–3: tải tệp lên vùng chờ, nhận diện mẫu/phiên bản, trả bảng đối chiếu cột."""
    d = _dot(db, dot_id)
    tai_len_id = dv.luu_tep_cho(tm, await tep.read(), tep.filename or "du_lieu.xlsx")
    return dv.kiem_tra_cot(db, tm, d, tai_len_id, sheet or None, None)


@router.post("/dot/{dot_id}/tep-du-lieu/kiem-tra-lai")
def kiem_tra_lai(dot_id: int, body: KiemTraLai, db: Session = Depends(lay_db), tm: ThuMuc = Depends(lay_tm)):
    """Bước 3–4: đổi sheet hoặc thử bộ ghép cột mà không phải tải lại tệp."""
    return dv.kiem_tra_cot(db, tm, _dot(db, dot_id), body.tai_len_id, body.sheet, body.bo_ghep)


@router.post("/dot/{dot_id}/tep-du-lieu/xac-nhan")
def xac_nhan(dot_id: int, body: XacNhanNhap, db: Session = Depends(lay_db), tm: ThuMuc = Depends(lay_tm)):
    t = dv.xac_nhan_nhap(db, tm, _dot(db, dot_id), body.tai_len_id, body.sheet, body.bo_ghep, body.ten_bo_ghep)
    return {"id": t.id, "thong_ke": t.thong_ke, "kiem_tra": t.kiem_tra[:200]}


@router.get("/tep-du-lieu/{tep_id}/kiem-tra")
def kiem_tra_tep(tep_id: int, db: Session = Depends(lay_db)):
    t = db.get(TepDuLieu, tep_id)
    if not t:
        raise LoiNghiepVu("Không tìm thấy tệp.", ma=404)
    return {"id": t.id, "ten_goc": t.ten_goc, "thong_ke": t.thong_ke, "kiem_tra": t.kiem_tra, "doi_chieu": t.doi_chieu}


@router.delete("/tep-du-lieu/{tep_id}")
def xoa_tep(tep_id: int, db: Session = Depends(lay_db)):
    t = db.get(TepDuLieu, tep_id)
    if not t:
        raise LoiNghiepVu("Không tìm thấy tệp.", ma=404)
    d = _dot(db, t.dot_id)
    dv.xoa_tep(db, d, t)
    if d.trang_thai == "da_tinh":
        d.trang_thai = "da_nhap"
    return {"ok": True}


@router.get("/tep-du-lieu/{tep_id}/tep-loi.xlsx")
def tep_loi(tep_id: int, db: Session = Depends(lay_db), tm: ThuMuc = Depends(lay_tm)):
    t = db.get(TepDuLieu, tep_id)
    if not t:
        raise LoiNghiepVu("Không tìm thấy tệp.", ma=404)
    dich = tm.cho / f"loi_{t.id}.xlsx"
    dv.tep_loi(db, t, dich)
    du_lieu = dich.read_bytes()
    dich.unlink(missing_ok=True)
    return tra_tep(du_lieu, f"Loi_{t.ten_goc}", XLSX)


# --- Tính điểm và kết quả ----------------------------------------------------------


@router.post("/dot/{dot_id}/tinh-diem")
def tinh_diem(dot_id: int, db: Session = Depends(lay_db)):
    return dv.tinh_diem_dot(db, _dot(db, dot_id))


@router.get("/dot/{dot_id}/ket-qua")
def ket_qua(dot_id: int, db: Session = Depends(lay_db)):
    kq = db.get(KetQuaDot, _dot(db, dot_id).id)
    if not kq:
        raise LoiNghiepVu("Đợt chưa được tính điểm.", ma=404)
    return {**kq.du_lieu, "ngay_tinh": kq.ngay_tinh.isoformat()}


@router.get("/dot/{dot_id}/tong-hop.xlsx")
def tong_hop(dot_id: int, db: Session = Depends(lay_db)):
    d = _dot(db, dot_id)
    bo = dv.lay_bo_ket_qua(db, d)
    buf = io.BytesIO()
    xuat_excel(buf, bo.mp, bo.dl, bo.kq, bo.yk, {"Đợt": d.ten, "Năm học": d.nam_hoc, "Học kỳ": d.hoc_ky})
    return tra_tep(buf.getvalue(), f"TongHop_dot{d.id}.xlsx", XLSX)


@router.get("/dot/{dot_id}/y-kien")
def y_kien(dot_id: int, db: Session = Depends(lay_db)):
    return [
        {
            "id": y.id,
            "ca_nhan": y.ca_nhan,
            "don_vi": y.don_vi,
            "cau_hoi": y.cau_hoi,
            "kem": y.kem,
            "noi_dung": y.noi_dung,
            "an": y.an,
        }
        for y in db.scalars(select(YKien).where(YKien.dot_id == dot_id).order_by(YKien.don_vi, YKien.ca_nhan))
    ]


@router.patch("/y-kien/{yk_id}")
def sua_y_kien(yk_id: int, body: SuaYKien, db: Session = Depends(lay_db)):
    y = db.get(YKien, yk_id)
    if not y:
        raise LoiNghiepVu("Không tìm thấy ý kiến.", ma=404)
    dv.kiem_tra_chua_duyet(_dot(db, y.dot_id))
    y.an = body.an
    dv.bo_nho_xoa(y.dot_id)
    ghi_nhat_ky(db, "Ẩn ý kiến" if body.an else "Hiện ý kiến", f"Đợt {y.dot_id}", f"{y.ca_nhan}: {y.noi_dung[:80]}")
    return {"id": y.id, "an": y.an}


# --- Báo cáo PDF ------------------------------------------------------------------


@router.get("/dot/{dot_id}/xem-truoc.pdf")
def xem_truoc(dot_id: int, ten: str, db: Session = Depends(lay_db)):
    return tra_tep(dv_bc.pdf_mot_nguoi(db, _dot(db, dot_id), ten), f"{ten}.pdf", "application/pdf", False)


@router.put("/dot/{dot_id}/dinh-kem")
def luu_dinh_kem(dot_id: int, ds: list[DinhKemMuc], db: Session = Depends(lay_db)):
    d = _dot(db, dot_id)
    for m in ds:
        if m.vi_tri not in ("dau", "sau_bieu_do", "cuoi") or m.pham_vi not in ("tat_ca", "don_vi", "ca_nhan"):
            raise LoiNghiepVu("Vị trí hoặc phạm vi đính kèm không hợp lệ.", ma=422)
    db.execute(delete(DinhKemDot).where(DinhKemDot.dot_id == d.id))
    for i, m in enumerate(ds):
        db.add(
            DinhKemDot(dot_id=d.id, tep_id=m.tep_id, vi_tri=m.vi_tri, pham_vi=m.pham_vi, gia_tri=m.gia_tri, thu_tu=i)
        )
    ghi_nhat_ky(db, "Cấu hình đính kèm", f"Đợt {d.id}", f"{len(ds)} tệp")
    return _thong_tin_dot(db, d, True)["dinh_kem"]


@router.post("/dot/{dot_id}/xuat-pdf")
def xuat_pdf(dot_id: int, request: Request, db: Session = Depends(lay_db)):
    d = _dot(db, dot_id)
    dv.lay_bo_ket_qua(db, d)  # báo lỗi ngay nếu chưa tính điểm
    tm = request.app.state.tm
    viec_id = tao_viec(
        request.app.state.tao_session, "xuat_pdf", d.id, lambda s, td: dv_bc.xuat_hang_loat(s, tm, dot_id, td)
    )
    return {"viec_id": viec_id}


@router.get("/viec/{viec_id}")
def viec(viec_id: int, db: Session = Depends(lay_db)):
    v = db.get(ViecNen, viec_id)
    if not v:
        raise LoiNghiepVu("Không tìm thấy việc.", ma=404)
    return thong_tin_viec(v)


@router.post("/viec/{viec_id}/huy")
def huy(viec_id: int):
    from ..dich_vu.viec_nen import huy_viec

    return {"ok": huy_viec(viec_id)}


@router.get("/lan-xuat/{lan_id}/tai.zip")
def tai_zip(lan_id: int, db: Session = Depends(lay_db)):
    x = db.get(LanXuat, lan_id)
    if not x or x.trang_thai != "xong":
        raise LoiNghiepVu("Lần xuất chưa hoàn tất.", ma=404)
    p = dv_bc.tao_zip(x)
    return FileResponse(p, filename=p.name, media_type="application/zip")


@router.post("/lan-xuat/{lan_id}/mo-thu-muc")
def mo_thu_muc(lan_id: int, db: Session = Depends(lay_db)):
    x = db.get(LanXuat, lan_id)
    if not x:
        raise LoiNghiepVu("Không tìm thấy lần xuất.", ma=404)
    if hasattr(os, "startfile"):
        os.startfile(x.thu_muc)  # noqa: S606 — mở File Explorer trên chính máy này
    return {"ok": True, "thu_muc": x.thu_muc}
