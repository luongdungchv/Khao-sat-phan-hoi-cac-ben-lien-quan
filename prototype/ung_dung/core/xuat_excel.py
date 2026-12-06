"""Xuất file Excel tổng hợp."""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .dinh_dang import nhom_cua_cot, ten_hien_thi, ten_sheet_an_toan
from .du_lieu import CA_NHAN, CAU_HOI, DON_VI, Y_KIEN, DuLieu
from .mau_phieu import MauPhieu, mo_ta_cach_tinh
from .tinh_diem import DU_DIEU_KIEN, SO_PHIEU, SO_PHIEU_TINH, KetQua

_VIEN = Border(*(Side(style="thin", color="A6A6A6"),) * 4)
_NEN_TIEU_DE = "B7DEE8"
_NEN_TBC = "C4BD97"
_NEN_DONG_TB = "F2F2F2"


def khoa_tu_nhien(s) -> list:
    return [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", str(s))]


def sap_xep_dong(dong: pd.DataFrame, cot: list[str]) -> pd.DataFrame:
    if dong.empty:
        return dong
    khoa = dong[cot].astype(str).apply(lambda r: [khoa_tu_nhien(v) for v in r], axis=1)
    return dong.loc[sorted(dong.index, key=lambda i: khoa[i])]


class _Bang:
    """Ghi một bảng có định dạng vào worksheet."""

    def __init__(self, ws, so_le: int):
        self.ws = ws
        self.dd_so = "0" if so_le == 0 else "0." + "0" * so_le

    def ghi(self, cot: list[tuple], dong: list[list], dong_dam: int = 0, dong_bat_dau: int = 1):
        """cot = [(tiêu đề, màu nền tiêu đề, là cột điểm)]; dong_dam = số dòng cuối in đậm."""
        ws, r0 = self.ws, dong_bat_dau
        for j, (td, mau, _) in enumerate(cot, start=1):
            c = ws.cell(row=r0, column=j, value=td)
            c.font = Font(bold=True)
            c.fill = PatternFill("solid", fgColor=(mau or _NEN_TIEU_DE).lstrip("#"))
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            c.border = _VIEN
        for i, gia_tri in enumerate(dong, start=r0 + 1):
            dam = i > r0 + len(dong) - dong_dam
            for j, v in enumerate(gia_tri, start=1):
                if isinstance(v, float) and np.isnan(v):
                    v = None
                if isinstance(v, (np.integer,)):
                    v = int(v)
                if isinstance(v, (np.floating,)):
                    v = float(v)
                c = ws.cell(row=i, column=j, value=v)
                c.border = _VIEN
                if cot[j - 1][2]:
                    c.number_format = self.dd_so
                    c.alignment = Alignment(horizontal="center")
                if dam:
                    c.font = Font(bold=True)
                    c.fill = PatternFill("solid", fgColor=_NEN_DONG_TB)
        for j, (td, _, la_so) in enumerate(cot, start=1):
            if la_so:
                rong = max(6, len(str(td)) + 2)
            else:
                dai = [len(str(td))] + [len(str(d[j - 1])) for d in dong if d[j - 1] is not None]
                rong = min(60, max(10, max(dai) + 2))
            ws.column_dimensions[get_column_letter(j)].width = rong
        ws.freeze_panes = ws.cell(row=r0 + 1, column=1)


def xuat_excel(duong_dan: Path, mp: MauPhieu, dl: DuLieu, kq: KetQua, yk: pd.DataFrame, thong_tin_dot: dict):
    wb = Workbook()
    wb.remove(wb.active)
    da_dung: set = set()
    so_le = int(mp.cach_tinh["so_chu_so_thap_phan"])
    ten = ten_hien_thi(mp)
    nhom_cot = nhom_cua_cot(mp)
    nhan_cn = mp.thong_tin["nhan_ca_nhan"] or "Cá nhân"
    nhan_dv = mp.thong_tin["nhan_don_vi"] or "Đơn vị"
    cot_dd = kq.cot_dinh_danh
    dv_rieng = dl.co_don_vi and dl.cot_don_vi not in cot_dd

    cot_diem = [(ten[k], nhom_cot[k].mau if k in nhom_cot else _NEN_TBC, True) for k in kq.cot_chi_so]

    def tao_sheet(ten_sheet: str):
        return wb.create_sheet(ten_sheet_an_toan(ten_sheet, da_dung))

    # --- TongHop và mỗi đơn vị một sheet --------------------------------------
    cot_dong = (
        ([(nhan_dv, None, False)] if dv_rieng else [])
        + [(nhan_cn, None, False)]
        + [(c, None, False) for c in cot_dd]
        + [(SO_PHIEU, None, False)]
        + cot_diem
        + [("Ghi chú", None, False)]
    )
    ghi_chu_it = f"Dưới {int(mp.cach_tinh['so_phieu_toi_thieu'])} phiếu: không tính vào TB"
    dong = sap_xep_dong(kq.dong, ([DON_VI] if dl.co_don_vi else []) + [CA_NHAN] + cot_dd)

    def hang_dong(r) -> list:
        return (
            ([r[DON_VI]] if dv_rieng else [])
            + [r[CA_NHAN]]
            + [r[c] for c in cot_dd]
            + [int(r[SO_PHIEU])]
            + [r[k] for k in kq.cot_chi_so]
            + ["" if r[DU_DIEU_KIEN] else ghi_chu_it]
        )

    def hang_tb(nhan: str, s: pd.Series) -> list:
        dau = [nhan] + [""] * (len(cot_dong) - len(cot_diem) - 3)
        return dau + [int(s[SO_PHIEU])] + [s[k] for k in kq.cot_chi_so] + [""]

    _Bang(tao_sheet("TongHop"), so_le).ghi(
        cot_dong, [hang_dong(r) for _, r in dong.iterrows()] + [hang_tb("Toàn trường", kq.truong)], dong_dam=1
    )

    if dl.co_don_vi:
        for dv in sorted(kq.don_vi.index, key=khoa_tu_nhien):
            b = dong[dong[DON_VI] == dv]
            _Bang(tao_sheet(dv), so_le).ghi(
                cot_dong,
                [hang_dong(r) for _, r in b.iterrows()]
                + [hang_tb(f"TB {nhan_dv}", kq.don_vi.loc[dv]), hang_tb("Toàn trường", kq.truong)],
                dong_dam=2,
            )

    # --- TB cá nhân -------------------------------------------------------
    cn = kq.ca_nhan
    if dl.co_don_vi:
        cn = cn.assign(_k=[khoa_tu_nhien(f"{cn.at[i, DON_VI]}|{i}") for i in cn.index])
    else:
        cn = cn.assign(_k=[khoa_tu_nhien(i) for i in cn.index])
    cn = cn.loc[sorted(cn.index, key=lambda i: cn.at[i, "_k"])]
    _Bang(tao_sheet("TB_CaNhan"), so_le).ghi(
        ([(nhan_dv, None, False)] if dl.co_don_vi else [])
        + [(nhan_cn, None, False), (SO_PHIEU, None, False), (SO_PHIEU_TINH, None, False), ("Số dòng", None, False)]
        + cot_diem,
        [
            ([r[DON_VI]] if dl.co_don_vi else [])
            + [i, int(r[SO_PHIEU]), int(r[SO_PHIEU_TINH]), int(r["Số dòng"])]
            + [r[k] for k in kq.cot_chi_so]
            for i, r in cn.iterrows()
        ],
    )

    # --- TB đơn vị ----------------------------------------------------------
    if dl.co_don_vi:
        dvs = kq.don_vi.loc[sorted(kq.don_vi.index, key=khoa_tu_nhien)]
        _Bang(tao_sheet("TB_DonVi"), so_le).ghi(
            [(nhan_dv, None, False), ("Số người", None, False), (SO_PHIEU, None, False), (SO_PHIEU_TINH, None, False)]
            + cot_diem,
            [
                [i, int(r["Số người"]), int(r[SO_PHIEU]), int(r[SO_PHIEU_TINH])] + [r[k] for k in kq.cot_chi_so]
                for i, r in dvs.iterrows()
            ]
            + [
                ["Toàn trường", int(kq.truong["Số người"]), int(kq.truong[SO_PHIEU]), int(kq.truong[SO_PHIEU_TINH])]
                + [kq.truong[k] for k in kq.cot_chi_so]
            ],
            dong_dam=1,
        )

    # --- Ý kiến -------------------------------------------------------------
    nhieu_cau = len(dl.cot_y_kien) > 1
    cot_yk = (
        ([DON_VI] if dl.co_don_vi else []) + [CA_NHAN] + dl.cot_kem_y_kien + ([CAU_HOI] if nhieu_cau else []) + [Y_KIEN]
    )
    yk_sx = sap_xep_dong(yk, cot_yk[:-1]) if not yk.empty else yk
    _Bang(tao_sheet("YKien"), so_le).ghi(
        [({DON_VI: nhan_dv, CA_NHAN: nhan_cn}.get(c, c), None, False) for c in cot_yk],
        [[r[c] for c in cot_yk] for _, r in yk_sx.iterrows()],
    )

    # --- Kiểm tra dữ liệu -----------------------------------------------------
    _Bang(tao_sheet("KiemTraDuLieu"), so_le).ghi(
        [
            ("Mức độ", None, False),
            ("Tệp", None, False),
            ("Dòng Excel", None, False),
            ("Cột", None, False),
            ("Nội dung", None, False),
        ],
        [[x["Mức độ"], x.get("Tệp", ""), x["Dòng Excel"], x["Cột"], x["Nội dung"]] for x in dl.kiem_tra]
        or [["", "", "", "", "Không phát hiện vấn đề."]],
    )

    # --- Thông tin đợt và cách tính ------------------------------------------------
    ws = tao_sheet("ThongTinDot")
    dong_tt = (
        [["THÔNG TIN ĐỢT TỔNG HỢP", ""]]
        + [[k, v] for k, v in thong_tin_dot.items()]
        + [["", ""]]
        + [["THỐNG KÊ PHIẾU", ""]]
        + [[k, v] for k, v in dl.thong_ke.items()]
        + [["", ""]]
        + [["CÁCH TÍNH ĐIỂM ĐÃ DÙNG", ""]]
        + [[k, v] for k, v in mo_ta_cach_tinh(mp.cach_tinh)]
        + [["", ""]]
        + [["NHÓM VẤN ĐỀ (mã | tên | trọng số | tính vào TBC | hiện)", ""]]
        + [
            [n.ma, f"{n.ten} | {n.trong_so:g} | {'Có' if n.tinh_tbc else 'Không'} | {'Có' if n.hien else 'Không'}"]
            for n in mp.nhom
        ]
        + [["", ""]]
        + [["TIÊU CHÍ (mã | nhóm | trọng số | nội dung)", ""]]
        + [[t.ma, f"{t.nhom} | {t.trong_so:g} | {t.noi_dung}"] for t in mp.tieu_chi]
    )
    for r in dong_tt:
        ws.append(r)
        if r[1] == "" and r[0]:
            ws.cell(row=ws.max_row, column=1).font = Font(bold=True)
    ws.column_dimensions["A"].width = 45
    ws.column_dimensions["B"].width = 110

    if isinstance(duong_dan, Path):
        duong_dan.parent.mkdir(parents=True, exist_ok=True)
    wb.save(duong_dan)
