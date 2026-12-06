"""Ghép PDF (pypdf), chuyển ảnh sang PDF (Pillow), dấu chìm "BẢN NHÁP" và số trang."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Union

from PIL import Image
from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.pdfgen import canvas

from . import phong_chu

DUOI_ANH = {".png", ".jpg", ".jpeg"}


def anh_sang_pdf(duong_dan: Path) -> bytes:
    """Ảnh → PDF một trang, co vừa khổ A4 (dọc hoặc ngang theo ảnh)."""
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.utils import ImageReader

    with Image.open(duong_dan) as img:
        img = img.convert("RGB")
        w, h = img.size
        trang = landscape(A4) if w > h else A4
        le = 28
        ty_le = min((trang[0] - 2 * le) / w, (trang[1] - 2 * le) / h)
        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=trang)
        c.drawImage(ImageReader(img), (trang[0] - w * ty_le) / 2, (trang[1] - h * ty_le) / 2, w * ty_le, h * ty_le)
        c.showPage()
        c.save()
        return buf.getvalue()


def doc_tep_dinh_kem(duong_dan: Path) -> bytes:
    if duong_dan.suffix.lower() in DUOI_ANH:
        return anh_sang_pdf(duong_dan)
    return duong_dan.read_bytes()


def so_trang(du_lieu: bytes) -> int:
    return len(PdfReader(io.BytesIO(du_lieu)).pages)


def _lop_phu(rong: float, cao: float, dau_chim: str, so_trang_txt: str) -> PdfReader:
    phong_chu.dang_ky_font()
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(rong, cao))
    if dau_chim:
        c.saveState()
        c.setFillColor(colors.Color(0.85, 0.1, 0.1, alpha=0.18))
        c.setFont("Sans-b", min(rong, cao) / 6)
        c.translate(rong / 2, cao / 2)
        c.rotate(35)
        c.drawCentredString(0, 0, dau_chim)
        c.restoreState()
    if so_trang_txt:
        c.setFont("Sans", 8)
        c.setFillColor(colors.HexColor("#595959"))
        c.drawCentredString(rong / 2, 14, so_trang_txt)
    c.showPage()
    c.save()
    return PdfReader(io.BytesIO(buf.getvalue()))


def ghep_pdf(cac_phan: list[Union[bytes, Path]], dau_chim: str = "", danh_so_trang: bool = False) -> bytes:
    w = PdfWriter()
    for p in cac_phan:
        du_lieu = p if isinstance(p, bytes) else doc_tep_dinh_kem(p)
        w.append(PdfReader(io.BytesIO(du_lieu)))
    tong = len(w.pages)
    if dau_chim or danh_so_trang:
        for i, trang in enumerate(w.pages, start=1):
            rong, cao = float(trang.mediabox.width), float(trang.mediabox.height)
            lop = _lop_phu(rong, cao, dau_chim, f"Trang {i}/{tong}" if danh_so_trang else "")
            trang.merge_page(lop.pages[0])
    out = io.BytesIO()
    w.write(out)
    return out.getvalue()
