"""API thư viện tệp đính kèm (PDF, ảnh)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..cau_hinh import ThuMuc
from ..dich_vu import bao_cao as dv
from ..dich_vu.mau_phieu import LoiNghiepVu, ghi_nhat_ky
from ..kho import TepDinhKem
from . import lay_db, lay_tm, tra_tep

router = APIRouter(tags=["Tệp đính kèm"])


@router.get("/tep-dinh-kem")
def danh_sach(db: Session = Depends(lay_db)):
    return [
        dv.thong_tin_tep(t)
        for t in db.scalars(select(TepDinhKem).where(TepDinhKem.da_xoa.is_(False)).order_by(TepDinhKem.id.desc()))
    ]


@router.post("/tep-dinh-kem")
async def tai_len(
    tep: UploadFile = File(...),
    nhan: str = Form(""),
    mo_ta: str = Form(""),
    db: Session = Depends(lay_db),
    tm: ThuMuc = Depends(lay_tm),
):
    t = dv.luu_tep_dinh_kem(db, tm, await tep.read(), tep.filename or "tep", nhan, mo_ta)
    return dv.thong_tin_tep(t)


@router.get("/tep-dinh-kem/{tep_id}/xem-truoc")
def xem_truoc(tep_id: int, db: Session = Depends(lay_db)):
    t = db.get(TepDinhKem, tep_id)
    if not t:
        raise LoiNghiepVu("Không tìm thấy tệp.", ma=404)
    return tra_tep(dv.pdf_cua_tep(t), f"{t.nhan}.pdf", "application/pdf", False)


@router.delete("/tep-dinh-kem/{tep_id}")
def xoa(tep_id: int, db: Session = Depends(lay_db)):
    t = db.get(TepDinhKem, tep_id)
    if t:
        t.da_xoa = True  # thùng rác; tệp vẫn giữ trên đĩa để khôi phục
        ghi_nhat_ky(db, "Xóa tệp đính kèm", t.nhan)
    return {"ok": True}
