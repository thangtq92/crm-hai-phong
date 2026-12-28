"""Kiểm chỗ hỏi nhiều dự án cùng lúc (phan_luong.py) và chống ghi trùng (loi/crm/mot_lan.py): python -X utf8 -B trung_tam/kiem/phan_luong_kiem.py"""
import importlib.util
import os
import sys
import tempfile
import threading
import time

KHO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, KHO)
os.environ.setdefault('HP_DU_LIEU', tempfile.mkdtemp(prefix='phan-luong-'))
from trung_tam import phan_luong as P  # noqa: E402
from trung_tam.nen import Loi  # noqa: E402

s = importlib.util.spec_from_file_location('mot_lan', os.path.join(KHO, 'loi', 'crm', 'mot_lan.py'))
mot = importlib.util.module_from_spec(s)
s.loader.exec_module(mot)
dat = tong = 0


def kt(ten, dung):
    global dat, tong
    tong += 1
    dat += bool(dung)
    if not dung:
        print('HỎNG', ten)


def cung(n, f):
    vach = threading.Barrier(n)  # máy bận thì luồng mở lâu: đợi đủ rồi mới cùng chạy
    ds = [threading.Thread(target=lambda: (vach.wait(20), f())) for _ in range(n)]
    for t in ds:
        t.start()
    for t in ds:
        t.join(20)


# ---------- Hỏi nhiều dự án ----------
def lam(ma):
    if ma == 'a':
        return {'so': 1}
    if ma == 'b':
        raise Loi('Dự án B đang tắt', 503)
    if ma == 'c':
        raise ValueError('hỏng')
    time.sleep(3)
    return {}


t = time.monotonic()
kq = P.hoi(['a', 'b', 'c', 'd', 'a'], lam, .2)
kt('dự án tốt vẫn có số khi dự án khác hỏng, chậm', kq['a'] == {'so': 1} and list(kq) == ['a', 'b', 'c', 'd'])
kt('dự án báo lỗi thì có câu báo', kq['b'] == 'Dự án B đang tắt' and kq['c'] == P.HONG and kq['d'] == P.CHAM)
kt('không chờ quá mức đã đặt', time.monotonic() - t < 2)

dang, nhat, khoa = [0], [0], threading.Lock()


def dem(ma):
    with khoa:
        dang[0] += 1
        nhat[0] = max(nhat[0], dang[0])
    time.sleep(.05)
    with khoa:
        dang[0] -= 1
    return {}


loi = []
cung(30, lambda: loi.append(P.hoi(['x'], dem, 5)['x']))
kt('một dự án không nhận quá mức cùng lúc', 1 < nhat[0] <= P.MOI_DU_AN)
kt('đông người thì xếp hàng, không ai mất số', loi == [{}] * 30)
kt('trả hết chỗ sau khi xong', P._cho['x']._value == P.MOI_DU_AN)

lan, ra = [0], []


def tinh():
    lan[0] += 1
    time.sleep(.3)
    return lan[0]


cung(20, lambda: ra.append(P.gop('k', tinh)))
kt('20 người hỏi cùng một số thì chỉ tính một lần', lan[0] == 1 and ra == [1] * 20)
kt('hỏi sau khi xong thì tính lại', P.gop('k', tinh) == 2 and not P._chung)


def hong():
    time.sleep(.1)
    raise Loi('tắt rồi', 503)


ma_loi = []


def thu():
    try:
        P.gop('h', hong)
    except Loi as e:
        ma_loi.append((e.msg, e.code))


cung(5, thu)
kt('lượt dùng chung báo lỗi thì ai cũng nhận đúng lỗi đó', ma_loi == [('tắt rồi', 503)] * 5 and not P._chung)

# ---------- Chống ghi trùng ----------
M, ghi = mot.MotLan(Loi), []


def luu(ai=1, ma='abcdef123456', data=b'{}', cham=0.0, loi_=False, duong='/x'):
    with M.lan(ai, duong, ma, data) as l:
        if l.kq is not None:
            return l.kq
        time.sleep(cham)
        if loi_:
            raise Loi('chưa lưu')
        ghi.append(ai)
        l.kq = b'%d' % len(ghi)
        return l.kq


a = luu()
kt('bấm lại cùng mã thì trả kết quả cũ, không ghi thêm', luu() == a and len(ghi) == 1)
luu(ma='khacma123456'), luu(ai=2), luu(data=b'{"a":1}'), luu(duong='/y')
kt('mã khác, người khác, nội dung khác, lệnh khác thì vẫn ghi', len(ghi) == 5)
luu(ma=None), luu(ma=None), luu(ma='a b!'), luu(ma='a b!')
kt('không có mã hoặc mã lạ thì chạy như thường', len(ghi) == 9)
ghi.clear()
cung(8, lambda: luu(ma='cunglucmoi12', cham=.2))
kt('bấm dồn cùng lúc chỉ ghi một lần', len(ghi) == 1)
try:
    luu(ma='hongroilam12', loi_=True)
except Loi:
    pass
luu(ma='hongroilam12')
kt('lượt trước lỗi thì bấm lại được ghi', len(ghi) == 2)
mot.CHO = .1
nen_ = threading.Thread(target=lambda: luu(ma='chamlamroi12', cham=.6))
nen_.start()
time.sleep(.1)
try:
    luu(ma='chamlamroi12')
    kt('lượt trước còn chạy thì báo chờ', False)
except Loi as e:
    kt('lượt trước còn chạy thì báo chờ', e.code == 409)
nen_.join()
for i in range(500):
    luu(ma=f'nhieuluot{i:05d}')
kt('sổ nhớ có trần', len(M._ds) <= mot.TOI_DA + 1)
print(f'phan_luong_kiem.py: {dat}/{tong} đạt')
sys.exit(dat != tong)
