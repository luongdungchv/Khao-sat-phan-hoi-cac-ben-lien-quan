"""Việc nền: một luồng thợ (ThreadPoolExecutor) + bảng viec_nen để giao diện hỏi tiến độ."""

from __future__ import annotations

import threading
import traceback
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, Optional

from sqlalchemy.orm import Session, sessionmaker

from ..kho import ViecNen, bay_gio

_tho = ThreadPoolExecutor(max_workers=1, thread_name_prefix="viec_nen")
_co_huy: dict[int, threading.Event] = {}


class DaHuy(Exception):
    pass


class TienDo:
    """Được truyền vào hàm việc nền để báo tiến độ và kiểm tra yêu cầu hủy."""

    def __init__(self, tao_session: sessionmaker, viec_id: int, co_huy: threading.Event):
        self._tao, self.viec_id, self._co_huy = tao_session, viec_id, co_huy

    def bao(self, tien_do: float, thong_bao: str = "") -> None:
        if self._co_huy.is_set():
            raise DaHuy()
        with self._tao() as db:
            v = db.get(ViecNen, self.viec_id)
            v.tien_do, v.thong_bao = round(tien_do, 3), thong_bao
            db.commit()

    @property
    def bi_huy(self) -> bool:
        return self._co_huy.is_set()


def tao_viec(
    tao_session: sessionmaker, loai: str, dot_id: Optional[int], ham: Callable[[Session, TienDo], dict]
) -> int:
    with tao_session() as db:
        v = ViecNen(loai=loai, dot_id=dot_id)
        db.add(v)
        db.commit()
        viec_id = v.id
    co = threading.Event()
    _co_huy[viec_id] = co

    def chay():
        with tao_session() as db:
            v = db.get(ViecNen, viec_id)
            v.trang_thai = "dang_chay"
            db.commit()
        trang_thai, thong_bao, ket_qua = "xong", "Hoàn tất", {}
        try:
            with tao_session() as db:
                ket_qua = ham(db, TienDo(tao_session, viec_id, co)) or {}
                db.commit()
        except DaHuy:
            trang_thai, thong_bao = "da_huy", "Đã hủy theo yêu cầu"
        except Exception as e:  # noqa: BLE001 — mọi lỗi đều phải hiện cho người dùng
            trang_thai, thong_bao = "loi", f"{e}"
            traceback.print_exc()
        with tao_session() as db:
            v = db.get(ViecNen, viec_id)
            v.trang_thai, v.thong_bao, v.ngay_xong = trang_thai, thong_bao, bay_gio()
            v.ket_qua = ket_qua if isinstance(ket_qua, dict) else {}
            if trang_thai == "xong":
                v.tien_do = 1
            db.commit()
        _co_huy.pop(viec_id, None)

    _tho.submit(chay)
    return viec_id


def huy_viec(viec_id: int) -> bool:
    co = _co_huy.get(viec_id)
    if co:
        co.set()
        return True
    return False


def thong_tin_viec(v: ViecNen) -> dict:
    return {
        "id": v.id,
        "loai": v.loai,
        "dot_id": v.dot_id,
        "trang_thai": v.trang_thai,
        "tien_do": v.tien_do,
        "thong_bao": v.thong_bao,
        "ket_qua": v.ket_qua,
        "ngay_tao": v.ngay_tao.isoformat(),
        "ngay_xong": v.ngay_xong.isoformat() if v.ngay_xong else None,
    }
