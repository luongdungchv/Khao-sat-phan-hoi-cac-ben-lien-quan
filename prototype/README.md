# Khảo sát phản hồi – prototype ứng dụng web cục bộ

Tổng hợp phiếu khảo sát (Excel) → điểm từng cá nhân, đơn vị, toàn trường → báo cáo PDF từng người.
Chạy hoàn toàn trên máy này (địa chỉ `127.0.0.1`), không cần Internet, không cần đăng nhập.

## Chạy phần mềm

1. Lần đầu trên máy mới (cần Internet một lần):
   `powershell -ExecutionPolicy Bypass -File scripts\chuan_bi_python.ps1`
2. Nhấp đúp **`khoi_dong.bat`** → trình duyệt tự mở trang phần mềm.
   Nhấp đúp `tao_loi_tat.bat` nếu muốn có lối tắt trên Desktop.
3. Tắt: nút “Tắt phần mềm” trong trang Cài đặt, hoặc đóng cửa sổ dòng lệnh thu nhỏ.

Cách khác: `python\python.exe -m ung_dung [--cong 8765] [--khong-mo-trinh-duyet]`.

Dữ liệu (CSDL SQLite, tệp gốc, tệp đính kèm, kết quả xuất, bản sao lưu) nằm trong `du_lieu\`.
Đặt biến môi trường `KHAOSAT_DU_LIEU` để dùng thư mục khác. Mỗi lần khởi động, CSDL được sao lưu
vào `du_lieu\sao_luu\` (giữ 30 bản gần nhất).

## Quy trình sử dụng

1. **Mẫu phiếu**: dùng mẫu có sẵn (GV THPT Chuyên, GVCN THPT Chuyên, Giảng viên ĐH) hoặc soạn mới /
   nhập từ Excel định nghĩa. Tải **mẫu Excel nhập liệu** của mẫu phiếu để phát cho nơi thu phiếu.
2. **Đợt khảo sát**: tạo đợt (năm học, học kỳ, mẫu phiếu) → tab Dữ liệu: tải tệp Excel lên, xem bảng
   đối chiếu cột, ghép tay cột thiếu nếu cần, xác nhận.
3. Tab **Cách tính**: kiểm tra tham số, bấm Tính điểm. Tab **Kết quả** / **Ý kiến**: xem, ẩn ý kiến
   không phù hợp, tải Excel tổng hợp.
4. Tab **Báo cáo**: xem trước PDF một người, chọn tệp đính kèm, xuất PDF hàng loạt (có thể hủy giữa chừng),
   tải ZIP. Khi chưa duyệt đợt, PDF có dấu chìm “BẢN NHÁP”.

Quy tắc khớp cột Excel: `docs/dac_ta/MAU_EXCEL.md`.

## Phát triển

Xem `AGENTS.md`. Kiểm tra trước khi bàn giao: `python\python.exe scripts\kiem_tra.py`.
