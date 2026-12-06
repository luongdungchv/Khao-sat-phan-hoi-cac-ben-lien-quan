"""Khởi động: nếu đã chạy thì chỉ mở trình duyệt; nếu chưa thì sao lưu CSDL, chạy uvicorn ở 127.0.0.1.

python -m ung_dung [--cong 8765] [--khong-mo-trinh-duyet]
"""

from __future__ import annotations

import argparse
import json
import socket
import sys
import threading
import urllib.request
import webbrowser

from .cau_hinh import CONG_MAC_DINH, thu_muc_mac_dinh


def _dang_chay(cong: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{cong}/api/suc-khoe", timeout=1) as r:
            return json.loads(r.read()).get("ung_dung") == "khaosat"
    except Exception:
        return False


def _cong_trong(uu_tien: int) -> int:
    for cong in (uu_tien, 0):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", cong))
                return s.getsockname()[1]
            except OSError:
                continue
    raise RuntimeError("Không tìm được cổng trống.")


def main(argv=None) -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except AttributeError:
            pass
    ap = argparse.ArgumentParser(prog="ung_dung")
    ap.add_argument("--cong", type=int, default=CONG_MAC_DINH)
    ap.add_argument("--khong-mo-trinh-duyet", action="store_true")
    a = ap.parse_args(argv)

    tm = thu_muc_mac_dinh()
    tep_cong = tm.goc / "cong.txt"
    if tep_cong.exists():
        cu = int(tep_cong.read_text() or 0)
        if cu and _dang_chay(cu):
            print(f"Phần mềm đang chạy tại http://127.0.0.1:{cu} – mở trình duyệt.")
            if not a.khong_mo_trinh_duyet:
                webbrowser.open(f"http://127.0.0.1:{cu}")
            return 0

    import uvicorn

    from .app import tao_app

    app = tao_app(tm, sao_luu=True)
    cong = _cong_trong(a.cong)
    tep_cong.write_text(str(cong))
    url = f"http://127.0.0.1:{cong}"
    print(f"Khảo sát phản hồi – đang chạy tại {url}\nThư mục dữ liệu: {tm.goc}\nĐóng cửa sổ này để tắt phần mềm.")
    if not a.khong_mo_trinh_duyet:
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    try:
        uvicorn.run(app, host="127.0.0.1", port=cong, log_level="warning")
    finally:
        tep_cong.unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
