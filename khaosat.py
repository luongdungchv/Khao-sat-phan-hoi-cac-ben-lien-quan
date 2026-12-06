"""Bộ công cụ tổng hợp phiếu lấy ý kiến phản hồi.

Các lệnh (chạy `python khaosat.py <lệnh> -h` để xem chi tiết):
  danh-sach          Liệt kê các mẫu phiếu đã khai báo
  tao-mau            Tạo mẫu phiếu mới (trắng hoặc sao chép từ mẫu khác)
  kiem-tra-mau       Kiểm tra file định nghĩa mẫu phiếu
  xem-mau            Xuất mẫu phiếu ra PDF để xem/in
  tao-file-du-lieu   Tạo file Excel nhập liệu đúng cột cho một mẫu phiếu
  chay               Chạy một đợt tổng hợp (Excel + PDF từng người)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass

from khaosat import THU_MUC_KET_QUA  # noqa: E402
from khaosat.chay import (LoiChay, chay_dot, doc_cau_hinh_dot, duong_dan_goc,  # noqa: E402
                          tao_file_du_lieu_mau, xuat_mau_phieu_pdf)
from khaosat.du_lieu import LoiDuLieu  # noqa: E402
from khaosat.mau_phieu import LoiMauPhieu, danh_sach_mau, doc_mau_phieu, mo_ta_cach_tinh, tao_mau_moi  # noqa: E402


def _cap_gia_tri(ds: list[str], ten: str) -> dict:
    kq = {}
    for x in ds or []:
        if "=" not in x:
            raise SystemExit(f"Tham số {ten} phải có dạng 'Tên=Giá trị' (đang là '{x}').")
        k, v = x.split("=", 1)
        kq[k.strip()] = v.strip()
    return kq


def lenh_danh_sach(_):
    ds = danh_sach_mau()
    if not ds:
        print("Chưa có mẫu phiếu nào. Tạo mới: python khaosat.py tao-mau <MA_PHIEU>")
        return
    for p in ds:
        try:
            mp = doc_mau_phieu(str(p))
            print(f"  ✔ {p.stem:<22} {len(mp.tieu_chi):>3} tiêu chí, {len(mp.nhom)} nhóm – {mp.thong_tin['ten_phieu']}")
        except LoiMauPhieu as e:
            print(f"  ✘ {p.stem:<22} có {len(e.loi)} lỗi (chạy: kiem-tra-mau {p.stem})")


def lenh_tao_mau(a):
    p = tao_mau_moi(a.ma, a.tu)
    print(f"Đã tạo: {p}\nMở file bằng Excel để khai báo, sau đó chạy: python khaosat.py kiem-tra-mau {a.ma}")


def lenh_kiem_tra_mau(a):
    mp = doc_mau_phieu(a.ma)
    print(f"Mẫu phiếu '{mp.ma}' hợp lệ: {len(mp.tieu_chi)} tiêu chí, {len(mp.nhom)} nhóm, thang {len(mp.thang)} mức.")
    for n in mp.nhom:
        cac_tc = ", ".join(f"{t.ma}" + (f"×{t.trong_so:g}" if t.trong_so != 1 else "") for t in n.tieu_chi)
        co = [] if n.tinh_tbc else ["không tính TBC"]
        co += [] if n.hien else ["ẩn trong báo cáo"]
        print(f"  {n.ma} (trọng số {n.trong_so:g}{'; ' + ', '.join(co) if co else ''}): {n.ten}\n      {cac_tc}")
    print("Cách tính:")
    for k, v in mo_ta_cach_tinh(mp.cach_tinh):
        print(f"  {k}: {v}")
    for cb in mp.canh_bao:
        print(f"Cảnh báo: {cb}")


def lenh_xem_mau(a):
    mp = doc_mau_phieu(a.ma)
    dich = Path(a.ra) if a.ra else THU_MUC_KET_QUA / "mau_phieu" / f"{mp.ma}.pdf"
    xuat_mau_phieu_pdf(mp, dich.resolve())
    print(f"Đã xuất mẫu phiếu: {dich.resolve()}")


def lenh_tao_file_du_lieu(a):
    mp = doc_mau_phieu(a.ma)
    dich = Path(a.ra) if a.ra else THU_MUC_KET_QUA / "file_nhap_lieu" / f"DuLieu_{mp.ma}.xlsx"
    print(f"Đã tạo file nhập liệu: {tao_file_du_lieu_mau(mp, dich.resolve())}")


def lenh_chay(a):
    cfg = doc_cau_hinh_dot(duong_dan_goc(a.cau_hinh)) if a.cau_hinh else {}
    for k_cli, k_cfg in [("mau", "mau_phieu"), ("du_lieu", "file_du_lieu"), ("sheet", "sheet"),
                         ("nam_hoc", "nam_hoc"), ("hoc_ky", "hoc_ky"), ("ra", "thu_muc_ket_qua")]:
        if getattr(a, k_cli):
            cfg[k_cfg] = getattr(a, k_cli)
    if a.loc:
        loc = dict(cfg.get("loc") or {})
        for k, v in _cap_gia_tri(a.loc, "--loc").items():
            loc[k] = [x.strip() for x in v.split("|")]
        cfg["loc"] = loc
    if a.dat:
        cfg["cach_tinh"] = {**(cfg.get("cach_tinh") or {}), **_cap_gia_tri(a.dat, "--dat")}
    kq = chay_dot(cfg, xuat_pdf=not a.khong_pdf, giu_html=a.giu_html, chi_ca_nhan=a.chi)
    print(f"\nHoàn tất. Kết quả trong: {kq['thu_muc']}")
    if a.khong_pdf:
        print("(Bỏ qua bước xuất PDF theo yêu cầu.)")
    else:
        print(f"Số file PDF: {kq['so_pdf']}")
    if kq["loi_pdf"]:
        print(f"Có {len(kq['loi_pdf'])} lỗi khi xuất PDF – xem nhat_ky.txt")
        return 1
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="khaosat", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="lenh", required=True, metavar="<lệnh>")

    p = sub.add_parser("danh-sach", help="Liệt kê mẫu phiếu")
    p.set_defaults(ham=lenh_danh_sach)

    p = sub.add_parser("tao-mau", help="Tạo mẫu phiếu mới")
    p.add_argument("ma", help="Mã phiếu mới (không dấu, không khoảng trắng)")
    p.add_argument("--tu", help="Sao chép từ mã phiếu có sẵn")
    p.set_defaults(ham=lenh_tao_mau)

    p = sub.add_parser("kiem-tra-mau", help="Kiểm tra định nghĩa mẫu phiếu")
    p.add_argument("ma", help="Mã phiếu hoặc đường dẫn file .xlsx")
    p.set_defaults(ham=lenh_kiem_tra_mau)

    p = sub.add_parser("xem-mau", help="Xuất mẫu phiếu ra PDF")
    p.add_argument("ma")
    p.add_argument("--ra", help="File PDF đích")
    p.set_defaults(ham=lenh_xem_mau)

    p = sub.add_parser("tao-file-du-lieu", help="Tạo file Excel nhập liệu cho mẫu phiếu")
    p.add_argument("ma")
    p.add_argument("--ra", help="File .xlsx đích")
    p.set_defaults(ham=lenh_tao_file_du_lieu)

    p = sub.add_parser("chay", help="Chạy một đợt tổng hợp",
                       description="Ví dụ: python khaosat.py chay dot_tong_hop/2025-2026_GV_THPTChuyen.json\n"
                                   "        python khaosat.py chay --mau GV_THPTChuyen --du-lieu data.xlsx "
                                   "--nam-hoc 2025-2026 --dat \"Cách tính TBC=Theo vấn đề\"",
                       formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cau_hinh", nargs="?", help="File cấu hình đợt (.json), tùy chọn")
    p.add_argument("--mau", help="Mã mẫu phiếu")
    p.add_argument("--du-lieu", help="File Excel dữ liệu")
    p.add_argument("--sheet", help="Tên sheet dữ liệu")
    p.add_argument("--nam-hoc", help="Năm học, ví dụ 2025-2026")
    p.add_argument("--hoc-ky", help="Học kỳ (để trống nếu báo cáo cả năm)")
    p.add_argument("--ra", help="Thư mục kết quả")
    p.add_argument("--loc", action="append", metavar="CỘT=GT1|GT2", help="Chỉ lấy phiếu có cột bằng các giá trị")
    p.add_argument("--dat", action="append", metavar="THAM_SỐ=GIÁ_TRỊ",
                   help="Ghi đè tham số cách tính cho lần chạy này")
    p.add_argument("--chi", action="append", metavar="HỌ TÊN", help="Chỉ xuất PDF cho người này (lặp lại được)")
    p.add_argument("--khong-pdf", action="store_true", help="Chỉ tạo file Excel tổng hợp")
    p.add_argument("--giu-html", action="store_true", help="Giữ các file HTML trung gian (để kiểm tra)")
    p.set_defaults(ham=lenh_chay)

    a = ap.parse_args(argv)
    try:
        return a.ham(a) or 0
    except (LoiMauPhieu, LoiDuLieu, LoiChay, FileNotFoundError, FileExistsError, ValueError) as e:
        sys.stdout.flush()
        print(f"\nLỖI: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
