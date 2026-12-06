"""Định dạng hiển thị: làm tròn, tiêu đề có biến, tên file."""

from __future__ import annotations

import math
import re
from decimal import ROUND_HALF_UP, Decimal

from .mau_phieu import MauPhieu
from .tinh_diem import TBC


def lam_tron(x, so_le: int = 1) -> str:
    """Làm tròn kiểu thông thường (0.05 → 0.1), không phải kiểu ngân hàng."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return ""
    mau = Decimal(1).scaleb(-int(so_le))
    return str(Decimal(str(float(x))).quantize(mau, rounding=ROUND_HALF_UP))


class _BienAnToan(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def dien_bien(mau_chuoi: str, **bien) -> str:
    return (mau_chuoi or "").format_map(_BienAnToan(bien))


def bien_bao_cao(mp: MauPhieu, nam_hoc: str, hoc_ky: str, ten: str = "", don_vi: str = "") -> dict:
    hk = (hoc_ky or "").strip()
    ky = f"HỌC KÌ {hk.upper()}, NĂM HỌC {nam_hoc}" if hk else f"NĂM HỌC {nam_hoc}"
    return {
        "TEN": ten,
        "TEN_HOA": ten.upper(),
        "DON_VI": don_vi or "",
        "DON_VI_HOA": (don_vi or "").upper(),
        "NAM_HOC": nam_hoc or "",
        "HOC_KY": hk,
        "KY_BAO_CAO": ky,
        "NGUOI_DANH_GIA": mp.thong_tin["nguoi_danh_gia"],
        "NGUOI_DANH_GIA_HOA": mp.thong_tin["nguoi_danh_gia"].upper(),
        "DOI_TUONG": mp.thong_tin["doi_tuong"],
        "DOI_TUONG_HOA": mp.thong_tin["doi_tuong"].upper(),
    }


def ten_hien_thi(mp: MauPhieu) -> dict:
    """Khóa cột nội bộ → tiêu đề hiển thị."""
    ten = {t.khoa: t.ma for t in mp.tieu_chi}
    ten.update({n.khoa: f"TB {n.ma}" for n in mp.nhom})
    ten[TBC] = mp.thong_tin.get("nhan_tbc") or "TB"
    return ten


def nhom_cua_cot(mp: MauPhieu) -> dict:
    """Khóa cột nội bộ → nhóm VĐ (để tô màu)."""
    kq = {}
    for n in mp.nhom:
        for t in n.tieu_chi:
            kq[t.khoa] = n
        kq[n.khoa] = n
    return kq


def ten_file_an_toan(ten: str, toi_da: int = 120) -> str:
    s = re.sub(r'[\\/:*?"<>|\[\]]', "_", ten).strip().strip(".")
    s = re.sub(r"\s+", "_", s)
    return (s or "khong_ten")[:toi_da]


def ten_sheet_an_toan(ten: str, da_dung: set) -> str:
    goc = re.sub(r"[\\/:*?\[\]]", "", ten).strip()[:31] or "Sheet"
    s, i = goc, 2
    while s.lower() in da_dung:
        hau_to = f"_{i}"
        s, i = goc[: 31 - len(hau_to)] + hau_to, i + 1
    da_dung.add(s.lower())
    return s
