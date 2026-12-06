// Gọi API nội bộ (cùng gốc 127.0.0.1). Prototype: kiểu dữ liệu viết tay; bản chính thức sinh từ OpenAPI (gen:api).

export class LoiApi extends Error {
  chiTiet: string[];
  ma: number;
  constructor(thongBao: string, chiTiet: string[], ma: number) {
    super(thongBao);
    this.chiTiet = chiTiet;
    this.ma = ma;
  }
}

async function goi<T>(duongDan: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`/api${duongDan}`, init);
  if (!r.ok) {
    let thongBao = `Lỗi ${r.status}`;
    let chiTiet: string[] = [];
    try {
      const j = await r.json();
      if (j.thong_bao) thongBao = j.thong_bao;
      else if (typeof j.detail === "string") thongBao = j.detail;
      else if (Array.isArray(j.detail)) chiTiet = j.detail.map((d: { msg: string }) => d.msg);
      if (Array.isArray(j.chi_tiet)) chiTiet = j.chi_tiet;
    } catch {
      /* phản hồi không phải JSON */
    }
    throw new LoiApi(thongBao, chiTiet, r.status);
  }
  return r.json() as Promise<T>;
}

const json = (method: string, body: unknown): RequestInit => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const api = {
  get: <T>(p: string) => goi<T>(p),
  post: <T>(p: string, body: unknown = {}) => goi<T>(p, json("POST", body)),
  put: <T>(p: string, body: unknown) => goi<T>(p, json("PUT", body)),
  patch: <T>(p: string, body: unknown) => goi<T>(p, json("PATCH", body)),
  del: <T>(p: string) => goi<T>(p, { method: "DELETE" }),
  form: <T>(p: string, fd: FormData) => goi<T>(p, { method: "POST", body: fd }),
};

export const url = (p: string) => `/api${p}`;

// ---------------------------------------------------------------------------
// Kiểu dữ liệu
// ---------------------------------------------------------------------------

export interface MucThang { muc: number; nhan: string; gia_tri: number }
export interface Nhom { ma: string; ten: string; mau: string; trong_so: number; tinh_tbc: boolean; hien: boolean }
export interface TieuChi { stt: number; ma: string; noi_dung: string; nhom: string; trong_so: number; cot_du_lieu: string }
export interface DinhNghia {
  thong_tin: Record<string, string>;
  thang: MucThang[];
  nhom: Nhom[];
  tieu_chi: TieuChi[];
  cach_tinh: Record<string, string | number>;
}

export interface MauPhieuTomTat {
  id: number; ma: string; ten: string; so_phien_ban: number; so_dot: number;
  phien_ban_moi: { id: number; so: number; khoa: boolean; ma_cau_truc: string; so_tieu_chi: number; so_nhom: number; ngay_tao: string };
}
export interface PhienBanTomTat { id: number; so: number; khoa: boolean; ghi_chu: string; ma_cau_truc: string; ngay_tao: string }
export interface MauPhieuChiTiet { id: number; ma: string; ten: string; phien_ban: PhienBanTomTat[] }
export interface CotCauHinh { khoa: string; ten: string; loai: string[]; bat_buoc: boolean; mo_ta: string }
export interface PhienBan {
  id: number; mau_phieu_id: number; ma: string; so: number; khoa: boolean; ghi_chu: string; ngay_tao: string;
  ma_cau_truc: string; dinh_nghia: DinhNghia; canh_bao: string[]; cong_thuc: string[]; cot: CotCauHinh[];
}
export interface ThamSo {
  thong_tin: { khoa: string; nhan: string; bat_buoc: boolean; mac_dinh: string; huong_dan: string }[];
  cach_tinh: { khoa: string; nhan: string; mac_dinh: string | number; lua_chon: string[] | null; huong_dan: string }[];
}

export interface TepDuLieu {
  id: number; ten_goc: string; sheet: string; tu_mau: boolean; ngay_tai: string;
  thong_ke: Record<string, number>; so_loi: number; so_canh_bao: number; ghep_tay: number;
}
export interface DinhKemDot { id?: number; tep_id: number; vi_tri: string; pham_vi: string; gia_tri: string[]; thu_tu?: number }
export interface LanXuat { id: number; so_tep: number; trang_thai: string; thu_muc: string; ngay_tao: string; viec_id: number | null }
export interface Dot {
  id: number; ten: string; nam_hoc: string; hoc_ky: string; trang_thai: string; nhan_trang_thai: string; ngay_tao: string;
  mau_phieu: { id: number; ma: string; ten: string; phien_ban_id: number; phien_ban: number };
  cach_tinh: Record<string, string | number>; loc: Record<string, string[]>; dau_chim: boolean; danh_so_trang: boolean;
  ngay_tinh: string | null; so_nguoi: number | null; tbc_truong: number | null;
  cach_tinh_hieu_luc?: Record<string, string | number>; tep?: TepDuLieu[]; dinh_kem?: DinhKemDot[]; lan_xuat?: LanXuat[];
}

export interface GoiY { cot_tep: string; chi_so: number; diem: number; ly_do: string }
export interface DongDoiChieu {
  khoa: string; ten: string; loai: string[]; bat_buoc: boolean; mo_ta: string; trang_thai: string;
  cot_tep: string | null; chi_so: number | null; ghi_chu: string; goi_y: GoiY[];
}
export interface KetQuaKiemTraCot {
  tai_len_id: string; ten_goc: string; sheets: string[]; sheet: string; so_dong: number; tieu_de_tep: string[];
  nhan_dien: { tu_mau: boolean; chan: boolean; muc: "success" | "info" | "warning" | "error"; thong_bao: string };
  doi_chieu: { cot: DongDoiChieu[]; cot_thua: { ten: string; chi_so: number }[]; cho_phep: boolean; loi: string[]; canh_bao: string[] };
  duoc_nhap: boolean;
  bo_ghep_da_luu: { id: number; ten: string; anh_xa: Record<string, string> }[];
}
export interface KiemTraMuc { "Mức độ": string; "Tệp": string; "Dòng Excel": number | string; "Cột": string; "Nội dung": string }

export type BanGhi = Record<string, string | number | boolean | null>;
export interface KetQua {
  so_le: number; cot_chi_so: string[]; ten_cot: Record<string, string>; cot_dinh_danh: string[]; co_don_vi: boolean;
  nhan: Record<string, string>; diem_toi_da: number;
  nhom: { ma: string; ten: string; mau: string; khoa: string; hien: boolean; tieu_chi: string[] }[];
  dong: BanGhi[]; ca_nhan: BanGhi[]; don_vi: BanGhi[]; truong: BanGhi;
  kiem_tra: KiemTraMuc[]; thong_ke: Record<string, number>; ngay_tinh: string;
  hang: { SO_PHIEU: string; SO_PHIEU_TINH: string; DU_DIEU_KIEN: string; CA_NHAN: string; DON_VI: string };
}
export interface YKien { id: number; ca_nhan: string; don_vi: string; cau_hoi: string; kem: Record<string, string>; noi_dung: string; an: boolean }
export interface TepDinhKem { id: number; ten_goc: string; nhan: string; mo_ta: string; loai: string; so_trang: number; ngay_tai: string }
export interface Viec { id: number; loai: string; trang_thai: string; tien_do: number; thong_bao: string; ket_qua: Record<string, unknown> }
