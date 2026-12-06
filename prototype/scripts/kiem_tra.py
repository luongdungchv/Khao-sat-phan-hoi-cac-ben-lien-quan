"""Kiểm tra toàn bộ prototype trước khi bàn giao (Agent PHẢI chạy trước khi báo "xong").

    python\\python.exe scripts\\kiem_tra.py [--bo-qua-frontend]

Các bước: ruff → pytest → (npm typecheck + build nếu có Node) → chạy thử máy chủ thật trên cổng
ngẫu nhiên với thư mục dữ liệu tạm → kiểm tra index.html không gọi URL bên ngoài.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
PY = sys.executable


def _buoc(ten: str, lenh: list[str], cwd: Path = GOC) -> bool:
    print(f"\n=== {ten} ===", flush=True)
    r = subprocess.run(lenh, cwd=cwd, shell=os.name == "nt" and lenh[0] == "npm")
    ok = r.returncode == 0
    print(f"--> {'ĐẠT' if ok else 'LỖI'}: {ten}", flush=True)
    return ok


def _chay_thu_may_chu() -> bool:
    print("\n=== Chạy thử máy chủ ===", flush=True)
    tam = Path(tempfile.mkdtemp(prefix="khaosat_kt_"))
    env = dict(os.environ, KHAOSAT_DU_LIEU=str(tam))
    # Cổng 0 không truyền được qua --cong (sẽ được hiểu là "ưu tiên 0" → cổng ngẫu nhiên); đọc lại cong.txt.
    p = subprocess.Popen([PY, "-m", "ung_dung", "--cong", "0", "--khong-mo-trinh-duyet"], cwd=GOC, env=env)
    try:
        cong = None
        for _ in range(100):
            time.sleep(0.2)
            f = tam / "cong.txt"
            if f.exists() and f.read_text().strip():
                cong = int(f.read_text())
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{cong}/api/suc-khoe", timeout=1) as r:
                        if json.loads(r.read()).get("ok"):
                            break
                except OSError:
                    continue
        else:
            print("Máy chủ không phản hồi /api/suc-khoe.")
            return False
        with urllib.request.urlopen(f"http://127.0.0.1:{cong}/", timeout=5) as r:
            html = r.read().decode("utf-8")
        if '<div id="root">' not in html:
            print("GET / không trả về index.html của giao diện.")
            return False
        with urllib.request.urlopen(f"http://127.0.0.1:{cong}/api/mau-phieu", timeout=5) as r:
            so_mau = len(json.loads(r.read()))
        print(f"Máy chủ chạy tại cổng {cong}; có {so_mau} mẫu phiếu mặc định.")
        print("--> ĐẠT: Chạy thử máy chủ")
        return so_mau > 0
    finally:
        p.terminate()
        try:
            p.wait(10)
        except subprocess.TimeoutExpired:
            p.kill()
        shutil.rmtree(tam, ignore_errors=True)


def _khong_url_ngoai() -> bool:
    print("\n=== Giao diện không tải tài nguyên bên ngoài ===", flush=True)
    static = GOC / "ung_dung" / "static"
    index = static / "index.html"
    if not index.exists():
        print("Chưa build giao diện (ung_dung/static/index.html).")
        return False
    vi_pham = re.findall(r'(?:src|href)="(https?://[^"]+)"', index.read_text(encoding="utf-8"))
    for css in static.glob("assets/*.css"):
        vi_pham += re.findall(r"url\((?:['\"])?(https?://[^)'\"]+)", css.read_text(encoding="utf-8"))
    for u in vi_pham:
        print("  URL ngoài:", u)
    print(f"--> {'LỖI' if vi_pham else 'ĐẠT'}: không có URL ngoài")
    return not vi_pham


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bo-qua-frontend", action="store_true", help="không chạy npm (máy không có Node)")
    a = ap.parse_args()
    kq: dict[str, bool] = {}
    kq["ruff"] = _buoc("ruff", [PY, "-m", "ruff", "check"])
    kq["pytest"] = _buoc("pytest", [PY, "-m", "pytest", "-q"])
    if not a.bo_qua_frontend and shutil.which("npm") and (GOC / "frontend" / "node_modules").exists():
        kq["typecheck"] = _buoc("npm typecheck", ["npm", "run", "typecheck"], GOC / "frontend")
        kq["build"] = _buoc("npm build", ["npm", "run", "build"], GOC / "frontend")
    else:
        print("\n(Bỏ qua frontend: không có npm/node_modules hoặc có --bo-qua-frontend)")
    kq["may_chu"] = _chay_thu_may_chu()
    kq["url_ngoai"] = _khong_url_ngoai()
    print("\n=== TỔNG KẾT ===")
    for k, v in kq.items():
        print(f"  {'✔' if v else '✘'} {k}")
    return 0 if all(kq.values()) else 1


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
