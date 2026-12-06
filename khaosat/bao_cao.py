"""Dựng các trang HTML của báo cáo: bảng điểm, biểu đồ, ý kiến, mẫu phiếu."""

from __future__ import annotations

import math
from html import escape

import pandas as pd

from .dinh_dang import dien_bien, lam_tron, ten_hien_thi
from .du_lieu import CA_NHAN, CAU_HOI, DON_VI, Y_KIEN, DuLieu
from .mau_phieu import MauPhieu
from .tinh_diem import DU_DIEU_KIEN, SO_PHIEU, TBC, KetQua
from .xuat_excel import sap_xep_dong

NEN_TIEU_DE = "#B7DEE8"
NEN_TBC = "#948A54"
MAU_COT = ["#4BACC6", "#9BBB59", "#F79646"]

CSS_CHUNG = """
* { box-sizing: border-box; }
body { margin: 0; font-family: Arial, Helvetica, sans-serif; color: #000; }
h1, h2 { font-family: "Times New Roman", Times, serif; text-align: center; margin: 0; }
thead { display: table-header-group; }
tr { page-break-inside: avoid; }
"""


def _trang(noi_dung: str, ngang: bool, css: str = "") -> str:
    kho = "A4 landscape" if ngang else "A4 portrait"
    return f"""<!DOCTYPE html>
<html lang="vi"><head><meta charset="UTF-8">
<style>@page {{ size: {kho}; margin: 1cm 0.8cm; }}{CSS_CHUNG}{css}</style>
</head><body>{noi_dung}</body></html>"""


# ---------------------------------------------------------------------------
# Trang 1: bảng điểm
# ---------------------------------------------------------------------------

CSS_BANG_DIEM = """
h1 { font-size: 14pt; margin: 18px 0 22px; }
table { border-collapse: collapse; width: 100%; font-size: 8pt; table-layout: fixed; }
th { font-weight: bold; padding: 4px 2px; border: 1px solid #fff; vertical-align: middle; overflow-wrap: anywhere; }
th.nhom { font-size: 8pt; }
th.tc { font-family: "Times New Roman", serif; font-size: 8pt; min-width: 24px; }
td { text-align: center; padding: 9px 2px; }
tbody tr + tr td { border-top: 1px solid #eee; }
td.chu { text-align: center; }
tr.it td { color: #7f7f7f; font-style: italic; }
p.chu-thich { font-size: 8pt; font-style: italic; margin-top: 10px; }
"""


def trang_bang_diem(mp: MauPhieu, dl: DuLieu, kq: KetQua, ten: str, bien: dict) -> str:
    so_le = int(mp.cach_tinh["so_chu_so_thap_phan"])
    ten_cot = ten_hien_thi(mp)
    hien_so_phieu = mp.cach_tinh["hien_so_phieu"] == "Có"
    cot_dd = kq.cot_dinh_danh
    dong = sap_xep_dong(kq.dong[kq.dong[CA_NHAN] == ten], cot_dd)
    nhom = mp.nhom_hien
    cot_tinh = [SO_PHIEU] if hien_so_phieu else []

    h1 = ""
    for c in cot_dd + cot_tinh:
        h1 += f'<th rowspan="2" style="background:{NEN_TIEU_DE}">{escape(c)}</th>'
    h2 = ""
    for n in nhom:
        h1 += (f'<th class="nhom" colspan="{len(n.tieu_chi) + 1}" style="background:{n.mau}">'
               f'{escape(n.ma)}: {escape(n.ten)}</th>')
        for t in n.tieu_chi:
            h2 += f'<th class="tc" style="background:{n.mau}">{escape(t.ma)}</th>'
        h2 += f'<th class="tc" style="background:{n.mau}">{escape(ten_cot[n.khoa])}</th>'
    h1 += f'<th rowspan="2" style="background:{NEN_TBC}">{escape(ten_cot[TBC])}</th>'

    than = ""
    co_it_phieu = False
    for _, r in dong.iterrows():
        du = bool(r[DU_DIEU_KIEN])
        co_it_phieu |= not du
        o = "".join(f'<td class="chu">{escape(str(r[c]))}</td>' for c in cot_dd)
        o += "".join(f"<td>{int(r[c])}</td>" for c in cot_tinh)
        for n in nhom:
            o += "".join(f"<td>{lam_tron(r[t.khoa], so_le)}</td>" for t in n.tieu_chi)
            o += f"<td><b>{lam_tron(r[n.khoa], so_le)}</b></td>"
        o += f"<td><b>{lam_tron(r[TBC], so_le)}{'' if du else '*'}</b></td>"
        than += f'<tr{"" if du else " class=it"}>{o}</tr>'

    chu_thich = ""
    if co_it_phieu:
        chu_thich = (f'<p class="chu-thich">(*) Dòng có dưới {int(mp.cach_tinh["so_phieu_toi_thieu"])} phiếu: '
                     "chỉ để tham khảo, không tính vào điểm trung bình.</p>")
    tieu_de = dien_bien(mp.thong_tin["tieu_de_bang_diem"], **bien)
    # Cột chữ: rộng theo nội dung dài nhất; cột điểm: chia đều phần còn lại (table-layout: fixed).
    cols = ""
    for c in cot_dd:
        dai = max([len(c)] + [len(str(v)) for v in dong[c]])
        cols += f'<col style="width:{min(170, max(48, dai * 6.5 + 14)):.0f}px">'
    cols += "<col>" * (len(cot_tinh) + sum(len(n.tieu_chi) + 1 for n in nhom) + 1)
    noi_dung = (f"<h1>{escape(tieu_de)}</h1><table><colgroup>{cols}</colgroup><thead><tr>{h1}</tr><tr>{h2}</tr></thead>"
                f"<tbody>{than}</tbody></table>{chu_thich}")
    return _trang(noi_dung, True, CSS_BANG_DIEM)


# ---------------------------------------------------------------------------
# Trang 2: biểu đồ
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


def ve_bieu_do_svg(nhan: list[str], gia_tri: list, tieu_de: str, toi_da: float, so_le: int) -> str:
    W, H = 1000, 560
    trai, phai, tren, duoi = 80, 40, 110, 110
    cao = H - tren - duoi
    rong_vung = W - trai - phai
    buoc = _buoc_dep(toi_da)
    tran = math.ceil(toi_da / buoc - 1e-9) * buoc

    def y(v):
        return tren + cao - (v / tran) * cao

    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%">',
           f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" fill="#fff" stroke="#7f7f7f"/>',
           f'<text x="{W / 2}" y="62" text-anchor="middle" font-family="Times New Roman" font-size="28" '
           f'font-weight="bold" fill="#1F497D">{escape(tieu_de)}</text>']
    v = 0.0
    while v <= tran + 1e-9:
        yy = y(v)
        svg.append(f'<line x1="{trai}" x2="{W - phai}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="#d9d9d9"/>')
        svg.append(f'<text x="{trai - 12}" y="{yy + 7:.1f}" text-anchor="end" font-size="20" '
                   f'font-family="Arial">{lam_tron(v, 0 if float(buoc).is_integer() else 1)}</text>')
        v += buoc
    svg.append(f'<line x1="{trai}" x2="{trai}" y1="{tren}" y2="{tren + cao}" stroke="#7f7f7f"/>')
    svg.append(f'<line x1="{trai}" x2="{W - phai}" y1="{tren + cao}" y2="{tren + cao}" stroke="#7f7f7f"/>')

    o = rong_vung / len(nhan)
    rong_cot = min(130, o * 0.42)
    for i, (n, g) in enumerate(zip(nhan, gia_tri)):
        cx = trai + o * (i + 0.5)
        mau = MAU_COT[i % len(MAU_COT)]
        if g is not None and not (isinstance(g, float) and math.isnan(g)):
            yy = y(max(0.0, min(float(g), tran)))
            svg.append(f'<rect x="{cx - rong_cot / 2:.1f}" y="{yy:.1f}" width="{rong_cot:.1f}" '
                       f'height="{tren + cao - yy:.1f}" fill="{mau}"/>')
            nhan_gt = lam_tron(g, so_le)
            svg.append(f'<rect x="{cx - 34:.1f}" y="{yy - 44:.1f}" width="68" height="34" fill="#FDEADA" '
                       f'stroke="#1F497D"/>')
            svg.append(f'<text x="{cx:.1f}" y="{yy - 19:.1f}" text-anchor="middle" font-size="22" '
                       f'font-weight="bold" font-family="Arial">{nhan_gt}</text>')
        else:
            svg.append(f'<text x="{cx:.1f}" y="{tren + cao - 12}" text-anchor="middle" font-size="18" '
                       f'fill="#7f7f7f" font-family="Arial">(không đủ dữ liệu)</text>')
        for k, d in enumerate(_chia_dong(n)):
            svg.append(f'<text x="{cx:.1f}" y="{tren + cao + 34 + k * 26}" text-anchor="middle" '
                       f'font-size="21" font-family="Arial">{escape(d)}</text>')
    svg.append("</svg>")
    return "".join(svg)


def trang_bieu_do(mp: MauPhieu, dl: DuLieu, kq: KetQua, ten: str, bien: dict) -> str:
    so_le = int(mp.cach_tinh["so_chu_so_thap_phan"])
    nhan = [mp.thong_tin["nhan_bieu_do_ca_nhan"]]
    gia_tri = [kq.ca_nhan.at[ten, TBC]]
    dv = kq.don_vi_cua(ten)
    if dv is not None and dv in kq.don_vi.index:
        nhan.append(mp.thong_tin["nhan_bieu_do_don_vi"])
        gia_tri.append(kq.don_vi.at[dv, TBC])
    nhan.append(mp.thong_tin["nhan_bieu_do_truong"])
    gia_tri.append(kq.truong[TBC])
    nhan = [dien_bien(x, **bien) for x in nhan]
    svg = ve_bieu_do_svg(nhan, gia_tri, dien_bien(mp.thong_tin["tieu_de_bieu_do"], **bien),
                         mp.diem_toi_da, so_le)
    return _trang(f'<div style="padding:70px 50px 0">{svg}</div>', True)


# ---------------------------------------------------------------------------
# Trang 3: ý kiến
# ---------------------------------------------------------------------------

CSS_Y_KIEN = """
h2 { font-size: 11pt; margin-top: 14px; }
h2 + h2 { margin-top: 2px; margin-bottom: 40px; }
table { border-collapse: collapse; width: 100%; font-family: "Times New Roman", serif; font-size: 10pt; }
th, td { border: 1px solid #000; padding: 2px 5px; vertical-align: top; text-align: left; }
th { text-align: center; }
"""


def trang_y_kien(mp: MauPhieu, dl: DuLieu, yk: pd.DataFrame, ten: str, bien: dict) -> str:
    rieng = yk[yk[CA_NHAN] == ten]
    nhieu_cau = len(dl.cot_y_kien) > 1
    cot_kem = dl.cot_kem_y_kien + ([CAU_HOI] if nhieu_cau else [])
    rieng = sap_xep_dong(rieng, cot_kem) if not rieng.empty else rieng
    h = (f'<th style="background:#FFC000;width:16%">{escape(mp.thong_tin["nhan_ca_nhan"])}</th>' +
         "".join(f'<th style="background:#A9D08E;width:12%">{escape(c)}</th>' for c in cot_kem) +
         '<th style="background:#F8CBAD">Ý kiến góp ý</th>')
    than = ""
    if rieng.empty:
        than = f'<tr><td>{escape(ten)}</td>{"<td></td>" * len(cot_kem)}<td><i>Không có ý kiến.</i></td></tr>'
    for i, (_, r) in enumerate(rieng.iterrows()):
        o = f'<td rowspan="{len(rieng)}">{escape(ten)}</td>' if i == 0 else ""
        o += "".join(f"<td>{escape(str(r[c]))}</td>" for c in cot_kem)
        o += f"<td>{escape(str(r[Y_KIEN]))}</td>"
        than += f"<tr>{o}</tr>"
    tieu_de = dien_bien(mp.thong_tin["tieu_de_y_kien"], **bien)
    phu = dien_bien(mp.thong_tin["tieu_de_phu_y_kien"], **bien)
    noi_dung = (f"<h2>{escape(tieu_de)}</h2>" + (f"<h2>{escape(phu)}</h2>" if phu.strip() else "<h2>&nbsp;</h2>") +
                f"<table><thead><tr>{h}</tr></thead><tbody>{than}</tbody></table>")
    return _trang(noi_dung, True, CSS_Y_KIEN)


# ---------------------------------------------------------------------------
# Trang 4: mẫu phiếu (tự sinh từ định nghĩa)
# ---------------------------------------------------------------------------

CSS_MAU_PHIEU = """
body { font-family: "Times New Roman", Times, serif; font-size: 11pt; }
h1 { font-size: 13.5pt; margin: 6px 40px 10px; line-height: 1.3; }
table { border-collapse: collapse; width: 100%; }
th, td { border: 1px solid #000; padding: 3px 5px; }
table.thang { width: 86%; margin: 0 auto 16px; font-size: 10pt; }
table.thang td { text-align: center; }
table.chinh th { background: #C5E3F0; font-style: italic; }
td.phan { background: #FFFFCC; font-weight: bold; font-style: italic; }
td.so { text-align: center; width: 7%; }
td.chon { text-align: center; width: 5.5%; font-size: 12pt; }
.cau-mo { margin-top: 14px; border: 1px solid #000; padding: 6px 8px; page-break-inside: avoid; }
.cau-mo .dong { border-bottom: 1px dotted #555; height: 22px; }
"""

KY_TU_VONG = "①②③④⑤⑥⑦⑧⑨⑩"


def _ky_hieu_muc(muc: float) -> str:
    if float(muc).is_integer() and 1 <= muc <= 10:
        return KY_TU_VONG[int(muc) - 1]
    return lam_tron(muc, 0 if float(muc).is_integer() else 1)


def trang_mau_phieu(mp: MauPhieu) -> str:
    thang = sorted(mp.thang, key=lambda m: m.muc)
    k = len(thang)
    theo_ma = str(mp.thong_tin.get("danh_so_mau_phieu") or "STT").strip().lower() in {"mã", "ma"}
    o_thang = ("<tr>" + "".join(f"<td><b>{_ky_hieu_muc(m.muc)}</b></td>" for m in thang) + "</tr><tr>" +
               "".join(f"<td><i>{escape(m.nhan)}</i></td>" for m in thang) + "</tr>")
    than = ""
    for i, n in enumerate(mp.nhom, start=1):
        than += f'<tr><td class="phan" colspan="2">Phần {i}. {escape(n.ten)} ({escape(n.ma)})</td>' \
                f'<td class="phan" colspan="{k}"></td></tr>'
        for t in n.tieu_chi:
            so = escape(t.ma) if theo_ma else f"{t.stt}."
            than += (f'<tr><td class="so">{so}</td><td>{escape(t.noi_dung)}</td>' +
                     '<td class="chon">○</td>' * k + "</tr>")
    cau_mo = ""
    for c in mp.danh_sach("cot_y_kien"):
        cau_mo += f'<div class="cau-mo"><b><i>{escape(c)}</i></b>' + '<div class="dong"></div>' * 4 + "</div>"
    noi_dung = (f"<h1>{escape(mp.thong_tin['ten_phieu'].upper())}</h1>"
                f'<table class="thang">{o_thang}</table>'
                f'<table class="chinh"><thead><tr><th colspan="2" rowspan="2">Nội dung đánh giá</th>'
                f'<th colspan="{k}">Thang đánh giá</th></tr><tr>' +
                "".join(f"<th>{_ky_hieu_muc(m.muc)}</th>" for m in thang) +
                f"</tr></thead><tbody>{than}</tbody></table>{cau_mo}")
    return _trang(noi_dung, False, CSS_MAU_PHIEU)
