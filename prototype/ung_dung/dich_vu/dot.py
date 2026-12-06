"""Đợt khảo sát: nhận tệp, đối chiếu cột, xác nhận nhập, tính điểm, ý kiến, tệp lỗi."""

from __future__ import annotations

import math
import shutil
import threading
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
from openpyxl import load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Font, PatternFill
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..cau_hinh import ThuMuc
from ..core.dinh_dang import ten_hien_thi
from ..core.du_lieu import (
    CA_NHAN,
    CAU_HOI,
    DON_VI,
    Y_KIEN,
    DuLieu,
    LoiDuLieu,
    chuan_hoa_phieu,
    danh_sach_sheet,
    doc_bang_tinh,
    gop_du_lieu,
    lay_y_kien,
)
from ..core.khop_cot import bo_ghep_tu_doi_chieu, cot_cau_hinh, doi_chieu, ma_cau_truc
from ..core.mau_excel import doc_cau_hinh_tep
from ..core.mau_phieu import MauPhieu
from ..core.tinh_diem import DU_DIEU_KIEN, SO_PHIEU, SO_PHIEU_TINH, KetQua, tinh_diem
from ..kho import BoGhepCot, Dot, KetQuaDot, PhienBanMau, TepDuLieu, YKien, bay_gio
from ..kho import MauPhieu as MauPhieuDB
from .mau_phieu import LoiNghiepVu, ghi_nhat_ky, lay_mau_phieu

TRANG_THAI_DOT = {"nhap": "Nháp", "da_nhap": "Đã nhập", "da_tinh": "Đã tính", "da_duyet": "Đã duyệt"}


def kiem_tra_chua_duyet(dot: Dot) -> None:
    if dot.trang_thai == "da_duyet":
        raise LoiNghiepVu("Đợt đã duyệt: số liệu bị khóa. Hãy mở khóa (bỏ duyệt) và ghi lý do trước khi sửa.", ma=409)


def mau_phieu_cua_dot(db: Session, dot: Dot) -> tuple[MauPhieu, PhienBanMau, MauPhieuDB]:
    pb = db.get(PhienBanMau, dot.phien_ban_mau_id)
    mau = db.get(MauPhieuDB, pb.mau_phieu_id)
    return lay_mau_phieu(pb, dot.cach_tinh), pb, mau


# ---------------------------------------------------------------------------
# Nhận tệp và đối chiếu cột (wizard bước 1–4)
# ---------------------------------------------------------------------------


def _duong_dan_cho(tm: ThuMuc, tai_len_id: str) -> Path:
    if not tai_len_id or not all(c.isalnum() for c in tai_len_id):
        raise LoiNghiepVu("Mã tệp tải lên không hợp lệ.")
    p = tm.cho / f"{tai_len_id}.xlsx"
    if not p.exists():
        raise LoiNghiepVu("Không tìm thấy tệp đã tải lên; hãy tải lại.", ma=404)
    return p


def luu_tep_cho(tm: ThuMuc, du_lieu: bytes, ten_goc: str) -> str:
    if not ten_goc.lower().endswith((".xlsx", ".xlsm")):
        raise LoiNghiepVu("Chỉ nhận tệp Excel .xlsx.")
    tai_len_id = uuid.uuid4().hex
    (tm.cho / f"{tai_len_id}.xlsx").write_bytes(du_lieu)
    (tm.cho / f"{tai_len_id}.ten").write_text(ten_goc, encoding="utf-8")
    return tai_len_id


def nhan_dien_phien_ban(db: Session, ch: Optional[dict], mau: MauPhieuDB, pb: PhienBanMau) -> dict:
    """Bước 2: tệp tạo từ mẫu thì kiểm tra đúng mẫu phiếu và phiên bản của đợt."""
    if not ch:
        return {
            "tu_mau": False,
            "chan": False,
            "muc": "info",
            "thong_bao": "Tệp không tạo từ mẫu Excel của phần mềm: kiểm tra từng cột ở bảng dưới.",
        }
    if ch.get("ma_mau_phieu") != mau.ma:
        return {
            "tu_mau": True,
            "chan": True,
            "muc": "error",
            "thong_bao": f"Tệp được tạo từ mẫu phiếu '{ch.get('ma_mau_phieu')}', "
            f"nhưng đợt này dùng mẫu phiếu '{mau.ma}'.",
        }
    if ch.get("phien_ban") == pb.so:
        return {
            "tu_mau": True,
            "chan": False,
            "muc": "success",
            "thong_bao": f"Tệp tạo từ mẫu Excel của {mau.ma}, phiên bản {pb.so} (đúng phiên bản của đợt).",
        }
    if ch.get("ma_cau_truc") == pb.ma_cau_truc:
        return {
            "tu_mau": True,
            "chan": False,
            "muc": "info",
            "thong_bao": f"Tệp tạo từ phiên bản {ch.get('phien_ban')}; đợt dùng phiên bản {pb.so}. "
            "Cấu trúc cột hai phiên bản giống nhau nên vẫn dùng được.",
        }
    khac = ""
    cu = db.scalar(select(PhienBanMau).where(PhienBanMau.mau_phieu_id == mau.id, PhienBanMau.so == ch.get("phien_ban")))
    if cu:
        cot_cu = [c.ten for c in cot_cau_hinh(lay_mau_phieu(cu))]
        cot_moi = [c.ten for c in cot_cau_hinh(lay_mau_phieu(pb))]
        them = [c for c in cot_moi if c not in cot_cu]
        bot = [c for c in cot_cu if c not in cot_moi]
        khac = "".join([f" Thêm: {', '.join(them)}." if them else "", f" Bớt: {', '.join(bot)}." if bot else ""])
    return {
        "tu_mau": True,
        "chan": True,
        "muc": "error",
        "thong_bao": f"Tệp được tạo từ phiên bản {ch.get('phien_ban')}; đợt này dùng phiên bản {pb.so}"
        f" (cấu trúc cột khác).{khac} Hãy tải mẫu Excel mới của đợt và nhập lại.",
    }


def kiem_tra_cot(
    db: Session, tm: ThuMuc, dot: Dot, tai_len_id: str, sheet: Optional[str], bo_ghep: Optional[dict]
) -> dict:
    mp, pb, mau = mau_phieu_cua_dot(db, dot)
    p = _duong_dan_cho(tm, tai_len_id)
    ten_goc = (tm.cho / f"{tai_len_id}.ten").read_text(encoding="utf-8")
    ds_sheet = danh_sach_sheet(p)
    ch = doc_cau_hinh_tep(p)
    if not sheet:
        mong_doi = (ch or {}).get("sheet_du_lieu") or (mp.thong_tin.get("sheet_du_lieu") or "").strip()
        sheet = mong_doi if mong_doi in ds_sheet else ds_sheet[0]
    bang = doc_bang_tinh(p, sheet)
    nd = nhan_dien_phien_ban(db, ch, mau, pb)
    kq = doi_chieu(mp, bang.tieu_de, bo_ghep)
    ds_bo_ghep = db.scalars(select(BoGhepCot).where(BoGhepCot.phien_ban_mau_id == pb.id)).all()
    return {
        "tai_len_id": tai_len_id,
        "ten_goc": ten_goc,
        "sheets": [s for s in ds_sheet if not s.startswith("_")],
        "sheet": sheet,
        "so_dong": len(bang.du_lieu),
        "tieu_de_tep": bang.tieu_de,
        "nhan_dien": nd,
        "doi_chieu": kq.sang_dict(),
        "duoc_nhap": kq.cho_phep and not nd["chan"],
        "bo_ghep_da_luu": [{"id": b.id, "ten": b.ten, "anh_xa": b.anh_xa} for b in ds_bo_ghep],
    }


def xac_nhan_nhap(
    db: Session, tm: ThuMuc, dot: Dot, tai_len_id: str, sheet: str, bo_ghep: Optional[dict], ten_bo_ghep: str = ""
) -> TepDuLieu:
    """Bước 5–6: kiểm tra giá trị và lưu. Chỉ chạy khi mọi cột bắt buộc đã khớp hoặc đã được xác nhận ghép."""
    kiem_tra_chua_duyet(dot)
    mp, pb, mau = mau_phieu_cua_dot(db, dot)
    p = _duong_dan_cho(tm, tai_len_id)
    ten_goc = (tm.cho / f"{tai_len_id}.ten").read_text(encoding="utf-8")
    ch = doc_cau_hinh_tep(p)
    nd = nhan_dien_phien_ban(db, ch, mau, pb)
    if nd["chan"]:
        raise LoiNghiepVu(nd["thong_bao"], ma=409)
    bang = doc_bang_tinh(p, sheet)
    kq = doi_chieu(mp, bang.tieu_de, bo_ghep)
    if not kq.cho_phep:
        raise LoiNghiepVu("Các cột chưa khớp cấu hình, không thể nhập.", kq.loi, ma=409)
    _, kiem_tra, thong_ke = chuan_hoa_phieu(mp, bang, kq.anh_xa, ten_goc, dot.loc or None)

    dich = tm.tep_goc / f"dot{dot.id}_{tai_len_id}.xlsx"
    shutil.move(str(p), dich)
    (tm.cho / f"{tai_len_id}.ten").unlink(missing_ok=True)
    tep = TepDuLieu(
        dot_id=dot.id,
        ten_goc=ten_goc,
        duong_dan=str(dich),
        sheet=sheet,
        bo_ghep=bo_ghep_tu_doi_chieu(kq),
        doi_chieu=kq.sang_dict(),
        kiem_tra=kiem_tra,
        thong_ke=thong_ke,
        tu_mau=bool(ch),
    )
    db.add(tep)
    if ten_bo_ghep and tep.bo_ghep:
        db.add(BoGhepCot(phien_ban_mau_id=pb.id, ten=ten_bo_ghep, anh_xa=tep.bo_ghep))
    pb.khoa = True  # phiên bản đã dùng cho đợt thì bị khóa
    if dot.trang_thai == "nhap":
        dot.trang_thai = "da_nhap"
    ghi_nhat_ky(db, "Nhập tệp dữ liệu", f"Đợt {dot.id}", f"{ten_goc} ({thong_ke['Số phiếu trong file']} phiếu)")
    db.flush()
    return tep


def xoa_tep(db: Session, dot: Dot, tep: TepDuLieu) -> None:
    kiem_tra_chua_duyet(dot)
    Path(tep.duong_dan).unlink(missing_ok=True)
    db.delete(tep)
    ghi_nhat_ky(db, "Xóa tệp dữ liệu", f"Đợt {dot.id}", tep.ten_goc)


def tep_loi(db: Session, tep: TepDuLieu, dich: Path) -> Path:
    """Bản sao tệp gốc, tô đỏ ô lỗi và thêm cột "Lỗi" (wizard bước 5)."""
    shutil.copyfile(tep.duong_dan, dich)
    wb = load_workbook(dich)
    for ten in list(wb.sheetnames):
        if ten.startswith("_"):
            del wb[ten]
    ws = wb[tep.sheet]
    ws.protection.sheet = False
    chi_so = {d["ten"]: d["chi_so"] for d in tep.doi_chieu.get("cot", []) if d.get("chi_so") is not None}
    cot_loi = ws.max_column + 1
    ws.cell(row=1, column=cot_loi, value="Lỗi").font = Font(bold=True, color="C00000")
    do = PatternFill("solid", fgColor="FFC7CE")
    theo_dong: dict[int, list[str]] = {}
    for x in tep.kiem_tra:
        dong = x.get("Dòng Excel")
        if not isinstance(dong, int):
            continue
        theo_dong.setdefault(dong, []).append(f"{x['Cột']}: {x['Nội dung']}" if x["Cột"] else x["Nội dung"])
        j = chi_so.get(x["Cột"])
        if j is not None:
            o = ws.cell(row=dong, column=j + 1)
            o.fill = do
            o.comment = Comment(x["Nội dung"], "KhaoSat")
    for dong, ds in theo_dong.items():
        ws.cell(row=dong, column=cot_loi, value="; ".join(ds)).font = Font(color="C00000")
    wb.save(dich)
    return dich


# ---------------------------------------------------------------------------
# Tính điểm
# ---------------------------------------------------------------------------


@dataclass
class BoKetQua:
    mp: MauPhieu
    dl: DuLieu
    kq: KetQua
    yk: pd.DataFrame


_bo_nho: dict[int, tuple[str, BoKetQua]] = {}
_khoa_bo_nho = threading.Lock()


def _dung_du_lieu(db: Session, dot: Dot) -> tuple[MauPhieu, DuLieu]:
    mp, _, _ = mau_phieu_cua_dot(db, dot)
    teps = db.scalars(select(TepDuLieu).where(TepDuLieu.dot_id == dot.id).order_by(TepDuLieu.id)).all()
    if not teps:
        raise LoiNghiepVu("Đợt chưa có tệp dữ liệu nào.")
    phan = []
    for t in teps:
        bang = doc_bang_tinh(t.duong_dan, t.sheet)
        kq = doi_chieu(mp, bang.tieu_de, t.bo_ghep)  # đối chiếu lại: tệp gốc + bộ ghép đã xác nhận
        if not kq.cho_phep:
            raise LoiNghiepVu(f"Tệp {t.ten_goc} không còn khớp cấu hình.", kq.loi, ma=409)
        phan.append(chuan_hoa_phieu(mp, bang, kq.anh_xa, t.ten_goc, dot.loc or None))
    try:
        return mp, gop_du_lieu(mp, phan)
    except LoiDuLieu as e:
        raise LoiNghiepVu(str(e)) from e


def _khoa_ket_qua(db: Session, dot: Dot) -> str:
    kq = db.get(KetQuaDot, dot.id)
    return kq.ngay_tinh.isoformat() if kq else ""


def lay_bo_ket_qua(db: Session, dot: Dot) -> BoKetQua:
    """Kết quả để in PDF: tính lại từ tệp gốc (đã khóa cấu hình), có bộ nhớ đệm theo lần tính."""
    khoa = _khoa_ket_qua(db, dot)
    if not khoa:
        raise LoiNghiepVu("Đợt chưa được tính điểm.")
    with _khoa_bo_nho:
        if dot.id in _bo_nho and _bo_nho[dot.id][0] == khoa:
            return _bo_nho[dot.id][1]
    mp, dl = _dung_du_lieu(db, dot)
    kq = tinh_diem(dl, mp)
    bo = BoKetQua(mp, dl, kq, _y_kien_hien(db, dot, lay_y_kien(dl, mp)))
    with _khoa_bo_nho:
        _bo_nho[dot.id] = (khoa, bo)
    return bo


def _y_kien_hien(db: Session, dot: Dot, yk: pd.DataFrame) -> pd.DataFrame:
    """Bỏ các ý kiến đã bị ẩn khi kiểm duyệt."""
    an = db.scalars(select(YKien).where(YKien.dot_id == dot.id, YKien.an.is_(True))).all()
    if yk.empty or not an:
        return yk
    bi_an = {(y.ca_nhan, y.cau_hoi, y.noi_dung) for y in an}
    giu = [(r[CA_NHAN], r[CAU_HOI], r[Y_KIEN]) not in bi_an for _, r in yk.iterrows()]
    return yk[giu].reset_index(drop=True)


def _sach(v):
    if isinstance(v, (np.floating, float)):
        return None if math.isnan(float(v)) else float(v)
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    return v


def _ban_ghi(df: pd.DataFrame, ten_index: Optional[str] = None) -> list[dict]:
    if ten_index:
        df = df.reset_index().rename(columns={"index": ten_index})
    return [{str(k): _sach(v) for k, v in r.items()} for r in df.to_dict(orient="records")]


def tinh_diem_dot(db: Session, dot: Dot) -> dict:
    kiem_tra_chua_duyet(dot)
    mp, dl = _dung_du_lieu(db, dot)
    kq = tinh_diem(dl, mp)
    yk = lay_y_kien(dl, mp)
    ten = ten_hien_thi(mp)
    anh = {
        "so_le": int(mp.cach_tinh["so_chu_so_thap_phan"]),
        "cot_chi_so": kq.cot_chi_so,
        "ten_cot": {k: ten[k] for k in kq.cot_chi_so},
        "cot_dinh_danh": kq.cot_dinh_danh,
        "co_don_vi": dl.co_don_vi,
        "nhan": {
            k: mp.thong_tin.get(k)
            for k in (
                "nhan_ca_nhan",
                "nhan_don_vi",
                "nhan_bieu_do_ca_nhan",
                "nhan_bieu_do_don_vi",
                "nhan_bieu_do_truong",
            )
        },
        "diem_toi_da": mp.diem_toi_da,
        "nhom": [
            {
                "ma": n.ma,
                "ten": n.ten,
                "mau": n.mau,
                "khoa": n.khoa,
                "hien": n.hien,
                "tieu_chi": [t.khoa for t in n.tieu_chi],
            }
            for n in mp.nhom
        ],
        "dong": _ban_ghi(kq.dong),
        "ca_nhan": _ban_ghi(kq.ca_nhan, "ten"),
        "don_vi": _ban_ghi(kq.don_vi, "ten") if dl.co_don_vi else [],
        "truong": {str(k): _sach(v) for k, v in kq.truong.items()},
        "kiem_tra": [{k: _sach(v) for k, v in x.items()} for x in dl.kiem_tra],
        "thong_ke": {k: _sach(v) for k, v in dl.thong_ke.items()},
        "hang": {
            "SO_PHIEU": SO_PHIEU,
            "SO_PHIEU_TINH": SO_PHIEU_TINH,
            "DU_DIEU_KIEN": DU_DIEU_KIEN,
            "CA_NHAN": CA_NHAN,
            "DON_VI": DON_VI,
        },
    }
    ban_ghi = db.get(KetQuaDot, dot.id)
    if ban_ghi:
        ban_ghi.du_lieu, ban_ghi.ngay_tinh = anh, bay_gio()
    else:
        db.add(KetQuaDot(dot_id=dot.id, du_lieu=anh))

    # Ý kiến: giữ trạng thái ẩn của lần kiểm duyệt trước (khóa: người + câu hỏi + nội dung).
    cu_an = {
        (y.ca_nhan, y.cau_hoi, y.noi_dung)
        for y in db.scalars(select(YKien).where(YKien.dot_id == dot.id, YKien.an.is_(True)))
    }
    db.execute(delete(YKien).where(YKien.dot_id == dot.id))
    for _, r in yk.iterrows():
        db.add(
            YKien(
                dot_id=dot.id,
                ca_nhan=r[CA_NHAN],
                don_vi=r[DON_VI] if DON_VI in yk.columns else "",
                cau_hoi=r[CAU_HOI],
                kem={c: r[c] for c in dl.cot_kem_y_kien},
                noi_dung=r[Y_KIEN],
                an=(r[CA_NHAN], r[CAU_HOI], r[Y_KIEN]) in cu_an,
            )
        )
    dot.trang_thai = "da_tinh"
    ghi_nhat_ky(
        db,
        "Tính điểm",
        f"Đợt {dot.id}",
        f"{dl.thong_ke['Số phiếu hợp lệ dùng để tính']} phiếu, {len(kq.ca_nhan)} người",
    )
    db.flush()
    with _khoa_bo_nho:
        _bo_nho.pop(dot.id, None)
    return {
        "so_phieu": dl.thong_ke["Số phiếu hợp lệ dùng để tính"],
        "so_nguoi": len(kq.ca_nhan),
        "so_y_kien": len(yk),
        "ma_cau_truc": ma_cau_truc(mp),
    }


def bo_nho_xoa(dot_id: int) -> None:
    with _khoa_bo_nho:
        _bo_nho.pop(dot_id, None)
