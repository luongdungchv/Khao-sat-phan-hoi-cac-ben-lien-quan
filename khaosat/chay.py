"""Điều phối một đợt tổng hợp: đọc mẫu phiếu → đọc dữ liệu → tính điểm → Excel → PDF."""

from __future__ import annotations

import json
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from . import THU_MUC_GOC, THU_MUC_KET_QUA
from .bao_cao import trang_bang_diem, trang_bieu_do, trang_mau_phieu, trang_y_kien
from .dinh_dang import bien_bao_cao, ten_file_an_toan
from .du_lieu import CA_NHAN, lay_y_kien, doc_du_lieu
from .mau_phieu import MauPhieu, doc_co_khong, doc_mau_phieu, mo_ta_cach_tinh
from .tinh_diem import tinh_diem
from .xuat_excel import khoa_tu_nhien, xuat_excel

KHOA_CAU_HINH = {"mau_phieu", "file_du_lieu", "sheet", "nam_hoc", "hoc_ky", "loc", "thu_muc_ket_qua", "cach_tinh",
                 "ghi_chu"}


class LoiChay(Exception):
    pass


def duong_dan_goc(p: str) -> Path:
    p = Path(p)
    return p if p.is_absolute() else (THU_MUC_GOC / p)


def doc_cau_hinh_dot(duong_dan: Path) -> dict:
    with open(duong_dan, encoding="utf-8") as f:
        cfg = json.load(f)
    la = set(cfg) - KHOA_CAU_HINH
    if la:
        raise LoiChay(f"Cấu hình đợt {duong_dan.name} có khóa lạ: {', '.join(sorted(la))}. "
                      f"Các khóa hợp lệ: {', '.join(sorted(KHOA_CAU_HINH))}")
    return cfg


# ---------------------------------------------------------------------------
# PDF qua Node/Puppeteer
# ---------------------------------------------------------------------------

def chay_render(manifest: dict, thu_muc_tam: Path, log: Callable[[str], None]) -> tuple[int, list[str]]:
    node = shutil.which("node")
    if not node:
        raise LoiChay("Không tìm thấy Node.js (lệnh 'node'). Cài Node.js rồi chạy 'npm install' trong thư mục dự án.")
    if not (THU_MUC_GOC / "node_modules" / "puppeteer").exists():
        raise LoiChay("Chưa cài thư viện puppeteer. Chạy 'npm install' trong thư mục dự án.")
    duong_manifest = thu_muc_tam / "manifest.json"
    duong_manifest.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    tong = sum(1 for j in manifest["jobs"] if not j.get("noi_bo"))
    so_ok, loi = 0, []
    proc = subprocess.Popen([node, str(THU_MUC_GOC / "render_pdf.js"), str(duong_manifest)], cwd=THU_MUC_GOC,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                            errors="replace")
    noi_bo = {j["output"] for j in manifest["jobs"] if j.get("noi_bo")}
    for dong in proc.stdout:
        dong = dong.rstrip("\n")
        phan = dong.split("\t")
        if phan[0] == "OK" and len(phan) > 1:
            if phan[1] in noi_bo:
                continue
            so_ok += 1
            log(f"  [{so_ok}/{tong}] {Path(phan[1]).name}")
        elif phan[0] == "LOI":
            loi.append(f"{phan[1]}: {phan[2] if len(phan) > 2 else ''}")
            log(f"  LỖI {dong}")
        elif dong.strip():
            loi.append(dong)
            log(f"  {dong}")
    proc.wait()
    if proc.returncode not in (0, 1):
        raise LoiChay(f"Bước xuất PDF dừng bất thường (mã {proc.returncode}). Chi tiết:\n" + "\n".join(loi[-20:]))
    return so_ok, loi


def xuat_mau_phieu_pdf(mp: MauPhieu, dich: Path, log: Callable[[str], None] = print) -> Path:
    tam = dich.parent / f"_tam_{mp.ma}"
    tam.mkdir(parents=True, exist_ok=True)
    try:
        html = tam / "mau_phieu.html"
        html.write_text(trang_mau_phieu(mp), encoding="utf-8")
        _, loi = chay_render({"jobs": [{"output": str(dich), "parts": [{"html": str(html)}]}]}, tam, log)
        if loi:
            raise LoiChay("Không xuất được mẫu phiếu:\n" + "\n".join(loi))
    finally:
        shutil.rmtree(tam, ignore_errors=True)
    return dich


# ---------------------------------------------------------------------------
# Một đợt tổng hợp
# ---------------------------------------------------------------------------

def chay_dot(cfg: dict, xuat_pdf: bool = True, giu_html: bool = False, chi_ca_nhan: Optional[list] = None,
             log: Callable[[str], None] = print) -> dict:
    for k in ("mau_phieu", "file_du_lieu", "nam_hoc"):
        if not cfg.get(k):
            raise LoiChay(f"Cấu hình đợt thiếu '{k}'.")
    bat_dau = datetime.now()
    mp = doc_mau_phieu(cfg["mau_phieu"], cfg.get("cach_tinh"))
    for cb in mp.canh_bao:
        log(f"Cảnh báo mẫu phiếu: {cb}")
    log(f"Mẫu phiếu: {mp.ma} ({len(mp.tieu_chi)} tiêu chí, {len(mp.nhom)} nhóm) – {mp.duong_dan.name}")

    file_dl = duong_dan_goc(cfg["file_du_lieu"])
    dl = doc_du_lieu(mp, file_dl, cfg.get("sheet"), cfg.get("loc"))
    log(f"Dữ liệu: {file_dl.name} – {dl.thong_ke['Số phiếu hợp lệ dùng để tính']} phiếu hợp lệ / "
        f"{dl.thong_ke['Số phiếu trong file']} phiếu, {dl.thong_ke['Số người được đánh giá']} người")
    so_loi = sum(1 for x in dl.kiem_tra if x["Mức độ"] == "Lỗi")
    if dl.kiem_tra:
        log(f"Kiểm tra dữ liệu: {so_loi} lỗi, {len(dl.kiem_tra) - so_loi} cảnh báo (xem sheet KiemTraDuLieu)")

    kq = tinh_diem(dl, mp)
    yk = lay_y_kien(dl, mp)

    nam_hoc, hoc_ky = str(cfg["nam_hoc"]), str(cfg.get("hoc_ky") or "")
    ten_dot = "_".join(x for x in [nam_hoc, f"HK{hoc_ky}" if hoc_ky else "", mp.ma] if x)
    thu_muc = duong_dan_goc(cfg["thu_muc_ket_qua"]) if cfg.get("thu_muc_ket_qua") else THU_MUC_KET_QUA / ten_dot
    thu_muc.mkdir(parents=True, exist_ok=True)

    thong_tin_dot = {
        "Mẫu phiếu": f"{mp.ma} – {mp.thong_tin['ten_phieu']}",
        "File định nghĩa mẫu phiếu": str(mp.duong_dan),
        "File dữ liệu": str(file_dl),
        "Sheet": cfg.get("sheet") or mp.thong_tin.get("sheet_du_lieu") or "(sheet đầu tiên)",
        "Năm học": nam_hoc,
        "Học kỳ": hoc_ky or "(cả năm)",
        "Lọc dữ liệu": json.dumps(cfg.get("loc") or {}, ensure_ascii=False),
        "Ghi đè cách tính": json.dumps(cfg.get("cach_tinh") or {}, ensure_ascii=False),
        "Ghi chú": cfg.get("ghi_chu", ""),
        "Thời điểm chạy": bat_dau.strftime("%d/%m/%Y %H:%M:%S"),
    }
    file_excel = thu_muc / f"TongHop_{ten_dot}.xlsx"
    xuat_excel(file_excel, mp, dl, kq, yk, thong_tin_dot)
    log(f"Đã ghi file tổng hợp: {file_excel}")

    ket_qua = {"thu_muc": thu_muc, "excel": file_excel, "so_pdf": 0, "loi_pdf": []}
    if xuat_pdf:
        so_pdf, loi = _xuat_pdf_ca_nhan(mp, dl, kq, yk, thu_muc, nam_hoc, hoc_ky, giu_html, chi_ca_nhan, log)
        ket_qua.update(so_pdf=so_pdf, loi_pdf=loi)

    nhat_ky = [f"Đợt tổng hợp: {ten_dot}"] + [f"{k}: {v}" for k, v in thong_tin_dot.items()] + [""] + \
              [f"{k}: {v}" for k, v in dl.thong_ke.items()] + [""] + \
              [f"Cách tính – {k}: {v}" for k, v in mo_ta_cach_tinh(mp.cach_tinh)] + [""] + \
              [f"File Excel: {file_excel}", f"Số file PDF: {ket_qua['so_pdf']}"] + \
              [f"LỖI PDF: {x}" for x in ket_qua["loi_pdf"]] + \
              [f"{x['Mức độ']} – dòng {x['Dòng Excel']} – {x['Cột']}: {x['Nội dung']}" for x in dl.kiem_tra]
    (thu_muc / "nhat_ky.txt").write_text("\n".join(nhat_ky), encoding="utf-8")
    return ket_qua


def _xuat_pdf_ca_nhan(mp, dl, kq, yk, thu_muc: Path, nam_hoc: str, hoc_ky: str, giu_html: bool,
                      chi_ca_nhan: Optional[list], log) -> tuple[int, list[str]]:
    tam = thu_muc / "_html"
    shutil.rmtree(tam, ignore_errors=True)
    tam.mkdir(parents=True)
    thu_muc_pdf = thu_muc / "PDF"

    jobs = []
    phan_mau_phieu = None
    if "mau_phieu" in mp.thu_tu_trang:
        co_san = mp.file_pdf_co_san()
        if co_san:
            phan_mau_phieu = {"pdf": str(co_san), "shared": True}
        else:
            f = tam / "_mau_phieu.html"
            f.write_text(trang_mau_phieu(mp), encoding="utf-8")
            phan_mau_phieu = {"html": str(f), "shared": True}
    an_y_kien_trong = doc_co_khong(mp.thong_tin.get("an_trang_y_kien_trong"), True)

    danh_sach = list(kq.ca_nhan.index)
    if chi_ca_nhan:
        tim = {x.strip().lower() for x in chi_ca_nhan}
        danh_sach = [x for x in danh_sach if x.lower() in tim]
        if not danh_sach:
            raise LoiChay(f"Không có ai trong dữ liệu khớp danh sách: {', '.join(chi_ca_nhan)}")
    danh_sach.sort(key=lambda t: khoa_tu_nhien(f"{kq.don_vi_cua(t) or ''}|{t}"))

    da_dung: set = set()
    for stt, ten in enumerate(danh_sach, start=1):
        dv = kq.don_vi_cua(ten)
        bien = bien_bao_cao(mp, nam_hoc, hoc_ky, ten, dv or "")
        co_y_kien = (yk[CA_NHAN] == ten).any() if not yk.empty else False
        parts = []
        for trang in mp.thu_tu_trang:
            if trang == "mau_phieu":
                parts.append(phan_mau_phieu)
                continue
            if trang == "y_kien" and (not dl.cot_y_kien or (an_y_kien_trong and not co_y_kien)):
                continue
            if trang == "bang_diem":
                html = trang_bang_diem(mp, dl, kq, ten, bien)
            elif trang == "bieu_do":
                html = trang_bieu_do(mp, dl, kq, ten, bien)
            else:
                html = trang_y_kien(mp, dl, yk, ten, bien)
            f = tam / f"{stt:04d}_{trang}.html"
            f.write_text(html, encoding="utf-8")
            parts.append({"html": str(f)})
        ten_file = ten_file_an_toan(ten)
        goc = (thu_muc_pdf / ten_file_an_toan(dv)) if dv else thu_muc_pdf
        dich, i = goc / f"{ten_file}.pdf", 2
        while str(dich).lower() in da_dung:
            dich, i = goc / f"{ten_file}_{i}.pdf", i + 1
        da_dung.add(str(dich).lower())
        jobs.append({"output": str(dich), "parts": parts})

    log(f"Đang xuất {len(jobs)} file PDF vào {thu_muc_pdf} ...")
    try:
        so_ok, loi = chay_render({"jobs": jobs}, tam, log)
    finally:
        if not giu_html:
            shutil.rmtree(tam, ignore_errors=True)
    return so_ok, loi


# ---------------------------------------------------------------------------
# File dữ liệu mẫu (khuôn nhập liệu)
# ---------------------------------------------------------------------------

def tao_file_du_lieu_mau(mp: MauPhieu, dich: Path) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = (mp.thong_tin.get("sheet_du_lieu") or "TongHop")[:31]
    cot = [mp.thong_tin["cot_ca_nhan"]] + ([mp.cot_don_vi] if mp.cot_don_vi else []) + \
          mp.danh_sach("cot_dinh_danh") + mp.danh_sach("cot_kem_y_kien")
    cot = list(dict.fromkeys(cot))
    so_cot_dau = len(cot)
    cot += [t.cot_du_lieu for t in mp.tieu_chi] + mp.danh_sach("cot_y_kien")
    ws.append(cot)
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="B7DEE8")
    muc = ",".join(str(int(m.muc)) if float(m.muc).is_integer() else str(m.muc) for m in mp.thang)
    dv = DataValidation(type="list", formula1=f'"{muc}"', allow_blank=True)
    dv.error = f"Điểm phải là một trong: {muc}"
    ws.add_data_validation(dv)
    from openpyxl.utils import get_column_letter
    for j in range(so_cot_dau + 1, so_cot_dau + len(mp.tieu_chi) + 1):
        dv.add(f"{get_column_letter(j)}2:{get_column_letter(j)}20000")
    ws.freeze_panes = "A2"

    hd = wb.create_sheet("HuongDan")
    hd.append(["Cột", "Ý nghĩa"])
    hd.append([mp.thong_tin["cot_ca_nhan"], f"Họ tên {mp.thong_tin['doi_tuong']} được đánh giá"])
    if mp.cot_don_vi:
        hd.append([mp.cot_don_vi, mp.thong_tin["nhan_don_vi"]])
    for t in mp.tieu_chi:
        hd.append([t.cot_du_lieu, f"[{t.nhom}] {t.noi_dung} – điểm {muc}"])
    for c in mp.danh_sach("cot_y_kien"):
        hd.append([c, "Ý kiến tự do (có thể để trống)"])
    hd.column_dimensions["A"].width = 30
    hd.column_dimensions["B"].width = 120
    dich.parent.mkdir(parents=True, exist_ok=True)
    wb.save(dich)
    return dich
