"""Tính điểm theo định nghĩa mẫu phiếu và tham số cách tính.

Các mức tổng hợp:
  phiếu → dòng (cá nhân × cột định danh) → cá nhân → đơn vị → trường

* Điểm tiêu chí của dòng  = trung bình điểm quy đổi của các phiếu (bỏ ô trống).
* TB VĐ của dòng          = Σ(w_tc · điểm tc) / Σ w_tc  trong nhóm (bỏ tiêu chí trống).
* TBC của dòng            = "Theo tiêu chí": Σ(w_tc · điểm tc) / Σ w_tc trên các nhóm tính TBC
                            "Theo vấn đề"  : Σ(W_vđ · TB VĐ) / Σ W_vđ trên các nhóm tính TBC
* Gộp dòng (cá nhân/đơn vị/trường): trung bình có trọng số = số phiếu của dòng
  ("Số phiếu") hoặc bằng nhau ("Đều nhau"); chỉ dùng các dòng đủ số phiếu tối thiểu.
* Đơn vị/trường "Các cá nhân": trung bình điểm của từng cá nhân, mỗi người như nhau.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .du_lieu import CA_NHAN, DON_VI, DuLieu
from .mau_phieu import MauPhieu

SO_PHIEU = "Số phiếu"
SO_PHIEU_TINH = "Số phiếu tính TB"
DU_DIEU_KIEN = "_du_dieu_kien"
TBC = "TBC"


@dataclass
class KetQua:
    dong: pd.DataFrame
    ca_nhan: pd.DataFrame
    don_vi: pd.DataFrame
    truong: pd.Series
    cot_chi_so: list[str]          # thứ tự cột điểm: TC..., TB VĐ..., TBC (mọi nhóm)
    cot_dinh_danh: list[str]

    def don_vi_cua(self, ten: str):
        if DON_VI not in self.ca_nhan.columns:
            return None
        return self.ca_nhan.at[ten, DON_VI]


def thu_tu_cot_chi_so(mp: MauPhieu, chi_nhom_hien: bool = False) -> list[str]:
    cot = []
    for n in (mp.nhom_hien if chi_nhom_hien else mp.nhom):
        cot += [t.khoa for t in n.tieu_chi] + [n.khoa]
    return cot + [TBC]


def _tb_trong_so_hang(x: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Trung bình có trọng số theo hàng, bỏ qua NaN (trọng số được chuẩn hóa lại)."""
    co = ~np.isnan(x)
    tu = np.where(co, x, 0.0) @ w
    mau = co.astype(float) @ w
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(mau > 0, tu / mau, np.nan)


def _tb_trong_so_cot(df: pd.DataFrame, cot: list[str], w: np.ndarray) -> pd.Series:
    """Trung bình có trọng số theo cột (gộp nhiều dòng), bỏ qua NaN."""
    x = df[cot].to_numpy(dtype=float)
    co = ~np.isnan(x)
    tu = (np.where(co, x, 0.0) * w[:, None]).sum(axis=0)
    mau = (co * w[:, None]).sum(axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        return pd.Series(np.where(mau > 0, tu / mau, np.nan), index=cot)


def tinh_chi_so_dong(bang: pd.DataFrame, mp: MauPhieu) -> pd.DataFrame:
    """Bổ sung cột TB VĐ và TBC cho bảng đã có điểm TC{stt}."""
    cach_tbc = mp.cach_tinh["cach_tinh_tbc"]
    for n in mp.nhom:
        cot = [t.khoa for t in n.tieu_chi]
        w = np.array([t.trong_so for t in n.tieu_chi], dtype=float)
        bang[n.khoa] = _tb_trong_so_hang(bang[cot].to_numpy(dtype=float), w)
    nhom_tbc = [n for n in mp.nhom if n.tinh_tbc]
    if cach_tbc == "Theo vấn đề":
        cot = [n.khoa for n in nhom_tbc]
        w = np.array([n.trong_so for n in nhom_tbc], dtype=float)
    else:
        tcs = [t for n in nhom_tbc for t in n.tieu_chi]
        cot = [t.khoa for t in tcs]
        w = np.array([t.trong_so for t in tcs], dtype=float)
    bang[TBC] = _tb_trong_so_hang(bang[cot].to_numpy(dtype=float), w)
    return bang


def tinh_diem(dl: DuLieu, mp: MauPhieu) -> KetQua:
    ct = mp.cach_tinh
    tc_cot = [t.khoa for t in mp.tieu_chi]
    cot_chi_so = thu_tu_cot_chi_so(mp)
    phieu = dl.phieu

    # --- Mức dòng -------------------------------------------------------------
    khoa_dong = [CA_NHAN] + [c for c in dl.cot_dinh_danh if c != CA_NHAN]
    g = phieu.groupby(khoa_dong, sort=False, dropna=False)
    dong = g[tc_cot].mean()
    dong.insert(0, SO_PHIEU, g.size())
    if dl.co_don_vi:
        dong.insert(0, DON_VI, g[DON_VI].agg(lambda s: s.value_counts().index[0]))
    dong = tinh_chi_so_dong(dong.reset_index(), mp)
    dong[DU_DIEU_KIEN] = dong[SO_PHIEU] >= ct["so_phieu_toi_thieu"]

    def gop_dong(bang: pd.DataFrame) -> pd.Series:
        bang = bang[bang[DU_DIEU_KIEN]]
        w = (bang[SO_PHIEU].to_numpy(dtype=float) if ct["trong_so_gop_dong"] == "Số phiếu"
             else np.ones(len(bang)))
        s = _tb_trong_so_cot(bang, cot_chi_so, w)
        s[SO_PHIEU_TINH] = int(bang[SO_PHIEU].sum())
        return s

    # --- Mức cá nhân ------------------------------------------------------------
    ca_nhan = pd.DataFrame({ten: gop_dong(b) for ten, b in dong.groupby(CA_NHAN, sort=False)}).T.astype(float)
    ca_nhan[SO_PHIEU] = dong.groupby(CA_NHAN)[SO_PHIEU].sum()
    ca_nhan["Số dòng"] = dong.groupby(CA_NHAN).size()
    if dl.co_don_vi:
        ca_nhan[DON_VI] = phieu.groupby(CA_NHAN)[DON_VI].agg(lambda s: s.value_counts().index[0])

    # --- Mức đơn vị và trường ---------------------------------------------------
    def gop_ca_nhan(bang: pd.DataFrame) -> pd.Series:
        s = bang[cot_chi_so].astype(float).mean(axis=0, skipna=True)
        s[SO_PHIEU_TINH] = int(bang[SO_PHIEU_TINH].sum())
        return s

    theo_ca_nhan = ct["tb_tap_the_tinh_tu"] == "Các cá nhân"
    if dl.co_don_vi:
        if theo_ca_nhan:
            don_vi = pd.DataFrame({dv: gop_ca_nhan(b) for dv, b in ca_nhan.groupby(DON_VI)}).T.astype(float)
        else:
            don_vi = pd.DataFrame({dv: gop_dong(b) for dv, b in dong.groupby(DON_VI)}).T.astype(float)
        don_vi[SO_PHIEU] = dong.groupby(DON_VI)[SO_PHIEU].sum()
        don_vi["Số người"] = ca_nhan.groupby(DON_VI).size()
        don_vi = don_vi.fillna({"Số người": 0})
    else:
        don_vi = pd.DataFrame(columns=cot_chi_so)
    truong = gop_ca_nhan(ca_nhan) if theo_ca_nhan else gop_dong(dong)
    truong[SO_PHIEU] = int(dong[SO_PHIEU].sum())
    truong["Số người"] = len(ca_nhan)

    return KetQua(dong, ca_nhan, don_vi, truong, cot_chi_so, khoa_dong[1:])
