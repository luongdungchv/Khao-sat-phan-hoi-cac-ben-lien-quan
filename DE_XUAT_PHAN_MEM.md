# Đề xuất phần mềm quản lý và xử lý phiếu lấy ý kiến phản hồi (ứng dụng web chạy cục bộ)

*Ngày lập: 06/12/2026, bản sửa 6 (**đã chốt các quyết định**, xem mục 12; **triển khai bằng AI Agent**, xem mục 10): ứng dụng web chạy trên một máy, mở bằng trình duyệt sẵn có. Giao diện React, Python di động, SQLite; không Docker, không đóng gói exe, không WebView/Qt, không đăng nhập.
Tài liệu liên quan: [PHAN_TICH_NGHIEP_VU.md](PHAN_TICH_NGHIEP_VU.md), [THIET_KE_BO_CONG_CU.md](THIET_KE_BO_CONG_CU.md), [HUONG_DAN_SU_DUNG.md](HUONG_DAN_SU_DUNG.md).*

## 1. Tóm tắt

Phần mềm là một **ứng dụng web chạy cục bộ**:

- **Backend Python** chạy ngay trên máy của Phòng Thanh tra, chỉ lắng nghe địa chỉ nội bộ `127.0.0.1`. Không ra Internet, máy khác không truy cập được, máy không cần nối mạng.
- **Frontend** mở bằng **trình duyệt có sẵn** (Edge, Chrome hoặc Firefox) tại `http://127.0.0.1:8765`.
- Không đăng nhập, không mật khẩu, không Docker, không đóng gói exe. Khởi động bằng một lối tắt trên Desktop.

| Lớp | Công nghệ |
|---|---|
| Frontend | **React + TypeScript + Ant Design + ECharts**. Bản đã build (HTML/JS tĩnh) nằm sẵn trong thư mục phần mềm |
| Backend | **Python FastAPI** + pandas, **tái sử dụng lõi tính điểm `khaosat/`** đã có và đã kiểm thử |
| Cơ sở dữ liệu | **SQLite**: một file duy nhất |
| Xuất PDF | **ReportLab** (Python thuần) + **pypdf** để ghép tệp đính kèm |
| Xuất Excel | **openpyxl** |

**Triển khai:** AI Agent viết mã, kiểm thử và tài liệu theo đặc tả và các nhiệm vụ nhỏ có tiêu chí nghiệm thu tự động. Con người duyệt tại 5 cổng (mục 10).

**Máy người dùng không cần cài gì thêm.** Python di động đã nằm sẵn trong thư mục phần mềm; trình duyệt Edge có sẵn trong Windows. Không cần Node.js, WebView, Qt hay trình duyệt chạy ẩn.

### Vì sao in PDF bằng ReportLab

Bộ công cụ hiện tại in PDF bằng cách mở HTML trong một trình duyệt chạy ẩn (Puppeteer/Chromium). Bản này bỏ hẳn engine trình duyệt ở phía backend:

| Tiêu chí | ReportLab (chọn) | Trình duyệt chạy ẩn (Playwright/Chromium) |
|---|---|---|
| Cài đặt | `pip install`, Python thuần, khoảng 5 MB | Phải tải Chromium khoảng 150 MB |
| Phụ thuộc | Không phụ thuộc gì ngoài Python | Phụ thuộc phiên bản trình duyệt |
| Tốc độ | Nhanh, khoảng 0,1–0,3 giây mỗi PDF | Chậm hơn, khoảng 1 giây mỗi PDF |
| Bố cục | Vẽ chính xác bảng, gộp ô, màu, biểu đồ vector | Dùng HTML/CSS, linh hoạt hơn |
| Công sức | Phải viết lại 4 khuôn trang (bảng điểm, biểu đồ, ý kiến, mẫu phiếu) bằng code ReportLab | Dùng lại khuôn HTML đã có |

**Xem trước** trên web chính là file PDF thật của một người, hiển thị bằng trình xem PDF của trình duyệt. Nhờ vậy bản xem và bản in luôn giống hệt nhau.

---

## 2. Kiến trúc

```
┌──────────────────────── Một máy Windows (không cần nối mạng) ───────────────────────┐
│                                                                                     │
│  Lối tắt "Khảo sát phản hồi" ──► khoi_dong.bat                                       │
│        │  1. chạy backend:  python -m ung_dung  (uvicorn, chỉ nghe 127.0.0.1:8765)   │
│        │  2. mở trình duyệt mặc định tại http://127.0.0.1:8765                       │
│        ▼                                                                            │
│  ┌──────────────────────────┐   HTTP nội bộ (127.0.0.1)   ┌───────────────────────┐ │
│  │ Trình duyệt sẵn có       │ ──────────────────────────▶ │ Backend FastAPI       │ │
│  │ (Edge / Chrome / Firefox)│ ◀────────────────────────── │ • phục vụ frontend    │ │
│  │ Frontend React           │      JSON, tệp, PDF         │   tĩnh + API /api/*   │ │
│  │ • trình soạn mẫu phiếu   │                             │ • luồng nền: nhập     │ │
│  │ • wizard nhập Excel      │                             │   Excel, tính điểm,   │ │
│  │ • kết quả, dashboard     │                             │   xuất PDF (có tiến độ)│
│  │ • xem trước PDF          │                             │ • lõi khaosat + PDF   │ │
│  └──────────────────────────┘                             │   ReportLab + pypdf   │ │
│                                                           └──────────┬────────────┘ │
│                                                                      ▼              │
│          Thư mục dữ liệu: khaosat.db (SQLite) · tep_goc\ · dinh_kem\ · ket_qua\ ·   │
│                           sao_luu\                                                  │
└─────────────────────────────────────────────────────────────────────────────────────┘
```

**Nguyên tắc:**

1. **Chỉ chạy nội bộ trên máy.** Backend lắng nghe `127.0.0.1`, không mở cổng ra mạng, không gọi dịch vụ bên ngoài. Frontend không tải gì từ Internet: thư viện, font, biểu tượng đều có sẵn trong bản build.
2. **Lõi nghiệp vụ tách khỏi web.** Thư mục `core/` (kiểm tra dữ liệu, tính điểm, dựng PDF) không phụ thuộc FastAPI. Nhờ vậy kiểm thử tự động được, và **công cụ dòng lệnh hiện có vẫn dùng được** trên cùng lõi.
3. **Việc nặng chạy nền.** Nhập Excel lớn, tính điểm và xuất hàng trăm PDF chạy trên luồng nền của backend. Trình duyệt hỏi tiến độ vài giây một lần và hiện thanh tiến độ, có nút Hủy.
4. **Toàn bộ dữ liệu nằm trong một thư mục.** Sao lưu hoặc chuyển máy chỉ cần chép thư mục, hoặc bấm nút trong phần mềm.
5. **Mọi cấu hình đều có phiên bản.** Mẫu phiếu và cách tính đã dùng cho một đợt thì bị khóa, nhờ đó báo cáo năm cũ luôn chạy lại ra đúng số.

---

## 3. Công nghệ và lý do

### 3.1. Backend

| Thành phần | Chọn | Lý do |
|---|---|---|
| Ngôn ngữ | **Python 3.12** | Lõi tính điểm đã viết bằng Python và có test; pandas mạnh về Excel |
| Web framework | **FastAPI** + **uvicorn** | Nhẹ, tự sinh tài liệu API để frontend gọi đúng kiểu dữ liệu; nhận tệp tải lên (`python-multipart`) |
| CSDL | **SQLite** (chế độ WAL) qua **SQLAlchemy 2** | Một file, không cần cài đặt; đủ cho hàng trăm nghìn phiếu với một người dùng |
| Nâng cấp CSDL | Script nâng cấp đánh số theo `PRAGMA user_version` | Đơn giản. Khởi động phiên bản mới thì CSDL tự nâng cấp, có sao lưu trước khi nâng cấp |
| Việc nền | **ThreadPoolExecutor** + bảng `viec_nen` trong SQLite | Không cần Redis hay hàng đợi riêng |
| Excel | **pandas** + **openpyxl** | Đã dùng trong lõi hiện tại |
| Tạo PDF | **ReportLab** | Python thuần, có bảng gộp ô, màu, xuống dòng, biểu đồ cột vector, khổ ngang/dọc từng trang. Dùng font Unicode (Times New Roman/Arial của Windows, hoặc font Noto đi kèm) cho tiếng Việt |
| Ghép PDF | **pypdf** | Ghép báo cáo với tệp đính kèm; đánh số trang; dấu chìm "BẢN NHÁP" |
| Ảnh sang PDF | **Pillow** | Cho phép tệp đính kèm là ảnh JPG/PNG |
| Khớp tên gần đúng | **RapidFuzz** | Gợi ý ghép tên giáo viên gõ sai với danh mục |
| Kiểm thử | **pytest**, **mypy**, **ruff**; khi phát triển thêm **pypdfium2** (dựng ảnh trang PDF để so sánh) | Giữ 14 test hiện có của lõi; thêm test API, test PDF so với golden. Công cụ kiểm thử không đưa vào bản giao cho người dùng |

### 3.2. Frontend

| Thành phần | Chọn | Lý do |
|---|---|---|
| Framework | **React 18 + TypeScript + Vite** | Phù hợp giao diện nhiều thao tác: soạn mẫu phiếu, kéo thả, bảng lớn. `npm run build` ra file tĩnh để backend phục vụ. **Node.js chỉ cần trên máy lập trình**; bản build được đưa sẵn vào thư mục phần mềm |
| Bộ giao diện | **Ant Design 5** (`vi_VN`) | Mạnh về bảng, biểu mẫu, tải tệp, wizard, cây đơn vị |
| Gọi API | **TanStack Query** + client sinh từ OpenAPI | Kiểu dữ liệu luôn khớp backend; tự làm mới sau khi sửa |
| Kéo thả | **dnd-kit** | Sắp xếp tiêu chí, nhóm VĐ, thứ tự trang, tệp đính kèm |
| Biểu đồ | **Apache ECharts** | Dashboard tương tác: cột, radar, heatmap, xu hướng |
| Xem PDF | Trình xem PDF có sẵn của trình duyệt (`<iframe>`) | Xem trước báo cáo và tệp đính kèm, không cần thư viện thêm |

**Đã bỏ so với các bản trước:** Docker, PostgreSQL, Redis, WebView2, PySide6/Qt WebEngine, Playwright/Edge/Chromium, PyInstaller, bộ cài, đăng nhập và mật khẩu.

---

## 4. Cài đặt và chạy

Phần mềm được giao dưới dạng **một thư mục**, không đóng gói exe:

```
KhaoSat\
├─ python\             ← Python 3.12 bản di động (embeddable, 64-bit) + thư viện đã cài sẵn
├─ ung_dung\           ← mã nguồn backend + frontend đã build (ung_dung\static\)
├─ wheels\             ← gói thư viện để cài lại offline (tùy chọn)
├─ khoi_dong.bat       ← chạy backend rồi mở trình duyệt
└─ tao_loi_tat.bat     ← tạo lối tắt có biểu tượng trên Desktop
```

- **Cài đặt:** chép thư mục `KhaoSat\` vào máy, ví dụ bằng USB, rồi chạy `tao_loi_tat.bat` một lần. Không cần Internet, không cần quyền quản trị, không cần cài Python.
- **Chuẩn bị bản Python di động** (agent làm một lần trên máy phát triển có mạng): tải bản *Windows embeddable package* của Python 3.12, bật `import site` trong file `python312._pth`, cài pip rồi cài thư viện theo `requirements.txt`. Lưu thư mục `wheels\` để cài lại offline khi cần.
- **Mở phần mềm:** bấm lối tắt. Backend khởi động trong một cửa sổ thu nhỏ, sau đó trình duyệt tự mở trang phần mềm. Nếu backend đã chạy sẵn thì chỉ mở trang.
- **Tắt phần mềm:** bấm nút **"Tắt phần mềm"** trên giao diện, hoặc đóng cửa sổ backend. Đóng tab trình duyệt thì backend vẫn chạy, có thể mở lại trang bất cứ lúc nào.
- **Cập nhật phiên bản:** thay thư mục `ung_dung\`. Dữ liệu không bị ảnh hưởng.
- **Thư mục dữ liệu** mặc định là `Documents\KhaoSat_DuLieu\`, đổi được trong Cài đặt.

**Yêu cầu máy:** Windows 10/11, 4–8 GB RAM, khoảng 300 MB cho phần mềm, một trình duyệt hiện đại (Edge có sẵn trong Windows là đủ).

---

## 5. Mô hình dữ liệu (SQLite)

```
DonVi (Trường ▸ Khoa ▸ Bộ môn, dạng cây)
  └─ NguoiDuocDanhGia (mã GV, họ tên, đơn vị, tên gọi khác)

MauPhieu ──< PhienBanMauPhieu (khóa khi đã dùng; mã nhận diện cấu trúc cột)
               ├─ ThangDiem (mức, nhãn, giá trị quy đổi)
               ├─ NhomVD (mã, tên, màu, thứ tự, trọng số, tính TBC, hiện)
               ├─ TieuChi (stt, mã, nội dung, nhóm, trọng số)
               ├─ CauHoiMo (cột ý kiến tự do)
               └─ BoGhepCot (tên bộ ghép; cột trong tệp ↔ cột cấu hình; dùng cho tệp không tạo từ mẫu)

HoSoCachTinh ──< PhienBanCachTinh (tham số + trọng số ghi đè)
MauBaoCao (thứ tự trang, tiêu đề có biến, nhãn & loại biểu đồ, đánh số trang, chân trang)
TepDinhKem (đường dẫn trong dinh_kem\, nhãn, số trang, ngày hiệu lực)

DotKhaoSat (năm học, học kỳ, phiên bản mẫu phiếu, phiên bản cách tính, mẫu báo cáo,
            trạng thái: Nháp → Đã nhập → Đã tính → Đã duyệt → Đã phát hành)
  ├─ TepDuLieu (Excel gốc lưu trong tep_goc\, sheet, kết quả kiểm tra)
  ├─ PhieuTraLoi (người được đánh giá, cột định danh & điểm dạng JSON, ý kiến, hợp lệ/lý do loại)
  ├─ KetQua (ảnh chụp số liệu: dòng / cá nhân / đơn vị / trường)
  ├─ CauHinhDinhKem (tệp nào, vị trí, áp dụng cho ai, thứ tự)
  └─ LanXuat (thư mục kết quả, số file, thời điểm, trạng thái)

ViecNen (loại việc, tiến độ %, trạng thái, thông báo lỗi)
NhatKy (thời điểm, thao tác, đối tượng, giá trị trước/sau)
CaiDat (thư mục dữ liệu, tên đơn vị trên báo cáo, số bản sao lưu giữ lại)
```

SQLite có hàm JSON (`json_extract`), đủ để truy vấn điểm theo tiêu chí cho dashboard.

---

## 6. Chức năng

### 6.1. Các chức năng theo yêu cầu

**A. Cấu hình mẫu phiếu**

- Trình soạn thảo trực quan:
  - Thêm, sửa, xóa và **kéo thả** nhóm VĐ và tiêu chí.
  - Chọn màu nhóm.
  - Khai báo thang điểm, giá trị quy đổi và câu hỏi mở.
- **Xem trước mẫu phiếu PDF** cập nhật khi sửa.
- **Phiên bản hóa**: phiên bản đã dùng thì bị khóa; tạo phiên bản mới bằng một nút. Có màn hình so sánh hai phiên bản.
- **Nhập/xuất định nghĩa bằng Excel**, tương thích `mau_phieu/*.xlsx` hiện tại. 3 mẫu phiếu đã khai báo chuyển sang được ngay.

**B. Cách tính điểm dựa trên trọng số**

- **Hồ sơ cách tính** đặt tên được. Mỗi hồ sơ gồm:
  - trọng số từng tiêu chí và từng nhóm;
  - cách tính TBC: theo tiêu chí hoặc theo vấn đề;
  - cách gộp dòng: theo số phiếu hoặc đều nhau;
  - TB đơn vị/trường: tính từ các dòng hoặc từ các cá nhân;
  - ngưỡng số phiếu tối thiểu, lọc phiếu chấm đồng loạt, tỷ lệ bỏ trống tối đa;
  - số chữ số thập phân.
- **Hiện công thức bằng lời** cạnh tham số, ví dụ "TBC = (1×TC1 + 3×TC2 + 1×TC3) / 5".
- **Mô phỏng và so sánh** hai hồ sơ trên cùng dữ liệu: chênh lệch điểm và thay đổi thứ hạng.
- *Giai đoạn sau:* **biểu thức tùy biến**, ví dụ `0.6*TB_VĐ2 + 0.4*TB_VĐ3`. Biểu thức được kiểm tra cú pháp và chỉ dùng biến, hàm trong danh sách cho phép; không chạy code tự do.

**C. Mẫu Excel nhập liệu và tải lên dữ liệu**

> **Nguyên tắc:** số liệu **chỉ được tính khi mọi cột bắt buộc của cấu hình đã khớp chính xác** với cột trong tệp Excel. Phần mềm không bao giờ tự đoán cột rồi tính. Cột bắt buộc gồm cột cá nhân, cột đơn vị, các cột định danh dòng và **mọi cột tiêu chí**. Cách đơn giản và an toàn nhất là **nhập liệu bằng mẫu Excel do chính cấu hình sinh ra**.

*C1. Tạo và xuất mẫu Excel từ cấu hình*

Mỗi phiên bản mẫu phiếu và mỗi đợt khảo sát đều có nút **"Tải mẫu Excel nhập liệu"**. Tệp sinh ra luôn khớp 100% với cấu hình đang dùng:

| Sheet | Nội dung |
|---|---|
| Sheet dữ liệu (tên theo cấu hình, ví dụ `TongHop`) | Hàng tiêu đề **đúng tên và thứ tự cột** của cấu hình: cá nhân, đơn vị, cột định danh, TC1…TCn, câu hỏi mở. Hàng tiêu đề bị **khóa** và cố định khi cuộn. Mỗi ô tiêu đề tiêu chí có ghi chú hiện nội dung tiêu chí. Ô điểm có **danh sách thả xuống** theo thang điểm, nhập sai bị Excel từ chối. Cột đơn vị và giáo viên có thả xuống từ danh mục (tùy chọn) |
| `HuongDan` | Giải thích từng cột, thang điểm, nhóm VĐ, kèm một dòng điền mẫu |
| `DanhMuc` (ẩn) | Danh sách đơn vị và giáo viên cho các ô thả xuống |
| `_CauHinh` (ẩn, khóa) | Mã mẫu phiếu, số phiên bản, ngày tạo và **mã nhận diện cấu trúc cột** (mã băm của danh sách cột), để phần mềm nhận ra tệp khi tải lên |

Tùy chọn khi xuất: kèm danh mục hay không; chọn số dòng được định dạng sẵn. Ngoài ra có thể xuất **mẫu kèm danh sách người được đánh giá** điền sẵn, dùng khi nhập phiếu giấy.

*C2. Tải lên và kiểm tra khớp cột*

Wizard 6 bước:

1. **Chọn tệp và sheet**, kéo thả tệp vào trang được.
2. **Nhận diện cấu hình.**
   - Tệp tạo từ mẫu (có sheet `_CauHinh`): tự xác định mẫu phiếu và phiên bản. **Nếu khác phiên bản mà đợt đang dùng thì chặn**, kèm thông báo: "Tệp được tạo từ phiên bản 2; đợt này dùng phiên bản 3 (thêm TC17, TC18). Hãy tải mẫu mới."
   - Mã cấu trúc cột không khớp (tiêu đề đã bị sửa): chuyển sang kiểm tra chi tiết ở bước 3.
3. **Bảng đối chiếu cột cấu hình ↔ cột trong tệp**, mỗi cột một trạng thái:
   - ✅ **Khớp chính xác.**
   - ⚠️ **Khớp sau chuẩn hóa**: chỉ khác khoảng trắng thừa, chữ hoa/thường hoặc dấu ":" cuối. Được chấp nhận nhưng vẫn hiển thị. *Không* bỏ dấu tiếng Việt khi so khớp.
   - ❌ **Thiếu.**
   - ➕ **Thừa**: bị bỏ qua, có liệt kê.
   - 🔁 **Trùng**: hai cột cùng tên.

   **Thiếu hoặc trùng bất kỳ cột bắt buộc nào thì không cho sang bước tiếp.** Thiếu cột ý kiến chỉ là cảnh báo; người dùng xác nhận thì được tiếp tục.
4. **Ghép cột thủ công**, chỉ dùng cho tệp *không* tạo từ mẫu, ví dụ tệp xuất từ Google Forms có tiêu đề là nội dung câu hỏi.
   - Phần mềm gợi ý ghép theo tên cột và theo **nội dung tiêu chí** (so khớp gần đúng tiêu đề với câu hỏi).
   - Người dùng **phải xác nhận từng cột**; mỗi cột cấu hình ghép với đúng một cột trong tệp.
   - Cách ghép được lưu thành **"bộ ghép cột"** có tên, gắn với phiên bản mẫu phiếu, để dùng lại lần sau.
5. **Kiểm tra giá trị**: điểm ngoài thang, ô trống, thiếu tên, phiếu trùng; tô màu ô sai; thống kê phiếu bị loại.
   - Có nút **"Xuất tệp lỗi"**: tạo bản sao tệp với ô lỗi tô đỏ và thêm cột "Lỗi", để sửa rồi tải lên lại.
6. **Xác nhận nhập.** Tệp gốc, bộ ghép cột đã dùng và kết quả kiểm tra được lưu cùng đợt để truy vết.

Quy tắc bổ sung:
- **Khớp tên giáo viên với danh mục** bằng so khớp gần đúng, để xử lý lỗi gõ sai và trùng tên.
- Một đợt nhận được nhiều tệp, ví dụ mỗi khoa một tệp, nhưng **mọi tệp phải khớp cùng cấu hình**. Phần mềm phát hiện phiếu nhập trùng giữa các tệp.
- Khi cấu hình có phiên bản mới (thêm/bớt/đổi tiêu chí), **mẫu Excel cũ không dùng được cho đợt dùng phiên bản mới**. Phần mềm liệt kê cụ thể cột nào được thêm, bớt hay đổi tên.

**D. Xuất PDF kết quả**

- Mỗi người một PDF: bảng điểm, biểu đồ, ý kiến, mẫu phiếu và tệp đính kèm, theo thứ tự cấu hình.
- **Xem trước một người** (PDF thật) trước khi xuất hàng loạt.
- **Xuất hàng loạt chạy nền** có thanh tiến độ và nút Hủy.
- Kết quả xuất ra thư mục chia theo đơn vị:
  - tải về được dạng **ZIP**, hoặc **gộp mỗi đơn vị thành một PDF** để in;
  - nút "Mở thư mục kết quả" mở thẳng thư mục trong File Explorer.
- Tùy chọn khi in: đánh số trang, chân trang, dấu chìm **"BẢN NHÁP"** khi đợt chưa duyệt, mẫu tên file.

**E. Biểu đồ điểm trung bình Cá nhân – Khoa – Trường**

- **Trong PDF:** biểu đồ cột vẽ bằng ReportLab (vector), 2 hoặc 3 cột. Cấu hình được nhãn, màu, tiêu đề có biến, thang trục và vị trí trang.
- **Trên web:** biểu đồ ECharts tương tác trong màn hình kết quả và dashboard.
- Biểu đồ mở rộng tùy chọn:
  - cột nhóm theo từng VĐ;
  - radar theo nhóm VĐ;
  - **xu hướng qua các năm** của người đó.

**F. Tệp đính kèm (addition) tùy chọn**

- **Thư viện tệp đính kèm**: tải lên PDF hoặc ảnh. Tệp được chép vào thư mục dữ liệu, nên xóa bản gốc cũng không ảnh hưởng. Mỗi tệp có nhãn, mô tả và xem trước được.
- Khi cấu hình một đợt, chọn tệp nào đính kèm:
  - **vị trí**: đầu file, sau biểu đồ hoặc cuối file;
  - **phạm vi**: mọi người, theo đơn vị, hoặc người cụ thể;
  - **thứ tự**: kéo thả.
- Mẫu phiếu (tự sinh hoặc tải lên) là một loại tệp đính kèm, gắn với phiên bản mẫu phiếu.
- Tệp Word (DOCX): xuất sang PDF bằng Word trước khi tải lên.

### 6.2. Các chức năng đề xuất thêm

| # | Chức năng | Lợi ích |
|---|---|---|
| 1 | **Quy trình đợt khảo sát** Nháp → Đã nhập → Đã tính → **Đã duyệt** → Đã phát hành. Số liệu bị khóa sau khi duyệt; muốn tính lại phải ghi lý do | Tránh sửa số sau khi đã công bố |
| 2 | **Danh mục đơn vị và giáo viên** (nhập từ Excel), có mã GV và các tên gọi khác | Hết lỗi trùng tên; theo dõi một người qua nhiều năm |
| 3 | **Dashboard**: phân bố điểm, so sánh đơn vị, **heatmap tiêu chí × đơn vị**, xu hướng nhiều năm, top/bottom | Nhìn nhanh, phát hiện điểm yếu theo tiêu chí |
| 4 | **Cảnh báo**: người dưới ngưỡng, dòng ít phiếu, tỷ lệ phiếu chấm đồng loạt cao, điểm giảm mạnh so với năm trước | Tập trung vào trường hợp cần xem xét |
| 5 | **Kiểm duyệt ý kiến**: tìm kiếm, gắn nhãn, **ẩn** ý kiến không phù hợp hoặc chứa thông tin cá nhân trước khi in | Báo cáo không lộ thông tin nhạy cảm |
| 6 | **Sao chép đợt** sang học kỳ hoặc năm sau | Mỗi kỳ chỉ cần tải dữ liệu mới |
| 7 | **Sao lưu tự động** mỗi lần khởi động (giữ 30 bản) và **khôi phục bằng một nút** | Dữ liệu chỉ nằm trên một máy |
| 8 | **Xuất/nhập gói dữ liệu** (.zip gồm CSDL và tệp) | Chuyển sang máy mới bằng USB |
| 9 | **Báo cáo tổng hợp cấp trường** (Excel/PDF): xếp hạng theo đơn vị, thống kê số phiếu | Phục vụ báo cáo định kỳ |
| 10 | **Nhật ký thao tác** | Truy vết khi cần đối chiếu |
| 11 | **Thùng rác và khôi phục** cho mẫu phiếu, đợt, tệp | Tránh mất dữ liệu do thao tác nhầm |
| 12 | **Trợ giúp ngay trong màn hình**, kèm ví dụ số | Người mới dùng được ngay |

---

## 7. Các màn hình chính

```
┌ Thanh bên ─────────────┐
│ Tổng quan (dashboard)  │  ← biểu đồ toàn trường, cảnh báo, đợt đang xử lý
│ Đợt khảo sát           │  ← danh sách, trạng thái, nút "Tạo đợt"
│   └ Chi tiết đợt       │     Tabs: Dữ liệu | Kiểm tra | Kết quả | Ý kiến | Báo cáo PDF | Nhật ký
│ Mẫu phiếu              │  ← danh sách, trình soạn thảo, phiên bản, xem trước
│ Cách tính điểm         │  ← hồ sơ cách tính, mô phỏng & so sánh
│ Mẫu báo cáo            │  ← thứ tự trang, tiêu đề, biểu đồ, chân trang
│ Tệp đính kèm           │  ← thư viện tệp, xem trước
│ Danh mục               │  ← đơn vị, giáo viên/giảng viên
│ Cài đặt                │  ← thư mục dữ liệu, sao lưu/khôi phục, nút "Tắt phần mềm"
└────────────────────────┘
```

Luồng làm việc của một đợt:

```
Chọn mẫu phiếu → Chọn hồ sơ cách tính → Tải Excel & ghép cột → Xem lỗi & xác nhận
→ Tính điểm → Xem kết quả, dashboard, kiểm duyệt ý kiến → Chọn mẫu báo cáo & tệp đính kèm
→ Xem trước 1 người → Duyệt → Xuất hàng loạt → Tải ZIP / mở thư mục kết quả
```

---

## 8. API nội bộ (trình duyệt ↔ backend, chỉ qua 127.0.0.1)

| Nhóm | Ví dụ endpoint |
|---|---|
| Mẫu phiếu | `GET/POST /api/mau-phieu`, `POST /api/mau-phieu/{id}/phien-ban`, `GET /api/phien-ban-mau/{id}/xem-truoc.pdf`, `POST /api/mau-phieu/nhap-excel` |
| Mẫu Excel nhập liệu | `GET /api/phien-ban-mau/{id}/mau-excel.xlsx?kem_danh_muc=true`, `GET/POST /api/phien-ban-mau/{id}/bo-ghep-cot` |
| Kiểm tra khớp cột | `POST /api/dot/{id}/tep-du-lieu/kiem-tra-cot` (trả bảng đối chiếu và trạng thái từng cột), `GET /api/tep-du-lieu/{id}/tep-loi.xlsx` |
| Cách tính | `GET/POST /api/cach-tinh`, `POST /api/cach-tinh/mo-phong` |
| Đợt | `POST /api/dot`, `POST /api/dot/{id}/tep-du-lieu`, `POST /api/dot/{id}/ghep-cot`, `POST /api/dot/{id}/tinh-diem`, `POST /api/dot/{id}/duyet` |
| Kết quả | `GET /api/dot/{id}/ket-qua?cap=ca-nhan` (hoặc `don-vi`, `truong`), `GET /api/dot/{id}/y-kien`, `PATCH /api/y-kien/{id}` |
| Báo cáo | `GET /api/dot/{id}/xem-truoc/{nguoi_id}.pdf`, `POST /api/dot/{id}/xuat-pdf` → `viec_id`, `GET /api/viec/{viec_id}`, `POST /api/viec/{viec_id}/huy`, `GET /api/lan-xuat/{id}/tai.zip` |
| Tệp đính kèm | `POST /api/tep-dinh-kem`, `GET /api/tep-dinh-kem/{id}/xem-truoc` |
| Danh mục | `GET/POST /api/don-vi`, `GET/POST /api/nguoi-duoc-danh-gia`, `POST /api/nguoi-duoc-danh-gia/nhap-excel` |
| Hệ thống | `POST /api/he-thong/sao-luu`, `POST /api/he-thong/khoi-phuc`, `POST /api/he-thong/mo-thu-muc`, `POST /api/he-thong/tat`, `GET/PUT /api/cai-dat` |

---

## 9. Cấu trúc mã nguồn

```
KhaoSat/
├─ ung_dung/
│  ├─ __main__.py         ← khởi động: kiểm tra đã chạy chưa, nâng cấp CSDL, sao lưu, chạy uvicorn, mở trình duyệt
│  ├─ core/               ← chuyển từ khaosat/ hiện tại: du_lieu, tinh_diem, dinh_dang
│  │  └─ pdf/             ← ReportLab: bang_diem, bieu_do, y_kien, mau_phieu + ghép pypdf
│  ├─ kho/                ← SQLAlchemy models + truy vấn + script nâng cấp CSDL
│  ├─ dich_vu/            ← đợt, nhập dữ liệu, tính điểm, đính kèm, sao lưu, nhật ký, việc nền
│  ├─ api/                ← router FastAPI
│  ├─ static/             ← frontend đã build (sinh từ frontend/)
│  └─ cli.py              ← công cụ dòng lệnh (khaosat.py hiện tại) dùng chung lõi
├─ frontend/              ← mã nguồn React (chỉ cần trên máy phát triển)
├─ tests/
│  ├─ fixtures/           ← dữ liệu giả lập ẩn danh + script sinh
│  └─ golden/             ← kết quả chuẩn đã duyệt (JSON, văn bản PDF, ảnh trang)
├─ docs/
│  ├─ dac_ta/             ← TINH_DIEM.md, BAO_CAO_PDF.md, GIAO_DIEN.md, DU_LIEU.md
│  ├─ adr/                ← quyết định kiến trúc
│  └─ NHAT_KY_TRIEN_KHAI.md
├─ scripts/kiem_tra.py    ← lệnh kiểm tra duy nhất (mục 10.4)
├─ AGENTS.md, CLAUDE.md   ← hướng dẫn cho AI Agent
├─ khoi_dong.bat, tao_loi_tat.bat
├─ requirements.txt       ← thư viện chạy (ghim phiên bản)
└─ requirements-dev.txt   ← thư viện phát triển/kiểm thử
```

---

## 10. Triển khai bằng AI Agent

Toàn bộ mã nguồn, kiểm thử và tài liệu kỹ thuật do **AI Agent** viết. Con người (Phòng Thanh tra) giữ ba vai trò: **cung cấp yêu cầu, duyệt tại các cổng, và quyết định nghiệp vụ**. Thiết kế trong tài liệu này được điều chỉnh để agent làm việc hiệu quả và kiểm chứng được:

- Mọi quy tắc đều được **viết thành đặc tả và test**, không để ngầm hiểu.
- Công việc được chia thành **nhiệm vụ nhỏ**, mỗi nhiệm vụ có tiêu chí nghiệm thu chạy tự động.
- Có **một lệnh kiểm tra duy nhất** mà agent phải chạy qua trước khi báo xong.
- Có **cổng duyệt** để con người kiểm tra những gì máy không tự đánh giá được, như bố cục PDF, cách hiển thị và sự đúng đắn nghiệp vụ.

### 10.1. Nguyên tắc làm việc

1. **Đặc tả trước, code sau.** Quy tắc tính điểm, bố cục PDF và luồng màn hình phải có trong `docs/dac_ta/` và có test, trước khi viết chức năng.
2. **Nhiệm vụ nhỏ, độc lập, kiểm chứng được.** Mỗi nhiệm vụ (mục 10.6) gói gọn trong một phiên làm việc, chạm ít tệp, có test riêng, commit riêng.
3. **Tự kiểm tra trước khi báo xong.** Agent chỉ báo hoàn thành khi lệnh `python scripts/kiem_tra.py` qua hết (mục 10.4), và phải báo cả phần chưa làm được.
4. **Không đoán nghiệp vụ.** Gặp điểm chưa rõ thì dừng và hỏi (mục 10.8); không tự chọn công thức.
5. **Ghi lại để phiên sau làm tiếp.** Mỗi phiên kết thúc bằng việc cập nhật `docs/NHAT_KY_TRIEN_KHAI.md`: đã làm gì, quyết định nhỏ nào, việc còn dở, câu hỏi mở.
6. **Không dùng dữ liệu thật để phát triển.** Agent dùng dữ liệu giả lập trong `tests/fixtures/`. Dữ liệu thật chỉ dùng để đối chiếu ở cổng duyệt, trên máy của Phòng; không commit, không chép vào log, không đưa ra ngoài.

### 10.2. Các tệp hướng dẫn và đặc tả trong kho mã

| Tệp | Nội dung | Ai cập nhật |
|---|---|---|
| `AGENTS.md` (và `CLAUDE.md` trỏ tới nó) | Mục tiêu dự án; lệnh cài đặt, chạy, kiểm tra; quy ước bắt buộc (mục 10.3); điều cấm; khi nào phải dừng hỏi | Agent đề xuất, người duyệt |
| `docs/dac_ta/TINH_DIEM.md` | Công thức từng mức (dòng, VĐ, TBC, cá nhân, đơn vị, trường), mỗi tham số cách tính, quy tắc làm tròn. **Mỗi ví dụ số trong tệp này đều có test tương ứng** | Người duyệt mọi thay đổi |
| `docs/dac_ta/MAU_EXCEL.md` | Cấu trúc tệp mẫu Excel (các sheet, khóa, thả xuống, `_CauHinh`); cách tính mã cấu trúc cột; **quy tắc chuẩn hóa và so khớp tên cột**; bảng trạng thái cột và trường hợp nào chặn hay cảnh báo | Người duyệt |
| `docs/dac_ta/BAO_CAO_PDF.md` | Bố cục từng trang: khổ giấy, lề, font, cỡ chữ, màu, độ rộng cột, cách xuống dòng, tiêu đề có biến; ảnh tham chiếu từ `DuongThanhNam1.pdf` | Người duyệt ở Cổng 1 |
| `docs/dac_ta/GIAO_DIEN.md` | Danh sách màn hình, luồng thao tác, trạng thái trống/lỗi/đang tải, toàn bộ chuỗi tiếng Việt | Agent viết, người duyệt |
| `docs/dac_ta/DU_LIEU.md` | Lược đồ SQLite, quy tắc phiên bản/khóa, quy tắc nâng cấp CSDL | Agent |
| `docs/adr/NNN-*.md` | Quyết định kiến trúc, mỗi tệp một quyết định (ví dụ: chọn ReportLab, chọn SQLite) | Agent, người duyệt khi đổi |
| `docs/NHAT_KY_TRIEN_KHAI.md` | Nhật ký các phiên: việc đã làm, việc dở, câu hỏi mở | Agent, mỗi phiên |
| `tests/fixtures/` | Dữ liệu giả lập ẩn danh cho 3 mẫu phiếu và script sinh dữ liệu | Agent |
| `tests/golden/` | Kết quả chuẩn đã được người duyệt: số liệu JSON, văn bản trích từ PDF, ảnh trang PDF | Agent tạo, người duyệt khi thay đổi |

### 10.3. Quy ước bắt buộc

| Mục | Quy ước |
|---|---|
| Tên trong mã | Khái niệm nghiệp vụ dùng **tiếng Việt không dấu** như mã hiện có (`tinh_diem`, `nhom_vd`, `so_phieu`); thuật ngữ kỹ thuật giữ tiếng Anh (`router`, `model`, `hook`) |
| Chuỗi giao diện | Tiếng Việt có dấu, gom vào một tệp `frontend/src/ngon_ngu/vi.ts`; không viết chuỗi rải rác trong component |
| Phiên bản thư viện | Ghim chính xác: `requirements.txt` dùng `==`; frontend dùng `package-lock.json`. **Chỉ dùng thư viện trong danh sách mục 3**; thêm thư viện mới phải hỏi |
| Kiểu dữ liệu | Python có type hint, kiểm bằng `mypy` ở mức cơ bản; TypeScript bật `strict` |
| Định dạng, lint | Python: `ruff check` + `ruff format`; frontend: `eslint` + `prettier` |
| API | FastAPI sinh OpenAPI → `npm run gen:api` sinh client TypeScript. Không viết tay kiểu dữ liệu trùng lặp ở frontend |
| Chạy cục bộ | Backend chỉ lắng nghe `127.0.0.1`. **Không gọi mạng khi chạy**: frontend không tải CDN, font, biểu tượng từ Internet; backend không dùng thư viện gọi HTTP ra ngoài. Có test tự động kiểm tra điều này |
| Khớp cột dữ liệu | **Không bao giờ tự ghép cột ngầm.** Việc tính điểm chỉ chạy khi mọi cột bắt buộc khớp chính xác hoặc đã được người dùng xác nhận ghép. Mọi đường nhập dữ liệu (giao diện, API, dòng lệnh) dùng chung một hàm kiểm tra khớp cột |
| Công thức tính điểm | Chỉ sửa khi có yêu cầu; phải cập nhật `TINH_DIEM.md`, test và golden cùng lúc, và báo rõ trong tóm tắt |
| Tương thích | Công cụ dòng lệnh hiện có vẫn chạy; **14 test cũ của lõi phải luôn qua** |
| Git | Làm trên nhánh `phat-trien`; mỗi nhiệm vụ một commit với tiêu đề `[T1.3] Mô tả ngắn`; không commit dữ liệu thật, tệp `.db`, thư mục `ket_qua/` |
| Tệp của người dùng | Không sửa, xóa hay ghi đè tệp ngoài kho mã hoặc các tệp dữ liệu `data_*.xlsx`; muốn thử nghiệm thì làm trên bản sao |

### 10.4. Định nghĩa "Hoàn thành" và lệnh kiểm tra duy nhất

Một nhiệm vụ chỉ được coi là xong khi `python scripts/kiem_tra.py` chạy qua các bước sau:

| Bước | Nội dung |
|---|---|
| 1. Lint và định dạng | `ruff check`, `ruff format --check`, `mypy`; `eslint`, `tsc --noEmit` |
| 2. Test backend | `pytest`: lõi tính điểm (gồm 14 test cũ), API (`TestClient`, CSDL SQLite tạm), PDF (so với golden) |
| 3. Test frontend | `vitest` + React Testing Library cho component và hook |
| 4. Build | `npm run build`, chép bản build vào `ung_dung/static/` |
| 5. Chạy thử đầu-cuối | Khởi động backend ở cổng ngẫu nhiên → `/api/suc-khoe` → tạo mẫu phiếu từ fixture → nhập Excel fixture → tính điểm → xuất PDF cho một người. Kiểm tra số trang, tên người, điểm TBC so với golden, và không có kết nối mạng nào ngoài 127.0.0.1 |
| 6. Tài liệu | Cập nhật đặc tả liên quan và `NHAT_KY_TRIEN_KHAI.md` |

Khi báo xong, agent liệt kê: tệp đã đổi, test đã thêm, kết quả lệnh kiểm tra, **những gì chưa kiểm chứng được** (ví dụ "chưa xem bằng mắt trên màn hình nhỏ"), và câu hỏi mở.

### 10.5. Agent tự kiểm chứng được gì, phần nào cần người

| Hạng mục | Agent tự kiểm chứng | Cần người duyệt |
|---|---|---|
| Số liệu tính điểm | Test với ví dụ tính tay và golden JSON; so với kết quả công cụ dòng lệnh trên cùng dữ liệu | Đúng ý nghĩa nghiệp vụ (Cổng 2, 3) |
| Báo cáo PDF | Trích văn bản bằng **pypdf**; dựng ảnh từng trang bằng **pypdfium2** (chỉ dùng khi phát triển, không cần trình duyệt) rồi tự xem và so với ảnh golden | Bố cục, thẩm mỹ, đúng mẫu của Phòng (Cổng 1, 4) |
| API | Test tự động toàn bộ endpoint | Không cần |
| Giao diện | Test component; kiểm tra luồng bằng test tích hợp. *Tùy chọn:* Playwright **chỉ trong môi trường phát triển** để chụp ảnh màn hình (không đưa vào phần mềm giao cho người dùng) | Thao tác có thuận tiện không, chữ có rõ không (các cổng) |
| Chạy cục bộ, không mạng | Test chặn kết nối ra ngoài trong bước chạy thử đầu-cuối | Chạy thử trên máy thật không nối mạng (Cổng 5) |

### 10.6. Kế hoạch theo giai đoạn và nhiệm vụ

Thứ tự đã tính sẵn các phụ thuộc. **🔒 Cổng** là điểm agent dừng chờ người duyệt, trước khi sang giai đoạn sau.

**Giai đoạn 0: Nền móng**

| Mã | Nhiệm vụ | Tiêu chí nghiệm thu tự động |
|---|---|---|
| T0.1 | Tạo nhánh và cấu trúc thư mục mới; `AGENTS.md`; ghim phiên bản thư viện; khung `scripts/kiem_tra.py` | Lệnh kiểm tra chạy được (dù còn ít bước) |
| T0.2 | Chuyển `khaosat/` vào `ung_dung/core/`; giữ `khaosat.py` chạy qua lõi mới | 14 test cũ qua; CLI chạy được trên fixture |
| T0.3 | Viết `TINH_DIEM.md` từ [HUONG_DAN_SU_DUNG.md](HUONG_DAN_SU_DUNG.md) mục 4; script sinh fixture ẩn danh cho 3 mẫu phiếu; golden JSON | Mỗi ví dụ trong đặc tả có test tương ứng |
| T0.4 | **4 trang PDF bằng ReportLab** (bảng điểm, biểu đồ, ý kiến, mẫu phiếu), font Noto đi kèm; ghép tệp bằng pypdf; viết `BAO_CAO_PDF.md` | Golden văn bản khớp; ảnh trang được tạo để người duyệt; tiếng Việt hiển thị đúng |
| T0.5 | Khung FastAPI: SQLite, nâng cấp CSDL theo `user_version`, `/api/suc-khoe`, phục vụ tệp tĩnh, việc nền, nút tắt; lệnh khởi động tự mở trình duyệt và tự chọn cổng trống | Test API qua; chạy thử đầu-cuối khởi động và tắt được |
| T0.6 | Khung React: Vite, Ant Design `vi_VN`, bố cục thanh bên, router, sinh client từ OpenAPI | Build qua; test component khung qua |
| T0.7 | Thư mục Python di động, `khoi_dong.bat`, `tao_loi_tat.bat` | Chạy thử đầu-cuối bằng chính Python di động |

🔒 **Cổng 1:** người duyệt ảnh 4 trang PDF (so với `DuongThanhNam1.pdf`) và bấm thử lối tắt mở phần mềm.

**Giai đoạn 1: Cấu hình**

| Mã | Nhiệm vụ | Tiêu chí nghiệm thu tự động |
|---|---|---|
| T1.1 | Danh mục đơn vị (cây) và người được đánh giá: model, API, màn hình, nhập từ Excel | Test API và nhập Excel fixture |
| T1.2 | Mẫu phiếu và phiên bản (khóa khi đã dùng): model, API; nhập/xuất định nghĩa Excel tương thích `mau_phieu/*.xlsx` | Nhập rồi xuất lại 3 tệp mẫu hiện có thì ra định nghĩa tương đương; sửa phiên bản đã khóa bị từ chối |
| T1.3 | Trình soạn mẫu phiếu: cây nhóm/tiêu chí kéo thả, thang điểm, câu hỏi mở, xem trước PDF, so sánh phiên bản | Test component; xem trước trả về PDF hợp lệ |
| T1.4 | Hồ sơ cách tính: model, API, màn hình; hiện công thức bằng lời | Câu công thức sinh ra khớp ví dụ trong `TINH_DIEM.md` |
| T1.5 | Nạp sẵn 3 mẫu phiếu hiện có khi khởi tạo CSDL | CSDL mới có đủ 3 mẫu phiếu hợp lệ |
| T1.6 | **Xuất mẫu Excel nhập liệu theo cấu hình** (mục 6.1 C1), phát triển từ lệnh `tao-file-du-lieu` hiện có; viết `MAU_EXCEL.md`; hàm kiểm tra khớp cột dùng chung. **Siết lại quy tắc hiện có trong `khaosat/du_lieu.py`**: hiện hàm này tự chấp nhận cột "TC1" hoặc "1" thay nhau mà không báo; theo quy tắc mới, trường hợp đó phải hiện trạng thái ⚠️ hoặc cần xác nhận | Mẫu xuất ra, điền fixture rồi tải lên lại thì khớp 100% cột và nhận đúng phiên bản; sửa một tiêu đề thì bị phát hiện; ô điểm chỉ nhận giá trị trong thang |

🔒 **Cổng 2:** người duyệt 3 mẫu phiếu, các hồ sơ cách tính, và **mở thử mẫu Excel nhập liệu** của từng mẫu phiếu bằng Excel.

**Giai đoạn 2: Dữ liệu và kết quả**

| Mã | Nhiệm vụ | Tiêu chí nghiệm thu tự động |
|---|---|---|
| T2.1 | Thành phần giao diện "việc nền": thanh tiến độ, nút Hủy, thông báo lỗi | Test hủy việc giữa chừng |
| T2.2 | Wizard nhập Excel 6 bước (mục 6.1 C2): nhận diện cấu hình, bảng đối chiếu cột, ghép cột thủ công và bộ ghép cột, kiểm tra giá trị, xuất tệp lỗi, khớp tên bằng RapidFuzz, phát hiện phiếu trùng | Bộ fixture "tệp sai cột" (thiếu cột, thừa cột, đổi tên, trùng tên, sai phiên bản, tệp kiểu Google Forms) cho đúng trạng thái từng cột và **chặn hay cho phép đúng quy tắc**; fixture có lỗi giá trị được phát hiện đủ và đúng dòng |
| T2.3 | Đợt khảo sát: tính điểm, lưu `KetQua` | Kết quả khớp golden và khớp công cụ dòng lệnh |
| T2.4 | Màn hình kết quả (dòng/cá nhân/đơn vị/trường) và ý kiến (tìm, gắn nhãn, ẩn) | Ý kiến bị ẩn không xuất hiện trong PDF |

🔒 **Cổng 3:** người chạy một đợt bằng dữ liệu thật trên máy của Phòng và đối chiếu số liệu với cách làm cũ.

**Giai đoạn 3: Báo cáo PDF**

| Mã | Nhiệm vụ | Tiêu chí nghiệm thu tự động |
|---|---|---|
| T3.1 | Mẫu báo cáo: thứ tự trang, tiêu đề có biến, cấu hình biểu đồ Cá nhân–Khoa–Trường, chân trang, đánh số trang | Golden PDF cho từng tổ hợp cấu hình chính |
| T3.2 | Thư viện tệp đính kèm (PDF, ảnh → PDF); cấu hình theo đợt: vị trí, phạm vi, thứ tự | Số trang và thứ tự trang đúng với từng phạm vi |
| T3.3 | Xuất hàng loạt chạy nền; thư mục theo đơn vị; ZIP; gộp PDF theo đơn vị; dấu chìm "BẢN NHÁP"; mở thư mục kết quả | 300 PDF giả lập xuất xong trong ngưỡng thời gian; hủy giữa chừng không để lại tệp hỏng |

🔒 **Cổng 4:** người duyệt bộ PDF hoàn chỉnh của một đợt.

**Giai đoạn 4: Quản lý và nghiệm thu**

| Mã | Nhiệm vụ | Tiêu chí nghiệm thu tự động |
|---|---|---|
| T4.1 | Quy trình trạng thái đợt; khóa sau duyệt; tính lại phải ghi lý do; nhật ký thao tác | Thao tác sửa trên đợt đã duyệt bị từ chối và được ghi nhật ký |
| T4.2 | Dashboard (ECharts) và cảnh báo | Số liệu dashboard khớp bảng kết quả |
| T4.3 | Sao lưu tự động/khôi phục; xuất/nhập gói dữ liệu; sao chép đợt; thùng rác | Sao lưu → xóa → khôi phục ra CSDL giống hệt |
| T4.4 | Trợ giúp trong màn hình; cập nhật `HUONG_DAN_SU_DUNG.md` cho phần mềm web | Mọi tham số cách tính có mục trợ giúp |

🔒 **Cổng 5:** nghiệm thu trên máy thật không nối mạng, chạy một đợt từ đầu đến cuối.

**Giai đoạn 5 (tùy chọn):** mô phỏng/so sánh cách tính, biểu thức tùy biến, xu hướng nhiều năm, biểu đồ radar/theo VĐ, khai báo đủ 13 loại phiếu.

### 10.7. Việc của con người

| Khi nào | Việc |
|---|---|
| Trước khi bắt đầu | Cung cấp mẫu báo cáo chuẩn (`DuongThanhNam1.pdf` đã có); bổ sung dần mẫu phiếu PDF của 13 loại; xác nhận agent được dùng Internet trên máy phát triển để tải thư viện |
| Trong lúc triển khai | Trả lời câu hỏi nghiệp vụ khi agent dừng hỏi; duyệt thay đổi đặc tả tính điểm |
| Tại 5 cổng | Duyệt theo danh sách kiểm tra agent chuẩn bị sẵn cho từng cổng; ghi nhận xét vào `NHAT_KY_TRIEN_KHAI.md` hoặc nói trực tiếp với agent |
| Đối chiếu dữ liệu thật | Chạy trên máy của Phòng (Cổng 3, 5); dữ liệu thật không cần đưa cho agent xử lý trong quá trình phát triển |

### 10.8. Khi nào agent phải dừng lại và hỏi

- Quy tắc nghiệp vụ hoặc công thức chưa rõ, hoặc các tài liệu mâu thuẫn nhau.
- Cần sửa đặc tả hoặc golden đã được duyệt, hoặc một thay đổi làm **số liệu tính ra khác đi**.
- Cần thêm thư viện ngoài danh sách đã chốt, hoặc đổi công nghệ.
- Thao tác có thể làm mất dữ liệu: xóa, ghi đè tệp của người dùng, đổi lược đồ CSDL mà không có bước nâng cấp.
- Đến một cổng duyệt.
- Một test cũ không qua mà không rõ nguyên nhân. Không được sửa test cho qua.

---

## 11. Rủi ro và cách xử lý

| Rủi ro | Cách xử lý |
|---|---|
| **Tệp Excel không khớp cấu hình dẫn đến tính sai** (thiếu cột, đổi tên cột, dùng mẫu của phiên bản cũ, ghép nhầm cột) | Mẫu Excel sinh từ cấu hình, có sheet `_CauHinh` để nhận diện; kiểm tra khớp cột chặt và chặn khi thiếu cột bắt buộc; ghép thủ công phải xác nhận từng cột; bộ fixture "tệp sai cột" trong test |
| **Agent hiểu sai nghiệp vụ** | Đặc tả và ví dụ số trước khi code; golden test; cổng duyệt nghiệp vụ (Cổng 2, 3) |
| **Agent "sửa test cho qua"** hoặc thay đổi số liệu ngầm | Golden do người duyệt; mọi thay đổi golden phải báo rõ; quy tắc dừng hỏi (mục 10.8) |
| **Mất ngữ cảnh giữa các phiên** | `AGENTS.md`, đặc tả, ADR, `NHAT_KY_TRIEN_KHAI.md`; nhiệm vụ nhỏ có mã rõ ràng |
| **Dùng sai API thư viện** (nhớ nhầm phiên bản) | Ghim phiên bản; lint, type check và test chạy mỗi nhiệm vụ |
| **Giao diện thiếu nhất quán** khi làm qua nhiều phiên | Chỉ dùng thành phần Ant Design và một tệp chuỗi tiếng Việt chung; đặc tả `GIAO_DIEN.md`; duyệt ở các cổng |
| **Agent không tự thấy được giao diện** | Test component; ảnh chụp màn hình bằng Playwright khi phát triển (tùy chọn); người duyệt ở cổng |
| Lộ dữ liệu đánh giá thật | Phát triển bằng fixture ẩn danh; `.gitignore` chặn dữ liệu thật; đối chiếu dữ liệu thật chỉ trên máy của Phòng |
| Máy hỏng hoặc mất dữ liệu (chỉ có một máy) | Tự sao lưu mỗi lần khởi động; khuyến nghị sao thư mục `sao_luu\` ra ổ khác hoặc USB định kỳ |
| Cổng 8765 bị phần mềm khác dùng | Tự chọn cổng trống và mở trình duyệt đúng cổng |
| Bố cục PDF ReportLab chưa giống mẫu ở lần đầu | Làm ngay ở T0.4, có ảnh trang để duyệt tại Cổng 1 trước khi làm phần khác |
| Font tiếng Việt khác nhau giữa các máy | Đưa font Noto (giấy phép OFL) vào thư mục phần mềm |
| Tường lửa Windows hỏi quyền khi chạy backend | Chỉ lắng nghe `127.0.0.1` nên thường không hỏi; nếu hỏi, chọn không cho phép mạng công cộng |

---

## 12. Các quyết định đã chốt (06/12/2026)

| # | Vấn đề | Quyết định | Hệ quả cho thiết kế |
|---|---|---|---|
| 1 | Số máy cài đặt | **Chỉ một máy** | Một người dùng, một CSDL SQLite; không cần đồng bộ hay gộp dữ liệu giữa các máy. "Xuất/nhập gói dữ liệu" chỉ dùng khi thay máy |
| 2 | Python trên máy | **Python di động đi kèm thư mục phần mềm** | Máy người dùng không cần cài Python; agent chuẩn bị sẵn thư mục `python\` (mục 4) |
| 3 | Giao diện | **React** (+ TypeScript, Ant Design, ECharts) | Node.js chỉ cần trên máy phát triển; bản build đưa sẵn vào `ung_dung\static\` |
| 4 | Tệp đính kèm | **PDF và ảnh là đủ** | Không hỗ trợ DOCX; không phụ thuộc Microsoft Office |
| 5 | Người triển khai | **AI Agent** | Đặc tả và golden test trước khi code; nhiệm vụ nhỏ có tiêu chí tự động; 5 cổng duyệt của con người (mục 10) |

Các vấn đề nghiệp vụ còn mở (tên nhóm VĐ của phiếu giảng viên ĐH, nhóm Cơ sở vật chất có tính TBC không, danh sách đủ 13 loại phiếu…) xem [THIET_KE_BO_CONG_CU.md](THIET_KE_BO_CONG_CU.md) mục 8. Những vấn đề này có thể chốt dần trong giai đoạn 1, vì phần mềm cho phép cấu hình mà không cần sửa code.
