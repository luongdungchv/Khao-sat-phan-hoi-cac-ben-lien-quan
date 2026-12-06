"""Đăng ký font Unicode cho ReportLab: Noto Serif/Sans đi kèm (OFL), dự phòng font Windows."""

from __future__ import annotations

from pathlib import Path

from reportlab.lib.fonts import addMapping
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

THU_MUC_FONT = Path(__file__).resolve().parent / "fonts"
_WIN = Path("C:/Windows/Fonts")

# tên họ font → [(kiểu, [ứng viên tệp])]; kiểu: "", "b", "i", "bi"
_HO = {
    "Serif": {
        "": ["NotoSerif-Regular.ttf", _WIN / "times.ttf"],
        "b": ["NotoSerif-Bold.ttf", _WIN / "timesbd.ttf"],
        "i": ["NotoSerif-Italic.ttf", _WIN / "timesi.ttf"],
        "bi": ["NotoSerif-BoldItalic.ttf", _WIN / "timesbi.ttf"],
    },
    "Sans": {
        "": ["NotoSans-Regular.ttf", _WIN / "arial.ttf"],
        "b": ["NotoSans-Bold.ttf", _WIN / "arialbd.ttf"],
        "i": ["NotoSans-Italic.ttf", _WIN / "ariali.ttf"],
        "bi": ["NotoSans-BoldItalic.ttf", _WIN / "arialbi.ttf"],
    },
}
_KY_HIEU = ["NotoSansSymbols2-Regular.ttf", _WIN / "seguisym.ttf"]
_da_dang_ky = False
CO_KY_HIEU = False


def _tim(ung_vien) -> Path:
    for u in ung_vien:
        p = u if isinstance(u, Path) else THU_MUC_FONT / u
        if p.exists():
            return p
    raise FileNotFoundError(f"Không tìm thấy font: {', '.join(str(u) for u in ung_vien)}")


def dang_ky_font() -> None:
    global _da_dang_ky, CO_KY_HIEU
    if _da_dang_ky:
        return
    for ho, kieu in _HO.items():
        ten = {}
        for k, ung_vien in kieu.items():
            ten[k] = f"{ho}{'-' + k if k else ''}"
            pdfmetrics.registerFont(TTFont(ten[k], str(_tim(ung_vien))))
        addMapping(ho, 0, 0, ten[""])
        addMapping(ho, 1, 0, ten["b"])
        addMapping(ho, 0, 1, ten["i"])
        addMapping(ho, 1, 1, ten["bi"])
    try:
        pdfmetrics.registerFont(TTFont("KyHieu", str(_tim(_KY_HIEU))))
        CO_KY_HIEU = True
    except FileNotFoundError:
        CO_KY_HIEU = False
    _da_dang_ky = True
