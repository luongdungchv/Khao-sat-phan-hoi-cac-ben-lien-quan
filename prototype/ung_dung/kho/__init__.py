"""Lưu trữ SQLite qua SQLAlchemy 2 (đặc tả: docs/dac_ta/DU_LIEU.md)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

PHIEN_BAN_CSDL = 1


class Base(DeclarativeBase):
    type_annotation_map = {dict[str, Any]: JSON, list[Any]: JSON}


def bay_gio() -> datetime:
    return datetime.now().replace(microsecond=0)


class MauPhieu(Base):
    __tablename__ = "mau_phieu"
    id: Mapped[int] = mapped_column(primary_key=True)
    ma: Mapped[str] = mapped_column(String(80), unique=True)
    ten: Mapped[str] = mapped_column(Text)
    da_xoa: Mapped[bool] = mapped_column(Boolean, default=False)
    ngay_tao: Mapped[datetime] = mapped_column(DateTime, default=bay_gio)


class PhienBanMau(Base):
    __tablename__ = "phien_ban_mau"
    id: Mapped[int] = mapped_column(primary_key=True)
    mau_phieu_id: Mapped[int] = mapped_column(ForeignKey("mau_phieu.id"))
    so: Mapped[int] = mapped_column(Integer)
    dinh_nghia: Mapped[dict[str, Any]] = mapped_column(JSON)
    ma_cau_truc: Mapped[str] = mapped_column(String(32))
    khoa: Mapped[bool] = mapped_column(Boolean, default=False)
    ghi_chu: Mapped[str] = mapped_column(Text, default="")
    ngay_tao: Mapped[datetime] = mapped_column(DateTime, default=bay_gio)


class BoGhepCot(Base):
    __tablename__ = "bo_ghep_cot"
    id: Mapped[int] = mapped_column(primary_key=True)
    phien_ban_mau_id: Mapped[int] = mapped_column(ForeignKey("phien_ban_mau.id"))
    ten: Mapped[str] = mapped_column(Text)
    anh_xa: Mapped[dict[str, Any]] = mapped_column(JSON)  # khóa cột cấu hình → tên cột trong tệp
    ngay_tao: Mapped[datetime] = mapped_column(DateTime, default=bay_gio)


class Dot(Base):
    __tablename__ = "dot"
    id: Mapped[int] = mapped_column(primary_key=True)
    ten: Mapped[str] = mapped_column(Text)
    nam_hoc: Mapped[str] = mapped_column(String(20))
    hoc_ky: Mapped[str] = mapped_column(String(10), default="")
    phien_ban_mau_id: Mapped[int] = mapped_column(ForeignKey("phien_ban_mau.id"))
    cach_tinh: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)  # ghi đè cho đợt
    loc: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    trang_thai: Mapped[str] = mapped_column(String(20), default="nhap")  # nhap|da_nhap|da_tinh|da_duyet
    dau_chim: Mapped[bool] = mapped_column(Boolean, default=True)  # in "BẢN NHÁP" khi chưa duyệt
    danh_so_trang: Mapped[bool] = mapped_column(Boolean, default=False)
    ngay_tao: Mapped[datetime] = mapped_column(DateTime, default=bay_gio)


class TepDuLieu(Base):
    __tablename__ = "tep_du_lieu"
    id: Mapped[int] = mapped_column(primary_key=True)
    dot_id: Mapped[int] = mapped_column(ForeignKey("dot.id"))
    ten_goc: Mapped[str] = mapped_column(Text)
    duong_dan: Mapped[str] = mapped_column(Text)
    sheet: Mapped[str] = mapped_column(Text)
    bo_ghep: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    doi_chieu: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    kiem_tra: Mapped[list[Any]] = mapped_column(JSON, default=list)
    thong_ke: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    tu_mau: Mapped[bool] = mapped_column(Boolean, default=False)
    ngay_tai: Mapped[datetime] = mapped_column(DateTime, default=bay_gio)


class KetQuaDot(Base):
    __tablename__ = "ket_qua_dot"
    dot_id: Mapped[int] = mapped_column(ForeignKey("dot.id"), primary_key=True)
    du_lieu: Mapped[dict[str, Any]] = mapped_column(JSON)
    ngay_tinh: Mapped[datetime] = mapped_column(DateTime, default=bay_gio)


class YKien(Base):
    __tablename__ = "y_kien"
    id: Mapped[int] = mapped_column(primary_key=True)
    dot_id: Mapped[int] = mapped_column(ForeignKey("dot.id"), index=True)
    ca_nhan: Mapped[str] = mapped_column(Text)
    don_vi: Mapped[str] = mapped_column(Text, default="")
    cau_hoi: Mapped[str] = mapped_column(Text, default="")
    kem: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    noi_dung: Mapped[str] = mapped_column(Text)
    an: Mapped[bool] = mapped_column(Boolean, default=False)


class TepDinhKem(Base):
    __tablename__ = "tep_dinh_kem"
    id: Mapped[int] = mapped_column(primary_key=True)
    ten_goc: Mapped[str] = mapped_column(Text)
    nhan: Mapped[str] = mapped_column(Text)
    mo_ta: Mapped[str] = mapped_column(Text, default="")
    duong_dan: Mapped[str] = mapped_column(Text)
    loai: Mapped[str] = mapped_column(String(10))  # pdf | anh
    so_trang: Mapped[int] = mapped_column(Integer, default=1)
    da_xoa: Mapped[bool] = mapped_column(Boolean, default=False)
    ngay_tai: Mapped[datetime] = mapped_column(DateTime, default=bay_gio)


class DinhKemDot(Base):
    __tablename__ = "dinh_kem_dot"
    id: Mapped[int] = mapped_column(primary_key=True)
    dot_id: Mapped[int] = mapped_column(ForeignKey("dot.id"), index=True)
    tep_id: Mapped[int] = mapped_column(ForeignKey("tep_dinh_kem.id"))
    vi_tri: Mapped[str] = mapped_column(String(20))  # dau | sau_bieu_do | cuoi
    pham_vi: Mapped[str] = mapped_column(String(20))  # tat_ca | don_vi | ca_nhan
    gia_tri: Mapped[list[Any]] = mapped_column(JSON, default=list)
    thu_tu: Mapped[int] = mapped_column(Integer, default=0)


class ViecNen(Base):
    __tablename__ = "viec_nen"
    id: Mapped[int] = mapped_column(primary_key=True)
    loai: Mapped[str] = mapped_column(String(30))
    dot_id: Mapped[Optional[int]] = mapped_column(ForeignKey("dot.id"), nullable=True)
    trang_thai: Mapped[str] = mapped_column(String(20), default="cho")  # cho|dang_chay|xong|loi|da_huy
    tien_do: Mapped[float] = mapped_column(Float, default=0)
    thong_bao: Mapped[str] = mapped_column(Text, default="")
    ket_qua: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    ngay_tao: Mapped[datetime] = mapped_column(DateTime, default=bay_gio)
    ngay_xong: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class LanXuat(Base):
    __tablename__ = "lan_xuat"
    id: Mapped[int] = mapped_column(primary_key=True)
    dot_id: Mapped[int] = mapped_column(ForeignKey("dot.id"), index=True)
    viec_id: Mapped[Optional[int]] = mapped_column(ForeignKey("viec_nen.id"), nullable=True)
    thu_muc: Mapped[str] = mapped_column(Text)
    so_tep: Mapped[int] = mapped_column(Integer, default=0)
    trang_thai: Mapped[str] = mapped_column(String(20), default="dang_chay")
    ngay_tao: Mapped[datetime] = mapped_column(DateTime, default=bay_gio)


class NhatKy(Base):
    __tablename__ = "nhat_ky"
    id: Mapped[int] = mapped_column(primary_key=True)
    thoi_diem: Mapped[datetime] = mapped_column(DateTime, default=bay_gio)
    thao_tac: Mapped[str] = mapped_column(Text)
    doi_tuong: Mapped[str] = mapped_column(Text, default="")
    chi_tiet: Mapped[str] = mapped_column(Text, default="")


def tao_engine(duong_dan_db):
    engine = create_engine(f"sqlite:///{duong_dan_db}", connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _pragma(conn, _):
        cur = conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    return engine


def nang_cap(engine) -> int:
    """Nâng cấp CSDL theo PRAGMA user_version. Mỗi bước nâng cấp là một hàm đánh số."""
    with engine.begin() as conn:
        hien_tai = conn.execute(text("PRAGMA user_version")).scalar() or 0
    if hien_tai < 1:
        Base.metadata.create_all(engine)
    # if hien_tai < 2: ... (các bước sau thêm vào đây, sao lưu trước khi chạy)
    with engine.begin() as conn:
        conn.execute(text(f"PRAGMA user_version = {PHIEN_BAN_CSDL}"))
    return hien_tai


def tao_session_factory(engine):
    return sessionmaker(engine, expire_on_commit=False)
