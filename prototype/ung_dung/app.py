"""Tạo ứng dụng FastAPI: CSDL, API /api/*, phục vụ giao diện React đã build."""

from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .cau_hinh import THU_MUC_STATIC, ThuMuc, thu_muc_mac_dinh
from .core.du_lieu import LoiDuLieu
from .core.mau_phieu import LoiMauPhieu
from .dich_vu.mau_phieu import LoiNghiepVu, nap_mau_mac_dinh
from .kho import nang_cap, tao_engine, tao_session_factory

SO_BAN_SAO_LUU = 30


def sao_luu_csdl(tm: ThuMuc, ly_do: str = "khoi_dong") -> Optional[Path]:
    if not tm.db.exists():
        return None
    dich = tm.sao_luu / f"khaosat_{datetime.now():%Y%m%d_%H%M%S}_{ly_do}.db"
    import sqlite3

    with sqlite3.connect(tm.db) as nguon, sqlite3.connect(dich) as dst:
        nguon.backup(dst)
    cu = sorted(tm.sao_luu.glob("khaosat_*.db"))
    for p in cu[:-SO_BAN_SAO_LUU]:
        p.unlink(missing_ok=True)
    return dich


def tao_app(tm: Optional[ThuMuc] = None, sao_luu: bool = False) -> FastAPI:
    tm = tm or thu_muc_mac_dinh()
    tm.tao()
    if sao_luu:
        sao_luu_csdl(tm)
    engine = tao_engine(tm.db)
    nang_cap(engine)
    tao_session = tao_session_factory(engine)
    with tao_session() as db:
        nap_mau_mac_dinh(db)

    app = FastAPI(title="Khảo sát phản hồi – API nội bộ", version="0.1.0")
    app.state.tm = tm
    app.state.tao_session = tao_session
    app.state.engine = engine

    @app.exception_handler(LoiNghiepVu)
    async def _loi_nv(_: Request, e: LoiNghiepVu):
        return JSONResponse(status_code=e.ma, content={"thong_bao": e.thong_bao, "chi_tiet": e.chi_tiet})

    @app.exception_handler(LoiMauPhieu)
    async def _loi_mp(_: Request, e: LoiMauPhieu):
        return JSONResponse(
            status_code=422, content={"thong_bao": "Định nghĩa mẫu phiếu chưa hợp lệ.", "chi_tiet": e.loi}
        )

    @app.exception_handler(LoiDuLieu)
    async def _loi_dl(_: Request, e: LoiDuLieu):
        return JSONResponse(status_code=422, content={"thong_bao": str(e), "chi_tiet": []})

    from .api import dinh_kem, dot, he_thong, mau_phieu

    for r in (mau_phieu.router, dot.router, dinh_kem.router, he_thong.router):
        app.include_router(r, prefix="/api")

    # Giao diện: tệp tĩnh + trả index.html cho mọi đường dẫn không phải /api (SPA).
    if (THU_MUC_STATIC / "assets").exists():
        app.mount("/assets", StaticFiles(directory=THU_MUC_STATIC / "assets"), name="assets")

    @app.get("/{duong_dan:path}", include_in_schema=False)
    async def spa(duong_dan: str):
        if duong_dan.startswith("api/"):
            return JSONResponse(status_code=404, content={"thong_bao": "Không có API này."})
        tep = (THU_MUC_STATIC / duong_dan).resolve()
        if duong_dan and tep.is_file() and THU_MUC_STATIC.resolve() in tep.parents:
            return FileResponse(tep)
        index = THU_MUC_STATIC / "index.html"
        if index.exists():
            return FileResponse(index)
        return JSONResponse({"thong_bao": "Chưa build giao diện (frontend). Chạy: npm run build trong frontend/."})

    return app


def xoa_thu_muc_tam(tm: ThuMuc) -> None:
    shutil.rmtree(tm.cho, ignore_errors=True)
    tm.cho.mkdir(parents=True, exist_ok=True)
