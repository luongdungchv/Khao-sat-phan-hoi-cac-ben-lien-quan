"""Mẫu Excel nhập liệu sinh từ cấu hình, và nhận diện tệp tải lên (đặc tả: docs/dac_ta/MAU_EXCEL.md).

Sheet của tệp mẫu:
* <sheet dữ liệu> : hàng tiêu đề đúng tên/thứ tự cột cấu hình, bị khóa; ô điểm có danh sách thả xuống.
* HuongDan       : giải thích từng cột, thang điểm, nhóm VĐ, một dòng điền mẫu.
* DanhMuc (ẩn)   : danh sách đơn vị/cá nhân cho ô thả xuống (khi có).
* _CauHinh (ẩn)  : mã mẫu phiếu, số phiên bản, mã cấu trúc cột để nhận diện khi tải lên.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import IO, Optional, Union

from openpyxl import Workbook, load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Protection, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from .du_lieu import hien_gia_tri
from .khop_cot import LOAI_CA_NHAN, LOAI_DON_VI, LOAI_TIEU_CHI, NHAN_LOAI, cot_cau_hinh, ma_cau_truc
from .mau_phieu import MauPhieu

SHEET_CAU_HINH = "_CauHinh"
PHAN_MEM = "KhaoSat-PhanHoi"
_VIEN = Border(*(Side(style="thin", color="A6A6A6"),) * 4)
_DAM = Font(bold=True)


def _so(m: float) -> str:
    return hien_gia_tri(float(m))


def tao_mau_excel(
    mp: MauPhieu,
    dich: Union[Path, IO[bytes]],
    *,
    ma_mau: str,
    phien_ban: int,
    danh_muc: Optional[dict[str, list[str]]] = None,
    dong_mau: bool = True,
) -> None:
    """Ghi tệp mẫu nhập liệu. danh_muc = {"don_vi": [...], "ca_nhan": [...]} (tùy chọn)."""
    cac_cot = cot_cau_hinh(mp)
    muc = [_so(m.muc) for m in sorted(mp.thang, key=lambda m: m.muc)]
    nhom_cua = {t.khoa: n for n in mp.nhom for t in n.tieu_chi}

    wb = Workbook()
    ws = wb.active
    ws.title = (mp.thong_tin.get("sheet_du_lieu") or "TongHop").strip()[:31] or "TongHop"

    # --- Sheet dữ liệu -------------------------------------------------------
    for j, c in enumerate(cac_cot, start=1):
        o = ws.cell(row=1, column=j, value=c.ten)
        nhom = nhom_cua.get(c.khoa)
        mau = (nhom.mau if nhom else "#B7DEE8").lstrip("#")
        o.font = Font(bold=True, color="C00000" if c.bat_buoc and not nhom else None)
        o.fill = PatternFill("solid", fgColor=mau)
        o.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        o.border = _VIEN
        o.protection = Protection(locked=True)
        if LOAI_TIEU_CHI in c.loai:
            ghi = f"[{nhom.ma if nhom else ''}] {c.mo_ta}\nĐiểm: {', '.join(muc)}"
        else:
            ghi = ("Bắt buộc. " if c.bat_buoc else "Không bắt buộc. ") + "/".join(NHAN_LOAI[x] for x in c.loai)
        o.comment = Comment(ghi, PHAN_MEM, width=320, height=120)
        cd = ws.column_dimensions[get_column_letter(j)]
        cd.width = 7 if LOAI_TIEU_CHI in c.loai else max(14, min(40, len(c.ten) + 4))
        cd.protection = Protection(locked=False)  # ô dữ liệu (không có style riêng) được nhập tự do
    ws.row_dimensions[1].height = 32
    ws.freeze_panes = "A2"

    cot_tc = [j for j, c in enumerate(cac_cot, start=1) if LOAI_TIEU_CHI in c.loai]
    if cot_tc:
        dv = DataValidation(
            type="list",
            formula1='"' + ",".join(muc) + '"',
            allow_blank=True,
            showErrorMessage=True,
            errorTitle="Điểm không hợp lệ",
            error=f"Chỉ nhập một trong các mức: {', '.join(muc)}",
        )
        ws.add_data_validation(dv)
        for j in cot_tc:
            dv.add(f"{get_column_letter(j)}2:{get_column_letter(j)}1048576")

    if danh_muc and any(danh_muc.values()):
        dm = wb.create_sheet("DanhMuc")
        for k, (khoa, nhan) in enumerate([("don_vi", "Đơn vị"), ("ca_nhan", "Cá nhân")], start=1):
            ds = sorted(set(danh_muc.get(khoa) or []))
            dm.cell(row=1, column=k, value=nhan).font = _DAM
            for i, v in enumerate(ds, start=2):
                dm.cell(row=i, column=k, value=v)
            loai = LOAI_DON_VI if khoa == "don_vi" else LOAI_CA_NHAN
            j = next((j for j, c in enumerate(cac_cot, start=1) if loai in c.loai), None)
            if ds and j:
                cl = get_column_letter(k)
                dv = DataValidation(
                    type="list",
                    formula1=f"DanhMuc!${cl}$2:${cl}${len(ds) + 1}",
                    allow_blank=True,
                    showErrorMessage=True,
                    errorStyle="warning",
                    errorTitle="Không có trong danh mục",
                    error="Giá trị không có trong danh mục. Kiểm tra lại chính tả.",
                )
                ws.add_data_validation(dv)
                dv.add(f"{get_column_letter(j)}2:{get_column_letter(j)}1048576")
        dm.sheet_state = "hidden"

    ws.protection.sheet = True
    for quyen in ("formatColumns", "formatRows", "sort", "autoFilter", "insertRows", "deleteRows"):
        setattr(ws.protection, quyen, False)  # False = được phép

    # --- Hướng dẫn -------------------------------------------------------------
    hd = wb.create_sheet("HuongDan")
    hd.append([f"MẪU NHẬP LIỆU: {mp.thong_tin['ten_phieu']}"])
    hd["A1"].font = Font(bold=True, size=13)
    hd.append(
        [
            f"Mẫu phiếu {ma_mau}, phiên bản {phien_ban}. Không sửa, thêm hay đổi thứ tự cột ở hàng tiêu đề; "
            "phần mềm chỉ tính điểm khi các cột khớp đúng cấu hình."
        ]
    )
    hd.append([])
    hd.append(["Cột", "Loại", "Bắt buộc", "Ý nghĩa"])
    for c in hd[4]:
        c.font, c.fill = _DAM, PatternFill("solid", fgColor="B7DEE8")
    for c in cac_cot:
        nhom = nhom_cua.get(c.khoa)
        y_nghia = (
            f"[{nhom.ma}: {nhom.ten}] {c.mo_ta}. Điểm: {', '.join(muc)}"
            if nhom
            else {
                LOAI_CA_NHAN: f"Họ tên {mp.thong_tin['doi_tuong']} được đánh giá",
                LOAI_DON_VI: mp.thong_tin.get("nhan_don_vi") or "Đơn vị",
            }.get(c.loai[0], "Ghi đúng như thực tế")
        )
        hd.append([c.ten, "/".join(NHAN_LOAI[x] for x in c.loai), "Có" if c.bat_buoc else "Không", y_nghia])
    hd.append([])
    hd.append(["THANG ĐIỂM"])
    hd.cell(row=hd.max_row, column=1).font = _DAM
    for m in sorted(mp.thang, key=lambda m: m.muc):
        hd.append([_so(m.muc), m.nhan, "", f"Giá trị quy đổi khi tính: {hien_gia_tri(float(m.gia_tri))}"])
    if dong_mau:
        hd.append([])
        hd.append(["DÒNG ĐIỀN MẪU (minh họa, không chép vào sheet dữ liệu)"])
        hd.cell(row=hd.max_row, column=1).font = _DAM
        hd.append([c.ten for c in cac_cot])
        vi_du = []
        for c in cac_cot:
            if LOAI_TIEU_CHI in c.loai:
                vi_du.append(muc[-2] if len(muc) > 1 else muc[0])
            elif LOAI_CA_NHAN in c.loai:
                vi_du.append("Nguyễn Văn A")
            elif LOAI_DON_VI in c.loai:
                vi_du.append("Toán")
            else:
                vi_du.append("…")
        hd.append(vi_du)
    for col, w in zip("ABCD", (28, 22, 10, 100), strict=False):
        hd.column_dimensions[col].width = w

    # --- _CauHinh (ẩn, khóa) ---------------------------------------------------
    ch = wb.create_sheet(SHEET_CAU_HINH)
    for k, v in [
        ("phan_mem", PHAN_MEM),
        ("ma_mau_phieu", ma_mau),
        ("phien_ban", phien_ban),
        ("ma_cau_truc", ma_cau_truc(mp)),
        ("sheet_du_lieu", ws.title),
        ("ngay_tao", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    ]:
        ch.append([k, v])
    ch.sheet_state = "hidden"
    ch.protection.sheet = True
    wb.active = 0
    if isinstance(dich, Path):
        dich.parent.mkdir(parents=True, exist_ok=True)
    wb.save(dich)


def doc_cau_hinh_tep(nguon: Union[str, Path, IO[bytes]]) -> Optional[dict]:
    """Đọc sheet _CauHinh nếu tệp được tạo từ mẫu của phần mềm; None nếu không có."""
    try:
        wb = load_workbook(nguon, read_only=True)
    except Exception:
        return None
    try:
        if SHEET_CAU_HINH not in wb.sheetnames:
            return None
        kq = {}
        for r in wb[SHEET_CAU_HINH].iter_rows(values_only=True):
            if r and r[0]:
                kq[str(r[0])] = r[1] if len(r) > 1 else None
        if kq.get("phan_mem") != PHAN_MEM:
            return None
        try:
            kq["phien_ban"] = int(kq.get("phien_ban"))
        except (TypeError, ValueError):
            kq["phien_ban"] = None
        return kq
    finally:
        wb.close()
