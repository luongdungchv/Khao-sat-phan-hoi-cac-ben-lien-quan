# Đặc tả: mẫu Excel nhập liệu và quy tắc khớp cột

Mã nguồn: `ung_dung/core/mau_excel.py` (tạo/đọc mẫu), `ung_dung/core/khop_cot.py` (đối chiếu cột).
Mọi đường nhập dữ liệu (giao diện, API, kiểm thử) đều đi qua `khop_cot.doi_chieu`. Không được thêm
một đường đọc cột thứ hai.

## 1. Danh sách cột của một phiên bản mẫu phiếu

`cot_cau_hinh(mp)` trả về các cột theo thứ tự cố định (cũng là thứ tự cột trong mẫu Excel):

| Thứ tự | Loại | Khóa | Bắt buộc |
|---|---|---|---|
| 1 | Cá nhân được đánh giá | `cot:<tên cột>` | Có |
| 2 | Đơn vị (nếu cấu hình có) | `cot:<tên cột>` | Có |
| 3 | Cột định danh phiếu (nếu có) | `cot:<tên cột>` | Theo cấu hình |
| 4 | Cột kèm ý kiến (nếu có) | `cot:<tên cột>` | Không |
| 5 | Tiêu chí TC1…TCn | `TC<stt>` | Có |
| 6 | Cột ý kiến tự do | `cot:<tên cột>` | Không |

Một cột có thể mang nhiều loại (ví dụ cùng là cá nhân và định danh): khi đó nó chỉ xuất hiện một lần.

**Mã cấu trúc** = 16 ký tự hex đầu của sha256 của JSON `[(tên, bắt_buộc), …]` theo thứ tự trên.
Hai phiên bản có cùng mã cấu trúc thì dùng chung được tệp Excel.

## 2. Tệp mẫu Excel do phần mềm tạo

| Sheet | Nội dung |
|---|---|
| `<sheet_du_lieu>` (mặc định `TongHop`) | Dòng 1 là tiêu đề cột, đúng tên trong cấu hình; ghi chú (comment) ở ô tiêu đề mô tả cột; ô điểm có danh sách thả xuống theo thang điểm; sheet được khóa trừ vùng nhập liệu. |
| `HuongDan` | Giải thích từng cột, thang điểm, nhóm vấn đề, một dòng điền mẫu. |
| `DanhMuc` (ẩn) | Danh sách đơn vị / cá nhân cho ô thả xuống, khi có danh mục. |
| `_CauHinh` (ẩn, khóa) | Cặp khóa–giá trị: `phan_mem = KhaoSat-PhanHoi`, `ma_mau_phieu`, `phien_ban`, `ma_cau_truc`, `sheet_du_lieu`, `ngay_tao`. |

## 3. Nhận diện phiên bản khi tải tệp lên

| Tình huống | Kết quả |
|---|---|
| Không có `_CauHinh` | Không chặn; đối chiếu từng cột (mục 4). |
| `ma_mau_phieu` khác mẫu phiếu của đợt | **Chặn.** |
| Đúng phiên bản của đợt | Thông báo thành công, đối chiếu cột. |
| Khác phiên bản nhưng cùng `ma_cau_truc` | Không chặn, thông báo. |
| Khác phiên bản và khác cấu trúc | **Chặn**, liệt kê cột thêm/bớt giữa hai phiên bản. |

## 4. Quy tắc khớp cột

| Trạng thái | Biểu tượng | Điều kiện | Dùng được |
|---|---|---|---|
| `khop` | ✅ | Tên cột trong tệp giống hệt cấu hình | Có |
| `khop_chuan_hoa` | ⚠️ | Chỉ khác khoảng trắng thừa, hoa/thường, dấu `:` cuối, dạng Unicode (NFC/NFD). **Không** bỏ dấu tiếng Việt. | Có, kèm cảnh báo |
| `ghep_tay` | 🔗 | Người dùng chọn cột trong bộ ghép cột | Có |
| `thieu` | ❌ | Không tìm thấy | Không |
| `trung` | 🔁 | Nhiều cột của tệp cùng khớp, hoặc một cột tệp được ghép cho nhiều cột | Không |
| cột thừa | ➕ | Cột của tệp không dùng cho cột nào | Bỏ qua, chỉ liệt kê |

* Thiếu hoặc trùng **bất kỳ cột bắt buộc nào** thì không được xác nhận nhập.
* Với cột thiếu, phần mềm đưa **gợi ý** (RapidFuzz theo tên cột / nội dung tiêu chí; dạng cũ `TC1`, `1`).
  Gợi ý không bao giờ được tự áp dụng: người dùng phải chọn, và lựa chọn được lưu thành bộ ghép cột.
* Bộ ghép cột có thể được lưu theo phiên bản mẫu phiếu để dùng lại cho các tệp cùng nguồn (ví dụ Google Forms).

## 5. Kiểm tra giá trị (sau khi khớp cột)

`du_lieu.chuan_hoa_phieu` ghi mỗi vấn đề với: Mức độ, Tệp, Dòng Excel, Cột, Nội dung. Điểm ngoài thang,
tên trống, phiếu trùng giữa các tệp… được liệt kê; tệp lỗi (`tep-loi.xlsx`) tô màu các ô có vấn đề.
