"""Kiểm phần đếm riêng lượt gặp lúc dự án mở lại hay tắt theo lệnh: chỉ đúng hai trường hợp đó được bỏ khỏi số hỏng, và số bỏ ra luôn đọc lại được.
Phần chạy trên máy chủ thật nằm ở trung_tam/kiem_tra.py. Chạy: python -X utf8 -B trung_tam/kiem/cho_mo_kiem.py"""
import os
import sqlite3
import sys
import time
from types import SimpleNamespace as O

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)
from trung_tam import cho_mo, du_an, may_chu  # noqa: E402

dat = tong = 0


def kt(ten, ok, them=''):
    global dat, tong
    tong += 1
    dat += bool(ok)
    print(('  đạt   ' if ok else '  SAI   ') + ten + ('' if ok else f'  {them}'))


def dat_may(khai=True, bat=0, **k):
    du_an._khai.clear()
    du_an._may.clear()
    if khai:
        du_an._khai['mot'] = {'ten': 'Một'}
    du_an.theo_ma = lambda ma: {'id': 1, 'bat': bat}
    if k:
        m = du_an._may['mot'] = du_an.May('mot')
        m.__dict__.update(k)
    return du_an.nghi_theo_lenh('mot')


nay = time.monotonic()
kt('chưa bật lần nào, vừa tắt theo lệnh: đếm riêng', dat_may() and dat_may(muon_chay=False, trang_thai='tat'))
kt('đang mở theo lệnh: đếm riêng', dat_may(muon_chay=True, trang_thai='dang_mo', lenh=nay))
kt('mở theo lệnh mà quá lâu: là hỏng', not dat_may(muon_chay=True, trang_thai='dang_mo', lenh=nay - du_an.CHO_LENH - 1))
kt('tự chết, đang chờ mở lại hoặc đang tự mở lại: là hỏng', not dat_may(muon_chay=True, trang_thai='loi', lenh=0) and not dat_may(muon_chay=True, trang_thai='dang_mo', lenh=0))
kt('mất thư mục, hỏng khai báo: là hỏng, kể cả khi chưa mở được lần nào', not dat_may(khai=False) and not dat_may(khai=False, muon_chay=False, trang_thai='tat'))
kt('đang bật mà chưa có tiến trình nào: là hỏng', not dat_may(bat=1))


def lenh_sau(viec):
    """Dự án nhận lệnh mở từ lâu mà chưa chạy được, rồi làm `viec`. Trả: có bị đếm riêng không."""
    dat_may(bat=1, muon_chay=True, trang_thai='dang_mo', lenh=nay - du_an.CHO_LENH - 1)
    cu, du_an._trong_coi = du_an._trong_coi, lambda m: None
    cu_db, du_an.nen.db = du_an.nen.db, lambda: O(execute=lambda *a: None)
    try:
        viec()
    finally:
        du_an._trong_coi, du_an.nen.db = cu, cu_db
    return du_an.nghi_theo_lenh('mot')


kt('treo quá hạn mà bấm mở lại nhiều lần: vẫn là hỏng', not lenh_sau(lambda: [du_an.mo_lai('mot') for _ in range(3)]))
kt('tắt hẳn rồi bật lại: tính hạn mới', lenh_sau(lambda: (du_an.dong('mot'), du_an.mo('mot'))))


def goi(loi):
    """Mở một đường của dự án đang chạy mà nối sang thì gặp `loi`. Trả (mã trả lời, có bị đếm riêng không)."""
    dat_may(muon_chay=True, trang_thai='chay', lenh=time.monotonic())
    ra = []

    def gui(*a, **k):
        raise loi
    h = O(nghi='', headers={}, ip=lambda: '', nguoi=lambda: {'id': 1, 'vai_he_thong': 'thanh_vien'}, loi=lambda ma, cau: ra.append(ma), dang_tat=lambda *a: ra.append(503))
    cu = du_an.gui, may_chu.tai_khoan.vao_du_an, may_chu.nen.nha
    du_an.gui, may_chu.tai_khoan.vao_du_an, may_chu.nen.nha = gui, lambda u, ma: {'nguoi_id': 1, 'tt': 0}, lambda: None
    try:
        may_chu.H.chuyen(h, 'GET', '/mot/api/x', '/mot/api/x', '', 0)
    finally:
        du_an.gui, may_chu.tai_khoan.vao_du_an, may_chu.nen.nha = cu
    return ra, h.nghi


kt('dự án trả lời quá lâu (504): là hỏng', goi(TimeoutError()) == ([504], ''), goi(TimeoutError()))
kt('dự án ngắt nối lúc đang chạy (503): là hỏng', goi(ConnectionResetError()) == ([503], ''), goi(ConnectionResetError()))

c = sqlite3.connect(':memory:')
c.executescript(cho_mo.SCHEMA)
gio = time.strftime('%Y-%m-%dT%H')
kt('không có lượt nào thì không thêm câu', cho_mo.cau(c, gio) == '')
for ma in ('mot', 'mot', 'hai'):
    cho_mo.dem(ma)
cho_mo.ghi(c)
cho_mo.dem('mot')
cho_mo.ghi(c)
cho_mo.ghi(c)
kt('ghi dồn theo giờ và dự án, không ghi hai lần', dict(c.execute('SELECT ma,SUM(lan) FROM cho_mo GROUP BY 1')) == {'mot': 3, 'hai': 1})
kt('câu trên màn nói đúng số đã bỏ ra', ' 4 lượt ' in cho_mo.cau(c, gio) and 'không tính là hỏng' in cho_mo.cau(c, gio), cho_mo.cau(c, gio))
kt('lượt ngoài kỳ không tính', cho_mo.cau(c, '9') == '')
print(f'{dat}/{tong} phép kiểm đạt')
sys.exit(dat != tong)
