"""Báo cáo PDF của đợt: xem trước một người, xuất hàng loạt (việc nền), ZIP, tệp đính kèm."""

from __future__ import annotations

import io
import shutil
import zipfile
from pathlib import Path

from pypdf import PdfReader
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..cau_hinh import ThuMuc
from ..core.dinh_dang import bien_bao_cao, ten_file_an_toan
from ..core.pdf import TuyChonIn, dung_bao_cao_ca_nhan
from ..core.pdf.ghep import DUOI_ANH, anh_sang_pdf
from ..core.pdf.trang import trang_mau_phieu
from ..core.xuat_excel import khoa_tu_nhien, xuat_excel
from ..kho import DinhKemDot, Dot, LanXuat, TepDinhKem, TepDuLieu
from .dot import lay_bo_ket_qua
from .mau_phieu import LoiNghiepVu, ghi_nhat_ky
from .viec_nen import TienDo

# --- Thư viện tệp đính kèm ---------------------------------------------------


def luu_tep_dinh_kem(db: Session, tm: ThuMuc, du_lieu: bytes, ten_goc: str, nhan: str, mo_ta: str) -> TepDinhKem:
    duoi = Path(ten_goc).suffix.lower()
    if duoi == ".pdf":
        try:
            so_trang = len(PdfReader(io.BytesIO(du_lieu)).pages)
        except Exception as e:  # noqa: BLE001
            raise LoiNghiepVu(f"Không đọc được tệp PDF: {e}") from e
        loai = "pdf"
    elif duoi in DUOI_ANH:
        so_trang, loai = 1, "anh"
    else:
        raise LoiNghiepVu("Chỉ nhận tệp PDF hoặc ảnh (PNG, JPG).")
    tep = TepDinhKem(
        ten_goc=ten_goc, nhan=nhan or Path(ten_goc).stem, mo_ta=mo_ta, duong_dan="", loai=loai, so_trang=so_trang
    )
    db.add(tep)
    db.flush()
    dich = tm.dinh_kem / f"{tep.id}{duoi}"
    dich.write_bytes(du_lieu)
    tep.duong_dan = str(dich)
    ghi_nhat_ky(db, "Thêm tệp đính kèm", tep.nhan, ten_goc)
    return tep


def pdf_cua_tep(tep: TepDinhKem) -> bytes:
    p = Path(tep.duong_dan)
    return anh_sang_pdf(p) if tep.loai == "anh" else p.read_bytes()


def thong_tin_tep(t: TepDinhKem) -> dict:
    return {
        "id": t.id,
        "ten_goc": t.ten_goc,
        "nhan": t.nhan,
        "mo_ta": t.mo_ta,
        "loai": t.loai,
        "so_trang": t.so_trang,
        "ngay_tai": t.ngay_tai.isoformat(),
    }


def dinh_kem_cho(
    db: Session, dot: Dot, ten: str, don_vi: str | None, bo_nho: dict[int, bytes] | None = None
) -> list[tuple[str, bytes]]:
    """Các tệp đính kèm áp dụng cho một người theo phạm vi (mọi người / đơn vị / cá nhân), đúng thứ tự."""
    cau_hinh = db.scalars(
        select(DinhKemDot).where(DinhKemDot.dot_id == dot.id).order_by(DinhKemDot.thu_tu, DinhKemDot.id)
    ).all()
    kq = []
    for c in cau_hinh:
        if c.pham_vi == "don_vi" and (don_vi or "") not in (c.gia_tri or []):
            continue
        if c.pham_vi == "ca_nhan" and ten not in (c.gia_tri or []):
            continue
        tep = db.get(TepDinhKem, c.tep_id)
        if not tep or tep.da_xoa:
            continue
        if bo_nho is not None and tep.id in bo_nho:
            du_lieu = bo_nho[tep.id]
        else:
            du_lieu = pdf_cua_tep(tep)
            if bo_nho is not None:
                bo_nho[tep.id] = du_lieu
        kq.append((c.vi_tri, du_lieu))
    return kq


# --- PDF một người -------------------------------------------------------------


def _tuy_chon(
    db: Session, dot: Dot, ten: str, don_vi, mau_phieu_pdf: bytes | None, bo_nho: dict | None = None
) -> TuyChonIn:
    return TuyChonIn(
        dau_chim="BẢN NHÁP" if dot.dau_chim and dot.trang_thai != "da_duyet" else "",
        danh_so_trang=dot.danh_so_trang,
        mau_phieu_pdf=mau_phieu_pdf,
        dinh_kem=dinh_kem_cho(db, dot, ten, don_vi, bo_nho),
    )


def pdf_mot_nguoi(db: Session, dot: Dot, ten: str) -> bytes:
    bo = lay_bo_ket_qua(db, dot)
    if ten not in bo.kq.ca_nhan.index:
        raise LoiNghiepVu(f"Không có '{ten}' trong kết quả của đợt.", ma=404)
    dv = bo.kq.don_vi_cua(ten)
    bien = bien_bao_cao(bo.mp, dot.nam_hoc, dot.hoc_ky, ten, dv or "")
    return dung_bao_cao_ca_nhan(bo.mp, bo.dl, bo.kq, bo.yk, ten, bien, _tuy_chon(db, dot, ten, dv, None))


# --- Xuất hàng loạt ------------------------------------------------------------


def xuat_hang_loat(db: Session, tm: ThuMuc, dot_id: int, tien_do: TienDo) -> dict:
    dot = db.get(Dot, dot_id)
    bo = lay_bo_ket_qua(db, dot)
    mp, kq = bo.mp, bo.kq
    lan = LanXuat(dot_id=dot.id, viec_id=tien_do.viec_id, thu_muc="")
    db.add(lan)
    db.flush()
    ten_dot = ten_file_an_toan("_".join(x for x in [dot.nam_hoc, f"HK{dot.hoc_ky}" if dot.hoc_ky else "", mp.ma] if x))
    thu_muc = tm.ket_qua / f"dot{dot.id}_{ten_dot}" / f"lan{lan.id}"
    thu_muc_pdf = thu_muc / "PDF"
    thu_muc_pdf.mkdir(parents=True, exist_ok=True)
    lan.thu_muc = str(thu_muc)
    db.commit()

    thong_tin_dot = {
        "Đợt": dot.ten,
        "Mẫu phiếu": mp.ma,
        "Năm học": dot.nam_hoc,
        "Học kỳ": dot.hoc_ky or "(cả năm)",
        "Số tệp dữ liệu": len(db.scalars(select(TepDuLieu).where(TepDuLieu.dot_id == dot.id)).all()),
        "Trạng thái đợt": dot.trang_thai,
    }
    xuat_excel(thu_muc / f"TongHop_{ten_dot}.xlsx", mp, bo.dl, kq, bo.yk, thong_tin_dot)

    mau_pdf = trang_mau_phieu(mp) if "mau_phieu" in mp.thu_tu_trang else None
    bo_nho_dk: dict[int, bytes] = {}
    ds = sorted(kq.ca_nhan.index, key=lambda t: khoa_tu_nhien(f"{kq.don_vi_cua(t) or ''}|{t}"))
    da_dung: set[str] = set()
    so_tep = 0
    tien_do.bao(0, f"Bắt đầu xuất {len(ds)} tệp PDF")
    try:
        for i, ten in enumerate(ds, start=1):
            dv = kq.don_vi_cua(ten)
            bien = bien_bao_cao(mp, dot.nam_hoc, dot.hoc_ky, ten, dv or "")
            pdf = dung_bao_cao_ca_nhan(mp, bo.dl, kq, bo.yk, ten, bien, _tuy_chon(db, dot, ten, dv, mau_pdf, bo_nho_dk))
            goc = thu_muc_pdf / ten_file_an_toan(dv) if dv else thu_muc_pdf
            goc.mkdir(parents=True, exist_ok=True)
            dich, k = goc / f"{ten_file_an_toan(ten)}.pdf", 2
            while str(dich).lower() in da_dung:
                dich, k = goc / f"{ten_file_an_toan(ten)}_{k}.pdf", k + 1
            da_dung.add(str(dich).lower())
            tam = dich.with_suffix(".pdf.tam")
            tam.write_bytes(pdf)
            tam.replace(dich)  # ghi xong mới đổi tên: hủy giữa chừng không để tệp hỏng
            so_tep += 1
            tien_do.bao(i / len(ds), f"{i}/{len(ds)}: {ten}")
    except Exception:
        lan.so_tep, lan.trang_thai = so_tep, "da_huy" if tien_do.bi_huy else "loi"
        db.commit()
        raise
    lan.so_tep, lan.trang_thai = so_tep, "xong"
    ghi_nhat_ky(db, "Xuất PDF hàng loạt", f"Đợt {dot.id}", f"{so_tep} tệp → {thu_muc}")
    db.commit()
    return {"lan_xuat_id": lan.id, "so_tep": so_tep, "thu_muc": str(thu_muc)}


def tao_zip(lan: LanXuat) -> Path:
    goc = Path(lan.thu_muc)
    dich = goc.parent / f"{goc.name}.zip"
    if not dich.exists():
        tam = dich.with_suffix(".zip.tam")
        with zipfile.ZipFile(tam, "w", zipfile.ZIP_DEFLATED) as z:
            for p in sorted(goc.rglob("*")):
                if p.is_file() and not p.name.endswith(".tam"):
                    z.write(p, p.relative_to(goc))
        tam.replace(dich)
    return dich


def xoa_lan_xuat(lan: LanXuat) -> None:
    shutil.rmtree(lan.thu_muc, ignore_errors=True)
    Path(f"{lan.thu_muc}.zip").unlink(missing_ok=True)
