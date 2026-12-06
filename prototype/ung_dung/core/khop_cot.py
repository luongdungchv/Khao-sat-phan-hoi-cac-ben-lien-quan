"""Đối chiếu cột của tệp Excel dữ liệu với cấu hình mẫu phiếu (đặc tả: docs/dac_ta/MAU_EXCEL.md).

Đây là hàm DUY NHẤT quyết định cột nào của tệp được dùng cho cột nào của cấu hình.
Mọi đường nhập dữ liệu (giao diện, API, dòng lệnh, kiểm thử) đều đi qua ``doi_chieu``.

Quy tắc:
* Khớp chính xác (``khop``): tên cột trong tệp giống hệt tên trong cấu hình.
* Khớp sau chuẩn hóa (``khop_chuan_hoa``): chỉ khác khoảng trắng thừa, hoa/thường, dấu ':' cuối,
  hoặc dạng mã Unicode (NFC/NFD). KHÔNG bỏ dấu tiếng Việt.
* Không bao giờ tự ghép theo mã tiêu chí ("TC1", "1") hay theo nội dung: những trường hợp đó chỉ là
  GỢI Ý; người dùng phải xác nhận bằng bộ ghép cột (``ghep_tay``).
* Thiếu hoặc trùng bất kỳ cột bắt buộc nào thì không được tính điểm (``cho_phep = False``).
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import asdict, dataclass, field
from typing import Optional

from .mau_phieu import MauPhieu

KHOP = "khop"
KHOP_CHUAN_HOA = "khop_chuan_hoa"
GHEP_TAY = "ghep_tay"
THIEU = "thieu"
TRUNG = "trung"
DUNG_DUOC = {KHOP, KHOP_CHUAN_HOA, GHEP_TAY}

LOAI_CA_NHAN, LOAI_DON_VI, LOAI_DINH_DANH = "ca_nhan", "don_vi", "dinh_danh"
LOAI_KEM_Y_KIEN, LOAI_Y_KIEN, LOAI_TIEU_CHI = "kem_y_kien", "y_kien", "tieu_chi"
NHAN_LOAI = {
    LOAI_CA_NHAN: "Cá nhân",
    LOAI_DON_VI: "Đơn vị",
    LOAI_DINH_DANH: "Định danh dòng",
    LOAI_KEM_Y_KIEN: "Hiển thị kèm ý kiến",
    LOAI_Y_KIEN: "Ý kiến",
    LOAI_TIEU_CHI: "Tiêu chí",
}
_BAT_BUOC = {LOAI_CA_NHAN, LOAI_DON_VI, LOAI_DINH_DANH, LOAI_TIEU_CHI}


@dataclass
class CotCauHinh:
    khoa: str  # "cot:<tên>" cho cột thông tin, "TC<stt>" cho tiêu chí
    ten: str  # tên cột mong đợi trong tệp
    loai: list[str]  # một cột có thể vừa là đơn vị vừa là định danh
    bat_buoc: bool
    mo_ta: str = ""  # nội dung tiêu chí (nếu là cột tiêu chí)


@dataclass
class GoiY:
    cot_tep: str
    chi_so: int
    diem: float
    ly_do: str


@dataclass
class DongDoiChieu:
    khoa: str
    ten: str
    loai: list[str]
    bat_buoc: bool
    mo_ta: str
    trang_thai: str
    cot_tep: Optional[str] = None
    chi_so: Optional[int] = None
    ghi_chu: str = ""
    goi_y: list[GoiY] = field(default_factory=list)


@dataclass
class KetQuaDoiChieu:
    cot: list[DongDoiChieu]
    cot_thua: list[dict]
    cho_phep: bool
    loi: list[str]
    canh_bao: list[str]

    @property
    def anh_xa(self) -> dict[str, int]:
        """khóa cột cấu hình → chỉ số cột trong tệp (chỉ các cột dùng được)."""
        return {d.khoa: d.chi_so for d in self.cot if d.trang_thai in DUNG_DUOC and d.chi_so is not None}

    def sang_dict(self) -> dict:
        return {
            "cot": [asdict(d) for d in self.cot],
            "cot_thua": self.cot_thua,
            "cho_phep": self.cho_phep,
            "loi": self.loi,
            "canh_bao": self.canh_bao,
            "anh_xa": self.anh_xa,
        }


def chuan_hoa_ten_cot(s) -> str:
    """Chuẩn hóa để so khớp: NFC, gộp khoảng trắng, bỏ ':' cuối, không phân biệt hoa thường. Giữ dấu."""
    s = unicodedata.normalize("NFC", "" if s is None else str(s))
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\s*:+$", "", s).strip()
    return s.casefold()


def cot_cau_hinh(mp: MauPhieu) -> list[CotCauHinh]:
    """Danh sách cột cấu hình theo đúng thứ tự trong mẫu Excel nhập liệu."""
    theo_ten: dict[str, CotCauHinh] = {}

    def them(ten: str, loai: str):
        ten = (ten or "").strip()
        if not ten:
            return
        if ten in theo_ten:
            c = theo_ten[ten]
            if loai not in c.loai:
                c.loai.append(loai)
            c.bat_buoc = c.bat_buoc or loai in _BAT_BUOC
            return
        theo_ten[ten] = CotCauHinh(f"cot:{ten}", ten, [loai], loai in _BAT_BUOC)

    them(mp.thong_tin["cot_ca_nhan"], LOAI_CA_NHAN)
    them(mp.cot_don_vi, LOAI_DON_VI)
    for t in mp.danh_sach("cot_dinh_danh"):
        them(t, LOAI_DINH_DANH)
    for t in mp.danh_sach("cot_kem_y_kien"):
        them(t, LOAI_KEM_Y_KIEN)
    dau = list(theo_ten.values())
    tc = [
        CotCauHinh(t.khoa, t.cot_du_lieu, [LOAI_TIEU_CHI], True, t.noi_dung)
        for t in sorted(mp.tieu_chi, key=lambda t: t.stt)
    ]
    duoi = [CotCauHinh(f"cot:{t}", t, [LOAI_Y_KIEN], False) for t in mp.danh_sach("cot_y_kien") if t not in theo_ten]
    for t in mp.danh_sach("cot_y_kien"):
        if t in theo_ten and LOAI_Y_KIEN not in theo_ten[t].loai:
            theo_ten[t].loai.append(LOAI_Y_KIEN)
    return dau + tc + duoi


def ma_cau_truc(mp: MauPhieu) -> str:
    """Mã nhận diện cấu trúc cột: băm SHA-256 của danh sách (tên cột, bắt buộc) theo thứ tự."""
    noi_dung = json.dumps([[c.ten, c.bat_buoc] for c in cot_cau_hinh(mp)], ensure_ascii=False)
    return hashlib.sha256(noi_dung.encode("utf-8")).hexdigest()[:16]


def _goi_y(c: CotCauHinh, mp: MauPhieu, tieu_de: list[str], da_dung: set[int]) -> list[GoiY]:
    from rapidfuzz import fuzz

    kq: dict[int, GoiY] = {}
    ma_tc = None
    if LOAI_TIEU_CHI in c.loai:
        stt = int(c.khoa[2:])
        tc = next(t for t in mp.tieu_chi if t.stt == stt)
        ma_tc = {chuan_hoa_ten_cot(x) for x in (tc.ma, f"TC{stt}", str(stt))}
    for i, h in enumerate(tieu_de):
        if i in da_dung or not str(h).strip():
            continue
        hc = chuan_hoa_ten_cot(h)
        if ma_tc and hc in ma_tc:
            kq[i] = GoiY(h, i, 100.0, "Trùng mã/số thứ tự tiêu chí")
            continue
        diem = fuzz.token_set_ratio(chuan_hoa_ten_cot(c.ten), hc)
        ly_do = "Gần giống tên cột"
        if c.mo_ta:
            d2 = fuzz.token_set_ratio(chuan_hoa_ten_cot(c.mo_ta), hc)
            if d2 > diem:
                diem, ly_do = d2, "Gần giống nội dung tiêu chí"
        if diem >= 60:
            kq[i] = GoiY(h, i, round(float(diem), 1), ly_do)
    return sorted(kq.values(), key=lambda g: -g.diem)[:3]


def doi_chieu(mp: MauPhieu, tieu_de: list, bo_ghep: Optional[dict[str, str]] = None) -> KetQuaDoiChieu:
    """So khớp hàng tiêu đề của tệp với cấu hình.

    tieu_de : tên các cột trong tệp, theo vị trí (giữ nguyên cả cột trùng tên).
    bo_ghep : {khóa cột cấu hình: tên cột trong tệp} do người dùng xác nhận (bộ ghép cột).
    """
    tieu_de = ["" if h is None else str(h) for h in tieu_de]
    bo_ghep = bo_ghep or {}
    chuan = [chuan_hoa_ten_cot(h) for h in tieu_de]
    cac_cot = cot_cau_hinh(mp)
    dong: list[DongDoiChieu] = []
    for c in cac_cot:
        d = DongDoiChieu(c.khoa, c.ten, list(c.loai), c.bat_buoc, c.mo_ta, THIEU)
        if c.khoa in bo_ghep and bo_ghep[c.khoa]:
            ten_ghep = bo_ghep[c.khoa]
            vi_tri = [i for i, h in enumerate(tieu_de) if h == ten_ghep]
            if len(vi_tri) == 1:
                d.trang_thai, d.cot_tep, d.chi_so = GHEP_TAY, ten_ghep, vi_tri[0]
                d.ghi_chu = "Ghép thủ công (đã xác nhận)"
            elif len(vi_tri) > 1:
                d.trang_thai, d.ghi_chu = TRUNG, f"Cột ghép '{ten_ghep}' xuất hiện {len(vi_tri)} lần trong tệp"
            else:
                d.ghi_chu = f"Bộ ghép cột chỉ tới cột '{ten_ghep}' nhưng tệp không có cột này"
            dong.append(d)
            continue
        chinh_xac = [i for i, h in enumerate(tieu_de) if h == c.ten]
        gan_dung = [i for i, h in enumerate(chuan) if h == chuan_hoa_ten_cot(c.ten)]
        if len(chinh_xac) == 1 and len(gan_dung) == 1:
            d.trang_thai, d.cot_tep, d.chi_so = KHOP, tieu_de[chinh_xac[0]], chinh_xac[0]
        elif len(gan_dung) > 1:
            d.trang_thai = TRUNG
            d.ghi_chu = "Tệp có nhiều cột cùng tên: " + ", ".join(f"cột {i + 1} '{tieu_de[i]}'" for i in gan_dung)
        elif len(gan_dung) == 1:
            i = gan_dung[0]
            d.trang_thai, d.cot_tep, d.chi_so = KHOP_CHUAN_HOA, tieu_de[i], i
            d.ghi_chu = f"Tên trong tệp là '{tieu_de[i]}' (khác khoảng trắng, hoa/thường hoặc dấu ':')"
        dong.append(d)

    # Một cột của tệp không được dùng cho hai cột cấu hình.
    loi: list[str] = []
    dem: dict[int, list[DongDoiChieu]] = {}
    for d in dong:
        if d.trang_thai in DUNG_DUOC and d.chi_so is not None:
            dem.setdefault(d.chi_so, []).append(d)
    for i, ds in dem.items():
        if len(ds) > 1:
            for d in ds:
                d.trang_thai = TRUNG
                d.ghi_chu = f"Cột '{tieu_de[i]}' của tệp được ghép cho nhiều cột cấu hình"
            loi.append(f"Cột '{tieu_de[i]}' của tệp được ghép cho nhiều cột: {', '.join(d.ten for d in ds)}.")

    da_dung = {d.chi_so for d in dong if d.trang_thai in DUNG_DUOC and d.chi_so is not None}
    for d, c in zip(dong, cac_cot, strict=False):
        if d.trang_thai == THIEU:
            d.goi_y = _goi_y(c, mp, tieu_de, da_dung)

    canh_bao: list[str] = []
    for d in dong:
        ten_loai = "/".join(NHAN_LOAI[x] for x in d.loai)
        if d.trang_thai == THIEU:
            (loi if d.bat_buoc else canh_bao).append(
                f"Thiếu cột {ten_loai.lower()} '{d.ten}'" + ("" if d.bat_buoc else " (không bắt buộc)") + "."
            )
        elif d.trang_thai == TRUNG and not any(d.ten in x for x in loi):
            (loi if d.bat_buoc else canh_bao).append(f"Cột '{d.ten}' bị trùng: {d.ghi_chu}.")
        elif d.trang_thai == KHOP_CHUAN_HOA:
            canh_bao.append(f"Cột '{d.ten}': {d.ghi_chu}.")
    thua = [{"ten": h, "chi_so": i} for i, h in enumerate(tieu_de) if i not in da_dung and h.strip()]
    cho_phep = all(d.trang_thai in DUNG_DUOC for d in dong if d.bat_buoc)
    return KetQuaDoiChieu(dong, thua, cho_phep, loi, canh_bao)


def bo_ghep_tu_doi_chieu(kq: KetQuaDoiChieu) -> dict[str, str]:
    """Bộ ghép cột (khóa → tên cột tệp) từ kết quả đã dùng được, để lưu lại dùng lần sau."""
    return {d.khoa: d.cot_tep for d in kq.cot if d.trang_thai == GHEP_TAY and d.cot_tep}
