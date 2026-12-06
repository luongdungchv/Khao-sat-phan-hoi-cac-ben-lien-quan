"""Sinh dữ liệu phiếu GIẢ LẬP, ẩn danh, điền vào chính mẫu Excel do cấu hình sinh ra.

Không dùng dữ liệu thật. Tên người là tổ hợp ngẫu nhiên có định (seed) để test lặp lại được.

    python\\python.exe tests\\fixtures\\sinh_du_lieu.py GV_THPTChuyen ra.xlsx [--so-nguoi 8]
"""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ung_dung.core.khop_cot import (
    LOAI_CA_NHAN,
    LOAI_DINH_DANH,
    LOAI_DON_VI,
    LOAI_TIEU_CHI,  # noqa: E402
    LOAI_Y_KIEN,
    cot_cau_hinh,
)
from ung_dung.core.mau_excel import tao_mau_excel  # noqa: E402
from ung_dung.core.mau_phieu import MauPhieu, doc_mau_phieu  # noqa: E402

HO = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Vũ", "Đặng", "Bùi", "Đỗ", "Ngô"]
DEM = ["Văn", "Thị", "Minh", "Thu", "Đức", "Ngọc", "Hồng", "Quang"]
TEN = ["An", "Bình", "Chi", "Dũng", "Hà", "Khánh", "Lan", "Minh", "Nam", "Phương", "Quân", "Trang"]
DON_VI = ["Toán", "Ngữ văn", "Vật lý", "Hóa học", "Sinh học", "Tin học"]
Y_KIEN = [
    "Thầy/cô giảng dễ hiểu.",
    "Mong thầy/cô cho thêm bài tập.",
    "không",
    "Cần nói chậm hơn.",
    "",
    "Rất nhiệt tình, em cảm ơn thầy/cô.",
    ".",
    "Nên dùng thêm ví dụ thực tế.",
]
MAC_DINH_DD = {
    "Học kỳ": ["1", "2"],
    "Năm học": ["2025-2026"],
    "Lớp": ["10A1", "10A2", "11A1", "12A1"],
    "Mã LHP": ["MAT101.1", "MAT101.2", "PHY102.1"],
    "Tên học phần": ["Giải tích", "Đại số", "Cơ học"],
}


def sinh_tep(
    mp: MauPhieu,
    dich: Path,
    so_nguoi: int = 8,
    seed: int = 7,
    ma_mau: str | None = None,
    phien_ban: int = 1,
    phieu_moi_dong: tuple[int, int] = (2, 9),
) -> Path:
    rd = random.Random(seed)
    tao_mau_excel(mp, dich, ma_mau=ma_mau or mp.ma, phien_ban=phien_ban)
    wb = load_workbook(dich)
    ws = wb.worksheets[0]
    cot = cot_cau_hinh(mp)
    muc = sorted(m.muc for m in mp.thang)
    nguoi = []
    while len(nguoi) < so_nguoi:
        t = f"{rd.choice(HO)} {rd.choice(DEM)} {rd.choice(TEN)}"
        if t not in [n[0] for n in nguoi]:
            nguoi.append((t, rd.choice(DON_VI), rd.uniform(-0.8, 0.6)))
    r = 2
    for so_tt, (ten, dv, lech) in enumerate(nguoi):
        so_dong = rd.randint(1, 3)
        for k in range(so_dong):
            dd = {}
            for c in cot:
                if LOAI_DINH_DANH in c.loai and LOAI_DON_VI not in c.loai:
                    ds = MAC_DINH_DD.get(c.ten, ["A", "B"])
                    dd[c.ten] = ds[(k + so_tt) % len(ds)]
            for _ in range(rd.randint(*phieu_moi_dong)):
                for j, c in enumerate(cot, start=1):
                    if LOAI_CA_NHAN in c.loai:
                        v = ten
                    elif LOAI_DON_VI in c.loai:
                        v = dv
                    elif LOAI_TIEU_CHI in c.loai:
                        x = round(rd.gauss(4.1 + lech, 0.7))
                        v = int(min(max(x, muc[0]), muc[-1]))
                        if rd.random() < 0.02:
                            v = None
                    elif c.ten in dd:
                        v = dd[c.ten]
                    elif LOAI_Y_KIEN in c.loai:
                        v = rd.choice(Y_KIEN) or None
                    else:
                        v = None
                    ws.cell(row=r, column=j, value=v)
                r += 1
    wb.save(dich)
    return dich


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("ma")
    ap.add_argument("ra")
    ap.add_argument("--so-nguoi", type=int, default=8)
    a = ap.parse_args()
    mp = doc_mau_phieu(Path(__file__).resolve().parents[2] / "ung_dung" / "mau_phieu_mac_dinh" / f"{a.ma}.xlsx")
    print(sinh_tep(mp, Path(a.ra), a.so_nguoi))
