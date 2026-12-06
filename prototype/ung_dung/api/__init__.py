"""Router FastAPI. Chỉ phục vụ 127.0.0.1; không gọi ra mạng."""

from __future__ import annotations

from typing import Iterator
from urllib.parse import quote

from fastapi import Request, Response
from sqlalchemy.orm import Session

from ..cau_hinh import ThuMuc


def lay_db(request: Request) -> Iterator[Session]:
    db = request.app.state.tao_session()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def lay_tm(request: Request) -> ThuMuc:
    return request.app.state.tm


def tra_tep(du_lieu: bytes, ten: str, kieu: str, tai_ve: bool = True) -> Response:
    cach = "attachment" if tai_ve else "inline"
    return Response(du_lieu, media_type=kieu, headers={"Content-Disposition": f"{cach}; filename*=UTF-8''{quote(ten)}"})


XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
