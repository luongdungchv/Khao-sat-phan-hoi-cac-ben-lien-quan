"""Đọc và kiểm tra file Excel dữ liệu phiếu trả lời."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

from .mau_phieu import MauPhieu

CA_NHAN = "_ca_nhan"
DON_VI = "_don_vi"
DONG_EXCEL = "_dong_excel"
KHONG_RO_DON_VI = "(Không rõ đơn vị)"
SO_LOI_GHI_TOI_DA = 500


class LoiDuLieu(Exception):
    pass


@dataclass
class DuLieu:
    phieu: pd.DataFrame
    cot_dinh_danh: list[str]
    cot_y_kien: list[str]
    cot_kem_y_kien: list[str]
    cot_don_vi: Optional[str]
    kiem_tra: list[dict] = field(default_factory=list)
    thong_ke: dict = field(default_factory=dict)

    @property
    def co_don_vi(self) -> bool:
        return bool(self.cot_don_vi)


def hien_gia_tri(v) -> str:
    """Giá trị ô Excel -> chuỗi hiển thị (1.0 -> '1', NaN -> '')."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return ""
    if isinstance(v, (float, np.floating)) and float(v).is_integer():
        return str(int(v))
    if isinstance(v, pd.Timestamp):
        return v.strftime("%d/%m/%Y")
    return re.sub(r"\s+", " ", str(v)).strip()


def _chuan(s: str) -> str:
    return re.sub(r"\s+", " ", str(s)).strip().rstrip(":").strip().lower()


def doc_du_lieu(mp: MauPhieu, duong_dan: Path, sheet: Optional[str] = None,
                loc: Optional[dict] = None) -> DuLieu:
    if not duong_dan.exists():
        raise LoiDuLieu(f"Không tìm thấy file dữ liệu: {duong_dan}")
    ten_sheet = sheet or (mp.thong_tin.get("sheet_du_lieu") or "").strip() or 0
    try:
        df = pd.read_excel(duong_dan, sheet_name=ten_sheet, dtype=object)
    except ValueError as e:
        co_san = pd.ExcelFile(duong_dan).sheet_names
        raise LoiDuLieu(f"Không đọc được sheet '{ten_sheet}' trong {duong_dan.name}. "
                        f"Các sheet có: {', '.join(co_san)}") from e
    df.columns = [str(c).strip() for c in df.columns]
    df = df.dropna(how="all")
    df[DONG_EXCEL] = df.index + 2
    theo_ten = {_chuan(c): c for c in df.columns}

    kiem_tra: list[dict] = []

    def ghi(muc, dong, cot, noi_dung):
        if len(kiem_tra) < SO_LOI_GHI_TOI_DA:
            kiem_tra.append({"Mức độ": muc, "Dòng Excel": dong, "Cột": cot, "Nội dung": noi_dung})

    def tim(ten: str) -> Optional[str]:
        return theo_ten.get(_chuan(ten))

    loi: list[str] = []

    # --- Ánh xạ cột ---------------------------------------------------------
    c_ca_nhan = tim(mp.thong_tin["cot_ca_nhan"])
    if not c_ca_nhan:
        loi.append(f"thiếu cột cá nhân '{mp.thong_tin['cot_ca_nhan']}'")
    c_don_vi = None
    if mp.cot_don_vi:
        c_don_vi = tim(mp.cot_don_vi)
        if not c_don_vi:
            loi.append(f"thiếu cột đơn vị '{mp.cot_don_vi}'")
    cot_dinh_danh = []
    for t in mp.danh_sach("cot_dinh_danh"):
        c = tim(t)
        if c:
            cot_dinh_danh.append(c)
        else:
            loi.append(f"thiếu cột định danh '{t}'")
    cot_kem = []
    for t in mp.danh_sach("cot_kem_y_kien"):
        c = tim(t)
        if c:
            cot_kem.append(c)
        else:
            ghi("Cảnh báo", "", t, "Không có cột hiển thị kèm ý kiến này trong file dữ liệu.")
    cot_y_kien = []
    for t in mp.danh_sach("cot_y_kien"):
        c = tim(t)
        if c:
            cot_y_kien.append(c)
        else:
            ghi("Cảnh báo", "", t, "Không có cột ý kiến này trong file dữ liệu: trang ý kiến sẽ trống.")
    anh_xa_tc = {}
    for tc in mp.tieu_chi:
        ung_vien = [tc.cot_du_lieu, tc.ma, f"TC{tc.stt}", str(tc.stt)]
        c = next((tim(u) for u in ung_vien if tim(u)), None)
        if c:
            anh_xa_tc[tc.khoa] = c
        else:
            loi.append(f"thiếu cột của tiêu chí {tc.ma} (tìm theo: {', '.join(dict.fromkeys(ung_vien))})")
    if loi:
        raise LoiDuLieu(f"File dữ liệu {duong_dan.name} (sheet '{ten_sheet}') không khớp mẫu phiếu "
                        f"'{mp.ma}':\n" + "\n".join(f"  - {x}" for x in loi) +
                        f"\nCác cột hiện có: {', '.join(c for c in df.columns if c != DONG_EXCEL)}")

    tong = len(df)

    # --- Lọc theo cấu hình đợt ------------------------------------------------
    for ten_cot, gia_tri in (loc or {}).items():
        c = tim(ten_cot)
        if not c:
            raise LoiDuLieu(f"Cột lọc '{ten_cot}' không có trong file dữ liệu.")
        cho_phep = {hien_gia_tri(v) for v in (gia_tri if isinstance(gia_tri, list) else [gia_tri])}
        df = df[df[c].map(hien_gia_tri).isin(cho_phep)]
    so_sau_loc = len(df)

    # --- Chuẩn hóa ----------------------------------------------------------
    out = pd.DataFrame(index=df.index)
    out[DONG_EXCEL] = df[DONG_EXCEL]
    out[CA_NHAN] = df[c_ca_nhan].map(hien_gia_tri)
    if c_don_vi:
        out[DON_VI] = df[c_don_vi].map(hien_gia_tri).replace("", KHONG_RO_DON_VI)
    for c in dict.fromkeys(cot_dinh_danh + cot_kem):
        out[c] = df[c].map(hien_gia_tri)
    for c in cot_y_kien:
        out[c] = df[c].map(hien_gia_tri)

    quy_doi = {m.muc: m.gia_tri for m in mp.thang}
    so_o_loi = 0
    for khoa, c in anh_xa_tc.items():
        so = pd.to_numeric(df[c], errors="coerce")
        hop_le = so.isin(list(quy_doi))
        sai = df[c].notna() & ~hop_le
        for idx in df.index[sai]:
            so_o_loi += 1
            ghi("Lỗi", int(df.at[idx, DONG_EXCEL]), c,
                f"Giá trị '{df.at[idx, c]}' không thuộc thang điểm ({', '.join(hien_gia_tri(m) for m in quy_doi)}); "
                "bỏ qua ô này.")
        out[khoa] = so.where(hop_le).map(quy_doi).astype(float)

    tc_cols = list(anh_xa_tc)

    khong_ten = out[CA_NHAN] == ""
    for idx in out.index[khong_ten]:
        ghi("Lỗi", int(out.at[idx, DONG_EXCEL]), c_ca_nhan, "Thiếu tên người được đánh giá; bỏ phiếu.")
    out = out[~khong_ten]

    so_trong = out[tc_cols].isna().sum(axis=1)
    toan_trong = so_trong == len(tc_cols)
    ty_le = mp.cach_tinh["ty_le_bo_trong_toi_da"]
    thieu = (~toan_trong) & (so_trong / len(tc_cols) > ty_le)
    for idx in out.index[thieu]:
        ghi("Cảnh báo", int(out.at[idx, DONG_EXCEL]), "",
            f"Phiếu bỏ trống {so_trong[idx]}/{len(tc_cols)} tiêu chí (> {ty_le:.0%}); bỏ phiếu.")
    so_toan_trong = int(toan_trong.sum())
    out = out[~(toan_trong | thieu)]

    so_dong_loat = 0
    if mp.cach_tinh["loai_phieu_dong_loat"] == "Có":
        vals = out[tc_cols]
        dong_loat = (vals.nunique(axis=1) == 1) & (vals.notna().sum(axis=1) >= 2)
        so_dong_loat = int(dong_loat.sum())
        out = out[~dong_loat]

    # --- Cảnh báo nghiệp vụ -------------------------------------------------
    if c_don_vi:
        nhieu_dv = out.groupby(CA_NHAN)[DON_VI].nunique()
        for ten in nhieu_dv[nhieu_dv > 1].index:
            ds = ", ".join(sorted(out.loc[out[CA_NHAN] == ten, DON_VI].unique()))
            ghi("Cảnh báo", "", c_ca_nhan,
                f"'{ten}' xuất hiện ở nhiều đơn vị ({ds}): có thể trùng tên. "
                "Biểu đồ dùng đơn vị có nhiều phiếu nhất.")

    thong_ke = {
        "Số phiếu trong file": tong,
        "Số phiếu sau khi lọc theo đợt": so_sau_loc,
        "Phiếu bị loại: thiếu tên": int(khong_ten.sum()),
        "Phiếu bị loại: bỏ trống toàn bộ": so_toan_trong,
        "Phiếu bị loại: bỏ trống quá tỷ lệ": int(thieu.sum()),
        "Phiếu bị loại: chấm đồng loạt": so_dong_loat,
        "Số ô điểm không hợp lệ (bỏ qua)": so_o_loi,
        "Số phiếu hợp lệ dùng để tính": len(out),
        "Số người được đánh giá": out[CA_NHAN].nunique(),
    }
    if len(kiem_tra) >= SO_LOI_GHI_TOI_DA:
        kiem_tra.append({"Mức độ": "Ghi chú", "Dòng Excel": "", "Cột": "",
                         "Nội dung": f"Chỉ ghi {SO_LOI_GHI_TOI_DA} vấn đề đầu tiên."})
    if out.empty:
        raise LoiDuLieu("Không còn phiếu hợp lệ nào sau khi kiểm tra và lọc.")

    return DuLieu(out.reset_index(drop=True), cot_dinh_danh, cot_y_kien, cot_kem, c_don_vi,
                  kiem_tra, thong_ke)


Y_KIEN = "Ý kiến"
CAU_HOI = "Câu hỏi"


def lay_y_kien(dl: DuLieu, mp: MauPhieu) -> pd.DataFrame:
    """Danh sách ý kiến có nghĩa: mỗi dòng một ý kiến."""
    bo_qua = {_chuan(x).strip(" .!") for x in mp.danh_sach("y_kien_bo_qua")}
    cot_giu = [CA_NHAN] + ([DON_VI] if dl.co_don_vi else []) + dl.cot_kem_y_kien
    phan = []
    for c in dl.cot_y_kien:
        b = dl.phieu[cot_giu + [c]].rename(columns={c: Y_KIEN})
        b[CAU_HOI] = c
        phan.append(b)
    if not phan:
        return pd.DataFrame(columns=cot_giu + [CAU_HOI, Y_KIEN])
    yk = pd.concat(phan, ignore_index=True)
    yk[Y_KIEN] = yk[Y_KIEN].astype(str).str.strip()
    chuan = yk[Y_KIEN].map(lambda s: _chuan(s).strip(" .!"))
    co_nghia = yk[Y_KIEN].str.contains(r"[^\W_]", regex=True) & ~chuan.isin(bo_qua)
    return yk[co_nghia].reset_index(drop=True)
