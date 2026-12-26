"""Luật riêng của An Cung: da đầu có dấu hiệu cần khám thì chưa tư vấn mua."""
import json
import re

from crm.core import bo_dau
from crm.luat import Luat as Chung

VIEC_KHAM = 'Hỏi kết quả khám da liễu'


# Tên hàng ở POS Cake (đã bỏ dấu) -> sản phẩm của An Cung. 'goi' đứng một mình có thể là 'gói' nên phải có chữ dầu gội
LOAI = (('goi', r'\b(dau goi|goi dau)\b'), ('xa', r'\bxa\b(?! phong)'), ('xit', r'\bxit\b'))
# Bán gộp, quà, chai nhỏ: không phải một chai thường, để thành sản phẩm riêng theo POS Cake
GOP = re.compile(r'\b(combo|set|cap|lieu trinh|mini|dung thu|sample|tang|qua|sachet)\b|\bbo (\d|ba|doi|san pham|qua)|\b([2-9]|1\d) ?(chai|x)\b|\bx ?[2-9]\b')


def san_pham_cua(ten):
    t = bo_dau(ten)
    ml = re.search(r'\b(\d+) ?ml\b', t)
    if GOP.search(t) or ml and int(ml[1]) < 150:
        return ''
    ds = [ma for ma, mau in LOAI if re.search(mau, t)]
    return ds[0] if len(ds) == 1 else ''


def _dau_hieu(c):
    return bool(c['can_kham'] or 'viem' in json.loads(c['hair'] or '[]'))


class Luat(Chung):
    def tam_dung_ban(self, c):
        if c['scalp_ok'] or not _dau_hieu(c):
            return None
        return {'ly_do': 'Da đầu có dấu hiệu cần khám: khuyên khách khám da liễu trước. Khi ổn định, đánh dấu "Da đầu đã ổn định" trong hồ sơ',
                'viec': VIEC_KHAM, 'sau': 7,
                'bat': 'Da đầu có dấu hiệu cần khám: dừng tư vấn mua, khuyên khách khám da liễu', 'tat': 'Da đầu đã ổn định'}

    def ma_tu_ngoai(self, ds_ma, ten):
        return san_pham_cua(ten)

    def mau(self, db, nguoi):
        from .mau import tao  # nặng, chỉ nạp khi bấm tạo
        return tao(db, nguoi)

    def kiem_ho_so(self, db, c, moi):
        # Dấu hiệu mới thì phải xác nhận ổn định lại từ đầu
        if c and not _dau_hieu(c) and _dau_hieu({**c, **moi}):
            return {**moi, 'scalp_ok': 0}
        return moi
