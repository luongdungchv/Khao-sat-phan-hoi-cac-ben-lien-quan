import socket
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parent.parent
if str(GOC) not in sys.path:
    sys.path.insert(0, str(GOC))

_connect_goc = socket.socket.connect


def _chi_noi_bo(self, dia_chi):
    """Quy ước 'không gọi mạng khi chạy': mọi kết nối ra ngoài 127.0.0.1 làm test thất bại."""
    host = dia_chi[0] if isinstance(dia_chi, tuple) else dia_chi
    if host not in ("127.0.0.1", "localhost", "::1", "testserver"):
        raise AssertionError(f"Phát hiện kết nối mạng ra ngoài: {dia_chi}")
    return _connect_goc(self, dia_chi)


@pytest.fixture(autouse=True)
def chan_mang(monkeypatch):
    monkeypatch.setattr(socket.socket, "connect", _chi_noi_bo)
