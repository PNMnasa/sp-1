import os
import re
import sys


# ==============================================================================
# CÁC LỚP PHỤ (HELPER CLASSES) HỖ TRỢ TRÍCH XUẤT, XẾP HẠNG VÀ BÁO CÁO
# ==============================================================================
class BoTrichXuatRegex:
    """Lớp phụ chuyên trách trích xuất địa chỉ email, tên miền và giờ bằng re."""

    PATTERN_FROM = re.compile(r"^From\s+([\w.+-]+@([\w.-]+))\s+\w{3}\s+\w{3}\s+\d{1,2}\s+(\d{2}):\d{2}:\d{2}")

    @classmethod
    def trich_xuat_dong(cls, dong: str) -> tuple[str, str, str] | None:
        """
        Trả về tuple (dia_chi_email, ten_mien, gio) nếu dòng khớp mẫu 'From ... HH:MM:SS',
        ngược lại trả về None.
        """
        match = cls.PATTERN_FROM.match(dong)
        if not match:
            return None
        dia_chi = match.group(1).strip().lower()
        ten_mien = match.group(2).strip().lower()
        gio = match.group(3)
        return dia_chi, ten_mien, gio


class BoXepHangDictTuple:
    """Lớp phụ chuyên trách đếm tần suất bằng dict và xếp hạng bằng list of tuple."""

    def __init__(self):
        self.tan_suat: dict[str, int] = {}

    def them(self, khoa: str | None) -> None:
        if khoa:
            self.tan_suat[khoa] = self.tan_suat.get(khoa, 0) + 1

    def xep_hang_giam_dan(self) -> list[tuple[str, int]]:
        """Chuyển dict thành list các tuple (khoa, so_luong) và sắp xếp giảm dần theo số lượng."""
        danh_sach_tuple = [(k, v) for k, v in self.tan_suat.items()]
        danh_sach_tuple.sort(key=lambda item: item[1], reverse=True)
        return danh_sach_tuple

    def xep_hang_theo_khoa(self, dao_nguoc: bool = False) -> list[tuple[str, int]]:
        """Chuyển dict thành list các tuple (khoa, so_luong) và sắp xếp theo khóa (vd: giờ '00'..'23')."""
        danh_sach_tuple = [(k, v) for k, v in self.tan_suat.items()]
        danh_sach_tuple.sort(key=lambda item: item[0], reverse=dao_nguoc)
        return danh_sach_tuple


class BoDinhDangBaoCao:
    """Lớp phụ chuyên trách in bảng Top 10, phân bố theo giờ và đối chiếu sách PY4E."""

    @staticmethod
    def in_top_10_nguoi_gui(xep_hang_gui: list[tuple[str, int]], top_n=10) -> None:
        top_n = max(1, min(top_n, len(xep_hang_gui)))
        print(f"\n--- BẢNG TOP {top_n} NGƯỜI GỬI NHIỀU THƯ NHẤT ---")
        print(f"{'Hạng':<6} {'Địa chỉ email người gửi':<42} {'Số thư':>8}")
        print("-" * 60)
        for hang, (email, so_luong) in enumerate(xep_hang_gui[:top_n], start=1):
            print(f"{hang:<6} {email:<42} {so_luong:>8}")

    @staticmethod
    def in_phan_bo_theo_gio(danh_sach_gio: list[tuple[str, int]]) -> None:
        print("\n--- PHÂN BỐ SỐ LƯỢNG THƯ THEO GIỜ (00 - 23) ---")
        print(f"{'Giờ':<6} {'Số thư':>8}   {'Biểu đồ tần suất'}")
        print("-" * 60)
        max_count = max((so_luong for _, so_luong in danh_sach_gio), default=1)
        for gio, so_luong in danh_sach_gio:
            do_dai_cot = int((so_luong / max_count) * 25) if max_count > 0 else 0
            cot = "#" * do_dai_cot
            print(f"{gio:<6} {so_luong:>8}   {cot}")

    @staticmethod
    def in_top_ten_mien(xep_hang_mien: list[tuple[str, int]], top_n: int = 10) -> None:
        print(f"\n--- TOP {top_n} TÊN MIỀN GỬI THƯ ---")
        print(f"{'Hạng':<6} {'Tên miền':<35} {'Số thư':>8}")
        print("-" * 53)
        for hang, (mien, so_luong) in enumerate(xep_hang_mien[:top_n], start=1):
            print(f"{hang:<6} {mien:<35} {so_luong:>8}")

    @staticmethod
    def in_doi_chieu_py4e(danh_sach_gio: list[tuple[str, int]]) -> None:
        print("\n--- ĐỐI CHIẾU VỚI BÀI TẬP MẪU PYTHON FOR EVERYBODY (PY4E) ---")
        print(
            "* Ch.9 (Ex 9.4): Đếm tần suất người gửi qua dòng 'From ' và tìm người gửi nhiều nhất "
            "(với mbox-short.txt chuẩn PY4E, 'cwen@iupui.edu' đứng đầu với 5 lần)."
        )
        print(
            "* Ch.10 (Ex 10.2): Đếm thư theo giờ và in sắp xếp tăng dần theo giờ ('00'..'23')."
        )
        print("  Danh sách tuple (giờ, số_lượng) đã sắp xếp theo giờ:")
        print(" ", danh_sach_gio)


# ==============================================================================
# LỚP CHÍNH PHÂN TÍCH NHẬT KÝ MBOX (SỬ DỤNG CÁC LỚP PHỤ)
# ==============================================================================
class PhanTichMbox:
    """Lớp chính điều phối đọc tệp mbox và ủy quyền công việc cho các lớp phụ."""

    def __init__(self, duong_dan_tep: str):
        self.duong_dan_tep = duong_dan_tep
        self.bo_trich_xuat = BoTrichXuatRegex()
        self.bo_xep_hang_gui = BoXepHangDictTuple()
        self.bo_xep_hang_mien = BoXepHangDictTuple()
        self.bo_xep_hang_gio = BoXepHangDictTuple()
        self.bo_bao_cao = BoDinhDangBaoCao()
        self.tong_so_dong = 0
        self.tong_so_thu = 0

    def chay_phan_tich(self) -> None:
        if not os.path.exists(self.duong_dan_tep):
            raise FileNotFoundError(
                f"Không tìm thấy tệp '{self.duong_dan_tep}'. "
                "Hãy đặt mbox-short.txt hoặc mbox.txt vào cùng thư mục."
            )

        with open(self.duong_dan_tep, "r", encoding="utf-8", errors="replace") as tep:
            for dong in tep:
                self.tong_so_dong += 1
                ket_qua = self.bo_trich_xuat.trich_xuat_dong(dong.rstrip())
                if ket_qua:
                    self.tong_so_thu += 1
                    dia_chi, ten_mien, gio = ket_qua
                    self.bo_xep_hang_gui.them(dia_chi)
                    self.bo_xep_hang_mien.them(ten_mien)
                    self.bo_xep_hang_gio.them(gio)

    def xuat_ket_qua(self) -> None:
        top_gui = self.bo_xep_hang_gui.xep_hang_giam_dan()
        top_mien = self.bo_xep_hang_mien.xep_hang_giam_dan()
        phan_bo_gio = self.bo_xep_hang_gio.xep_hang_theo_khoa(dao_nguoc=False)

        print("=" * 72)
        print(f"TỆP PHÂN TÍCH : {self.duong_dan_tep}")
        print(f"TỔNG SỐ DÒNG  : {self.tong_so_dong} | TỔNG SỐ THƯ (From ): {self.tong_so_thu}")
        print("-" * 72)
        if top_gui:
            print(f"1. Người gửi nhiều nhất : {top_gui[0][0]} ({top_gui[0][1]} thư)")
        if phan_bo_gio:
            gio_nhieu_nhat = max(phan_bo_gio, key=lambda item: item[1])
            print(f"2. Giờ gửi nhiều nhất   : {gio_nhieu_nhat[0]}h ({gio_nhieu_nhat[1]} thư)")
        if top_mien:
            print(f"3. Tên miền nhiều nhất  : {top_mien[0][0]} ({top_mien[0][1]} thư)")
        print("=" * 72)

        self.bo_bao_cao.in_top_10_nguoi_gui(top_gui)
        self.bo_bao_cao.in_phan_bo_theo_gio(phan_bo_gio)
        self.bo_bao_cao.in_top_ten_mien(top_mien, top_n=10)
        self.bo_bao_cao.in_doi_chieu_py4e(phan_bo_gio)


def chon_tep_mbox() -> str | None:
    paths = ["mbox-short.txt", "mbox.txt"]
    for ung_vien in paths:
        if os.path.exists(ung_vien):
            return ung_vien
    return None


if __name__ == "__main__":
    
    pathchossen = sys.argv[1] if len(sys.argv) > 1 else chon_tep_mbox()

    if pathchossen is None:
        print("Error: FileNotFound")
        exit(0)

    ung_dung = PhanTichMbox(pathchossen)
    try:
        ung_dung.chay_phan_tich()
        ung_dung.xuat_ket_qua()
    except FileNotFoundError as loi:
        print(loi)