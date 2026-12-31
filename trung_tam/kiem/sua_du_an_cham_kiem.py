"""Kiểm sửa thiết lập dự án: dự án mở được nhưng trả lời chậm thì không bị coi là hỏng; khai báo sai dạng thì báo rõ. Chạy: python -X utf8 -B trung_tam/kiem/sua_du_an_cham_kiem.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from trung_tam import api_du_an as A  # noqa: E402
from trung_tam.nen import Loi  # noqa: E402

hong, dem = [], [0]


def kt(ten, dung, them=''):
    dem[0] += 1
    if not dung:
        hong.append(ten)
    print('  đạt ' if dung else '  HỎNG', ten, '' if dung else them)


def thu(lau, tt='chay', loi='', mo=40):
    """_cho_song với dự án giả cần `lau` giây mới trả lời câu hỏi đầu tiên sau khi mở."""
    da_cho = []

    def goi(ma, method, duong, body=None, cho=10):
        da_cho.append(cho)
        if lau > cho:
            raise Loi('Dự án Thử trả lời quá lâu', 504)
        if loi:
            raise Loi(loi, 500)
        return {}
    A.du_an.goi, A.du_an.danh_sach = goi, lambda: [{'ma': 'thu', 'trang_thai': tt, 'loi': 'Dự án dừng đột ngột'}]
    return A._cho_song('thu', mo), da_cho


cu = A.du_an.goi, A.du_an.danh_sach
try:
    kt('vừa mở, trả lời nhanh thì đạt', thu(0)[0] == '')
    kq, cho = thu(25)
    kt('đang đông người nên trả lời sau 25 giây: vẫn là chạy được, không trả bản cũ', kq == '' and cho[0] <= 40, (kq, cho))
    kt('quá hạn chung vẫn báo', 'quá lâu' in thu(60)[0])
    kt('hạn chung còn ít thì vẫn chờ câu trả lời đủ 10 giây như trước', thu(9, mo=.5)[0] == '')
    kt('luật riêng của dự án hỏng thì báo lỗi, không chờ thêm', thu(0, loi='Phần này đang gặp lỗi')[0] == 'Phần này đang gặp lỗi')
    kt('dự án dừng ngay lúc mở thì báo lý do', thu(0, tt='loi') == ('Dự án dừng đột ngột', []))
    kt('dự án mãi chưa mở thì báo quá lâu', thu(0, tt='dang_mo', mo=.3) == ('Dự án mở quá lâu', []))
finally:
    A.du_an.goi, A.du_an.danh_sach = cu


def ma_loi(**khai):
    try:
        A._dung_dang(khai)
    except Loi as e:
        return e.code
    return 0


o = {'khoa': 'gu', 'ten': 'Gu', 'kieu': 'chu'}
kt('khai báo đúng, thiếu mục đều qua', [ma_loi(), ma_loi(truong=[o], san_pham=[{'ma': 'a', 'ten': 'A', 'gia': 1}], bien_the=['size'])] == [0, 0])
sai = [ma_loi(**k) for k in ({'truong': None}, {'truong': 'x'}, {'truong': [1]}, {'truong': [{**o, 'kieu': None}]}, {'truong': [{'khoa': 'gu', 'ten': 'Gu'}]}, {'truong': [{'ten': 'Gu', 'kieu': 'chu'}]},
                             {'san_pham': ['a']}, {'san_pham': [{'ten': 'A'}]}, {'san_pham': None}, {'bien_the': None})]
kt('khai báo sai dạng báo 400, không vỡ thành 500', sai == [400] * len(sai), sai)
print(f'sua_du_an_cham_kiem.py: {dem[0] - len(hong)}/{dem[0]} đạt')
sys.exit(1 if hong else 0)
