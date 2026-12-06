"""Đường dẫn và thiết lập chung của ứng dụng."""

from __future__ import annotations

import os
from pathlib import Path

PHIEN_BAN_UNG_DUNG = "0.1.0-prototype"
GOC_UNG_DUNG = Path(__file__).resolve().parent
THU_MUC_STATIC = GOC_UNG_DUNG / "static"
THU_MUC_MAU_MAC_DINH = GOC_UNG_DUNG / "mau_phieu_mac_dinh"
CONG_MAC_DINH = 8765


class ThuMuc:
    """Thư mục dữ liệu (đổi được bằng biến môi trường KHAOSAT_DU_LIEU, dùng cho kiểm thử)."""

    def __init__(self, goc: Path):
        self.goc = goc
        self.db = goc / "khaosat.db"
        self.tep_goc = goc / "tep_goc"
        self.cho = goc / "tep_goc" / "_cho_xac_nhan"
        self.dinh_kem = goc / "dinh_kem"
        self.ket_qua = goc / "ket_qua"
        self.sao_luu = goc / "sao_luu"

    def tao(self) -> None:
        for p in (self.goc, self.tep_goc, self.cho, self.dinh_kem, self.ket_qua, self.sao_luu):
            p.mkdir(parents=True, exist_ok=True)


def thu_muc_mac_dinh() -> ThuMuc:
    goc = os.environ.get("KHAOSAT_DU_LIEU")
    return ThuMuc(Path(goc) if goc else GOC_UNG_DUNG.parent / "du_lieu")
