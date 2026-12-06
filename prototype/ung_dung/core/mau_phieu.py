"""Định nghĩa mẫu phiếu: đọc, kiểm tra, chuyển dict <-> đối tượng, ghi file Excel định nghĩa.

Chuyển từ ``khaosat/mau_phieu.py``. Định nghĩa được lưu trong CSDL dạng dict (JSON);
file Excel định nghĩa (tương thích ``mau_phieu/*.xlsx``) dùng để nhập/xuất. Các sheet:

* ``ThongTin``  : thông tin chung, cột dữ liệu, nhãn và tiêu đề báo cáo
* ``ThangDiem`` : các mức của thang đánh giá và giá trị quy đổi
* ``NhomVD``    : các nhóm vấn đề (VĐ), trọng số, có tính vào TBC hay không
* ``TieuChi``   : nội dung từng tiêu chí, thuộc nhóm nào, trọng số
* ``CachTinh``  : tham số cách tính điểm
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import IO, Optional, Union

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation


class LoiMauPhieu(Exception):
    """Định nghĩa mẫu phiếu không hợp lệ."""

    def __init__(self, duong_dan, loi: list[str]):
        self.loi = loi
        noi_dung = "\n".join(f"  - {x}" for x in loi)
        super().__init__(f"Mẫu phiếu '{duong_dan}' có {len(loi)} lỗi:\n{noi_dung}")


# ---------------------------------------------------------------------------
# Khai báo các trường
# ---------------------------------------------------------------------------

TRANG_HOP_LE = {
    "bảng điểm": "bang_diem",
    "biểu đồ": "bieu_do",
    "ý kiến": "y_kien",
    "mẫu phiếu": "mau_phieu",
}

# (khóa, nhãn hiển thị trong Excel, bắt buộc, mặc định, hướng dẫn)
TRUONG_THONG_TIN = [
    (
        "ma_phieu",
        "Mã phiếu",
        True,
        "",
        "Mã ngắn, không dấu, không khoảng trắng. Trùng với tên file, ví dụ GV_THPTChuyen.",
    ),
    (
        "ten_phieu",
        "Tên phiếu",
        True,
        "",
        "Tiêu đề in trên mẫu phiếu, ví dụ PHIẾU LẤY Ý KIẾN PHẢN HỒI CỦA HỌC SINH VỀ ...",
    ),
    ("nguoi_danh_gia", "Người đánh giá", True, "học sinh", "Ví dụ: học sinh, sinh viên, cựu sinh viên."),
    ("doi_tuong", "Đối tượng được đánh giá", True, "giáo viên", "Ví dụ: giáo viên, giảng viên."),
    (
        "sheet_du_lieu",
        "Sheet dữ liệu",
        False,
        "TongHop",
        "Tên sheet trong file Excel dữ liệu. Để trống: sheet đầu tiên.",
    ),
    ("cot_ca_nhan", "Cột cá nhân", True, "Giáo viên", "Tên cột chứa họ tên người được đánh giá trong file dữ liệu."),
    (
        "cot_don_vi",
        "Cột đơn vị",
        False,
        "",
        "Tên cột Bộ môn/Khoa để so sánh. Để trống: biểu đồ chỉ so sánh cá nhân với toàn trường.",
    ),
    (
        "cot_dinh_danh",
        "Cột định danh dòng",
        False,
        "",
        "Các cột tạo nên một dòng trong bảng điểm (cách nhau dấu phẩy), ví dụ: Năm học, Học kỳ, Mã LHP, Tên học phần.",
    ),
    (
        "cot_y_kien",
        "Cột ý kiến",
        False,
        "",
        "Các cột chứa ý kiến tự do (cách nhau dấu phẩy). Mỗi cột in thành một câu hỏi mở trên mẫu phiếu.",
    ),
    (
        "cot_kem_y_kien",
        "Cột hiển thị kèm ý kiến",
        False,
        "",
        "Các cột hiển thị cạnh ý kiến trên trang ý kiến, ví dụ: Mã LHP, Tên học phần.",
    ),
    ("nhan_ca_nhan", "Nhãn cá nhân", False, "Giáo viên", "Dùng trong bảng ý kiến và file tổng hợp."),
    ("nhan_don_vi", "Nhãn đơn vị", False, "Bộ môn", "Ví dụ: Bộ môn, Khoa, Tổ."),
    ("nhan_tbc", "Nhãn cột trung bình chung", False, "TB", "Tiêu đề cột trung bình chung trong bảng điểm."),
    (
        "file_mau_phieu_pdf",
        "File mẫu phiếu PDF",
        False,
        "",
        "Để trống: tự sinh mẫu phiếu từ định nghĩa này (khuyên dùng). "
        "Hoặc ghi đường dẫn file PDF có sẵn (tính từ thư mục mau_phieu).",
    ),
    (
        "thu_tu_trang",
        "Thứ tự trang",
        False,
        "Bảng điểm, Biểu đồ, Ý kiến, Mẫu phiếu",
        "Các trang trong file PDF của mỗi người, theo thứ tự. Chọn trong: Bảng điểm, Biểu đồ, Ý kiến, Mẫu phiếu.",
    ),
    (
        "danh_so_mau_phieu",
        "Đánh số tiêu chí trên mẫu phiếu",
        False,
        "STT",
        "STT: in 1, 2, 3... ; Mã: in theo cột Mã ở sheet TieuChi (ví dụ TC1, TC2...).",
    ),
    (
        "an_trang_y_kien_trong",
        "Ẩn trang ý kiến nếu trống",
        False,
        "Có",
        "Có: người không có ý kiến nào thì không in trang ý kiến.",
    ),
    (
        "tieu_de_bang_diem",
        "Tiêu đề bảng điểm",
        False,
        "KẾT QUẢ GÓP Ý CỦA {NGUOI_DANH_GIA_HOA} ĐỐI VỚI {DOI_TUONG_HOA}: {TEN_HOA}",
        "Có thể dùng các biến: {TEN}, {TEN_HOA}, {DON_VI}, {DON_VI_HOA}, {NAM_HOC}, {HOC_KY}, "
        "{KY_BAO_CAO}, {NGUOI_DANH_GIA_HOA}, {DOI_TUONG_HOA}.",
    ),
    (
        "tieu_de_bieu_do",
        "Tiêu đề biểu đồ",
        False,
        "Điểm đánh giá trung bình trong năm học {NAM_HOC}",
        "Dùng được các biến như trên.",
    ),
    ("nhan_bieu_do_ca_nhan", "Nhãn biểu đồ: cá nhân", False, "Điểm trung bình của Giáo viên", ""),
    ("nhan_bieu_do_don_vi", "Nhãn biểu đồ: đơn vị", False, "Điểm trung bình toàn Bộ môn", ""),
    ("nhan_bieu_do_truong", "Nhãn biểu đồ: trường", False, "Điểm trung bình toàn Trường", ""),
    (
        "tieu_de_y_kien",
        "Tiêu đề trang ý kiến",
        False,
        "TỔNG HỢP Ý KIẾN GÓP Ý CỦA {NGUOI_DANH_GIA_HOA}, {KY_BAO_CAO}",
        "Dùng được các biến như trên.",
    ),
    ("tieu_de_phu_y_kien", "Tiêu đề phụ trang ý kiến", False, "{DON_VI_HOA}", "Dòng thứ hai của tiêu đề."),
    (
        "y_kien_bo_qua",
        "Ý kiến bỏ qua",
        False,
        "không, không có, ko, k, kh, no, none, ., -, ok, x",
        "Các ý kiến vô nghĩa sẽ bị bỏ qua (cách nhau dấu phẩy, không phân biệt hoa thường).",
    ),
]

CO_KHONG = ["Có", "Không"]

# (khóa, nhãn, mặc định, lựa chọn (None = số), hướng dẫn)
THAM_SO_CACH_TINH = [
    (
        "cach_tinh_tbc",
        "Cách tính TBC",
        "Theo tiêu chí",
        ["Theo tiêu chí", "Theo vấn đề"],
        "Theo tiêu chí: TBC = Σ(trọng số tiêu chí × điểm tiêu chí) / Σ trọng số tiêu chí. "
        "Theo vấn đề: TBC = Σ(trọng số VĐ × TB VĐ) / Σ trọng số VĐ. "
        "Chỉ tính các nhóm có 'Tính vào TBC' = Có.",
    ),
    (
        "trong_so_gop_dong",
        "Trọng số khi gộp các dòng",
        "Số phiếu",
        ["Số phiếu", "Đều nhau"],
        "Cách gộp các dòng (môn/lớp học phần) thành điểm của cá nhân, đơn vị, trường. "
        "Số phiếu: dòng nhiều phiếu nặng hơn. Đều nhau: mỗi dòng như nhau.",
    ),
    (
        "tb_tap_the_tinh_tu",
        "TB đơn vị và trường tính từ",
        "Các dòng",
        ["Các dòng", "Các cá nhân"],
        "Các dòng: gộp mọi dòng của đơn vị/trường theo trọng số ở trên. "
        "Các cá nhân: lấy trung bình điểm của từng cá nhân, mỗi người như nhau.",
    ),
    (
        "so_phieu_toi_thieu",
        "Số phiếu tối thiểu của một dòng",
        1,
        None,
        "Dòng có ít phiếu hơn vẫn hiện trong bảng điểm (đánh dấu *) nhưng không tính vào điểm trung bình.",
    ),
    (
        "loai_phieu_dong_loat",
        "Loại phiếu chấm đồng loạt",
        "Không",
        CO_KHONG,
        "Có: bỏ các phiếu chấm cùng một mức cho mọi tiêu chí.",
    ),
    (
        "ty_le_bo_trong_toi_da",
        "Tỷ lệ tiêu chí bỏ trống tối đa",
        1,
        None,
        "Từ 0 đến 1. Phiếu bỏ trống nhiều hơn tỷ lệ này bị loại. 1 = không loại.",
    ),
    (
        "so_chu_so_thap_phan",
        "Số chữ số thập phân",
        1,
        None,
        "Chỉ làm tròn khi hiển thị; khi tính toán luôn dùng giá trị đầy đủ.",
    ),
    ("hien_so_phieu", "Hiện cột số phiếu trong bảng điểm", "Không", CO_KHONG, ""),
]

MAU_MAC_DINH = ["#D7E4BD", "#E4DFEC", "#FCD5B4", "#DDEBF7", "#FFF2CC", "#E2EFDA", "#FCE4D6", "#EDEDED"]


@dataclass
class MucThang:
    muc: float
    nhan: str
    gia_tri: float


@dataclass
class TieuChi:
    stt: int
    ma: str
    noi_dung: str
    nhom: str
    trong_so: float = 1.0
    cot_du_lieu: str = ""

    @property
    def khoa(self) -> str:
        """Tên cột nội bộ, ổn định kể cả khi người dùng đổi mã hiển thị."""
        return f"TC{self.stt}"


@dataclass
class NhomVD:
    ma: str
    ten: str
    mau: str
    trong_so: float = 1.0
    tinh_tbc: bool = True
    hien: bool = True
    tieu_chi: list[TieuChi] = field(default_factory=list)

    @property
    def khoa(self) -> str:
        return f"TB {self.ma}"


@dataclass
class MauPhieu:
    thong_tin: dict
    thang: list[MucThang]
    nhom: list[NhomVD]
    cach_tinh: dict
    duong_dan: Optional[Path] = None
    canh_bao: list[str] = field(default_factory=list)

    # --- tiện ích ---------------------------------------------------------
    @property
    def ma(self) -> str:
        return self.thong_tin["ma_phieu"]

    @property
    def tieu_chi(self) -> list[TieuChi]:
        return [tc for n in self.nhom for tc in n.tieu_chi]

    @property
    def nhom_hien(self) -> list[NhomVD]:
        return [n for n in self.nhom if n.hien]

    def danh_sach(self, khoa: str) -> list[str]:
        return tach_danh_sach(self.thong_tin.get(khoa, ""))

    @property
    def cot_don_vi(self) -> str:
        return (self.thong_tin.get("cot_don_vi") or "").strip()

    @property
    def thu_tu_trang(self) -> list[str]:
        return [TRANG_HOP_LE[x.lower()] for x in self.danh_sach("thu_tu_trang")]

    @property
    def diem_toi_da(self) -> float:
        return max(m.gia_tri for m in self.thang)

    @property
    def diem_toi_thieu(self) -> float:
        return min(m.gia_tri for m in self.thang)


# ---------------------------------------------------------------------------
# Tiện ích chuyển đổi
# ---------------------------------------------------------------------------


def tach_danh_sach(gia_tri) -> list[str]:
    if gia_tri is None or (isinstance(gia_tri, float) and pd.isna(gia_tri)):
        return []
    return [x.strip() for x in str(gia_tri).split(",") if x.strip()]


def la_trong(v) -> bool:
    return v is None or (isinstance(v, float) and pd.isna(v)) or (isinstance(v, str) and not v.strip())


def doc_co_khong(v, mac_dinh: bool) -> Optional[bool]:
    if la_trong(v):
        return mac_dinh
    s = str(v).strip().lower()
    if s in {"có", "co", "c", "yes", "y", "x", "1", "true", "đúng"}:
        return True
    if s in {"không", "khong", "k", "no", "n", "0", "false", "sai"}:
        return False
    return None


def doc_so(v) -> Optional[float]:
    if la_trong(v):
        return None
    try:
        return float(str(v).replace(",", "."))
    except ValueError:
        return None


def chuan_hoa_nhan(s) -> str:
    s = re.sub(r"\(\*\)\s*$", "", str(s).strip())
    return re.sub(r"\s+", " ", s).strip().lower()


def chuan_hoa_cach_tinh(gia_tri_vao: dict, loi: list[str], nguon: str) -> dict:
    """Chuyển {nhãn hoặc khóa: giá trị} thành {khóa: giá trị đã kiểm tra}."""
    theo_nhan = {chuan_hoa_nhan(nhan): (khoa, lua_chon) for khoa, nhan, _, lua_chon, _ in THAM_SO_CACH_TINH}
    theo_khoa = {khoa: (khoa, lua_chon) for khoa, _, _, lua_chon, _ in THAM_SO_CACH_TINH}
    ket_qua = {}
    for ten, gt in gia_tri_vao.items():
        muc = theo_khoa.get(str(ten).strip()) or theo_nhan.get(chuan_hoa_nhan(ten))
        if not muc:
            loi.append(f"{nguon}: tham số không tồn tại '{ten}'.")
            continue
        khoa, lua_chon = muc
        if la_trong(gt):
            continue
        if lua_chon is None:
            so = doc_so(gt)
            if so is None:
                loi.append(f"{nguon}: '{ten}' phải là số (đang là '{gt}').")
                continue
            ket_qua[khoa] = so
        else:
            khop = [x for x in lua_chon if chuan_hoa_nhan(x) == chuan_hoa_nhan(gt)]
            if not khop:
                loi.append(f"{nguon}: '{ten}' = '{gt}' không hợp lệ. Chọn một trong: {', '.join(lua_chon)}.")
                continue
            ket_qua[khoa] = khop[0]
    return ket_qua


def mo_ta_cach_tinh(ct: dict) -> list[tuple[str, str]]:
    """[(nhãn, giá trị hiển thị)] theo đúng thứ tự khai báo."""
    kq = []
    for khoa, nhan, *_ in THAM_SO_CACH_TINH:
        v = ct.get(khoa)
        if isinstance(v, float) and v.is_integer():
            v = int(v)
        kq.append((nhan, str(v)))
    return kq


def cach_tinh_mac_dinh() -> dict:
    return {khoa: md for khoa, _, md, _, _ in THAM_SO_CACH_TINH}


def kiem_tra_cach_tinh(ct: dict, loi: list[str]):
    if ct["so_phieu_toi_thieu"] < 1:
        loi.append("CachTinh: 'Số phiếu tối thiểu của một dòng' phải ≥ 1.")
    if not 0 <= ct["ty_le_bo_trong_toi_da"] <= 1:
        loi.append("CachTinh: 'Tỷ lệ tiêu chí bỏ trống tối đa' phải trong khoảng 0–1.")
    if not 0 <= ct["so_chu_so_thap_phan"] <= 4:
        loi.append("CachTinh: 'Số chữ số thập phân' phải trong khoảng 0–4.")


# ---------------------------------------------------------------------------
# Đọc
# ---------------------------------------------------------------------------


def _doc_sheet(sheets: dict, ten: str, loi: list[str]) -> pd.DataFrame:
    for k, df in sheets.items():
        if k.strip().lower() == ten.lower():
            df = df.dropna(how="all")
            df.columns = [str(c).strip() for c in df.columns]
            return df
    loi.append(f"Thiếu sheet '{ten}'.")
    return pd.DataFrame()


def _cot(df: pd.DataFrame, *ten: str) -> Optional[str]:
    """Tìm cột theo tên (không phân biệt hoa thường, chỉ cần bắt đầu bằng)."""
    for c in df.columns:
        for t in ten:
            if chuan_hoa_nhan(c).startswith(chuan_hoa_nhan(t)):
                return c
    return None


def doc_mau_phieu(nguon: Union[str, Path, IO[bytes]], ghi_de_cach_tinh: Optional[dict] = None) -> MauPhieu:
    """Đọc file Excel định nghĩa mẫu phiếu (đường dẫn hoặc luồng byte)."""
    duong_dan = Path(nguon) if isinstance(nguon, (str, Path)) else None
    sheets = pd.read_excel(nguon, sheet_name=None, dtype=object)
    return _dung_mau_phieu(sheets, duong_dan.name if duong_dan else "tệp tải lên", ghi_de_cach_tinh, duong_dan)


def mau_phieu_tu_dict(dn: dict, ghi_de_cach_tinh: Optional[dict] = None) -> MauPhieu:
    """Dựng mẫu phiếu từ định nghĩa dạng dict (lưu trong CSDL), cùng quy tắc kiểm tra với file Excel."""
    tt = dn.get("thong_tin", {})
    thang = [_muc_thang_dict(m) for m in dn.get("thang", [])]
    sheets = {
        "ThongTin": pd.DataFrame([[k, v] for k, v in tt.items()], columns=["Thuộc tính", "Giá trị"], dtype=object),
        "ThangDiem": pd.DataFrame(
            [[m["muc"], m.get("nhan", ""), m.get("gia_tri")] for m in thang],
            columns=["Mức", "Nhãn", "Giá trị quy đổi"],
            dtype=object,
        ),
        "NhomVD": pd.DataFrame(
            [
                [
                    n.get("ma"),
                    n.get("ten", ""),
                    n.get("mau", ""),
                    n.get("trong_so", 1),
                    "Có" if n.get("tinh_tbc", True) else "Không",
                    "Có" if n.get("hien", True) else "Không",
                ]
                for n in dn.get("nhom", [])
            ],
            columns=["Mã", "Tên nhóm", "Màu", "Trọng số", "Tính vào TBC", "Hiện trong báo cáo"],
            dtype=object,
        ),
        "TieuChi": pd.DataFrame(
            [
                [
                    t.get("stt"),
                    t.get("ma", ""),
                    t.get("noi_dung", ""),
                    t.get("nhom", ""),
                    t.get("trong_so", 1),
                    t.get("cot_du_lieu", ""),
                ]
                for t in dn.get("tieu_chi", [])
            ],
            columns=["STT", "Mã", "Nội dung", "Nhóm", "Trọng số", "Cột dữ liệu"],
            dtype=object,
        ),
        "CachTinh": pd.DataFrame(
            [[k, v] for k, v in dn.get("cach_tinh", {}).items()], columns=["Tham số", "Giá trị"], dtype=object
        ),
    }
    for df in sheets.values():
        df.replace({"": None}, inplace=True)
    return _dung_mau_phieu(sheets, tt.get("ma_phieu") or "định nghĩa", ghi_de_cach_tinh, None)


def _muc_thang_dict(m) -> dict:
    if isinstance(m, dict):
        return m
    muc, nhan, gt = (list(m) + [None, None])[:3]
    return {"muc": muc, "nhan": nhan or "", "gia_tri": gt}


def mau_phieu_sang_dict(mp: MauPhieu) -> dict:
    """Đối tượng mẫu phiếu → dict thuần JSON (dạng lưu trong CSDL)."""
    return {
        "thong_tin": dict(mp.thong_tin),
        "thang": [{"muc": m.muc, "nhan": m.nhan, "gia_tri": m.gia_tri} for m in mp.thang],
        "nhom": [
            {"ma": n.ma, "ten": n.ten, "mau": n.mau, "trong_so": n.trong_so, "tinh_tbc": n.tinh_tbc, "hien": n.hien}
            for n in mp.nhom
        ],
        "tieu_chi": [
            {
                "stt": t.stt,
                "ma": t.ma,
                "noi_dung": t.noi_dung,
                "nhom": t.nhom,
                "trong_so": t.trong_so,
                "cot_du_lieu": t.cot_du_lieu,
            }
            for t in sorted(mp.tieu_chi, key=lambda t: t.stt)
        ],
        "cach_tinh": dict(mp.cach_tinh),
    }


def _dung_mau_phieu(sheets: dict, nguon: str, ghi_de_cach_tinh: Optional[dict], duong_dan: Optional[Path]) -> MauPhieu:
    loi: list[str] = []
    canh_bao: list[str] = []

    # --- ThongTin ---------------------------------------------------------
    df = _doc_sheet(sheets, "ThongTin", loi)
    thong_tin = {k: md for k, _, _, md, _ in TRUONG_THONG_TIN}
    if not df.empty:
        theo_nhan = {chuan_hoa_nhan(nhan): khoa for khoa, nhan, *_ in TRUONG_THONG_TIN}
        theo_nhan.update({khoa: khoa for khoa, *_ in TRUONG_THONG_TIN})
        c_ten, c_gt = df.columns[0], df.columns[1] if len(df.columns) > 1 else None
        for _, r in df.iterrows():
            if la_trong(r[c_ten]):
                continue
            khoa = theo_nhan.get(chuan_hoa_nhan(r[c_ten]))
            if not khoa:
                canh_bao.append(f"ThongTin: bỏ qua thuộc tính lạ '{r[c_ten]}'.")
                continue
            gt = r[c_gt] if c_gt else None
            thong_tin[khoa] = "" if la_trong(gt) else str(gt).strip()
    for khoa, nhan, bat_buoc, _, _ in TRUONG_THONG_TIN:
        if bat_buoc and la_trong(thong_tin.get(khoa)):
            loi.append(f"ThongTin: thiếu '{nhan}'.")
    if thong_tin.get("ma_phieu") and not re.fullmatch(r"[A-Za-z0-9_\-]+", thong_tin["ma_phieu"]):
        loi.append("ThongTin: 'Mã phiếu' chỉ được gồm chữ không dấu, số, '_' và '-'.")
    for x in tach_danh_sach(thong_tin.get("thu_tu_trang")):
        if x.lower() not in TRANG_HOP_LE:
            loi.append(
                f"ThongTin: trang '{x}' không hợp lệ trong 'Thứ tự trang'. "
                f"Chọn trong: Bảng điểm, Biểu đồ, Ý kiến, Mẫu phiếu."
            )
    if doc_co_khong(thong_tin.get("an_trang_y_kien_trong"), True) is None:
        loi.append("ThongTin: 'Ẩn trang ý kiến nếu trống' phải là Có hoặc Không.")
    if str(thong_tin.get("danh_so_mau_phieu") or "STT").strip().lower() not in {"stt", "mã", "ma"}:
        loi.append("ThongTin: 'Đánh số tiêu chí trên mẫu phiếu' phải là STT hoặc Mã.")

    # --- ThangDiem --------------------------------------------------------
    df = _doc_sheet(sheets, "ThangDiem", loi)
    thang: list[MucThang] = []
    if not df.empty:
        c_muc, c_nhan, c_gt = _cot(df, "Mức"), _cot(df, "Nhãn"), _cot(df, "Giá trị")
        if not c_muc:
            loi.append("ThangDiem: thiếu cột 'Mức'.")
        else:
            for i, r in df.iterrows():
                muc = doc_so(r[c_muc])
                if muc is None:
                    loi.append(f"ThangDiem dòng {i + 2}: 'Mức' phải là số.")
                    continue
                gt = doc_so(r[c_gt]) if c_gt else None
                nhan = "" if (not c_nhan or la_trong(r[c_nhan])) else str(r[c_nhan]).strip()
                thang.append(MucThang(muc, nhan, muc if gt is None else gt))
    if len(thang) < 2:
        loi.append("ThangDiem: cần ít nhất 2 mức.")
    if len({m.muc for m in thang}) != len(thang):
        loi.append("ThangDiem: các 'Mức' bị trùng nhau.")

    # --- NhomVD -----------------------------------------------------------
    df = _doc_sheet(sheets, "NhomVD", loi)
    nhom: list[NhomVD] = []
    if not df.empty:
        c_ma, c_ten = _cot(df, "Mã"), _cot(df, "Tên")
        c_mau, c_ts = _cot(df, "Màu"), _cot(df, "Trọng số")
        c_tinh, c_hien = _cot(df, "Tính vào"), _cot(df, "Hiện")
        if not c_ma or not c_ten:
            loi.append("NhomVD: cần có cột 'Mã' và 'Tên nhóm'.")
        else:
            for i, r in df.iterrows():
                dong = i + 2
                if la_trong(r[c_ma]):
                    loi.append(f"NhomVD dòng {dong}: thiếu Mã.")
                    continue
                mau = "" if (not c_mau or la_trong(r[c_mau])) else str(r[c_mau]).strip()
                if mau and not re.fullmatch(r"#?[0-9A-Fa-f]{6}", mau):
                    loi.append(f"NhomVD dòng {dong}: màu '{mau}' không đúng dạng #RRGGBB.")
                    mau = ""
                if mau and not mau.startswith("#"):
                    mau = "#" + mau
                ts = doc_so(r[c_ts]) if c_ts else 1.0
                ts = 1.0 if ts is None and (not c_ts or la_trong(r[c_ts])) else ts
                if ts is None or ts < 0:
                    loi.append(f"NhomVD dòng {dong}: Trọng số phải là số ≥ 0.")
                    ts = 1.0
                tinh = doc_co_khong(r[c_tinh], True) if c_tinh else True
                hien = doc_co_khong(r[c_hien], True) if c_hien else True
                if tinh is None or hien is None:
                    loi.append(f"NhomVD dòng {dong}: cột 'Tính vào TBC'/'Hiện trong báo cáo' phải là Có hoặc Không.")
                nhom.append(
                    NhomVD(
                        ma=str(r[c_ma]).strip(),
                        ten="" if la_trong(r[c_ten]) else str(r[c_ten]).strip(),
                        mau=mau or MAU_MAC_DINH[len(nhom) % len(MAU_MAC_DINH)],
                        trong_so=ts,
                        tinh_tbc=bool(tinh),
                        hien=bool(hien),
                    )
                )
    ma_nhom = [n.ma for n in nhom]
    if len(set(ma_nhom)) != len(ma_nhom):
        loi.append("NhomVD: Mã nhóm bị trùng.")
    if not nhom:
        loi.append("NhomVD: cần ít nhất một nhóm.")
    elif not any(n.tinh_tbc for n in nhom):
        loi.append("NhomVD: cần ít nhất một nhóm có 'Tính vào TBC' = Có.")

    # --- TieuChi ----------------------------------------------------------
    df = _doc_sheet(sheets, "TieuChi", loi)
    theo_ma_nhom = {n.ma: n for n in nhom}
    if not df.empty:
        c_stt, c_ma, c_nd = _cot(df, "STT"), _cot(df, "Mã"), _cot(df, "Nội dung")
        c_nhom, c_ts, c_cot = _cot(df, "Nhóm"), _cot(df, "Trọng số"), _cot(df, "Cột dữ liệu")
        if not (c_stt and c_nd and c_nhom):
            loi.append("TieuChi: cần có cột 'STT', 'Nội dung', 'Nhóm'.")
        else:
            da_co_stt, da_co_cot = set(), set()
            for i, r in df.iterrows():
                dong = i + 2
                stt = doc_so(r[c_stt])
                if stt is None or stt != int(stt) or stt < 1:
                    loi.append(f"TieuChi dòng {dong}: STT phải là số nguyên dương.")
                    continue
                stt = int(stt)
                if stt in da_co_stt:
                    loi.append(f"TieuChi dòng {dong}: STT {stt} bị trùng.")
                    continue
                da_co_stt.add(stt)
                ma_nh = "" if la_trong(r[c_nhom]) else str(r[c_nhom]).strip()
                if ma_nh not in theo_ma_nhom:
                    loi.append(f"TieuChi dòng {dong}: nhóm '{ma_nh}' không có trong sheet NhomVD.")
                    continue
                if la_trong(r[c_nd]):
                    loi.append(f"TieuChi dòng {dong}: thiếu Nội dung.")
                ts = doc_so(r[c_ts]) if c_ts else 1.0
                ts = 1.0 if ts is None and (not c_ts or la_trong(r[c_ts])) else ts
                if ts is None or ts < 0:
                    loi.append(f"TieuChi dòng {dong}: Trọng số phải là số ≥ 0.")
                    ts = 1.0
                ma = f"TC{stt}" if (not c_ma or la_trong(r[c_ma])) else str(r[c_ma]).strip()
                cot = ma if (not c_cot or la_trong(r[c_cot])) else str(r[c_cot]).strip()
                if cot in da_co_cot:
                    loi.append(f"TieuChi dòng {dong}: cột dữ liệu '{cot}' bị dùng cho hai tiêu chí.")
                da_co_cot.add(cot)
                theo_ma_nhom[ma_nh].tieu_chi.append(
                    TieuChi(
                        stt=stt,
                        ma=ma,
                        noi_dung="" if la_trong(r[c_nd]) else str(r[c_nd]).strip(),
                        nhom=ma_nh,
                        trong_so=ts,
                        cot_du_lieu=cot,
                    )
                )
    for n in nhom:
        n.tieu_chi.sort(key=lambda t: t.stt)
        if not n.tieu_chi:
            loi.append(f"NhomVD: nhóm '{n.ma}' chưa có tiêu chí nào.")
        elif sum(t.trong_so for t in n.tieu_chi) <= 0:
            loi.append(f"TieuChi: tổng trọng số các tiêu chí của nhóm '{n.ma}' phải > 0.")
    if nhom and sum(n.trong_so for n in nhom if n.tinh_tbc) <= 0:
        loi.append("NhomVD: tổng trọng số các nhóm tính vào TBC phải > 0.")

    # --- CachTinh ---------------------------------------------------------
    cach_tinh = cach_tinh_mac_dinh()
    df = _doc_sheet(sheets, "CachTinh", canh_bao)
    if not df.empty:
        c_ten, c_gt = df.columns[0], df.columns[1] if len(df.columns) > 1 else None
        vao = {r[c_ten]: (r[c_gt] if c_gt else None) for _, r in df.iterrows() if not la_trong(r[c_ten])}
        cach_tinh.update(chuan_hoa_cach_tinh(vao, loi, "CachTinh"))
    if ghi_de_cach_tinh:
        cach_tinh.update(chuan_hoa_cach_tinh(ghi_de_cach_tinh, loi, "Cấu hình đợt tổng hợp"))
    kiem_tra_cach_tinh(cach_tinh, loi)

    if loi:
        raise LoiMauPhieu(nguon, loi)
    return MauPhieu(thong_tin, thang, nhom, cach_tinh, duong_dan, canh_bao)


# ---------------------------------------------------------------------------
# Ghi (tạo mới / mẫu trắng)
# ---------------------------------------------------------------------------

_DAM = Font(bold=True)
_NEN_TIEU_DE = PatternFill("solid", fgColor="B7DEE8")
_VIEN = Border(*(Side(style="thin", color="999999"),) * 4)
_XUONG_DONG = Alignment(wrap_text=True, vertical="top")

HUONG_DAN = [
    "HƯỚNG DẪN KHAI BÁO MẪU PHIẾU",
    "",
    "File này là định nghĩa của MỘT loại phiếu. Sửa trực tiếp rồi lưu lại; lần chạy sau sẽ dùng nội dung mới.",
    "Nhập lại vào phần mềm: màn hình Mẫu phiếu → Nhập từ Excel.",
    "",
    "Sheet ThongTin  – thông tin chung, tên cột trong file dữ liệu, tiêu đề và nhãn trong báo cáo.",
    "Sheet ThangDiem – các mức đánh giá. 'Giá trị quy đổi' là điểm dùng để tính (mặc định bằng Mức).",
    "Sheet NhomVD    – các nhóm vấn đề (VĐ1, VĐ2...). Thứ tự dòng = thứ tự in trong bảng điểm và mẫu phiếu.",
    "                  Trọng số: dùng khi 'Cách tính TBC' = Theo vấn đề.",
    "                  Tính vào TBC = Không: nhóm vẫn được tổng hợp nhưng không cộng vào điểm trung bình chung.",
    "                  Hiện trong báo cáo = Không: không in nhóm trong bảng điểm (vẫn in trên mẫu phiếu).",
    "Sheet TieuChi   – mỗi dòng một tiêu chí. 'Nhóm' phải trùng Mã ở sheet NhomVD.",
    "                  Trọng số: tiêu chí quan trọng hơn thì đặt lớn hơn (mặc định 1).",
    "                  Cột dữ liệu: tên cột trong file Excel dữ liệu; để trống thì dùng Mã (ví dụ TC1).",
    "Sheet CachTinh  – các tham số cách tính điểm; chọn giá trị trong danh sách thả xuống.",
    "",
    "CÔNG THỨC",
    "  Điểm tiêu chí của một dòng   = trung bình điểm quy đổi của các phiếu hợp lệ trong dòng.",
    "  TB VĐ của một dòng           = Σ(trọng số tiêu chí × điểm tiêu chí) / Σ trọng số tiêu chí trong nhóm.",
    "  TBC của một dòng             = theo tham số 'Cách tính TBC'.",
    "  Điểm cá nhân/đơn vị/trường   = gộp các dòng theo 'Trọng số khi gộp các dòng' và 'TB đơn vị và trường tính từ'.",
]


def _ghi_bang(ws, tieu_de: list[str], dong: list[list], rong: list[int]):
    ws.append(tieu_de)
    for c in ws[1]:
        c.font, c.fill, c.border = _DAM, _NEN_TIEU_DE, _VIEN
        c.alignment = Alignment(wrap_text=True, vertical="center")
    for d in dong:
        ws.append(d)
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        for c in row:
            c.border, c.alignment = _VIEN, _XUONG_DONG
    for i, w in enumerate(rong):
        ws.column_dimensions[chr(65 + i)].width = w
    ws.freeze_panes = "A2"


def _dv_danh_sach(ws, lua_chon: list[str], vung: str):
    dv = DataValidation(type="list", formula1='"' + ",".join(lua_chon) + '"', allow_blank=True)
    dv.error, dv.errorTitle = "Chọn một giá trị trong danh sách.", "Giá trị không hợp lệ"
    ws.add_data_validation(dv)
    dv.add(vung)


def ghi_mau_phieu(dn: dict, dich: Union[Path, IO[bytes]]):
    """Ghi định nghĩa (dạng dict) ra file Excel.

    dn = {"thong_tin": {khóa: giá trị}, "thang": [(mức, nhãn, giá trị)],
          "nhom": [{"ma","ten","mau","trong_so","tinh_tbc","hien"}],
          "tieu_chi": [{"stt","ma","noi_dung","nhom","trong_so","cot_du_lieu"}],
          "cach_tinh": {khóa: giá trị}}
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "HuongDan"
    for dong in HUONG_DAN:
        ws.append([dong])
    ws["A1"].font = Font(bold=True, size=14)
    ws["A17"].font = _DAM
    ws.column_dimensions["A"].width = 130

    ws = wb.create_sheet("ThongTin")
    tt = dn.get("thong_tin", {})
    _ghi_bang(
        ws,
        ["Thuộc tính", "Giá trị", "Hướng dẫn"],
        [[nhan + (" (*)" if bb else ""), tt.get(khoa, md), hd] for khoa, nhan, bb, md, hd in TRUONG_THONG_TIN],
        [34, 70, 90],
    )
    for i, (khoa, *_) in enumerate(TRUONG_THONG_TIN, start=2):
        if khoa == "an_trang_y_kien_trong":
            _dv_danh_sach(ws, CO_KHONG, f"B{i}")
        if khoa == "danh_so_mau_phieu":
            _dv_danh_sach(ws, ["STT", "Mã"], f"B{i}")

    ws = wb.create_sheet("ThangDiem")
    _ghi_bang(
        ws,
        ["Mức", "Nhãn", "Giá trị quy đổi"],
        [[m["muc"], m.get("nhan", ""), m.get("gia_tri")] for m in map(_muc_thang_dict, dn["thang"])],
        [8, 30, 16],
    )

    ws = wb.create_sheet("NhomVD")
    nhom = dn["nhom"]
    _ghi_bang(
        ws,
        ["Mã", "Tên nhóm", "Màu (#RRGGBB)", "Trọng số", "Tính vào TBC", "Hiện trong báo cáo"],
        [
            [
                n["ma"],
                n["ten"],
                n.get("mau") or MAU_MAC_DINH[i % len(MAU_MAC_DINH)],
                n.get("trong_so", 1),
                "Có" if n.get("tinh_tbc", True) else "Không",
                "Có" if n.get("hien", True) else "Không",
            ]
            for i, n in enumerate(nhom)
        ],
        [8, 50, 16, 10, 14, 18],
    )
    for i in range(2, len(nhom) + 2):
        mau = str(ws[f"C{i}"].value).lstrip("#")
        ws[f"C{i}"].fill = PatternFill("solid", fgColor=mau)
    _dv_danh_sach(ws, CO_KHONG, "E2:F100")

    ws = wb.create_sheet("TieuChi")
    _ghi_bang(
        ws,
        ["STT", "Mã", "Nội dung", "Nhóm", "Trọng số", "Cột dữ liệu (để trống = theo Mã)"],
        [
            [
                t["stt"],
                t.get("ma", f"TC{t['stt']}"),
                t["noi_dung"],
                t["nhom"],
                t.get("trong_so", 1),
                t.get("cot_du_lieu", ""),
            ]
            for t in dn["tieu_chi"]
        ],
        [6, 8, 100, 8, 10, 30],
    )
    dv = DataValidation(type="list", formula1="NhomVD!$A$2:$A$100", allow_blank=False)
    ws.add_data_validation(dv)
    dv.add("D2:D500")

    ws = wb.create_sheet("CachTinh")
    ct = {**cach_tinh_mac_dinh(), **dn.get("cach_tinh", {})}
    _ghi_bang(
        ws,
        ["Tham số", "Giá trị", "Các lựa chọn", "Giải thích"],
        [[nhan, ct[khoa], ", ".join(lc) if lc else "(số)", hd] for khoa, nhan, _, lc, hd in THAM_SO_CACH_TINH],
        [34, 18, 28, 100],
    )
    for i, (_, _, _, lc, _) in enumerate(THAM_SO_CACH_TINH, start=2):
        if lc:
            _dv_danh_sach(ws, lc, f"B{i}")

    if isinstance(dich, Path):
        dich.parent.mkdir(parents=True, exist_ok=True)
    wb.save(dich)


MAU_TRANG = {
    "thong_tin": {
        "ma_phieu": "MA_PHIEU_MOI",
        "ten_phieu": "PHIẾU LẤY Ý KIẾN PHẢN HỒI CỦA ... VỀ ...",
        "cot_dinh_danh": "Học kỳ",
        "cot_y_kien": "Ý kiến góp ý",
    },
    "thang": [
        (1, "Hoàn toàn không đồng ý", 1),
        (2, "Không đồng ý", 2),
        (3, "Trung lập", 3),
        (4, "Đồng ý", 4),
        (5, "Hoàn toàn đồng ý", 5),
    ],
    "nhom": [{"ma": "VĐ1", "ten": "Tên nhóm vấn đề 1"}, {"ma": "VĐ2", "ten": "Tên nhóm vấn đề 2"}],
    "tieu_chi": [
        {"stt": 1, "noi_dung": "Nội dung tiêu chí 1", "nhom": "VĐ1"},
        {"stt": 2, "noi_dung": "Nội dung tiêu chí 2", "nhom": "VĐ1"},
        {"stt": 3, "noi_dung": "Nội dung tiêu chí 3", "nhom": "VĐ2"},
    ],
}
