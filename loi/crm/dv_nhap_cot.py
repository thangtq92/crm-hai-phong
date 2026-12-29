"""Bảng cũ nhập vào dự án Dịch vụ: tên cột nào là mục nào, chữ trạng thái nào là bước nào. Chỉ hiểu chữ, không đọc ghi dữ liệu. dv_nhap.py gọi."""
import re

from . import dv_sx
from .core import bo_dau_cau

DONG, LOAT = 1000, 50  # số dòng tối đa của một tệp, của một lần ghi
TEN_BANG = {'hm': 'Kế hoạch, hạng mục', 'bai': 'Bài mạng xã hội', 'kt': 'Tài liệu kỹ thuật', **{k: v['ten'] for k, v in dv_sx.LOAI.items()}}
# mục: các tên cột có thể gặp, đã bỏ dấu. Đứng trước được ưu tiên
CHUNG = {'ma': ['ma crm', 'ma hang muc crm', 'ma viec crm'], 'ghi_chu': ['ghi chu', 'nhan xet', 'ghi chu nhan xet', 'nhan xet ghi chu', 'nhan xet kich ban'], 'tu': ['ngay bat dau', 'bat dau', 'ngay viet', 'start'], 'duyet': ['nguoi kiem duyet', 'nguoi duyet', 'nguoi duyet bai', 'nguoi duyet bai hai phong', 'nguoi duyet hai phong'],
         'tt': ['trang thai', 'trang thai bai viet', 'trang thai video', 'tien do'], 'tt_kb': ['tinh trang kich ban'], 'tt_sp': ['tinh trang video', 'tinh trang draft'], 'tt_duyet': ['trang thai duyet vnl', 'trang thai duyet', 'trang thai phe duyet', 'danh gia']}
COT = {
    'hm': {'ten': ['noi dung cong viec', 'cong viec', 'ten hang muc', 'ten cong viec', 'hang muc'], 'nhom': ['hang muc', 'loai', 'nhom du an'], 'cha': ['cac muc me', 'viec cha', 'muc me'], 'lam': ['nguoi phu trach', 'phu trach', 'nguoi lam', 'pic'], 'ho_tro': ['nguoi ho tro'], 'gs': ['nguoi giam sat'],
           'han': ['ket thuc', 'han', 'ngay ket thuc', 'deadline'], 'link': ['link file dinh kem', 'link dinh kem', 'link']},
    'bai': {'ten': ['ten bai', 'bai viet', 'tieu de', 'noi dung bai', 'chu de'], 'kenh': ['kenh', 'kenh dang', 'nen tang', 'kenh phan phoi'], 'nd': ['noi dung', 'noi dung bai viet', 'caption'], 'lam': ['nguoi viet', 'nguoi viet bai', 'nguoi phu trach'], 'ngay': ['ngay dang', 'ngay xuat ban', 'ngay dang tai'],
            'thiet_ke': ['link thiet ke', 'hinh anh', 'hinh anh media', 'link bai viet'], 'link': ['link bai dang', 'link dang', 'link da dang']},
    'kt': {'ten': ['ten tai lieu', 'tai lieu', 'ten tai lieu ky thuat', 'ten file', 'ten'], 'nhom': ['nhom thiet bi', 'thiet bi', 'loai thiet bi', 'nhom', 'loai'], 'link': ['link', 'link tai lieu', 'link file dinh kem', 'link goc'], 'phien_ban': ['phien ban', 'ban', 'version'], 'ngay': ['ngay', 'ngay ban hanh', 'ngay cap nhat', 'ngay tai lieu'],
           'tt': ['duoc dung cong khai', 'pham vi dung', 'trang thai', 'tinh trang', 'pham vi']},
}
_SX = {'ten': ['bai viet', 'ten bai', 'case study', 'video', 'sale kit', 'du an', 'ten du an', 'tieu de', 'ten'], 'lam': ['nguoi viet bai', 'nguoi viet', 'nguoi viet kich ban', 'nguoi thu thap'], 'lam2': ['nguoi lam video', 'nguoi lam sale kit', 'nguoi thuc hien'], 'dang': ['nguoi xuat ban', 'nguoi dang tai', 'nguoi dang'],
       'han': ['ngay nop', 'han', 'ngay nop video', 'ngay nop draft', 'ngay nop kich ban'], 'ngay': ['ngay xuat ban', 'ngay dang tai', 'ngay dang'], 'xong_ngay': ['ngay hoan thanh']}
_O = {'tu_khoa': ['tu khoa main', 'tu khoa chinh', 'tu khoa'], 'tu_khoa_phu': ['tu khoa sub', 'tu khoa phu'], 'nhom_tk': ['nhom tu khoa'], 'intent': ['intent', 'y dinh tim kiem'], 'persona': ['persona', 'nguoi doc'], 'muc_tieu': ['muc tieu', 'muc tieu bai'], 'chu_de': ['chu de'], 'ban_viet': ['bai viet vi', 'bai vi', 'bai tieng viet', 'link bai viet', 'bai viet tieng viet'],
      'ban_en': ['bai viet en', 'bai en', 'bai tieng anh', 'ban tieng anh'], 'hinh': ['hinh anh', 'hinh anh media'], 'link_dang': ['link dang bai website', 'link dang web', 'link da dang', 'link bai dang'], 'nganh': ['nganh', 'nhom nganh', 'nhom du an', 'nhom du an nganh'], 'nguon': ['source du an', 'source', 'tai nguyen', 'nguon tu lieu'], 'brief': ['brief', 'de bai'],
      'kich_ban': ['kich ban'], 'ban_nhap': ['video draft', 'draft', 'ban nhap', 'ban dung thu'], 'ban_cuoi': ['video final', 'sale kit final', 'ban cuoi'], 'kenh': ['kenh phan phoi', 'kenh'], 'khach': ['chu dau tu tong thau', 'chu dau tu', 'khach hang'], 'dia_diem': ['dia diem'], 'nam': ['nam'], 'thiet_bi': ['thiet bi'],
      'thu_muc': ['thu muc anh tai lieu', 'thu muc', 'link'], 'quyen_dung': ['duoc dung cong khai'], 'ky_thuat': ['du lieu ky thuat', 'tai lieu ky thuat'], 'ky_thuat_tt': ['trang thai tai lieu ky thuat', 'trang thai du lieu ky thuat'],
      'hien_truong': ['tu lieu hien truong source', 'tu lieu hien truong'], 'hien_truong_tt': ['trang thai source', 'trang thai tu lieu hien truong'], 'marketing': ['tu lieu marketing']}
NGUOI, NGAY, LINK = ('lam', 'lam2', 'dang', 'duyet', 'gs', 'ho_tro'), ('tu', 'han', 'ngay', 'xong_ngay'), ('link', 'thiet_ke')
KENH = (('linkedin', 'in'), ('facebook', 'fb'), ('fanpage', 'fb'), ('youtube', 'yt'), ('tiktok', 'tt'), ('zalo', 'zalo'), ('mail', 'mail'), ('web', 'web'), ('su kien', 'sk'))


def muc(bang):
    if bang in dv_sx.LOAI:
        return CHUNG | _SX | {'o_' + c[0]: _O[c[0]] for c in dv_sx.LOAI[bang]['cot']}
    return CHUNG | COT[bang]


def la_link(bang, k):
    return any(c[0] == k and c[2] == 'link' for c in dv_sx.LOAI.get(bang, {}).get('cot', ()))


# ---------- Hiểu trạng thái ----------
def y(s):
    """Chữ trạng thái → dang | xong | duyet (đã duyệt) | sua | cho | nhap | viet | hoan | '' (chưa bắt đầu, trống)."""
    s = bo_dau_cau(s)
    for y, mau in (('hoan', r'^(hoan|tam hoan|dung|tam dung|hoan dung)$'), ('', r'^chua'), ('cho', r'\bcho\b|da (sua|viet lai|lam lai)'), ('sua', r'khong (phe )?duyet|chinh sua|can sua|yeu cau|(sua|viet|lam) lai'), ('dang', r'da (dang|xuat ban|phat hanh)'), ('xong', r'\bxong\b|hoan thanh|da thuc hien'), ('duyet', r'phe duyet|da kiem duyet|da duyet|duyet'),
                   ('nhap', r'draft|nhap|lam video|dung video|thiet ke'), ('viet', r'viet|kich ban|dang|\blam\b')):
        if re.search(mau, s):
            return y
    return ''


def suy_buoc(kieu, v):
    """(bước, cần sửa) từ các cột trạng thái. kieu: danh sách lam|duyet|xong của các bước. Lấy bước xa nhất; cùng một lần duyệt mà cột này ghi chờ, cột kia ghi cần sửa thì là cần sửa."""
    moc, kq = [i for i, k in enumerate(kieu) if k == 'duyet'], [(0, '')]
    for m, d in (('tt_kb', moc[0]), ('tt_sp', moc[-1]), ('tt_duyet', moc[-1]), ('tt', moc[-1])):
        s = y(v.get(m, ''))
        kq.append(({'dang': len(kieu) - 1, 'xong': len(kieu) - 1 if m == 'tt' else d + 1, 'duyet': d + 1, 'cho': d, 'sua': d - 1, 'nhap': moc[-1] - 1, 'viet': 1}.get(s, 0), s))
    xa = max(i for i, _ in kq)
    sua = [i for i, s in kq if s == 'sua' and (i == xa or i == xa - 1 and all(s2 == 'cho' for i2, s2 in kq if i2 == xa))]
    return (sua[0], True) if sua else (xa, False)
