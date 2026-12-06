# Hướng dẫn sử dụng phần mềm Khảo sát phản hồi

Phần mềm đọc các tệp Excel kết quả khảo sát và tạo ra:

- **Bảng điểm** theo từng dòng (một người × một môn/lớp/học phần), cá nhân, đơn vị và toàn trường; xem ngay trên màn hình và tải về dạng Excel tổng hợp.
- **Mỗi giáo viên/giảng viên một tệp PDF** gồm bảng điểm, biểu đồ so sánh, ý kiến góp ý và mẫu phiếu, có thể kèm tệp đính kèm. Các tệp được xếp vào thư mục theo Bộ môn/Khoa và tải về một lần dạng ZIP.

Phần mềm chạy **hoàn toàn trên máy này**, mở bằng trình duyệt (Edge, Chrome…). Không cần Internet, không cần đăng nhập, dữ liệu không gửi đi đâu.

---

## 1. Cài đặt và khởi động

**Lần đầu trên máy mới** (cần Internet một lần): mở PowerShell trong thư mục `prototype` và chạy

```
powershell -ExecutionPolicy Bypass -File scripts\chuan_bi_python.ps1
```

Lệnh này tải Python di động vào `prototype\python\`. Không cần cài Python hay Node.js vào máy.

**Hằng ngày:**

| Việc | Cách làm |
|---|---|
| Mở phần mềm | Nhấp đúp `prototype\khoi_dong.bat`. Trình duyệt tự mở trang phần mềm. Nếu phần mềm đang chạy, chỉ mở thêm tab trình duyệt. |
| Tạo lối tắt trên Desktop | Nhấp đúp `prototype\tao_loi_tat.bat` (làm một lần) |
| Tắt phần mềm | Trang **Cài đặt** → **Tắt phần mềm**, hoặc đóng cửa sổ dòng lệnh đang thu nhỏ dưới thanh tác vụ |

Thanh bên trái có 5 mục: **Tổng quan**, **Đợt khảo sát**, **Mẫu phiếu**, **Tệp đính kèm**, **Cài đặt**.

## 2. Quy trình một đợt tổng hợp

```
Chuẩn bị mẫu phiếu ─► Tạo đợt ─► 1. Dữ liệu ─► 2. Cách tính ─► 3. Kết quả ─► 4. Ý kiến ─► 5. Báo cáo PDF ─► Duyệt số liệu
```

### Bước 0. Phát mẫu Excel nhập liệu cho nơi thu phiếu

Vào **Mẫu phiếu**, ở mẫu cần dùng bấm **Mẫu Excel nhập liệu**. Tệp tải về có:

- dòng tiêu đề đúng tên cột phần mềm cần, với chú thích ở từng ô tiêu đề;
- ô điểm có danh sách thả xuống theo thang điểm, nên không gõ sai được;
- sheet **HuongDan** giải thích từng cột.

Tệp còn mang dấu nhận diện ẩn, nhờ đó phần mềm biết tệp được tạo từ mẫu phiếu nào, phiên bản nào. **Không đổi tên, xóa hay chèn cột tiêu đề.**

Dữ liệu từ nguồn khác (Google Forms, tệp cũ) vẫn nhập được, nhưng phải ghép cột ở bước 1.

### Bước 1. Tạo đợt khảo sát

**Đợt khảo sát** → **Tạo đợt**, nhập:

- **Tên đợt**, ví dụ "Học sinh đánh giá GV bộ môn – HK I 2025-2026";
- **Mẫu phiếu** (luôn dùng phiên bản mới nhất);
- **Năm học**;
- **Học kỳ** (để trống nếu báo cáo cả năm).

Trang đợt có 5 thẻ, làm lần lượt từ trái sang phải.

### Bước 2. Thẻ "1. Dữ liệu": nhập tệp Excel

Kéo thả tệp Excel vào khung **Tải lên tệp dữ liệu**. Phần mềm đi qua 6 bước:

| Bước | Nội dung |
|---|---|
| **Chọn tệp** | Chọn tệp; có thể nhập nhiều tệp cho một đợt (ví dụ mỗi khối một tệp) |
| **Nhận diện** | Cho biết tệp có tạo từ mẫu Excel của phần mềm không, đúng mẫu phiếu và phiên bản không. Chọn **Sheet** nếu tệp có nhiều sheet. |
| **Đối chiếu cột** | Bảng so từng cột phần mềm cần với cột trong tệp (xem bảng biểu tượng dưới đây) |
| **Ghép cột** | Với cột ❌, chọn cột tương ứng trong tệp. Phần mềm có **gợi ý**, nhưng chỉ dùng khi bạn chọn. Nên đặt tên và lưu cách ghép thành **bộ ghép cột** để lần sau chọn ở mục **Dùng bộ ghép cột đã lưu**. |
| **Kiểm tra giá trị** | Liệt kê điểm sai thang, phiếu thiếu tên… kèm số **Dòng Excel** để sửa |
| **Xác nhận** | Nhập tệp vào đợt |

| Biểu tượng | Ý nghĩa | Nhập được? |
|---|---|---|
| ✅ Khớp chính xác | Tên cột giống hệt | Có |
| ⚠️ Khớp sau chuẩn hóa | Chỉ khác khoảng trắng thừa, chữ hoa/thường, dấu ":" ở cuối. **Khác dấu tiếng Việt thì không tính là khớp.** | Có, kèm cảnh báo |
| 🔗 Ghép thủ công | Bạn đã chọn cột | Có |
| ❌ Thiếu | Không tìm thấy cột | Không, nếu là cột bắt buộc |
| 🔁 Trùng | Nhiều cột cùng khớp, hoặc một cột được ghép hai lần | Không, nếu là cột bắt buộc |
| ➕ Cột thừa | Cột trong tệp mà phần mềm không dùng | Bỏ qua |

> Phần mềm **không bao giờ tự ghép cột** theo kiểu "TC1", "1" hay theo nội dung câu hỏi. Mọi cột không khớp tên phải được người dùng chọn. Như vậy điểm không bao giờ bị lấy nhầm cột.

Sau khi nhập, bảng **Các tệp đã nhập của đợt** cho biết số phiếu và số lỗi/cảnh báo của từng tệp. Ở đây có thể:

- **Xem kiểm tra**: xem lại danh sách lỗi;
- **Xuất tệp lỗi**: tải tệp Excel có tô màu các ô có vấn đề, gửi lại nơi thu phiếu sửa;
- **Xóa**: bỏ tệp khỏi đợt (ví dụ để nhập lại bản đã sửa).

### Bước 3. Thẻ "2. Cách tính"

Mặc định đợt dùng tham số cách tính của mẫu phiếu. Có thể đổi **chỉ cho đợt này** rồi bấm **Lưu**. Nếu muốn quay về như mẫu phiếu, bấm **Dùng toàn bộ theo mẫu phiếu**. Mục **Công thức áp dụng (bằng lời)** diễn giải công thức đang dùng. Ý nghĩa từng tham số xem ở mục 4.

### Bước 4. Thẻ "3. Kết quả"

Bấm **Tính điểm**. Màn hình hiện:

- **Số liệu tổng quát**: số phiếu trong tệp, số phiếu hợp lệ, số phiếu bị loại theo từng lý do, số ô điểm sai thang;
- **Bảng cá nhân, đơn vị, toàn trường**: dòng chưa đủ số phiếu tối thiểu được đánh dấu và không tính vào trung bình;
- **Bảng điểm chi tiết (dòng)** và **Biểu đồ**; bấm **Xem PDF** ở một người để xem ngay báo cáo của người đó.

Nếu sau đó nhập thêm tệp hoặc đổi cách tính, phần mềm nhắc **Tính lại điểm**. Bấm **Tải Excel tổng hợp** để lấy tệp Excel gồm các sheet điểm, ý kiến, **KiemTraDuLieu** (có cột *Tệp* cho biết lỗi ở tệp nào) và **ThongTinDot** (ghi lại cách tính đã dùng).

### Bước 5. Thẻ "4. Ý kiến"

Danh sách ý kiến góp ý. Tìm được theo tên, đơn vị hoặc nội dung. Bấm **Ẩn** với ý kiến không phù hợp: ý kiến bị ẩn **không được in vào PDF**, nhưng vẫn còn trong dữ liệu và bỏ ẩn được. Các ý kiến vô nghĩa ("không", "ok"…) đã được lọc sẵn theo cấu hình mẫu phiếu.

### Bước 6. Thẻ "5. Báo cáo PDF"

**Tùy chọn in:**

- **Dấu chìm "BẢN NHÁP"**: in lên PDF khi đợt chưa duyệt;
- **Đánh số trang**.

**Tệp đính kèm vào báo cáo:** bấm **Thêm**, chọn tệp từ thư viện, rồi chọn:

- vị trí: *Đầu tệp*, *Sau biểu đồ* hoặc *Cuối tệp*;
- phạm vi: *Mọi người*, *Theo đơn vị* (chọn đơn vị) hoặc *Người cụ thể* (chọn người).

Bấm **Lưu cấu hình đính kèm**. Tệp phải được tải lên trước ở mục **Tệp đính kèm** bên thanh trái (nhận PDF hoặc ảnh PNG/JPG).

**Xem trước PDF của một người:** chọn tên, xem đúng bản PDF sẽ được xuất.

**Xuất hàng loạt:** bấm xuất, theo dõi thanh tiến độ, có thể **Hủy** giữa chừng. Xong thì ở danh sách các lần xuất:

- **Tải ZIP**: một tệp chứa toàn bộ PDF, xếp theo `PDF\<Đơn vị>\<Họ_Tên>.pdf`, kèm Excel tổng hợp;
- **Mở thư mục**: mở thư mục kết quả trên máy.

### Bước 7. Duyệt số liệu

Khi số liệu đã đúng, bấm **Duyệt số liệu** ở đầu trang đợt. Đợt đã duyệt:

- không nhận thêm dữ liệu, không tính lại;
- in PDF **không có dấu chìm**. Hãy xuất lại PDF sau khi duyệt để có bản chính thức.

Muốn sửa lại thì bấm **Bỏ duyệt** và ghi lý do. Lý do được lưu vào nhật ký.

## 3. Mẫu phiếu: tạo và chỉnh sửa

Vào **Mẫu phiếu**:

| Việc cần làm | Cách làm |
|---|---|
| Tạo mẫu mới | **Tạo mẫu phiếu**: nhập mã (không dấu, không khoảng trắng) và tên phiếu. Có thể **sao chép từ mẫu có sẵn**. |
| Sửa mẫu | **Soạn**, sửa trong các thẻ, rồi bấm **Lưu** (hoặc **Lưu thành phiên bản mới** nếu phiên bản đã khóa) |
| Tải mẫu Excel nhập liệu | Nút **Mẫu Excel nhập liệu** |
| Soạn bằng Excel | **Xuất định nghĩa Excel**, sửa trong Excel, rồi **Nhập định nghĩa từ Excel** |

Các thẻ trong trang soạn mẫu:

| Thẻ | Nội dung |
|---|---|
| **Nhóm & tiêu chí** | *Nhóm vấn đề (VĐ)*: các nhóm theo thứ tự in, màu, **trọng số**, *Tính TBC*, *Hiện* trong báo cáo. *Tiêu chí*: mỗi dòng một tiêu chí với nội dung, nhóm, **trọng số**, **tên cột trong tệp Excel**. Thứ tự dòng chính là số thứ tự (STT), dùng nút lên/xuống để sắp xếp. |
| **Thông tin & cột dữ liệu** | Tên phiếu, tên các cột trong tệp dữ liệu (cá nhân, đơn vị, định danh dòng, ý kiến), nhãn và tiêu đề trên báo cáo, thứ tự trang trong PDF |
| **Thang điểm** | Các mức (giá trị trong tệp), nhãn và **giá trị quy đổi khi tính** (ví dụ 1→0, 5→100 nếu muốn thang 100) |
| **Cách tính điểm** | Tham số mặc định của mẫu phiếu (mục 4) và công thức bằng lời |
| **Cột của mẫu Excel** | Chính xác các cột tệp dữ liệu phải có (dấu * là bắt buộc), kèm số phiên bản, mã cấu trúc cột và ghi chú thay đổi |
| **Xem trước mẫu phiếu** | Mẫu phiếu in ra dạng PDF (là bản đã lưu, nên lưu trước khi xem) |

Tiêu đề trên báo cáo dùng được các biến: `{TEN}`, `{TEN_HOA}`, `{DON_VI}`, `{DON_VI_HOA}`, `{NAM_HOC}`, `{HOC_KY}`, `{KY_BAO_CAO}` (= "HỌC KÌ I, NĂM HỌC 2025-2026" hoặc "NĂM HỌC 2025-2026"), `{NGUOI_DANH_GIA}`, `{NGUOI_DANH_GIA_HOA}`, `{DOI_TUONG}`, `{DOI_TUONG_HOA}`.

### Phiên bản mẫu phiếu

Lịch sử mẫu phiếu được giữ tự động. Không cần tạo mẫu mới mỗi năm như trước.

- Mẫu phiếu **đang soạn** (chưa đợt nào dùng) được sửa trực tiếp.
- Khi một đợt đã nhập dữ liệu theo mẫu phiếu, phiên bản đó **bị khóa**. Lưu thay đổi sẽ tạo **phiên bản mới**. Các đợt cũ vẫn giữ phiên bản cũ, nên báo cáo năm trước luôn chạy lại đúng như phiếu năm đó.
- Muốn xem một phiên bản cũ, chọn nó ở ô chọn phiên bản đầu trang soạn mẫu. Phiên bản cũ chỉ đọc; nút **Mẫu Excel nhập liệu** khi đó tải đúng mẫu của phiên bản đang chọn.
- Nếu tải lên tệp Excel tạo từ **phiên bản khác** của đợt:
  - cột giống nhau thì vẫn nhập được;
  - cột khác nhau thì phần mềm chặn và liệt kê cột thêm/bớt. Khi đó hãy tải lại **Mẫu Excel nhập liệu** đúng phiên bản.

## 4. Cách tính điểm và các tham số

```
phiếu ──► dòng (một người × một môn/lớp/học phần) ──► cá nhân ──► đơn vị ──► toàn trường
```

| Mức | Công thức |
|---|---|
| Điểm tiêu chí của dòng | Trung bình điểm (đã quy đổi) của các phiếu hợp lệ. Ô trống hoặc sai thang thì bỏ qua. |
| TB VĐ của dòng | Σ(trọng số tiêu chí × điểm tiêu chí) / Σ trọng số tiêu chí, tính trong nhóm |
| TBC của dòng | *Theo tiêu chí*: như trên nhưng tính trên mọi nhóm có "Tính TBC" = Có. *Theo vấn đề*: Σ(trọng số VĐ × TB VĐ) / Σ trọng số VĐ |
| Điểm cá nhân, đơn vị, trường | Gộp các dòng theo tham số *Trọng số khi gộp các dòng* |

| Tham số | Lựa chọn | Khi nào dùng |
|---|---|---|
| Cách tính TBC | Theo tiêu chí / Theo vấn đề | *Theo vấn đề* khi muốn mỗi nhóm có sức nặng riêng, không phụ thuộc số câu trong nhóm |
| Trọng số khi gộp các dòng | Số phiếu / Đều nhau | *Số phiếu* (mặc định): lớp đông phiếu nặng hơn. *Đều nhau*: mỗi lớp/học phần như nhau |
| TB đơn vị và trường tính từ | Các dòng / Các cá nhân | *Các cá nhân*: mỗi giáo viên đóng góp như nhau vào điểm đơn vị và trường |
| Số phiếu tối thiểu của một dòng | số ≥ 1 | Dòng ít phiếu hơn vẫn được in (đánh dấu *) nhưng không tính vào trung bình |
| Loại phiếu chấm đồng loạt | Có / Không | Bỏ các phiếu chấm cùng một mức cho mọi tiêu chí |
| Tỷ lệ tiêu chí bỏ trống tối đa | 0–1 | Ví dụ 0.3: bỏ phiếu để trống quá 30% số tiêu chí |
| Số chữ số thập phân | 0–4 | Chỉ ảnh hưởng hiển thị. Làm tròn kiểu thông thường (4.25 → 4.3) |
| Hiện cột số phiếu trong bảng điểm | Có / Không | |

Tham số ở thẻ **Cách tính điểm** của mẫu phiếu là **mặc định của loại phiếu đó**. Tham số ở thẻ **2. Cách tính** của đợt chỉ áp dụng cho **đợt đó**.

## 5. Các mẫu phiếu có sẵn

Lần đầu khởi động, phần mềm nạp sẵn 3 mẫu:

| Mã | Phiếu | Ghi chú cần xác nhận |
|---|---|---|
| `GV_THPTChuyen` | Học sinh đánh giá giáo viên bộ môn (16 tiêu chí) | Nhóm VĐ theo mẫu phiếu: 1–2 / 3–10 / 11–13 / 14–16 |
| `GVCN_THPTChuyen` | Học sinh đánh giá GVCN (18 tiêu chí) | Không đặt đơn vị so sánh, vì mỗi GVCN chỉ một lớp |
| `GiangVien_DH` | Sinh viên đánh giá giảng viên (22 tiêu chí) | Tên phiếu là tạm đặt. Nhóm Cơ sở vật chất (TC19–22) đang **ẩn và không tính TBC**. Tên sheet và tên cột dữ liệu lấy theo cấu hình cũ (`Final_TH`), cần đối chiếu với tệp thật. |

## 6. Dữ liệu, sao lưu và nhật ký

- Toàn bộ dữ liệu nằm trong `prototype\du_lieu\`:
  - CSDL `khaosat.db`;
  - `tep_goc\`: bản gốc các tệp Excel đã nhập;
  - `dinh_kem\`: tệp đính kèm;
  - `ket_qua\`: PDF và ZIP đã xuất;
  - `sao_luu\`: bản sao lưu.
- **Sao lưu tự động** mỗi lần khởi động; phần mềm giữ 30 bản gần nhất. Muốn sao lưu thủ công, vào **Cài đặt** → **Sao lưu ngay**. Muốn sao lưu ra ngoài, chép cả thư mục `du_lieu` sang ổ khác khi phần mềm đã tắt.
- Trang **Cài đặt** có **nhật ký thao tác**: ghi lại nhập/xóa tệp, tính điểm, duyệt/bỏ duyệt, xuất PDF…
- Chuyển sang máy khác: chép cả thư mục `prototype` (gồm `python` và `du_lieu`) rồi chạy `khoi_dong.bat`.

## 7. Xử lý lỗi thường gặp

| Hiện tượng / thông báo | Cách xử lý |
|---|---|
| "Chưa thể nhập: các cột bắt buộc chưa khớp cấu hình" | Xem các dòng ❌/🔁 ở bảng đối chiếu. Ghép cột thủ công, hoặc sửa tên cột trong tệp, hoặc dùng **Mẫu Excel nhập liệu** |
| Tệp tạo từ mẫu phiếu khác / phiên bản khác bị chặn | Kiểm tra đúng đợt chưa. Nếu đúng, tải lại **Mẫu Excel nhập liệu** của đợt (nút ở thẻ 1. Dữ liệu) và chép dữ liệu sang |
| "Đợt đã duyệt: không nhận thêm dữ liệu" | **Bỏ duyệt** (ghi lý do) rồi làm tiếp |
| "Dữ liệu hoặc cách tính đã thay đổi sau lần tính cuối" | Bấm **Tính lại điểm** trước khi xuất PDF |
| "Định nghĩa mẫu phiếu chưa hợp lệ" | Sửa theo từng dòng lỗi được liệt kê rồi lưu lại |
| Nhấp `khoi_dong.bat` báo chưa có Python | Chạy lại bước cài đặt ở mục 1 |
| Trình duyệt không tự mở | Mở cửa sổ dòng lệnh của phần mềm để xem địa chỉ `http://127.0.0.1:…` rồi gõ vào trình duyệt |

## 8. Chưa có trong bản hiện tại

- **Lọc phiếu theo cột** (ví dụ chỉ lấy "Học kỳ = 1"): chưa có trên giao diện. Hãy tách tệp Excel theo học kỳ trước khi nhập.
- **Danh mục đơn vị/cá nhân** dùng chung, **khôi phục bản sao lưu** ngay trên giao diện: chưa có. Muốn khôi phục, tắt phần mềm rồi chép bản trong `du_lieu\sao_luu\` đè lên `du_lieu\khaosat.db`.
- Lỗi giá trị hiện đầy đủ sau khi xác nhận nhập; nếu tệp có nhiều lỗi, hãy xóa tệp, sửa và nhập lại.

## 9. Dành cho người bảo trì

- Kiểm tra toàn bộ trước khi bàn giao: `prototype\python\python.exe prototype\scripts\kiem_tra.py`.
- Quy ước phát triển: `prototype\AGENTS.md`.
- Đặc tả khớp cột: `prototype\docs\dac_ta\MAU_EXCEL.md`.
- Bộ công cụ dòng lệnh cũ (`khaosat.bat`) vẫn còn ở thư mục gốc nhưng không còn được phát triển tiếp.
