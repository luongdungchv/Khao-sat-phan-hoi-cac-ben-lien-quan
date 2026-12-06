"""Mẫu phiếu và phiên bản: nạp sẵn, nhập Excel, lưu (phiên bản đã khóa thì tạo phiên bản mới)."""

from __future__ import annotations

import io
import re
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..cau_hinh import THU_MUC_MAU_MAC_DINH
from ..core.khop_cot import cot_cau_hinh, ma_cau_truc
from ..core.mau_phieu import (
    MAU_TRANG,
    THAM_SO_CACH_TINH,
    MauPhieu,
    doc_mau_phieu,
    mau_phieu_sang_dict,
    mau_phieu_tu_dict,
)
from ..kho import MauPhieu as MauPhieuDB
from ..kho import NhatKy, PhienBanMau


class LoiNghiepVu(Exception):
    def __init__(self, thong_bao: str, chi_tiet: Optional[list[str]] = None, ma: int = 400):
        super().__init__(thong_bao)
        self.thong_bao, self.chi_tiet, self.ma = thong_bao, chi_tiet or [], ma


def ghi_nhat_ky(db: Session, thao_tac: str, doi_tuong: str = "", chi_tiet: str = "") -> None:
    db.add(NhatKy(thao_tac=thao_tac, doi_tuong=doi_tuong, chi_tiet=chi_tiet))


def lay_mau_phieu(pb: PhienBanMau, ghi_de_cach_tinh: Optional[dict] = None) -> MauPhieu:
    return mau_phieu_tu_dict(pb.dinh_nghia, ghi_de_cach_tinh or None)


def phien_ban_moi_nhat(db: Session, mau_id: int) -> PhienBanMau:
    pb = db.scalars(
        select(PhienBanMau).where(PhienBanMau.mau_phieu_id == mau_id).order_by(PhienBanMau.so.desc())
    ).first()
    if not pb:
        raise LoiNghiepVu("Mẫu phiếu chưa có phiên bản nào.", ma=404)
    return pb


def _them_phien_ban(db: Session, mau: MauPhieuDB, mp: MauPhieu, ghi_chu: str) -> PhienBanMau:
    so = (db.scalar(select(func.max(PhienBanMau.so)).where(PhienBanMau.mau_phieu_id == mau.id)) or 0) + 1
    dn = mau_phieu_sang_dict(mp)
    dn["thong_tin"]["ma_phieu"] = mau.ma
    pb = PhienBanMau(mau_phieu_id=mau.id, so=so, dinh_nghia=dn, ma_cau_truc=ma_cau_truc(mp), ghi_chu=ghi_chu)
    db.add(pb)
    db.flush()
    return pb


def tao_mau_phieu(db: Session, mp: MauPhieu, ghi_chu: str = "") -> PhienBanMau:
    ma = mp.ma
    if not re.fullmatch(r"[A-Za-z0-9_\-]+", ma or ""):
        raise LoiNghiepVu("Mã phiếu chỉ được gồm chữ không dấu, số, '_' và '-'.")
    mau = db.scalar(select(MauPhieuDB).where(MauPhieuDB.ma == ma))
    if mau and not mau.da_xoa:
        raise LoiNghiepVu(f"Mã phiếu '{ma}' đã tồn tại.", ma=409)
    if mau:
        mau.da_xoa = False
    else:
        mau = MauPhieuDB(ma=ma, ten=mp.thong_tin["ten_phieu"])
        db.add(mau)
        db.flush()
    pb = _them_phien_ban(db, mau, mp, ghi_chu or "Tạo mới")
    ghi_nhat_ky(db, "Tạo mẫu phiếu", ma, ghi_chu)
    return pb


def luu_dinh_nghia(db: Session, mau: MauPhieuDB, dinh_nghia: dict, ghi_chu: str = "") -> PhienBanMau:
    """Phiên bản mới nhất chưa khóa thì sửa tại chỗ; đã khóa (đã dùng cho đợt) thì tạo phiên bản mới."""
    dinh_nghia = {**dinh_nghia, "thong_tin": {**dinh_nghia.get("thong_tin", {}), "ma_phieu": mau.ma}}
    mp = mau_phieu_tu_dict(dinh_nghia)  # ném LoiMauPhieu nếu không hợp lệ
    pb = phien_ban_moi_nhat(db, mau.id)
    if pb.khoa:
        pb = _them_phien_ban(db, mau, mp, ghi_chu or "Sửa sau khi phiên bản trước đã khóa")
    else:
        pb.dinh_nghia = mau_phieu_sang_dict(mp)
        pb.ma_cau_truc = ma_cau_truc(mp)
        if ghi_chu:
            pb.ghi_chu = ghi_chu
    mau.ten = mp.thong_tin["ten_phieu"]
    ghi_nhat_ky(db, "Lưu mẫu phiếu", f"{mau.ma} v{pb.so}", ghi_chu)
    return pb


def nhap_excel(db: Session, du_lieu: bytes, ten_tep: str) -> PhienBanMau:
    mp = doc_mau_phieu(io.BytesIO(du_lieu))
    mau = db.scalar(select(MauPhieuDB).where(MauPhieuDB.ma == mp.ma, MauPhieuDB.da_xoa.is_(False)))
    if mau:
        pb = phien_ban_moi_nhat(db, mau.id)
        if pb.khoa:
            return _them_phien_ban(db, mau, mp, f"Nhập từ {ten_tep}")
        return luu_dinh_nghia(db, mau, mau_phieu_sang_dict(mp), f"Nhập từ {ten_tep}")
    return tao_mau_phieu(db, mp, f"Nhập từ {ten_tep}")


def mau_trang(ma: str) -> MauPhieu:
    dn = {**MAU_TRANG, "thong_tin": {**MAU_TRANG["thong_tin"], "ma_phieu": ma}}
    return mau_phieu_tu_dict(dn)


def nap_mau_mac_dinh(db: Session) -> int:
    """CSDL mới: nạp sẵn các mẫu phiếu đã khai báo (T1.5)."""
    if db.scalar(select(func.count(MauPhieuDB.id))):
        return 0
    n = 0
    for p in sorted(THU_MUC_MAU_MAC_DINH.glob("*.xlsx")):
        if p.name.startswith("~$"):
            continue
        tao_mau_phieu(db, doc_mau_phieu(p), "Nạp sẵn khi khởi tạo")
        n += 1
    db.commit()
    return n


# --- Mô tả công thức bằng lời (T1.4) ----------------------------------------


def _so(x: float) -> str:
    return f"{x:g}"


def cong_thuc_bang_loi(mp: MauPhieu) -> list[str]:
    ct = mp.cach_tinh
    dong = []
    for n in mp.nhom:
        tu = " + ".join(f"{_so(t.trong_so)}×{t.ma}" for t in n.tieu_chi)
        dong.append(f"TB {n.ma} = ({tu}) / {_so(sum(t.trong_so for t in n.tieu_chi))}")
    nhom_tbc = [n for n in mp.nhom if n.tinh_tbc]
    if ct["cach_tinh_tbc"] == "Theo vấn đề":
        tu = " + ".join(f"{_so(n.trong_so)}×TB {n.ma}" for n in nhom_tbc)
        dong.append(f"TBC = ({tu}) / {_so(sum(n.trong_so for n in nhom_tbc))}")
    else:
        tcs = [t for n in nhom_tbc for t in n.tieu_chi]
        if all(t.trong_so == 1 for t in tcs):
            dong.append(f"TBC = trung bình cộng {len(tcs)} tiêu chí của các nhóm " + ", ".join(n.ma for n in nhom_tbc))
        else:
            tu = " + ".join(f"{_so(t.trong_so)}×{t.ma}" for t in tcs)
            dong.append(f"TBC = ({tu}) / {_so(sum(t.trong_so for t in tcs))}")
    bo = [n.ma for n in mp.nhom if not n.tinh_tbc]
    if bo:
        dong.append(f"Không tính vào TBC: {', '.join(bo)}")
    gop = "có trọng số = số phiếu của từng dòng" if ct["trong_so_gop_dong"] == "Số phiếu" else "mỗi dòng như nhau"
    dong.append(f"Điểm cá nhân = trung bình các dòng của người đó, {gop}")
    if ct["tb_tap_the_tinh_tu"] == "Các cá nhân":
        dong.append("Điểm đơn vị/trường = trung bình điểm các cá nhân, mỗi người như nhau")
    else:
        dong.append(f"Điểm đơn vị/trường = trung bình mọi dòng của đơn vị/trường, {gop}")
    if ct["so_phieu_toi_thieu"] > 1:
        dong.append(f"Dòng dưới {_so(ct['so_phieu_toi_thieu'])} phiếu: in kèm dấu *, không tính vào trung bình")
    return dong


def thong_tin_phien_ban(pb: PhienBanMau, mau: MauPhieuDB) -> dict:
    mp = lay_mau_phieu(pb)
    return {
        "id": pb.id,
        "mau_phieu_id": mau.id,
        "ma": mau.ma,
        "so": pb.so,
        "khoa": pb.khoa,
        "ghi_chu": pb.ghi_chu,
        "ngay_tao": pb.ngay_tao.isoformat(),
        "ma_cau_truc": pb.ma_cau_truc,
        "dinh_nghia": pb.dinh_nghia,
        "canh_bao": mp.canh_bao,
        "cong_thuc": cong_thuc_bang_loi(mp),
        "cot": [
            {"khoa": c.khoa, "ten": c.ten, "loai": c.loai, "bat_buoc": c.bat_buoc, "mo_ta": c.mo_ta}
            for c in cot_cau_hinh(mp)
        ],
    }


def tham_so_cach_tinh() -> list[dict]:
    return [
        {"khoa": k, "nhan": n, "mac_dinh": md, "lua_chon": lc, "huong_dan": hd}
        for k, n, md, lc, hd in THAM_SO_CACH_TINH
    ]
