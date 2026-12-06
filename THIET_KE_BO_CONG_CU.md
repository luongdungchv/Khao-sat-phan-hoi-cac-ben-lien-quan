# Yêu cầu và thiết kế: Bộ công cụ tổng hợp 13 mẫu phiếu phản hồi

*Cập nhật: 06/12/2026. Tài liệu đi kèm: [PHAN_TICH_NGHIEP_VU.md](PHAN_TICH_NGHIEP_VU.md) (phân tích hiện trạng).*

## 1. Mục tiêu

Phát triển công cụ hiện tại (đang phục vụ 2–3 loại phiếu) thành **bộ công cụ dùng chung cho 13 loại mẫu phiếu phản hồi**. Với mỗi loại phiếu, công cụ đọc dữ liệu Excel (.xlsx), tổng hợp, và xuất **một file PDF kết quả cho mỗi giáo viên/giảng viên**, xếp theo Bộ môn/Khoa.

Thêm một loại phiếu mới chỉ cần **khai báo cấu hình và đặt file mẫu phiếu PDF**, không phải sửa code.

## 2. Cấu trúc file kết quả cho mỗi giáo viên/giảng viên

Theo mẫu `DuongThanhNam1.pdf` (báo cáo giảng viên ĐH, năm học 2023–2024):

| Thứ tự | Trang | Nội dung |
|---|---|---|
| 1 | **Bảng điểm** | Tiêu đề `KẾT QUẢ GÓP Ý CỦA {NGƯỜI ĐÁNH GIÁ} ĐỐI VỚI {ĐỐI TƯỢNG}: {HỌ TÊN IN HOA}`. Mỗi dòng là một môn học/học phần/lớp: các cột định danh (Năm học, Học kỳ, Mã LHP, Tên học phần…), điểm từng tiêu chí TC1..TCn, **TB VĐ** sau mỗi nhóm, cột **TB** (TBC) cuối dòng. Tiêu đề nhóm VĐ gộp ô, mỗi nhóm một màu. |
| 2 | **Biểu đồ** | Biểu đồ cột *"Điểm đánh giá trung bình trong năm học {năm}"*, gồm 3 cột: Điểm TB của giáo viên/giảng viên, Điểm TB toàn Bộ môn/Khoa, Điểm TB toàn Trường. Thang 0–5, nhãn giá trị 1 chữ số thập phân. |
| 3 | **Ý kiến góp ý** | Tiêu đề `TỔNG HỢP Ý KIẾN GÓP Ý CỦA {NGƯỜI ĐÁNH GIÁ}, HỌC KÌ {x}, NĂM HỌC {y}` / `{TÊN KHOA/BỘ MÔN}`. Bảng: Giảng viên, Mã lớp học phần, Tên học phần, Ý kiến góp ý. Mỗi ý kiến một dòng. Ô tên giảng viên được gộp. |
| 4 | **Mẫu phiếu** | Ghép nguyên file PDF mẫu phiếu áp dụng cho loại khảo sát đó. |

> ⚠️ Trong file mẫu, trang **Mẫu phiếu đứng trước trang Ý kiến** (trang 3 và trang 4). Yêu cầu bằng lời lại nói ý kiến trước, mẫu phiếu sau. Thiết kế dưới đây cho phép **cấu hình thứ tự trang**. Mặc định: Bảng điểm, Biểu đồ, Ý kiến, Mẫu phiếu.

## 3. Đối chiếu với hiện trạng

| Yêu cầu | Hiện trạng | Cần làm |
|---|---|---|
| Bảng điểm có TC, TB VĐ, TB | ✅ Có ([main2.py](main2.py) `create_html_report`) | Bỏ 2 dòng "TB Bộ môn/Trường" trong bảng (mẫu không có); in hoa tên; dùng nhãn theo cấu hình |
| Biểu đồ 3 cột | ✅ Có, dùng matplotlib | Đổi nhãn theo mẫu ("Điểm trung bình toàn Khoa/Trường"); thống nhất công thức (mục 5) |
| **Trang ý kiến góp ý** | ❌ **Chưa có**. Cột nhận xét bị bỏ qua | Xây mới |
| Ghép mẫu phiếu PDF | ⚠️ Có, nhưng đường dẫn viết cứng trong [main.js:10](main.js#L10) | Lấy theo cấu hình của từng loại phiếu |
| Hỗ trợ 13 loại phiếu | ⚠️ Có 4 file config, mấy file đang lẫn nhau | Xây kho cấu hình loại phiếu, có kiểm tra hợp lệ |
| Xử lý theo Bộ môn/Khoa | ⚠️ Có sheet theo đơn vị trong file summary | Sắp xếp/đặt thư mục PDF theo đơn vị |
| Chạy một lệnh | ❌ Phải chạy 2 bước Python và Node bằng tay | Một lệnh duy nhất |

### Sai lệch phát hiện khi đối chiếu mẫu

1. **Phiếu giảng viên ĐH (22 tiêu chí):** mẫu phiếu ghi *Phần 1. Nội dung học phần* (TC1–5), *Phần 2. Hoạt động giảng dạy* (TC6–13). File kết quả mẫu lại ghi **VĐ1: Hoạt động giảng dạy** (TC1–5), **VĐ2: Nội dung học phần** (TC6–13), tức là **tên 2 nhóm bị đảo**. Ngoài ra, file kết quả mẫu chỉ có TC1–18 (3 VĐ), **không có Phần 4. Cơ sở vật chất (TC19–22)**.
2. **Phiếu giáo viên bộ môn THPT Chuyên (16 tiêu chí,** [additional/additional.pdf](additional/additional.pdf)**):** mẫu phiếu chia nhóm VĐ1 = 1–2, VĐ2 = 3–10, VĐ3 = 11–13, VĐ4 = 14–16. Các file summary GV 2024–2025 và 2025–2026 đã xuất lại chia **1–5 / 6–9 / 10–13 / 14–16**, sai với mẫu phiếu. Cần xác nhận mẫu phiếu đó có đúng là bản áp dụng cho các năm này không.
3. **Phiếu GVCN:** tên nhóm sai, chi tiết ở [PHAN_TICH_NGHIEP_VU.md](PHAN_TICH_NGHIEP_VU.md) mục 3.1.

**Hệ quả:** tên nhóm và cách chia nhóm phải lấy **từ chính mẫu phiếu**, khai báo một lần trong kho cấu hình và có người duyệt, không chép tay qua nhiều file config.

## 4. Thiết kế đề xuất

### 4.1. Cấu trúc thư mục

```
forms/                              # Kho mẫu phiếu: mỗi loại phiếu 1 thư mục
  GV_THPTChuyen/
    form.json                       # Định nghĩa loại phiếu (tiêu chí, nhóm VĐ, nhãn)
    mau_phieu.pdf                   # Mẫu phiếu áp dụng, ghép vào cuối báo cáo
  GVCN_THPTChuyen/
  GiangVien_DH/
  ...                               # 13 loại
runs/                               # Mỗi đợt tổng hợp 1 file
  2025-2026_HK1_GV_THPTChuyen.json  # Chọn loại phiếu, file dữ liệu, năm học, học kỳ
data/                               # File Excel đầu vào
output/<đợt>/                       # Kết quả: summary.xlsx, pdf/<Đơn vị>/<Tên>.pdf, log
src/                                # Mã nguồn bộ công cụ
```

### 4.2. Định nghĩa loại phiếu (`forms/<mã>/form.json`)

```json
{
  "ma_phieu": "GiangVien_DH",
  "ten_phieu": "Phiếu lấy ý kiến phản hồi của sinh viên về hoạt động giảng dạy của giảng viên",
  "nguoi_danh_gia": "sinh viên",
  "doi_tuong": "giảng viên",
  "nhan_ca_nhan": "Giảng viên",
  "nhan_don_vi": "Khoa",
  "so_tieu_chi": 22,
  "cot_ca_nhan": "Giảng viên",
  "cot_don_vi": "Khoa",
  "cot_dinh_danh": ["Năm học", "Học kỳ", "Mã LHP", "Tên học phần"],
  "cot_y_kien": ["Ý kiến góp ý"],
  "nhom_van_de": [
    { "ma": "VĐ1", "ten": "Nội dung học phần",   "tieu_chi": [1,2,3,4,5],               "mau": "#D9E5BC" },
    { "ma": "VĐ2", "ten": "Hoạt động giảng dạy", "tieu_chi": [6,7,8,9,10,11,12,13],     "mau": "#E3DFED" },
    { "ma": "VĐ3", "ten": "Kiểm tra, đánh giá",  "tieu_chi": [14,15,16,17,18],          "mau": "#FBD5B5" },
    { "ma": "VĐ4", "ten": "Cơ sở vật chất",      "tieu_chi": [19,20,21,22],             "mau": "#DDEBF7", "tinh_vao_TB": false }
  ],
  "mau_phieu_pdf": "mau_phieu.pdf",
  "thu_tu_trang": ["bang_diem", "bieu_do", "y_kien", "mau_phieu"]
}
```

`tinh_vao_TB: false` cho phép hiển thị một nhóm mà không tính nhóm đó vào TBC hay biểu đồ, ví dụ nhóm cơ sở vật chất không phản ánh cá nhân giảng viên. Đây là đề xuất, cần Phòng Thanh tra quyết định.

### 4.3. Cấu hình đợt tổng hợp (`runs/*.json`)

```json
{
  "ma_phieu": "GiangVien_DH",
  "file_du_lieu": "data/2023-2024_GiangVien_DH.xlsx",
  "sheet": "TongHop",
  "nam_hoc": "2023-2024",
  "hoc_ky": "II",
  "thu_muc_ket_qua": "output/2023-2024_HK2_GiangVien_DH"
}
```

### 4.4. Các bước xử lý

```
1. Kiểm tra đầu vào   → đủ cột theo form.json? điểm thuộc 1–5? dòng trống? trùng tên?
                        → xuất bao_cao_kiem_tra.xlsx; lỗi nghiêm trọng thì dừng.
2. Tổng hợp           → mỗi (cá nhân × các cột định danh): số phiếu, TB từng TC, TB VĐ, TBC
                        → TB cá nhân / đơn vị / trường theo công thức mục 5
                        → summary.xlsx (sheet tổng + mỗi đơn vị 1 sheet)
3. Ý kiến góp ý       → lọc ý kiến rỗng hoặc vô nghĩa ("không", ".", "k có"…), nhóm theo cá nhân và lớp
4. Dựng trang (HTML)  → bảng điểm, biểu đồ, ý kiến (dùng template Jinja2 cho mỗi loại trang)
5. Xuất PDF và ghép   → HTML → PDF (Chromium), ghép thêm mẫu phiếu theo thu_tu_trang
                        → output/<đợt>/pdf/<Đơn vị>/<Họ_Tên>.pdf
6. Nhật ký            → danh sách file đã tạo, cá nhân bị bỏ qua và lý do
```

Lệnh chạy:

```
python khaosat.py run runs/2023-2024_HK2_GiangVien_DH.json
python khaosat.py check runs/...json     # chỉ kiểm tra dữ liệu, không xuất PDF
python khaosat.py list-forms             # liệt kê 13 loại phiếu đã khai báo
```

**Công nghệ:** nên chuyển toàn bộ sang Python, dùng `playwright` để in PDF và `pypdf` để ghép. Khi đó chỉ còn một môi trường và một lệnh, bỏ hẳn bước `node main.js`. Phương án tạm, nếu muốn giữ Node: Python sinh một file `manifest.json` để [main.js](main.js) đọc, thay cho việc viết cứng đường dẫn.

## 5. Quy tắc tính điểm (cần chốt)

Gọi *n* là số phiếu của một dòng (một môn học/học phần/lớp), *x* là điểm TB của dòng đó.

| Chỉ số | Công thức đề xuất |
|---|---|
| TB tiêu chí TCi của một dòng | Trung bình điểm TCi trên các phiếu của dòng |
| TB VĐk của một dòng | Trung bình các TCi thuộc VĐk |
| TB (TBC) của một dòng | Trung bình các TCi thuộc những nhóm có `tinh_vao_TB` |
| **Điểm TB giáo viên/giảng viên** | Σ(n·x) / Σn trên các dòng của cá nhân, tức **có trọng số theo số phiếu** |
| **Điểm TB toàn Bộ môn/Khoa** | Σ(n·x) / Σn trên các dòng của đơn vị |
| **Điểm TB toàn Trường** | Σ(n·x) / Σn trên toàn bộ dòng của loại phiếu trong đợt |
| Làm tròn | Chỉ làm tròn 1 chữ số **khi hiển thị**, không làm tròn trong lúc tính |

Kiểm chứng với file mẫu: giảng viên Bùi Hồng Vân có TB các dòng là 3.4; 3.4; 3.3; 4.4; 4.8. Trung bình không trọng số là 3.86, còn biểu đồ ghi **4.1**. Vậy báo cáo mẫu đang dùng trung bình **có trọng số**, phù hợp với đề xuất trên.

## 6. Danh mục 13 loại phiếu (cần bổ sung)

| # | Mã phiếu | Người đánh giá → Đối tượng | Số TC | Nhóm VĐ | Đơn vị so sánh | Có ý kiến? | Mẫu phiếu PDF |
|---|---|---|---|---|---|---|---|
| 1 | GV_THPTChuyen | Học sinh → GV bộ môn | 16 | 1–2 / 3–10 / 11–13 / 14–16 | Bộ môn | Có | ✅ [additional/additional.pdf](additional/additional.pdf) |
| 2 | GVCN_THPTChuyen | Học sinh → GVCN | 18 | 1–2 / 3–13 / 14–15 / 16–18 | ? (hiện là Lớp) | ? | ✅ [additional/3374_Mauphieu_GVCN_TruongChuyen.pdf](additional/3374_Mauphieu_GVCN_TruongChuyen.pdf) |
| 3 | GiangVien_DH | Sinh viên → Giảng viên | 22 | 1–5 / 6–13 / 14–18 / (19–22?) | Khoa | Có | ⚠️ Mới có ảnh trong file mẫu |
| 4–13 | … | … | … | … | … | … | ❌ Chưa có |

## 7. Lộ trình

| Giai đoạn | Nội dung | Kết quả nghiệm thu |
|---|---|---|
| **0. Chốt nghiệp vụ** | Trả lời các câu hỏi ở mục 8; thu thập 13 mẫu phiếu PDF và 1 file dữ liệu mẫu cho mỗi loại | Bảng mục 6 đầy đủ |
| **1. Lõi dùng chung** | Kho `forms/`, bước kiểm tra đầu vào, tổng hợp theo mục 5, summary.xlsx | Số liệu khớp với báo cáo mẫu `DuongThanhNam1.pdf` |
| **2. Báo cáo PDF** | Template bảng điểm, biểu đồ, **trang ý kiến (mới)**, ghép mẫu phiếu, một lệnh chạy | PDF giống mẫu về bố cục |
| **3. Khai báo 13 loại phiếu** | Mỗi loại: form.json + mẫu phiếu + chạy thử với dữ liệu thật | 13 loại chạy được, người duyệt ký xác nhận nhóm VĐ |
| **4. Bàn giao** | README tiếng Việt, hướng dẫn thêm loại phiếu mới, dọn [app.py](app.py) và các config cũ | Một người không lập trình tự chạy được một đợt |

## 8. Câu hỏi cần Phòng Thanh tra trả lời

1. **Danh sách 13 loại phiếu:** tên, mẫu phiếu PDF và một file dữ liệu Excel mẫu cho mỗi loại.
2. **Thứ tự trang:** Ý kiến trước Mẫu phiếu (theo yêu cầu) hay Mẫu phiếu trước Ý kiến (theo file mẫu)?
3. **Phiếu giảng viên ĐH:** tên VĐ1/VĐ2 theo mẫu phiếu (Nội dung học phần / Hoạt động giảng dạy) hay theo file kết quả mẫu (bị đảo)? Nhóm **Cơ sở vật chất (TC19–22)** có hiển thị không, có tính vào TBC không?
4. **Phiếu GV THPT Chuyên:** cách chia nhóm 1–2 / 3–10 / 11–13 / 14–16 theo mẫu phiếu có đúng không? Nếu đúng, có cần xuất lại báo cáo các năm 2024–2025 và 2025–2026 không?
5. **Phạm vi điểm "Trường":** chỉ trong cùng loại phiếu của đợt đó (đề xuất), hay gộp nhiều loại phiếu?
6. **Phạm vi thời gian:** báo cáo theo **năm học** (gộp 2 học kỳ như file mẫu) hay theo **từng học kỳ**? Trang ý kiến ghi "Học kì II", trong khi bảng điểm có cả HK1 và HK2.
7. **Lọc ý kiến:** có bỏ các ý kiến rỗng hoặc vô nghĩa không? Có cần ẩn thông tin cá nhân trong ý kiến không?
8. **Lọc phiếu và ngưỡng số phiếu:** có loại phiếu chấm cùng một điểm cho mọi tiêu chí không? Có đặt số phiếu tối thiểu để công bố không?
9. **Cấu trúc dữ liệu Excel đầu vào:** có thống nhất một khuôn mẫu (tên cột cố định) cho cả 13 loại phiếu được không?
