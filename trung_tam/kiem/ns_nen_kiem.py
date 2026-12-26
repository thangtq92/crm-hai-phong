"""Kiểm luật tính công và phép (hàm thuần + kho tạm). Chạy: python -X utf8 -B trung_tam/kiem/ns_nen_kiem.py"""
import datetime as dt
import os
import sys
import tempfile

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)
os.environ['HP_DU_LIEU'] = tempfile.mkdtemp(prefix='ns-nen-')
os.environ['HP_NS_KIEM'] = '1'
from trung_tam import nen, ns_nen as N  # noqa: E402

sai = so = 0


def kt(ten, co, muon):
    global sai, so
    so += 1
    if co != muon:
        sai += 1
        print('  SAI ', ten, 'ra', co, 'cần', muon)


L = dict(N._THUONG)
D = '2026-12-22'
SAU = dt.datetime(2026, 12, 25, 9)


def ch(vao='', ra='', ra_ngay=D, vp=1):
    return [{'luc': f'{D}T{vao}:00', 'loai': 'vao', 'vp': vp, 'nguon': 'web'}] * bool(vao) + [{'luc': f'{ra_ngay}T{ra}:00', 'loai': 'ra', 'vp': vp, 'nguon': 'web'}] * bool(ra)


def dn(loai, buoi='', phut=0):
    return {'loai': loai, 'buoi': buoi, 'phut': phut}


def t(ten, cham, don=(), le='', luc=SAU, lich=L, **muon):
    k = N.tinh_ngay(D, lich, cham, list(don), le, luc)
    kt(ten, {x: k[x] for x in muon}, muon)


t('đủ công', ch('08:28', '17:31'), tt='du', cong=1, luong=1, muon=0, som=0, lam=453, hieu='x')
t('trễ trong mức cho phép', ch('08:35', '17:30'), muon=0, cong=1)
t('trễ 20 phút', ch('08:50', '17:30'), tt='du', muon=20, cong=1)
t('trễ có đơn', ch('08:50', '17:30'), [dn('muon')], muon=0, muon_phep=20)
t('về sớm 30', ch('08:30', '17:00'), som=30, cong=1)
t('về sớm có đơn', ch('08:30', '17:00'), [dn('som')], som=0, som_phep=30)
t('chỉ làm sáng', ch('08:30', '12:00'), tt='nua', cong=.5, vang=.5, som=0, hieu='x/V')
t('chỉ làm chiều', ch('13:30', '17:30'), tt='nua', cong=.5, vang=.5, muon=0)
t('quên ra ca', ch('08:30'), tt='thieu', thieu=1, cong=0, vang=0, hieu='?')
t('chỉ có giờ ra', ch('', '17:30'), tt='thieu', cong=0, vang=0)
t('vắng', [], tt='vang', vang=1, cong=0, hieu='V')
t('phép cả ngày', [], [dn('phep')], tt='nghi_don', phep=1, luong=1, cong=0, vang=0, hieu='P')
t('phép sáng, làm chiều', ch('13:28', '17:30'), [dn('phep', 'sang')], phep=.5, cong=.5, luong=1, vang=0, muon=0, tt='nua', hieu='P/x')
t('phép chiều, về trưa', ch('08:30', '12:00'), [dn('phep', 'chieu')], phep=.5, cong=.5, som=0, vang=0)
t('không lương', [], [dn('khong_luong')], tt='nghi_don', khong_luong=1, luong=0)
t('chế độ', [], [dn('che_do')], che_do=1, luong=0, tt='nghi_don')
t('làm ngoài', [], [dn('ngoai')], tt='ngoai', cong=1, luong=1, hieu='N')
t('ngày lễ', [], le='Quốc khánh', tt='le', luong=1, cong=0, hieu='L')
t('chủ nhật có đi làm', ch('08:30', '12:30'), lich=None, tt='nghi', lam=240, cong=0)
t('ra ca sau nửa đêm', ch('08:30', '00:30', '2026-12-23'), tt='du', cong=1, som=0)
t('làm thêm', ch('08:30', '19:30'), [dn('them_gio', phut=120)], them=120, cong=1)
t('ngoài văn phòng', ch('08:30', '17:30', vp=0), ngoai_vp=1)
t('ca nửa ngày', ch('08:30', '12:00'), lich={'vao': '08:30', 'ra': '12:00', 'cong': .5}, tt='du', cong=.5)
n9, n13, n18 = (dt.datetime(2026, 12, 22, h, m) for h, m in ((9, 0), (13, 0), (18, 0)))
t('sáng nay chưa vào', [], luc=n9, tt='chua', vang=0)
t('đang làm, trễ 15', ch('08:45'), luc=n9, tt='dang', muon=15, vang=0)
t('hết giờ mà chưa ra', ch('08:30'), luc=n18, tt='dang', cong=1)
t('hết ngày không vào', [], luc=n18, tt='vang', vang=1)
t('buổi sáng vắng, chiều chưa tới', [], luc=n13, tt='chua', vang=.5)
t('ngày mai', [], luc=dt.datetime(2026, 12, 21, 9), tt='sau', vang=0)
t('phép ngày mai', [], [dn('phep')], luc=dt.datetime(2026, 12, 21, 9), tt='nghi_don', phep=1)

os.makedirs(os.path.join(os.environ['HP_DU_LIEU'], 'trung-tam'))
nen.khoi_tao()
N.khoi_tao()
with open(os.path.join(os.environ['HP_DU_LIEU'], 'trung-tam', 'gio-gia.txt'), 'w') as f:
    f.write('2026-12-25T09:00:00')
d = N.db()


def nv(ma, vao, **k):
    return N.nhan_vien(nen.chen(d, 'nhan_vien', {'ma': ma, 'ten': ma, 'ngay_vao': vao, **k}))


def don(n, tu, den, tt='duyet', buoi=''):
    nen.chen(d, 'don', {'nv_id': n['id'], 'loai': 'phep', 'tu': tu, 'den': den, 'buoi': buoi, 'trang_thai': tt, 'tao': 'x'})


a = nv('A', '2020-03-01')
kt('thâm niên 5 năm thêm 1 ngày', N.phep(a, 2026)['quyen'], 13)
kt('vào giữa năm', N.phep(nv('B', '2026-07-01'), 2026)['quyen'], 6)
kt('vào 20/12: chưa đủ nửa tháng', N.phep(nv('C', '2026-12-20'), 2026)['quyen'], 0)
kt('nghỉ việc 30/6', N.phep(nv('E', '2024-01-01', nghi_viec=1, ngay_nghi='2026-06-30'), 2026)['quyen'], 6)
don(a, '2026-12-18', '2026-12-21')  # thứ Sáu tới thứ Hai, bỏ Chủ nhật
don(a, '2026-12-28', '2026-12-28', 'cho', 'sang')
kt('phép còn', N.phep(a, 2026), {'quyen': 13, 'sua': 0, 'dung': 3, 'cho': .5, 'con': 9.5, 'tich': 13})
d.execute("INSERT INTO ngay_le VALUES('2026-12-21','Thử')")
kt('lễ không trừ phép', N.phep(a, 2026)['dung'], 2)
kt('công chuẩn tháng 12', N.chuan(a, '2026-12-01', '2026-12-31'), 27)
with N.ghi() as g:
    N.dat_gio(g, a['id'], '2026-12-22', '08:30', '17:30', 'tay', 1)
    N.dat_gio(g, a['id'], '2026-12-22', '', '18:00', 'tay', 1)
r = N.tinh([a], '2026-12-01', '2026-12-31')[a['id']]
kt('sửa giờ ra giữ giờ vào', (r['2026-12-22']['vao'], r['2026-12-22']['ra'], d.execute('SELECT COUNT(*) FROM cham WHERE bo=1').fetchone()[0]), ('08:30', '18:00', 1))
kt('tổng tháng', {k: v for k, v in N.tong(r).items() if k in ('cong', 'phep', 'le', 'luong')}, {'cong': 1, 'phep': 2, 'le': 1, 'luong': 4})
b1, b2 = nv('F', '2026-01-01', quan_ly_id=a['id']), nv('G', '2026-01-01')
b3 = nv('H', '2026-01-01', quan_ly_id=b1['id'])
kt('cấp dưới nhiều tầng', N.cap_duoi(a['id']), {b1['id'], b3['id']})
d.execute('UPDATE nhan_vien SET quan_ly_id=? WHERE id=?', (b3['id'], a['id']))
kt('vòng quản lý không lặp mãi', a['id'] in N.cap_duoi(a['id']), False)
kt('người không chấm công', N.tinh([nv('K', '2026-12-01', cham=0)], '2026-12-22', '2026-12-22').popitem()[1]['2026-12-22']['tt'], 'du')
kt('tệp excel', N.xlsx('Bảng công 12/2026', [['Tên', 'Công'], ['A & B', 1.5]]).data[:2], b'PK')
print(f'Nền nhân sự: {so - sai}/{so} đạt')
sys.stdout.flush()
os._exit(1 if sai else 0)
