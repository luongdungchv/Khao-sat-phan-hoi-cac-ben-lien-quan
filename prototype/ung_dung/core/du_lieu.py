"""Đọc, chuẩn hóa và kiểm tra phiếu trả lời (chuyển từ khaosat/du_lieu.py).

Khác bản cũ: việc tìm cột KHÔNG còn nằm ở đây. Cột được xác định bởi ``khop_cot.doi_chieu``
(khớp chặt + bộ ghép cột đã xác nhận); module này chỉ nhận ``anh_xa`` {khóa cấu hình: chỉ số cột}.
Các cột trong ``DuLieu.phieu`` mang TÊN THEO CẤU HÌNH, không theo tiêu đề của tệp.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import IO, Optional, Union

import numpy as np
import pandas as pd

from .khop_cot import doi_chieu
from .mau_phieu import MauPhieu

CA_NHAN = "_ca_nhan"
DON_VI = "_don_vi"
DONG_EXCEL = "_dong_excel"
TEP = "_tep"
KHONG_RO_DON_VI = "(Không rõ đơn vị)"
SO_LOI_GHI_TOI_DA = 500
Y_KIEN = "Ý kiến"
CAU_HOI = "Câu hỏi"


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


@dataclass
class BangTinh:
    """Một sheet đã đọc: hàng tiêu đề thô (giữ cột trùng tên) và dữ liệu đánh chỉ số theo vị trí."""

    ten_sheet: str
    tieu_de: list[str]
    du_lieu: pd.DataFrame  # cột = 0..n-1, index = số dòng Excel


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


def danh_sach_sheet(nguon: Union[str, Path, IO[bytes]]) -> list[str]:
    with pd.ExcelFile(nguon) as xl:
        return list(xl.sheet_names)


def doc_bang_tinh(nguon: Union[str, Path, IO[bytes]], sheet: Union[str, int, None] = None) -> BangTinh:
    """Đọc một sheet; dòng 1 là tiêu đề. Không để pandas đổi tên cột trùng (X.1)."""
    if sheet is None or sheet == "":
        sheet = 0
    with pd.ExcelFile(nguon) as xl:
        if isinstance(sheet, str) and sheet not in xl.sheet_names:
            raise LoiDuLieu(f"Không có sheet '{sheet}'. Các sheet có: {', '.join(xl.sheet_names)}")
        df = xl.parse(sheet_name=sheet, header=None, dtype=object)
        ten = sheet if isinstance(sheet, str) else xl.sheet_names[sheet]
    if df.empty:
        return BangTinh(ten, [], pd.DataFrame())
    tieu_de = [hien_gia_tri(v) for v in df.iloc[0].tolist()]
    du_lieu = df.iloc[1:].copy()
    du_lieu.index = du_lieu.index + 1  # index 0-based của pandas → số dòng Excel (1-based)
    du_lieu.columns = range(len(tieu_de))
    du_lieu = du_lieu.dropna(how="all")
    return BangTinh(ten, tieu_de, du_lieu)


def chuan_hoa_phieu(
    mp: MauPhieu, bang: BangTinh, anh_xa: dict[str, int], ten_tep: str = "", loc: Optional[dict] = None
) -> tuple[pd.DataFrame, list[dict], dict]:
    """Phiếu của MỘT tệp → bảng chuẩn (tên cột theo cấu hình) + danh sách vấn đề + thống kê."""
    df = bang.du_lieu
    kiem_tra: list[dict] = []

    def ghi(muc, dong, cot, noi_dung):
        if len(kiem_tra) < SO_LOI_GHI_TOI_DA:
            kiem_tra.append({"Mức độ": muc, "Tệp": ten_tep, "Dòng Excel": dong, "Cột": cot, "Nội dung": noi_dung})

    def cot(ten: str) -> Optional[int]:
        return anh_xa.get(f"cot:{ten}")

    c_ca_nhan = cot(mp.thong_tin["cot_ca_nhan"])
    if c_ca_nhan is None:
        raise LoiDuLieu(f"Chưa ghép cột cá nhân '{mp.thong_tin['cot_ca_nhan']}'.")
    tong = len(df)

    for ten_cot, gia_tri in (loc or {}).items():
        c = cot(ten_cot)
        if c is None:
            raise LoiDuLieu(f"Cột lọc '{ten_cot}' không phải cột đã ghép của cấu hình.")
        cho_phep = {hien_gia_tri(v) for v in (gia_tri if isinstance(gia_tri, list) else [gia_tri])}
        df = df[df[c].map(hien_gia_tri).isin(cho_phep)]
    so_sau_loc = len(df)

    out = pd.DataFrame(index=df.index)
    out[DONG_EXCEL] = df.index
    out[TEP] = ten_tep
    out[CA_NHAN] = df[c_ca_nhan].map(hien_gia_tri)
    if mp.cot_don_vi:
        c = cot(mp.cot_don_vi)
        if c is None:
            raise LoiDuLieu(f"Chưa ghép cột đơn vị '{mp.cot_don_vi}'.")
        out[DON_VI] = df[c].map(hien_gia_tri).replace("", KHONG_RO_DON_VI)
    for ten in dict.fromkeys(
        mp.danh_sach("cot_dinh_danh") + mp.danh_sach("cot_kem_y_kien") + mp.danh_sach("cot_y_kien")
    ):
        c = cot(ten)
        if c is not None:
            out[ten] = df[c].map(hien_gia_tri)
        elif ten in mp.danh_sach("cot_dinh_danh"):
            raise LoiDuLieu(f"Chưa ghép cột định danh '{ten}'.")

    quy_doi = {m.muc: m.gia_tri for m in mp.thang}
    so_o_loi = 0
    tc_cols = []
    for tc in mp.tieu_chi:
        c = anh_xa.get(tc.khoa)
        if c is None:
            raise LoiDuLieu(f"Chưa ghép cột tiêu chí {tc.ma} ('{tc.cot_du_lieu}').")
        so = pd.to_numeric(df[c], errors="coerce")
        hop_le = so.isin(list(quy_doi))
        sai = df[c].notna() & ~hop_le & (df[c].map(hien_gia_tri) != "")
        for idx in df.index[sai]:
            so_o_loi += 1
            ghi(
                "Lỗi",
                int(idx),
                tc.cot_du_lieu,
                f"Giá trị '{df.at[idx, c]}' không thuộc thang điểm ({', '.join(hien_gia_tri(m) for m in quy_doi)}); "
                "bỏ qua ô này.",
            )
        out[tc.khoa] = so.where(hop_le).map(quy_doi).astype(float)
        tc_cols.append(tc.khoa)

    khong_ten = out[CA_NHAN] == ""
    for idx in out.index[khong_ten]:
        ghi("Lỗi", int(idx), mp.thong_tin["cot_ca_nhan"], "Thiếu tên người được đánh giá; bỏ phiếu.")
    out = out[~khong_ten]

    so_trong = out[tc_cols].isna().sum(axis=1)
    toan_trong = so_trong == len(tc_cols)
    ty_le = mp.cach_tinh["ty_le_bo_trong_toi_da"]
    thieu = (~toan_trong) & (so_trong / len(tc_cols) > ty_le)
    for idx in out.index[thieu]:
        ghi(
            "Cảnh báo",
            int(idx),
            "",
            f"Phiếu bỏ trống {so_trong[idx]}/{len(tc_cols)} tiêu chí (> {ty_le:.0%}); bỏ phiếu.",
        )
    so_toan_trong = int(toan_trong.sum())
    out = out[~(toan_trong | thieu)]

    so_dong_loat = 0
    if mp.cach_tinh["loai_phieu_dong_loat"] == "Có":
        vals = out[tc_cols]
        dong_loat = (vals.nunique(axis=1) == 1) & (vals.notna().sum(axis=1) >= 2)
        so_dong_loat = int(dong_loat.sum())
        out = out[~dong_loat]

    thong_ke = {
        "Số phiếu trong file": tong,
        "Số phiếu sau khi lọc theo đợt": so_sau_loc,
        "Phiếu bị loại: thiếu tên": int(khong_ten.sum()),
        "Phiếu bị loại: bỏ trống toàn bộ": so_toan_trong,
        "Phiếu bị loại: bỏ trống quá tỷ lệ": int(thieu.sum()),
        "Phiếu bị loại: chấm đồng loạt": so_dong_loat,
        "Số ô điểm không hợp lệ (bỏ qua)": so_o_loi,
    }
    return out, kiem_tra, thong_ke


def gop_du_lieu(mp: MauPhieu, cac_phan: list[tuple[pd.DataFrame, list[dict], dict]]) -> DuLieu:
    """Gộp phiếu của nhiều tệp (cùng cấu hình) thành một bộ dữ liệu để tính điểm."""
    if not cac_phan:
        raise LoiDuLieu("Đợt chưa có tệp dữ liệu nào.")
    out = pd.concat([p[0] for p in cac_phan], ignore_index=True)
    kiem_tra = [x for p in cac_phan for x in p[1]][:SO_LOI_GHI_TOI_DA]
    thong_ke: dict = {}
    for p in cac_phan:
        for k, v in p[2].items():
            thong_ke[k] = thong_ke.get(k, 0) + v

    cot_dd = mp.danh_sach("cot_dinh_danh")
    tc_cols = [t.khoa for t in mp.tieu_chi]
    if len(cac_phan) > 1:
        khoa = [CA_NHAN] + cot_dd + tc_cols + [c for c in mp.danh_sach("cot_y_kien") if c in out.columns]
        trung = out.duplicated(subset=khoa, keep="first")
        for idx in out.index[trung]:
            kiem_tra.append(
                {
                    "Mức độ": "Cảnh báo",
                    "Tệp": out.at[idx, TEP],
                    "Dòng Excel": int(out.at[idx, DONG_EXCEL]),
                    "Cột": "",
                    "Nội dung": "Phiếu giống hệt một phiếu ở tệp/dòng khác (có thể nhập trùng).",
                }
            )

    if mp.cot_don_vi:
        nhieu_dv = out.groupby(CA_NHAN)[DON_VI].nunique()
        for ten in nhieu_dv[nhieu_dv > 1].index:
            ds = ", ".join(sorted(out.loc[out[CA_NHAN] == ten, DON_VI].unique()))
            kiem_tra.append(
                {
                    "Mức độ": "Cảnh báo",
                    "Tệp": "",
                    "Dòng Excel": "",
                    "Cột": mp.thong_tin["cot_ca_nhan"],
                    "Nội dung": f"'{ten}' xuất hiện ở nhiều đơn vị ({ds}): có thể trùng tên. "
                    "Biểu đồ dùng đơn vị có nhiều phiếu nhất.",
                }
            )
    thong_ke["Số phiếu hợp lệ dùng để tính"] = len(out)
    thong_ke["Số người được đánh giá"] = int(out[CA_NHAN].nunique())
    if out.empty:
        raise LoiDuLieu("Không còn phiếu hợp lệ nào sau khi kiểm tra và lọc.")
    cot_y_kien = [c for c in mp.danh_sach("cot_y_kien") if c in out.columns]
    cot_kem = [c for c in mp.danh_sach("cot_kem_y_kien") if c in out.columns]
    return DuLieu(out.reset_index(drop=True), cot_dd, cot_y_kien, cot_kem, mp.cot_don_vi or None, kiem_tra, thong_ke)


def doc_du_lieu(
    mp: MauPhieu,
    nguon: Union[str, Path],
    sheet: Optional[str] = None,
    loc: Optional[dict] = None,
    bo_ghep: Optional[dict] = None,
) -> DuLieu:
    """Tiện ích cho dòng lệnh/kiểm thử: đọc một tệp, khớp cột CHẶT, chặn nếu không khớp."""
    nguon = Path(nguon)
    if not nguon.exists():
        raise LoiDuLieu(f"Không tìm thấy file dữ liệu: {nguon}")
    bang = doc_bang_tinh(nguon, sheet or (mp.thong_tin.get("sheet_du_lieu") or "").strip() or None)
    kq = doi_chieu(mp, bang.tieu_de, bo_ghep)
    if not kq.cho_phep:
        raise LoiDuLieu(
            f"File dữ liệu {nguon.name} (sheet '{bang.ten_sheet}') không khớp mẫu phiếu '{mp.ma}':\n"
            + "\n".join(f"  - {x}" for x in kq.loi)
            + f"\nCác cột hiện có: {', '.join(h for h in bang.tieu_de if h)}"
        )
    return gop_du_lieu(mp, [chuan_hoa_phieu(mp, bang, kq.anh_xa, nguon.name, loc)])


def lay_y_kien(dl: DuLieu, mp: MauPhieu) -> pd.DataFrame:
    """Danh sách ý kiến có nghĩa: mỗi dòng một ý kiến."""
    bo_qua = {_chuan(x).strip(" .!") for x in mp.danh_sach("y_kien_bo_qua")}
    cot_giu = [CA_NHAN] + ([DON_VI] if dl.co_don_vi else []) + dl.cot_kem_y_kien
    cot_giu = list(dict.fromkeys(cot_giu))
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
