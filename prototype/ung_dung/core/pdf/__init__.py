"""Dựng báo cáo PDF của một người: các trang theo thứ tự cấu hình + tệp đính kèm."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Union

import pandas as pd

from ..du_lieu import CA_NHAN, DuLieu
from ..mau_phieu import MauPhieu, doc_co_khong
from ..tinh_diem import KetQua
from .ghep import ghep_pdf
from .trang import trang_bang_diem, trang_bieu_do, trang_mau_phieu, trang_y_kien

VI_TRI_DINH_KEM = ("dau", "sau_bieu_do", "cuoi")


@dataclass
class TuyChonIn:
    dau_chim: str = ""  # ví dụ "BẢN NHÁP"
    danh_so_trang: bool = False
    mau_phieu_pdf: Optional[bytes] = None  # dựng sẵn một lần cho cả lô
    # (vị trí, tệp) đã lọc theo phạm vi áp dụng cho người này, đúng thứ tự
    dinh_kem: list[tuple[str, Union[bytes, Path]]] = field(default_factory=list)


def dung_bao_cao_ca_nhan(
    mp: MauPhieu, dl: DuLieu, kq: KetQua, yk: pd.DataFrame, ten: str, bien: dict, tuy_chon: Optional[TuyChonIn] = None
) -> bytes:
    tc = tuy_chon or TuyChonIn()
    an_y_kien_trong = doc_co_khong(mp.thong_tin.get("an_trang_y_kien_trong"), True)
    co_y_kien = bool((yk[CA_NHAN] == ten).any()) if not yk.empty else False
    dk = {v: [t for vt, t in tc.dinh_kem if vt == v] for v in VI_TRI_DINH_KEM}

    phan: list[Union[bytes, Path]] = list(dk["dau"])
    da_chen_sau_bd = False
    for trang in mp.thu_tu_trang:
        if trang == "bang_diem":
            phan.append(trang_bang_diem(mp, kq, ten, bien))
        elif trang == "bieu_do":
            phan.append(trang_bieu_do(mp, kq, ten, bien))
            phan += dk["sau_bieu_do"]
            da_chen_sau_bd = True
        elif trang == "y_kien":
            if dl.cot_y_kien and not (an_y_kien_trong and not co_y_kien):
                phan.append(trang_y_kien(mp, dl, yk, ten, bien))
        elif trang == "mau_phieu":
            phan.append(tc.mau_phieu_pdf or trang_mau_phieu(mp))
    if not da_chen_sau_bd:
        phan += dk["sau_bieu_do"]
    phan += dk["cuoi"]
    return ghep_pdf(phan, tc.dau_chim, tc.danh_so_trang)
