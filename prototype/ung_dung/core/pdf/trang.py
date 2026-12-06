"""Bốn khuôn trang PDF bằng ReportLab (đặc tả: docs/dac_ta/BAO_CAO_PDF.md).

Mỗi hàm trả về bytes của một PDF (có thể nhiều trang). Việc ghép do ``ghep.py`` làm.
Bố cục bám theo bản HTML cũ trong khaosat/bao_cao.py và mẫu DuongThanhNam1.pdf.
"""

from __future__ import annotations

import io
import math
from typing import Optional
from xml.sax.saxutils import escape

import pandas as pd
from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import Flowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..dinh_dang import dien_bien, lam_tron, ten_hien_thi
from ..du_lieu import CA_NHAN, CAU_HOI, Y_KIEN, DuLieu
from ..mau_phieu import MauPhieu
from ..tinh_diem import DU_DIEU_KIEN, SO_PHIEU, TBC, KetQua
from ..xuat_excel import sap_xep_dong
from . import phong_chu

NEN_TIEU_DE = colors.HexColor("#B7DEE8")
NEN_TBC = colors.HexColor("#948A54")
MAU_COT = ["#4BACC6", "#9BBB59", "#F79646"]
LE_NGANG = dict(leftMargin=0.8 * cm, rightMargin=0.8 * cm, topMargin=1 * cm, bottomMargin=1 * cm)
LE_DOC = dict(leftMargin=1.5 * cm, rightMargin=1.5 * cm, topMargin=1.2 * cm, bottomMargin=1.2 * cm)


def _kieu(
    ten: str,
    font: str = "Sans",
    co: float = 8,
    dam: bool = False,
    nghieng: bool = False,
    can: int = TA_CENTER,
    mau=colors.black,
    dong: Optional[float] = None,
) -> ParagraphStyle:
    hau_to = ("-b" if dam else "") + ("i" if nghieng and dam else ("-i" if nghieng else ""))
    return ParagraphStyle(
        ten, fontName=font + hau_to, fontSize=co, leading=dong or co * 1.2, alignment=can, textColor=mau
    )


def _dung(phan: list, ngang: bool, tieu_de_tai_lieu: str = "") -> bytes:
    phong_chu.dang_ky_font()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4) if ngang else A4,
        title=tieu_de_tai_lieu,
        author="Phòng Thanh tra",
        **(LE_NGANG if ngang else LE_DOC),
    )
    doc.build(phan)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Trang 1: bảng điểm
# ---------------------------------------------------------------------------


def trang_bang_diem(mp: MauPhieu, kq: KetQua, ten: str, bien: dict) -> bytes:
    phong_chu.dang_ky_font()
    so_le = int(mp.cach_tinh["so_chu_so_thap_phan"])
    ten_cot = ten_hien_thi(mp)
    hien_so_phieu = mp.cach_tinh["hien_so_phieu"] == "Có"
    cot_dd = kq.cot_dinh_danh
    dong = sap_xep_dong(kq.dong[kq.dong[CA_NHAN] == ten], cot_dd)
    nhom = mp.nhom_hien
    cot_tinh = [SO_PHIEU] if hien_so_phieu else []
    so_cot_chu = len(cot_dd) + len(cot_tinh)

    k_td = _kieu("td", co=7.5, dam=True)
    k_tc = _kieu("tc", font="Serif", co=7.5, dam=True)
    k_o = _kieu("o", co=8)
    k_o_dam = _kieu("od", co=8, dam=True)
    k_it = _kieu("it", co=8, nghieng=True, mau=colors.HexColor("#7F7F7F"))
    k_it_dam = _kieu("itd", co=8, dam=True, nghieng=True, mau=colors.HexColor("#7F7F7F"))

    h1, h2, kieu = [], [], []
    for c in cot_dd + cot_tinh:
        h1.append(Paragraph(escape(c), k_td))
        h2.append("")
    for i in range(so_cot_chu):
        kieu += [("SPAN", (i, 0), (i, 1)), ("BACKGROUND", (i, 0), (i, 1), NEN_TIEU_DE)]
    j = so_cot_chu
    for n in nhom:
        mau = colors.HexColor(n.mau)
        rong = len(n.tieu_chi) + 1
        h1 += [Paragraph(f"{escape(n.ma)}: {escape(n.ten)}", k_td)] + [""] * (rong - 1)
        h2 += [Paragraph(escape(t.ma), k_tc) for t in n.tieu_chi] + [Paragraph(escape(ten_cot[n.khoa]), k_tc)]
        kieu += [("SPAN", (j, 0), (j + rong - 1, 0)), ("BACKGROUND", (j, 0), (j + rong - 1, 1), mau)]
        j += rong
    h1.append(Paragraph(escape(ten_cot[TBC]), _kieu("tbc", co=8, dam=True, mau=colors.white)))
    h2.append("")
    kieu += [("SPAN", (j, 0), (j, 1)), ("BACKGROUND", (j, 0), (j, 1), NEN_TBC)]

    than, co_it_phieu = [], False
    for _, r in dong.iterrows():
        du = bool(r[DU_DIEU_KIEN])
        co_it_phieu |= not du
        ko, kd = (k_o, k_o_dam) if du else (k_it, k_it_dam)
        o = [Paragraph(escape(str(r[c])), ko) for c in cot_dd] + [Paragraph(str(int(r[c])), ko) for c in cot_tinh]
        for n in nhom:
            o += [Paragraph(lam_tron(r[t.khoa], so_le), ko) for t in n.tieu_chi]
            o.append(Paragraph(lam_tron(r[n.khoa], so_le), kd))
        o.append(Paragraph(lam_tron(r[TBC], so_le) + ("" if du else "*"), kd))
        than.append(o)

    rong_trang = landscape(A4)[0] - LE_NGANG["leftMargin"] - LE_NGANG["rightMargin"]
    rong_chu = []
    for c in cot_dd:
        dai = max([len(c)] + [len(str(v)) for v in dong[c]])
        rong_chu.append(min(128, max(36, dai * 4.9 + 10)))
    rong_chu += [34] * len(cot_tinh)
    so_cot_diem = sum(len(n.tieu_chi) + 1 for n in nhom) + 1
    rong_diem = max(18, (rong_trang - sum(rong_chu)) / so_cot_diem)

    bang = Table([h1, h2] + than, colWidths=rong_chu + [rong_diem] * so_cot_diem, repeatRows=2)
    bang.setStyle(
        TableStyle(
            kieu
            + [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, 1), 0.8, colors.white),
                ("LINEBELOW", (0, 2), (-1, -1), 0.3, colors.HexColor("#E6E6E6")),
                ("TOPPADDING", (0, 2), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 2), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 1.5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 1.5),
            ]
        )
    )
    tieu_de = dien_bien(mp.thong_tin["tieu_de_bang_diem"], **bien)
    phan = [
        Spacer(1, 0.3 * cm),
        Paragraph(escape(tieu_de), _kieu("h1", "Serif", 14, dam=True, dong=18)),
        Spacer(1, 0.6 * cm),
        bang,
    ]
    if co_it_phieu:
        phan += [
            Spacer(1, 0.3 * cm),
            Paragraph(
                f"(*) Dòng có dưới {int(mp.cach_tinh['so_phieu_toi_thieu'])} phiếu: chỉ để tham khảo, "
                "không tính vào điểm trung bình.",
                _kieu("ct", co=8, nghieng=True, can=TA_LEFT),
            ),
        ]
    return _dung(phan, True, tieu_de)


# ---------------------------------------------------------------------------
# Trang 2: biểu đồ Cá nhân – Đơn vị – Trường
# ---------------------------------------------------------------------------


def _buoc_dep(gia_tri_max: float) -> float:
    tho = gia_tri_max / 5
    mu = 10 ** math.floor(math.log10(tho))
    for k in (1, 2, 2.5, 5, 10):
        if k * mu >= tho:
            return k * mu
    return 10 * mu


def _chia_dong(s: str, rong: int = 24) -> list[str]:
    dong, hien_tai = [], ""
    for tu in s.split():
        if hien_tai and len(hien_tai) + 1 + len(tu) > rong:
            dong.append(hien_tai)
            hien_tai = tu
        else:
            hien_tai = f"{hien_tai} {tu}".strip()
    return dong + ([hien_tai] if hien_tai else [])


def ve_bieu_do(nhan: list[str], gia_tri: list, tieu_de: str, toi_da: float, so_le: int, rong: float) -> Drawing:
    """Biểu đồ cột vector. Toạ độ thiết kế trên khung 1000×560 rồi co giãn theo ``rong``."""
    phong_chu.dang_ky_font()
    W, H = 1000, 560
    s = rong / W
    trai, phai, tren, duoi = 80, 40, 110, 110
    cao = H - tren - duoi
    buoc = _buoc_dep(toi_da)
    tran = math.ceil(toi_da / buoc - 1e-9) * buoc
    d = Drawing(W * s, H * s)

    def Y(y):  # toạ độ SVG (từ trên xuống) → ReportLab (từ dưới lên)
        return (H - y) * s

    def chu(x, y, txt, co, font="Sans", mau=colors.black, neo="middle"):
        d.add(String(x * s, Y(y), txt, fontName=font, fontSize=co * s, fillColor=mau, textAnchor=neo))

    def yv(v):
        return tren + cao - (v / tran) * cao

    d.add(Rect(1 * s, 1 * s, (W - 2) * s, (H - 2) * s, fillColor=colors.white, strokeColor=colors.HexColor("#7F7F7F")))
    chu(W / 2, 62, tieu_de, 28, "Serif-b", colors.HexColor("#1F497D"))
    v = 0.0
    while v <= tran + 1e-9:
        yy = yv(v)
        d.add(Line(trai * s, Y(yy), (W - phai) * s, Y(yy), strokeColor=colors.HexColor("#D9D9D9")))
        chu(trai - 12, yy + 7, lam_tron(v, 0 if float(buoc).is_integer() else 1), 20, neo="end")
        v += buoc
    d.add(Line(trai * s, Y(tren), trai * s, Y(tren + cao), strokeColor=colors.HexColor("#7F7F7F")))
    d.add(Line(trai * s, Y(tren + cao), (W - phai) * s, Y(tren + cao), strokeColor=colors.HexColor("#7F7F7F")))
    o = (W - trai - phai) / len(nhan)
    rong_cot = min(130, o * 0.42)
    for i, (n, g) in enumerate(zip(nhan, gia_tri, strict=False)):
        cx = trai + o * (i + 0.5)
        if g is not None and not (isinstance(g, float) and math.isnan(g)):
            yy = yv(max(0.0, min(float(g), tran)))
            d.add(
                Rect(
                    (cx - rong_cot / 2) * s,
                    Y(tren + cao),
                    rong_cot * s,
                    (tren + cao - yy) * s,
                    fillColor=colors.HexColor(MAU_COT[i % len(MAU_COT)]),
                    strokeColor=None,
                )
            )
            d.add(
                Rect(
                    (cx - 34) * s,
                    Y(yy - 10),
                    68 * s,
                    34 * s,
                    fillColor=colors.HexColor("#FDEADA"),
                    strokeColor=colors.HexColor("#1F497D"),
                )
            )
            chu(cx, yy - 19, lam_tron(g, so_le), 22, "Sans-b")
        else:
            chu(cx, tren + cao - 12, "(không đủ dữ liệu)", 18, mau=colors.HexColor("#7F7F7F"))
        for k, dd in enumerate(_chia_dong(n)):
            chu(cx, tren + cao + 34 + k * 26, dd, 21)
    return d


def trang_bieu_do(mp: MauPhieu, kq: KetQua, ten: str, bien: dict) -> bytes:
    so_le = int(mp.cach_tinh["so_chu_so_thap_phan"])
    nhan, gia_tri = gia_tri_bieu_do(mp, kq, ten)
    nhan = [dien_bien(x, **bien) for x in nhan]
    rong = landscape(A4)[0] - LE_NGANG["leftMargin"] - LE_NGANG["rightMargin"] - 2.6 * cm
    d = ve_bieu_do(nhan, gia_tri, dien_bien(mp.thong_tin["tieu_de_bieu_do"], **bien), mp.diem_toi_da, so_le, rong)
    d.hAlign = "CENTER"
    return _dung([Spacer(1, 1.6 * cm), d], True, "Biểu đồ")


def gia_tri_bieu_do(mp: MauPhieu, kq: KetQua, ten: str) -> tuple[list[str], list]:
    """Nhãn và giá trị TBC của Cá nhân – (Đơn vị) – Trường; dùng chung cho PDF và giao diện web."""
    nhan = [mp.thong_tin["nhan_bieu_do_ca_nhan"]]
    gia_tri = [kq.ca_nhan.at[ten, TBC]]
    dv = kq.don_vi_cua(ten)
    if dv is not None and dv in kq.don_vi.index:
        nhan.append(mp.thong_tin["nhan_bieu_do_don_vi"])
        gia_tri.append(kq.don_vi.at[dv, TBC])
    nhan.append(mp.thong_tin["nhan_bieu_do_truong"])
    gia_tri.append(kq.truong[TBC])
    return nhan, gia_tri


# ---------------------------------------------------------------------------
# Trang 3: ý kiến
# ---------------------------------------------------------------------------


def trang_y_kien(mp: MauPhieu, dl: DuLieu, yk: pd.DataFrame, ten: str, bien: dict) -> bytes:
    rieng = yk[yk[CA_NHAN] == ten]
    nhieu_cau = len(dl.cot_y_kien) > 1
    cot_kem = dl.cot_kem_y_kien + ([CAU_HOI] if nhieu_cau else [])
    rieng = sap_xep_dong(rieng, cot_kem) if not rieng.empty and cot_kem else rieng
    k_th = _kieu("yth", "Serif", 10, dam=True)
    k_o = _kieu("yo", "Serif", 10, can=TA_LEFT, dong=12.5)
    tieu_de_bang = (
        [Paragraph(escape(mp.thong_tin["nhan_ca_nhan"] or "Cá nhân"), k_th)]
        + [Paragraph(escape(c), k_th) for c in cot_kem]
        + [Paragraph("Ý kiến góp ý", k_th)]
    )
    than = []
    if rieng.empty:
        than.append([Paragraph(escape(ten), k_o)] + [""] * len(cot_kem) + [Paragraph("<i>Không có ý kiến.</i>", k_o)])
    for i, (_, r) in enumerate(rieng.iterrows()):
        than.append(
            [Paragraph(escape(ten), k_o) if i == 0 else ""]
            + [Paragraph(escape(str(r[c])), k_o) for c in cot_kem]
            + [Paragraph(escape(str(r[Y_KIEN])), k_o)]
        )
    rong_trang = landscape(A4)[0] - LE_NGANG["leftMargin"] - LE_NGANG["rightMargin"]
    rong = [rong_trang * 0.16] + [rong_trang * 0.12] * len(cot_kem)
    rong.append(rong_trang - sum(rong))
    den = colors.black
    bang = Table([tieu_de_bang] + than, colWidths=rong, repeatRows=1)
    bang.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#FFC000")),
                ("BACKGROUND", (1, 0), (-2, 0), colors.HexColor("#A9D08E")),
                ("BACKGROUND", (-1, 0), (-1, 0), colors.HexColor("#F8CBAD")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOX", (0, 0), (-1, -1), 0.6, den),
                ("GRID", (1, 0), (-1, -1), 0.6, den),  # cột tên: chỉ kẻ khung, gộp thị giác như rowspan
                ("LINEBELOW", (0, 0), (0, 0), 0.6, den),
                ("LINEAFTER", (0, 0), (0, -1), 0.6, den),
            ]
        )
    )
    tieu_de = dien_bien(mp.thong_tin["tieu_de_y_kien"], **bien)
    phu = dien_bien(mp.thong_tin["tieu_de_phu_y_kien"], **bien)
    k_h = _kieu("yh", "Serif", 11, dam=True, dong=15)
    phan = [Spacer(1, 0.2 * cm), Paragraph(escape(tieu_de), k_h)]
    if phu.strip():
        phan.append(Paragraph(escape(phu), k_h))
    return _dung(phan + [Spacer(1, 1.0 * cm), bang], True, tieu_de)


# ---------------------------------------------------------------------------
# Trang 4: mẫu phiếu (tự sinh từ định nghĩa)
# ---------------------------------------------------------------------------


class _SoTrongVong(Flowable):
    """Số trong vòng tròn (thay cho ký tự ①..⑩ mà font thường không có)."""

    def __init__(self, so: str, r: float = 6.5, co: float = 8.5):
        super().__init__()
        self.so, self.r, self.co = so, r, co
        self.width = self.height = 2 * r

    def draw(self):
        c = self.canv
        c.setLineWidth(0.7)
        c.circle(self.r, self.r, self.r, stroke=1, fill=0)
        c.setFont("Serif-b", self.co)
        c.drawCentredString(self.r, self.r - self.co * 0.35, self.so)


class _VongTron(Flowable):
    def __init__(self, r: float = 4.5):
        super().__init__()
        self.r = r
        self.width = self.height = 2 * r

    def draw(self):
        self.canv.setLineWidth(0.6)
        self.canv.circle(self.r, self.r, self.r, stroke=1, fill=0)


def _ky_hieu_muc(muc: float):
    s = lam_tron(muc, 0 if float(muc).is_integer() else 1)
    return _SoTrongVong(s) if len(s) <= 2 else s


def trang_mau_phieu(mp: MauPhieu) -> bytes:
    phong_chu.dang_ky_font()
    thang = sorted(mp.thang, key=lambda m: m.muc)
    k = len(thang)
    theo_ma = str(mp.thong_tin.get("danh_so_mau_phieu") or "STT").strip().lower() in {"mã", "ma"}
    rong_trang = A4[0] - LE_DOC["leftMargin"] - LE_DOC["rightMargin"]
    k_o = _kieu("mo", "Serif", 10.5, can=TA_LEFT, dong=13)
    k_giua = _kieu("mg", "Serif", 10.5)
    k_nhan = _kieu("mn", "Serif", 9, nghieng=True)
    k_phan = _kieu("mp", "Serif", 10.5, dam=True, nghieng=True, can=TA_LEFT)
    k_th = _kieu("mth", "Serif", 10.5, dam=True, nghieng=True)

    bang_thang = Table(
        [[_ky_hieu_muc(m.muc) for m in thang], [Paragraph(escape(m.nhan), k_nhan) for m in thang]],
        colWidths=[rong_trang * 0.86 / k] * k,
    )
    bang_thang.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.6, colors.black),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )

    rong_chon = rong_trang * 0.055
    rong_so = rong_trang * (0.075 if theo_ma else 0.06)
    if theo_ma:
        dai_nhat = max(stringWidth(t.ma, "Serif", 10.5) for t in mp.tieu_chi) + 16
        rong_so = max(rong_so, dai_nhat)
    du_lieu = [
        [Paragraph("Nội dung đánh giá", k_th), ""] + [Paragraph("Thang đánh giá", k_th)] + [""] * (k - 1),
        ["", ""] + [_ky_hieu_muc(m.muc) for m in thang],
    ]
    kieu = [
        ("SPAN", (0, 0), (1, 1)),
        ("SPAN", (2, 0), (-1, 0)),
        ("BACKGROUND", (0, 0), (-1, 1), colors.HexColor("#C5E3F0")),
        ("GRID", (0, 0), (-1, -1), 0.6, colors.black),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (2, 1), (-1, -1), "CENTER"),
    ]
    for i, n in enumerate(mp.nhom, start=1):
        r = len(du_lieu)
        du_lieu.append([Paragraph(f"Phần {i}. {escape(n.ten)} ({escape(n.ma)})", k_phan), ""] + [""] * k)
        kieu += [
            ("SPAN", (0, r), (1, r)),
            ("SPAN", (2, r), (-1, r)),
            ("BACKGROUND", (0, r), (-1, r), colors.HexColor("#FFFFCC")),
        ]
        for t in n.tieu_chi:
            so = escape(t.ma) if theo_ma else f"{t.stt}."
            du_lieu.append([Paragraph(so, k_giua), Paragraph(escape(t.noi_dung), k_o)] + [_VongTron() for _ in thang])
    bang = Table(du_lieu, colWidths=[rong_so, rong_trang - rong_so - rong_chon * k] + [rong_chon] * k, repeatRows=2)
    bang.setStyle(TableStyle(kieu))

    phan = [
        Paragraph(escape(mp.thong_tin["ten_phieu"].upper()), _kieu("mh", "Serif", 13.5, dam=True, dong=17)),
        Spacer(1, 0.35 * cm),
        bang_thang,
        Spacer(1, 0.45 * cm),
        bang,
    ]
    for c in mp.danh_sach("cot_y_kien"):
        o = Table(
            [[Paragraph(f"<b><i>{escape(c)}</i></b>", k_o)]] + [[""]] * 4,
            colWidths=[rong_trang],
            rowHeights=[None] + [20] * 4,
        )
        o.setStyle(
            TableStyle(
                [
                    ("BOX", (0, 0), (-1, -1), 0.6, colors.black),
                    ("LINEBELOW", (0, 1), (0, 4), 0.5, colors.HexColor("#555555"), None, (1, 2)),
                ]
            )
        )
        phan += [Spacer(1, 0.4 * cm), o]
    return _dung(phan, False, mp.thong_tin["ten_phieu"])
