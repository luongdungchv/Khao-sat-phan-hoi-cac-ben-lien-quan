"""API hệ thống: sức khỏe, cài đặt, sao lưu, nhật ký, tắt phần mềm."""

from __future__ import annotations

import os
import signal
import threading

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..cau_hinh import PHIEN_BAN_UNG_DUNG, ThuMuc
from ..kho import NhatKy
from . import lay_db, lay_tm

router = APIRouter(tags=["Hệ thống"])


@router.get("/suc-khoe")
def suc_khoe():
    return {"ok": True, "ung_dung": "khaosat", "phien_ban": PHIEN_BAN_UNG_DUNG}


@router.get("/cai-dat")
def cai_dat(tm: ThuMuc = Depends(lay_tm)):
    ban_sao = sorted(tm.sao_luu.glob("khaosat_*.db"), reverse=True)
    return {
        "thu_muc_du_lieu": str(tm.goc),
        "csdl": str(tm.db),
        "phien_ban": PHIEN_BAN_UNG_DUNG,
        "sao_luu": [{"ten": p.name, "kich_thuoc": p.stat().st_size} for p in ban_sao[:30]],
    }


@router.post("/he-thong/sao-luu")
def sao_luu(tm: ThuMuc = Depends(lay_tm)):
    from ..app import sao_luu_csdl

    p = sao_luu_csdl(tm, "thu_cong")
    return {"ok": True, "tep": p.name if p else None}


@router.get("/nhat-ky")
def nhat_ky(db: Session = Depends(lay_db)):
    return [
        {
            "id": x.id,
            "thoi_diem": x.thoi_diem.isoformat(),
            "thao_tac": x.thao_tac,
            "doi_tuong": x.doi_tuong,
            "chi_tiet": x.chi_tiet,
        }
        for x in db.scalars(select(NhatKy).order_by(NhatKy.id.desc()).limit(300))
    ]


@router.post("/he-thong/tat")
def tat(request: Request):
    """Tắt backend (nút "Tắt phần mềm"). Trả lời trước rồi mới dừng tiến trình."""
    if getattr(request.app.state, "cho_phep_tat", True):
        threading.Timer(0.5, lambda: os.kill(os.getpid(), signal.SIGINT)).start()
    return {"ok": True}
