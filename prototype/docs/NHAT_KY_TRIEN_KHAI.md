# Nhật ký triển khai

## 2026-12-06 – Prototype đầu tiên

**Đã làm**

* Lõi tính toán chuyển từ `khaosat/` sang `ung_dung/core/`; 14 test hồi quy của chương trình cũ vẫn đạt.
* Khớp cột nghiêm ngặt (`khop_cot.py`), mẫu Excel nhập liệu có `_CauHinh` ẩn, nhận diện phiên bản,
  bộ ghép cột lưu lại được. Bỏ việc tự nhận cột dạng `TC1`/`1` (nay chỉ là gợi ý).
* CSDL SQLite (WAL): mẫu phiếu có phiên bản, đợt, tệp dữ liệu, kết quả, ý kiến (ẩn/hiện), tệp đính kèm,
  việc nền, lần xuất, nhật ký thao tác. Sao lưu tự động khi khởi động.
* PDF bằng ReportLab với font Noto đóng gói (OFL): bảng điểm, biểu đồ, ý kiến, mẫu phiếu; ghép tệp
  đính kèm (PDF/ảnh) theo vị trí và phạm vi; dấu chìm “BẢN NHÁP”; đánh số trang.
* Xuất hàng loạt chạy nền, có tiến độ và hủy; ghi tệp tạm rồi đổi tên; ZIP.
* Giao diện React: Tổng quan, Đợt (wizard nhập 6 bước, cách tính, kết quả, ý kiến, báo cáo),
  Mẫu phiếu (soạn, phiên bản, xem trước PDF, tải mẫu Excel), Thư viện đính kèm, Cài đặt/nhật ký.
* `scripts/kiem_tra.py`: ruff, pytest (38 test), typecheck, build, chạy thử máy chủ, kiểm tra URL ngoài.

**Chưa làm / còn hạn chế**

* Danh mục đơn vị/cá nhân (T1.1), heatmap ở tổng quan, khôi phục từ bản sao lưu qua giao diện.
* Kiểm tra giá trị chỉ hiện đầy đủ sau khi xác nhận nhập; tệp lỗi chỉ có cho tệp đã nhập.
* Chưa sinh client từ OpenAPI; sắp xếp tiêu chí dùng nút lên/xuống (chưa kéo thả); chưa có vitest, mypy.
* Wizard nhập dữ liệu mới được kiểm qua test API, chưa bấm thử đầy đủ trên trình duyệt.

**Câu hỏi nghiệp vụ còn mở**

* Chi tiết mẫu phiếu Giảng viên ĐH; có tính “Cơ sở vật chất” vào TBC không; danh sách 13 mẫu phiếu.
