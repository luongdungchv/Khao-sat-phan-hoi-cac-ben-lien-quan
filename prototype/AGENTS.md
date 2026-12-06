# Hướng dẫn cho AI Agent phát triển prototype

Phần mềm tổng hợp phiếu khảo sát phản hồi (xlsx) thành báo cáo PDF từng cá nhân. Ứng dụng web
**chạy cục bộ trên một máy**: FastAPI + SQLite, giao diện React, PDF bằng ReportLab, Python 3.12 di động.
Bối cảnh nghiệp vụ: `../PHAN_TICH_NGHIEP_VU.md`, `../DE_XUAT_PHAN_MEM.md`.

## Ràng buộc cứng (không thay đổi khi chưa được người dùng đồng ý)

1. Máy chủ chỉ nghe `127.0.0.1`. Không gọi mạng lúc chạy (không CDN, không font/analytics từ Internet).
   `tests/conftest.py` chặn mọi kết nối không cục bộ.
2. Không Docker, không đóng gói exe, không WebView/Qt, không đăng nhập.
3. **Không tự ghép cột ngầm.** Mọi việc đọc cột đi qua `ung_dung/core/khop_cot.py::doi_chieu`.
   Gợi ý chỉ là gợi ý; xem `docs/dac_ta/MAU_EXCEL.md`.
4. Phiên bản mẫu phiếu đã khóa (đã dùng để nhập dữ liệu) không bao giờ sửa tại chỗ: lưu sẽ tạo phiên bản mới.
5. Chỉ phát triển bằng **dữ liệu giả** (`tests/fixtures/sinh_du_lieu.py`). Không đọc, không commit,
   không sửa các tệp `data_*.xlsx` thật ở thư mục gốc repo.
6. Kết quả tính điểm phải khớp chương trình cũ: `tests/test_tinh_diem_cu.py` không được sửa kỳ vọng.

## Cấu trúc

```
ung_dung/
  core/        logic thuần (không biết CSDL/HTTP): mau_phieu, khop_cot, du_lieu, tinh_diem,
               mau_excel, xuat_excel, dinh_dang, pdf/ (trang, ghep, phong_chu, fonts/)
  kho/         mô hình SQLAlchemy + nâng cấp CSDL (PRAGMA user_version)
  dich_vu/     nghiệp vụ dùng CSDL: mau_phieu, dot, bao_cao, viec_nen
  api/         router FastAPI, tiền tố /api
  app.py       tạo app, xử lý lỗi, phục vụ static (SPA)
  __main__.py  python -m ung_dung
  mau_phieu_mac_dinh/  mẫu phiếu nạp sẵn khi CSDL trống
  static/      bản build giao diện (sinh từ frontend/, CÓ commit)
frontend/      React 18 + TS strict + Vite + antd 5 + TanStack Query + ECharts
tests/         pytest; fixtures sinh dữ liệu giả
scripts/       chuan_bi_python.ps1, kiem_tra.py
```

Quy ước: tên định danh tiếng Việt không dấu (`dot`, `mau_phieu`, `tinh_diem`); thông báo cho người dùng
tiếng Việt có dấu. Lỗi nghiệp vụ ném `LoiNghiepVu(thong_bao, chi_tiet, ma)` → JSON `{thong_bao, chi_tiet}`.

## Lệnh

```powershell
# một lần: Python di động + thư viện dev
powershell -ExecutionPolicy Bypass -File scripts\chuan_bi_python.ps1 -Dev
cd frontend; npm install; cd ..

.\python\python.exe -m pytest -q
.\python\python.exe -m ruff check; .\python\python.exe -m ruff format
cd frontend; npm run dev      # giao diện dev, proxy /api → 127.0.0.1:8765
.\python\python.exe -m ung_dung --cong 8765 --khong-mo-trinh-duyet
```

## Định nghĩa "xong"

Chạy `.\python\python.exe scripts\kiem_tra.py` và mọi bước ĐẠT (ruff, pytest, typecheck, build,
chạy thử máy chủ, không URL ngoài). Sau khi đổi giao diện phải build lại để `ung_dung/static` cập nhật.
Ghi thay đổi đáng kể vào `docs/NHAT_KY_TRIEN_KHAI.md`.
