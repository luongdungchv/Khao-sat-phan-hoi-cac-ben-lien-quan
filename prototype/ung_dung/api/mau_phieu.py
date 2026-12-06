"""API mẫu phiếu, phiên bản, mẫu Excel nhập liệu, bộ ghép cột."""

from __future__ import annotations

import io
from typing import Any, Optional

from fastapi import APIRouter, Depends, File, UploadFile
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..core.mau_excel import tao_mau_excel
from ..core.mau_phieu import TRUONG_THONG_TIN, ghi_mau_phieu, mau_phieu_tu_dict
from ..core.pdf.trang import trang_mau_phieu
from ..dich_vu import mau_phieu as dv
from ..dich_vu.mau_phieu import LoiNghiepVu
from ..kho import BoGhepCot, Dot, PhienBanMau
from ..kho import MauPhieu as MauPhieuDB
from . import XLSX, lay_db, tra_tep

router = APIRouter(tags=["Mẫu phiếu"])


class TaoMau(BaseModel):
    ma: str
    tu_phien_ban_id: Optional[int] = None


class LuuDinhNghia(BaseModel):
    dinh_nghia: dict[str, Any]
    ghi_chu: str = ""


class KiemTraDinhNghia(BaseModel):
    dinh_nghia: dict[str, Any]


def _mau(db: Session, mau_id: int) -> MauPhieuDB:
    m = db.get(MauPhieuDB, mau_id)
    if not m or m.da_xoa:
        raise LoiNghiepVu("Không tìm thấy mẫu phiếu.", ma=404)
    return m


def _pb(db: Session, pb_id: int) -> tuple[PhienBanMau, MauPhieuDB]:
    pb = db.get(PhienBanMau, pb_id)
    if not pb:
        raise LoiNghiepVu("Không tìm thấy phiên bản mẫu phiếu.", ma=404)
    return pb, db.get(MauPhieuDB, pb.mau_phieu_id)


@router.get("/tham-so")
def tham_so():
    """Danh mục trường thông tin và tham số cách tính (để giao diện dựng biểu mẫu)."""
    return {
        "thong_tin": [
            {"khoa": k, "nhan": n, "bat_buoc": bb, "mac_dinh": md, "huong_dan": hd}
            for k, n, bb, md, hd in TRUONG_THONG_TIN
        ],
        "cach_tinh": dv.tham_so_cach_tinh(),
    }


@router.get("/mau-phieu")
def danh_sach(db: Session = Depends(lay_db)):
    kq = []
    for m in db.scalars(select(MauPhieuDB).where(MauPhieuDB.da_xoa.is_(False)).order_by(MauPhieuDB.ma)):
        pb = dv.phien_ban_moi_nhat(db, m.id)
        so_pb = db.scalar(select(func.count(PhienBanMau.id)).where(PhienBanMau.mau_phieu_id == m.id))
        so_dot = db.scalar(
            select(func.count(Dot.id))
            .join(PhienBanMau, Dot.phien_ban_mau_id == PhienBanMau.id)
            .where(PhienBanMau.mau_phieu_id == m.id)
        )
        kq.append(
            {
                "id": m.id,
                "ma": m.ma,
                "ten": m.ten,
                "so_phien_ban": so_pb,
                "so_dot": so_dot,
                "phien_ban_moi": {
                    "id": pb.id,
                    "so": pb.so,
                    "khoa": pb.khoa,
                    "ma_cau_truc": pb.ma_cau_truc,
                    "so_tieu_chi": len(pb.dinh_nghia.get("tieu_chi", [])),
                    "so_nhom": len(pb.dinh_nghia.get("nhom", [])),
                    "ngay_tao": pb.ngay_tao.isoformat(),
                },
            }
        )
    return kq


@router.post("/mau-phieu")
def tao(body: TaoMau, db: Session = Depends(lay_db)):
    if body.tu_phien_ban_id:
        goc, _ = _pb(db, body.tu_phien_ban_id)
        dn = {**goc.dinh_nghia, "thong_tin": {**goc.dinh_nghia["thong_tin"], "ma_phieu": body.ma}}
        mp = mau_phieu_tu_dict(dn)
    else:
        mp = dv.mau_trang(body.ma)
    pb = dv.tao_mau_phieu(db, mp, "Sao chép" if body.tu_phien_ban_id else "Tạo mới (mẫu trắng)")
    return {"id": pb.mau_phieu_id, "phien_ban_id": pb.id}


@router.post("/mau-phieu/nhap-excel")
async def nhap_excel(tep: UploadFile = File(...), db: Session = Depends(lay_db)):
    pb = dv.nhap_excel(db, await tep.read(), tep.filename or "tệp")
    return {"id": pb.mau_phieu_id, "phien_ban_id": pb.id, "so": pb.so}


@router.get("/mau-phieu/{mau_id}")
def chi_tiet(mau_id: int, db: Session = Depends(lay_db)):
    m = _mau(db, mau_id)
    ds = db.scalars(select(PhienBanMau).where(PhienBanMau.mau_phieu_id == m.id).order_by(PhienBanMau.so.desc()))
    return {
        "id": m.id,
        "ma": m.ma,
        "ten": m.ten,
        "phien_ban": [
            {
                "id": p.id,
                "so": p.so,
                "khoa": p.khoa,
                "ghi_chu": p.ghi_chu,
                "ma_cau_truc": p.ma_cau_truc,
                "ngay_tao": p.ngay_tao.isoformat(),
            }
            for p in ds
        ],
    }


@router.delete("/mau-phieu/{mau_id}")
def xoa(mau_id: int, db: Session = Depends(lay_db)):
    m = _mau(db, mau_id)
    m.da_xoa = True  # thùng rác: chỉ đánh dấu
    dv.ghi_nhat_ky(db, "Xóa mẫu phiếu", m.ma)
    return {"ok": True}


@router.put("/mau-phieu/{mau_id}/dinh-nghia")
def luu(mau_id: int, body: LuuDinhNghia, db: Session = Depends(lay_db)):
    pb = dv.luu_dinh_nghia(db, _mau(db, mau_id), body.dinh_nghia, body.ghi_chu)
    db.flush()
    return dv.thong_tin_phien_ban(pb, _mau(db, mau_id))


@router.post("/mau-phieu/kiem-tra")
def kiem_tra(body: KiemTraDinhNghia):
    mp = mau_phieu_tu_dict(body.dinh_nghia)
    return {"hop_le": True, "canh_bao": mp.canh_bao, "cong_thuc": dv.cong_thuc_bang_loi(mp)}


@router.get("/phien-ban-mau/{pb_id}")
def phien_ban(pb_id: int, db: Session = Depends(lay_db)):
    pb, m = _pb(db, pb_id)
    return dv.thong_tin_phien_ban(pb, m)


@router.get("/phien-ban-mau/{pb_id}/xem-truoc.pdf")
def xem_truoc(pb_id: int, db: Session = Depends(lay_db)):
    pb, m = _pb(db, pb_id)
    return tra_tep(trang_mau_phieu(dv.lay_mau_phieu(pb)), f"MauPhieu_{m.ma}_v{pb.so}.pdf", "application/pdf", False)


@router.get("/phien-ban-mau/{pb_id}/mau-excel.xlsx")
def mau_excel(pb_id: int, db: Session = Depends(lay_db)):
    pb, m = _pb(db, pb_id)
    buf = io.BytesIO()
    tao_mau_excel(dv.lay_mau_phieu(pb), buf, ma_mau=m.ma, phien_ban=pb.so)
    return tra_tep(buf.getvalue(), f"MauNhapLieu_{m.ma}_v{pb.so}.xlsx", XLSX)


@router.get("/phien-ban-mau/{pb_id}/dinh-nghia.xlsx")
def dinh_nghia_excel(pb_id: int, db: Session = Depends(lay_db)):
    pb, m = _pb(db, pb_id)
    buf = io.BytesIO()
    ghi_mau_phieu(pb.dinh_nghia, buf)
    return tra_tep(buf.getvalue(), f"{m.ma}.xlsx", XLSX)


@router.get("/phien-ban-mau/{pb_id}/bo-ghep-cot")
def ds_bo_ghep(pb_id: int, db: Session = Depends(lay_db)):
    return [
        {"id": b.id, "ten": b.ten, "anh_xa": b.anh_xa, "ngay_tao": b.ngay_tao.isoformat()}
        for b in db.scalars(select(BoGhepCot).where(BoGhepCot.phien_ban_mau_id == pb_id))
    ]


@router.delete("/bo-ghep-cot/{bg_id}")
def xoa_bo_ghep(bg_id: int, db: Session = Depends(lay_db)):
    b = db.get(BoGhepCot, bg_id)
    if b:
        db.delete(b)
    return {"ok": True}
