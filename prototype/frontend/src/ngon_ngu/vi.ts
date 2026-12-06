// Chuỗi giao diện dùng chung (tiếng Việt). Bổ sung dần; không viết chuỗi rải rác cho các nhãn lặp lại.

export const vi = {
  tenPhanMem: "Khảo sát phản hồi",
  menu: {
    tongQuan: "Tổng quan",
    dot: "Đợt khảo sát",
    mauPhieu: "Mẫu phiếu",
    dinhKem: "Tệp đính kèm",
    caiDat: "Cài đặt",
  },
  trangThaiDot: { nhap: "Nháp", da_nhap: "Đã nhập", da_tinh: "Đã tính", da_duyet: "Đã duyệt" } as Record<string, string>,
  mauTrangThaiDot: { nhap: "default", da_nhap: "processing", da_tinh: "warning", da_duyet: "success" } as Record<string, string>,
  trangThaiCot: {
    khop: { nhan: "Khớp chính xác", bieuTuong: "✅", mau: "success" },
    khop_chuan_hoa: { nhan: "Khớp sau chuẩn hóa", bieuTuong: "⚠️", mau: "warning" },
    ghep_tay: { nhan: "Ghép thủ công", bieuTuong: "🔗", mau: "processing" },
    thieu: { nhan: "Thiếu", bieuTuong: "❌", mau: "error" },
    trung: { nhan: "Trùng", bieuTuong: "🔁", mau: "error" },
  } as Record<string, { nhan: string; bieuTuong: string; mau: string }>,
  loaiCot: {
    ca_nhan: "Cá nhân", don_vi: "Đơn vị", dinh_danh: "Định danh dòng", kem_y_kien: "Kèm ý kiến",
    y_kien: "Ý kiến", tieu_chi: "Tiêu chí",
  } as Record<string, string>,
  viTriDinhKem: { dau: "Đầu tệp", sau_bieu_do: "Sau biểu đồ", cuoi: "Cuối tệp" } as Record<string, string>,
  phamViDinhKem: { tat_ca: "Mọi người", don_vi: "Theo đơn vị", ca_nhan: "Người cụ thể" } as Record<string, string>,
  trangThaiViec: { cho: "Đang chờ", dang_chay: "Đang chạy", xong: "Hoàn tất", loi: "Lỗi", da_huy: "Đã hủy" } as Record<string, string>,
};
