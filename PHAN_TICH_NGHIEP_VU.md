# Phân tích nghiệp vụ: Khảo sát phản hồi các bên liên quan

*Cập nhật: 06/12/2026. Dữ liệu tham chiếu: năm học 2025–2026.*

## 1. Mục đích

Đây là công cụ của **Phòng Thanh tra** (Trường THPT Chuyên KHTN). Nó tổng hợp **phiếu lấy ý kiến của người học** về giáo viên và xuất **báo cáo PDF riêng cho từng giáo viên**. Công cụ dùng chung cho nhiều loại khảo sát, mỗi loại có một file config riêng:

| Config | Đối tượng được đánh giá | Người đánh giá | "Đơn vị" để so sánh |
|---|---|---|---|
| [config_GV_HighSch.json](config_GV_HighSch.json) | Giáo viên bộ môn (trường Chuyên) | Học sinh | Bộ môn (Toán Đại, Vật lý…) + Học kỳ |
| [config_GVCN_HighSch.json](config_GVCN_HighSch.json) / [config_GVCN.json](config_GVCN.json) | Giáo viên chủ nhiệm | Học sinh | Lớp |
| [config_LecUni.json](config_LecUni.json) | Giảng viên đại học | Sinh viên | Khoa, lớp học phần, năm học, học kỳ |

## 2. Quy trình

```
Google Form → Excel (sheet "TongHop": mỗi dòng là 1 phiếu, cột TC1..TCn điểm 1–5)
   │
   ▼  Bước 1: python main2.py <config.json>
   ├─ File summary (.xlsx): sheet TongHop + 1 sheet cho mỗi Bộ môn/Lớp, kèm dòng trung bình có trọng số
   ├─ records.xlsx: 1 sheet cho mỗi giáo viên
   └─ records_html/: mỗi giáo viên có 2 file HTML (bảng điểm, biểu đồ so sánh)
   │
   ▼  Bước 2: node main.js
   └─ pdf_records/<Tên_GV>.pdf = trang bảng điểm + trang biểu đồ + mẫu phiếu khảo sát đính kèm
```

### Quy tắc tính điểm (trong [main2.py](main2.py))

- **Thang Likert 5 mức**: 1 = Hoàn toàn không đồng ý … 5 = Hoàn toàn đồng ý.
- **Gom nhóm** theo `groupby_cols`, ví dụ (Giáo viên, Bộ môn, Học kỳ). Mỗi nhóm có: số phiếu, điểm TB của từng tiêu chí, `TB VĐx` cho từng nhóm tiêu chí ("vấn đề") khai báo trong config, và `TB_Chung`.
- **Bảng điểm của giáo viên** có thêm 2 dòng so sánh: "Điểm TB Bộ môn" và "Điểm TB Trường".
- **Biểu đồ cột** so sánh 3 mức điểm: Giáo viên, Bộ môn/Lớp và Trường, trên thang 0–5.

### Quy mô dữ liệu 2025–2026

- **Giáo viên bộ môn**: 7.722 phiếu, 97 giáo viên, 11 bộ môn, 16 tiêu chí, có 1 cột nhận xét tự do.
- **Giáo viên chủ nhiệm**: 213 phiếu, 33 giáo viên / 33 lớp, 18 tiêu chí.

## 3. Các vấn đề nghiệp vụ phát hiện được

### 🔴 Nghiêm trọng: báo cáo sai nội dung

1. **Báo cáo GVCN đang in sai tên nhóm tiêu chí.** Mẫu phiếu GVCN ([additional/3374_Mauphieu_GVCN_TruongChuyen.pdf](additional/3374_Mauphieu_GVCN_TruongChuyen.pdf)) gồm 4 phần:

   | Phần | Câu | Nội dung |
   |---|---|---|
   | Phần 1 | 1–2 | Giờ sinh hoạt lớp hàng tuần của thầy, cô chủ nhiệm |
   | Phần 2 | 3–13 | Việc quan tâm của thầy, cô chủ nhiệm |
   | Phần 3 | 14–15 | Mức độ tương tác giữa giáo viên chủ nhiệm với học sinh |
   | Phần 4 | 16–18 | Đánh giá chung |

   Các file HTML/PDF đã sinh ra lại ghi "VĐ1: Hoạt động giảng dạy", "VĐ2: Nội dung giảng dạy"…, tức là tên nhóm của phiếu giáo viên bộ môn. Đã kiểm tra trực tiếp trong `records_html/Hoàng_Lê_Lan.html`.

2. **Các config bị lẫn với nhau:**
   - [config_GVCN_HighSch.json](config_GVCN_HighSch.json): nhóm câu đúng (1–2 / 3–13 / 14–15 / 16–18) nhưng tên nhóm sai.
   - [config_GVCN.json](config_GVCN.json): cả nhóm câu (1–5 / 6–12 / 13–16 / 17–18) lẫn tên nhóm đều không khớp mẫu phiếu GVCN.
   - [config_GV_HighSch.json](config_GV_HighSch.json): mang tên nhóm của phiếu GVCN, khai báo câu tới 18, trong khi dữ liệu giáo viên bộ môn chỉ có TC1–TC16. Chạy config này sẽ lỗi `KeyError: TC17`. Riêng VĐ3 lại ghi "Kiểm tra và đánh giá" thay vì "Mức độ tương tác".
   - File summary GV 2025–2026 hiện có được tạo bằng cách chia nhóm 1–5 / 6–9 / 10–13 / 14–16, nên config hiện tại đã khác với config đã dùng để tạo ra nó.
   - **Cách chia nhóm đó cũng sai với mẫu phiếu GV bộ môn** ([additional/additional.pdf](additional/additional.pdf)): VĐ1 = câu 1–2 (Việc học tập của học sinh), VĐ2 = câu 3–10 (Việc giảng dạy của giáo viên), VĐ3 = câu 11–13 (Mức độ tương tác), VĐ4 = câu 14–16 (Kiểm tra đánh giá). Lỗi này có ở cả summary 2024–2025 lẫn 2025–2026.

3. **Ba mức điểm so sánh được tính theo ba cách khác nhau:**

   | Chỉ số | Vị trí | Cách tính |
   |---|---|---|
   | Điểm giáo viên (biểu đồ) | [main2.py:238](main2.py#L238) | Trung bình **có trọng số** theo số phiếu |
   | Điểm Bộ môn/Lớp (biểu đồ) | [main2.py:242](main2.py#L242) | Trung bình **không trọng số** của các dòng |
   | Điểm Trường (biểu đồ) | [main2.py:495](main2.py#L495) | TB có trọng số của từng tiêu chí, rồi lấy TB các tiêu chí đó |
   | Dòng "TB Trường" trong bảng | [main2.py:169](main2.py#L169) | Trung bình **không trọng số** |
   | Dòng "TB Bộ môn" trong bảng | [main2.py:184](main2.py#L184) | Trung bình **không trọng số** |

   **Hệ quả:** điểm "Trường" trong bảng và trên biểu đồ có thể khác nhau, và một nhóm chỉ có 1–2 phiếu lại nặng ngang nhóm có 22 phiếu.

### 🟠 Trung bình: phương pháp và ý nghĩa

4. **Mục so sánh "Bộ môn" vô nghĩa với GVCN.** Với GVCN, đơn vị so sánh là `Lớp`, mà mỗi giáo viên chủ nhiệm đúng 1 lớp. Vì vậy cột "Lớp" trên biểu đồ luôn bằng điểm của chính giáo viên. Ngoài ra nhãn "Điểm trung bình Bộ môn" bị viết cứng ([main2.py:185](main2.py#L185)), không lấy theo `faculty_alias`.
5. **Mẫu nhỏ:** 25% số GVCN chỉ có từ 2 phiếu trở xuống, có người chỉ 1 phiếu. Báo cáo không cảnh báo độ tin cậy. Cột "Số phiếu" còn bị **ẩn** khỏi báo cáo PDF.
6. **Chất lượng phiếu:** 57% phiếu giáo viên bộ môn (4.434/7.722) chấm **cùng một điểm cho cả 16 tiêu chí**. Có cả phiếu toàn 1 điểm hoặc toàn 3 điểm. Hiện không có quy tắc lọc nào. Lọc hay không là quyết định của Phòng Thanh tra, nhưng nên được ghi rõ trong báo cáo.
7. **1.550 nhận xét tự do** ("Nhận xét của em về phương pháp giảng dạy của giáo viên") bị bỏ qua hoàn toàn, không xuất hiện trong báo cáo.
8. **Gộp dữ liệu theo tên giáo viên:** hai người trùng họ tên sẽ bị gộp làm một. Tên sheet bị cắt còn 31 ký tự nên có thể bị trùng.

### 🟡 Vận hành

9. Đường dẫn mẫu phiếu đính kèm bị viết cứng trong [main.js:10](main.js#L10). Khi chạy báo cáo giáo viên bộ môn mà quên sửa, PDF sẽ đính kèm **mẫu phiếu GVCN**.
10. [main2.py:647](main2.py#L647) luôn xóa thư mục `./records_html` và `./pdf_records`, bất kể config khai báo thư mục nào. Kết quả của lần chạy trước sẽ mất nếu chưa sao lưu.
11. [README.txt](README.txt) hướng dẫn dùng `config_GVHighSch.json`, nhưng file này đã bị xóa.
12. Lỗi nhỏ ở [main2.py:593](main2.py#L593): đoạn này so sánh một chuỗi với danh sách đối tượng Worksheet nên luôn `continue`. Vì vậy độ rộng cột trong `records.xlsx` không bao giờ được chỉnh.
13. [app.py](app.py) là bản cũ, chia 3 nhóm cố định và đọc sheet `Xuly_TH`, không còn dùng. Nên xóa để tránh nhầm.

## 4. Đề xuất

### Việc nên làm trước

- Sửa tên nhóm trong config GVCN cho khớp mẫu phiếu rồi **sinh lại PDF GVCN 2025–2026**, vì các báo cáo đang có ghi sai tên nhóm tiêu chí.
- Tách riêng config GV bộ môn (16 tiêu chí) và config GVCN (18 tiêu chí).

### Cải tiến kỹ thuật

- **Chuẩn hóa cách tính điểm:** chọn một cách duy nhất, nên là trung bình có trọng số theo số phiếu, và dùng thống nhất cho Giáo viên, Bộ môn và Trường.
- **Đưa đường dẫn mẫu phiếu và thư mục output vào config**, để `main.js` đọc cùng một config với `main2.py`.
- Cập nhật [README.txt](README.txt) và xóa [app.py](app.py).

### Cần Phòng Thanh tra quyết định

- [ ] Có lọc phiếu chấm cùng một điểm cho mọi tiêu chí không?
- [ ] Có hiển thị số phiếu và đặt ngưỡng tối thiểu để công bố không?
- [ ] Có đưa các nhận xét tự do vào báo cáo không?
- [ ] Với GVCN, nên so sánh với mức nào thay cho "Lớp" (ví dụ trung bình khối hoặc toàn trường)?
