"""Báo khi một tài khoản mở, xuất dữ liệu nhiều khác hẳn mọi ngày của chính họ, và dấu vết ai xuất trên tệp Excel. Tên, số ở đây là bịa.
Chạy: python -X utf8 -B trung_tam/kiem/bat_thuong_kiem.py"""
import io
import os
import re
import sqlite3
import sys
import tempfile
import zipfile
from xml.etree import ElementTree as ET

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)
TAM = tempfile.mkdtemp(prefix='bat-thuong-')
os.environ |= {'HP_DU_LIEU': TAM, 'HP_DU_AN': os.path.join(TAM, 'du_an')}
from trung_tam import bat_thuong as B, day_may, nen, ns_nen, tep, thong_bao  # noqa: E402

sai = []


def kt(ten, dung, them=''):
    if not dung:
        sai.append(ten)
        print('  SAI  ', ten, str(them)[:400])


nen.khoi_tao()
ns_nen.khoi_tao()
thong_bao.khoi_tao()
day_may.khoi_tao()
for i, (t, v) in enumerate((('chu', 'chu'), ('chu2', 'chu'), ('sale', 'thanh_vien'), ('moi', 'thanh_vien')), 1):
    nen.chen(nen.db(), 'tai_khoan', {'id': i, 'ten': 'Người ' + t, 'ten_dang_nhap': t, 'mk': 'x', 'vai_he_thong': v, 'tao': 'x'})
c = sqlite3.connect(os.path.join(TAM, 'do.db'), isolation_level=None)
c.row_factory = sqlite3.Row
c.executescript(B.SCHEMA)
NAY = nen.hom_nay()
hom = lambda: {r['tk']: (r['mo'], r['ds'], r['xuat']) for r in c.execute('SELECT * FROM xem_nhieu WHERE ngay=?', (NAY,))}  # noqa: E731

# ---------- Đếm ----------
for _ in range(3):
    B.qua(3, 'an-cung', '/api/khach/xem', 'id=5')
B.qua(3, 'an-cung', '/api/khach/xem', 'id=6')
B.qua(3, 'msmile', '/api/khach/xem', 'id=5')
B.qua(3, 'an-cung', '/api/khach', 'trang=1&moi_trang=50')
B.qua(3, 'an-cung', '/api/khach', 'trang=1&moi_trang=50')
B.qua(3, 'an-cung', '/api/don', 'trang=2')
B.qua(3, 'an-cung', '/api/don', 'moi_trang=999999')
B.qua(3, 'an-cung', '/api/don', 'moi_trang=-5')
for d in ('/api/me', '/api/nhip', '/js/core.js', '/api/meta', '/api/khach/luu', '/api/dashboard'):
    B.qua(3, 'an-cung', d, '')
B.qua(3, 'an-cung', '/api/don/xuat_bang', 'cot=id', 1200)
B.xuat(3, 30)
B.xuat(3, 0)
B.ghi(c)
kt('đếm hồ sơ khác nhau, trang khác nhau; mở lại hồ sơ cũ, màn khác thì không tính', hom() == {3: (3, 50 + 20 + 100 + 20, 1230)}, hom())
B.qua(3, 'an-cung', '/api/khach/xem', 'id=7')
B.ghi(c)
B.ghi(c)
kt('cộng dồn trong ngày, ghi hai lần không nhân đôi', hom()[3][0] == 4, hom())


# ---------- So với chính họ ----------
def dat(tk, mo=0, ds=0, xuat=0, cu=()):
    c.execute('DELETE FROM xem_nhieu WHERE tk=?', (tk,))
    for i, v in enumerate(cu, 1):
        c.execute('INSERT INTO xem_nhieu VALUES(?,?,?,?,?)', (nen.lui_ngay(i)[:10], tk, *v))
    c.execute('INSERT INTO xem_nhieu VALUES(?,?,?,?,?)', (NAY, tk, mo, ds, xuat))
    return [(k, n) for t, k, n, _ in B.soi(c) if t == tk]


kt('người mở nhiều đều đặn mỗi ngày thì không báo', dat(3, mo=700, cu=[(600, 0, 0)] * 10) == [])
kt('gấp hơn bốn lần ngày thường thì báo', dat(3, mo=700, cu=[(100, 0, 0)] * 10) == [('mo', 700)])
kt('dưới sàn thì không báo dù gấp nhiều lần', dat(3, mo=149, cu=[(3, 0, 0)] * 10) == [])
kt('một ngày bất thường cũ không kéo mức thường lên', dat(3, mo=700, cu=[(100, 0, 0)] * 9 + [(9000, 0, 0)]) == [('mo', 700)])
kt('chưa đủ ngày để biết mức thường: chỉ báo khi gấp đôi sàn', dat(4, mo=290, cu=[(5, 0, 0)] * 2) == [] and dat(4, mo=310, cu=[(5, 0, 0)] * 2) == [('mo', 310)])
kt('xuất tệp và lật danh sách cũng xét riêng', dat(4, ds=3500, xuat=2500, cu=[(0, 500, 10)] * 8) == [('ds', 3500), ('xuat', 2500)])

# ---------- Báo ----------
dat(3, mo=700, cu=[(100, 0, 0)] * 10)
c.execute('DELETE FROM xem_nhieu WHERE tk=4')
tin = []
that = thong_bao.bao
thong_bao.bao = lambda loai, ai, tieu, nd, *a, **k: tin.append((loai, sorted(ai), tieu, nd, k.get('khoa')))
B.bao(c)
kt('báo mọi Chủ hệ thống, nói con số và ngày thường, không báo người đang bị xét', len(tin) == 1 and tin[0][1] == [1, 2] and '700' in tin[0][3] and '100' in tin[0][3] and 'Người sale' in tin[0][2], tin)
dat(1, mo=900, cu=[(10, 0, 0)] * 10)
tin.clear()
B.bao(c)
kt('Chủ hệ thống bị xét thì báo Chủ khác', [t[1] for t in tin if 'Người chu ' in t[2]] == [[2]], tin)
thong_bao.bao = that
B.bao(c)
B.bao(c)
n = nen.db().execute("SELECT COUNT(*) FROM tb_tin WHERE tieu LIKE '%nhiều khác thường%'").fetchone()[0]
kt('mỗi người mỗi ngày một tin, vòng sau không báo lại', n == 3, n)
kt('dòng ở Sức khỏe nêu tên và số', B.dong_kiem(c)[0] == 'canh' and '700' in B.dong_kiem(c)[2])
c.execute('DELETE FROM xem_nhieu')
kt('ngày thường thì dòng đó xanh', B.dong_kiem(c)[0] == 'tot')
B.TOI_DA = 50
for i in range(200):
    B.qua(4, 'an-cung', '/api/khach/xem', f'id={i}')
kt('bộ nhớ có trần', len(B._gap[4]) == 50)
kt('chỉ giữ số đếm: không tên, số điện thoại, từ khóa tìm', [r[1] for r in c.execute('PRAGMA table_info(xem_nhieu)')] == ['ngay', 'tk', 'mo', 'ds', 'xuat'] and all(isinstance(x, int) for v in B._gap.values() for x in v))

# ---------- Dấu vết trên tệp Excel ----------
goc = ns_nen.xlsx('Bảng thử', [['Tên', 'Tiền'], ['Khách <A> & "B"', 5], ['Khách C', 6]])
ra, so = tep.dau_vet.dong(goc.data, 'Người "thử" <&>\x07', 'An Cung')
z = zipfile.ZipFile(io.BytesIO(ra))
for t in z.namelist():
    ET.fromstring(z.read(t))
nguon = ''.join(' '.join(ET.fromstring(z.read('xl/worksheets/nguon-tep.xml')).itertext()))
kt('có trang nói ai xuất, lúc nào, ở đâu, bao nhiêu dòng', so == 2 and all(x in nguon for x in ('Người "thử" <&>', nen.hom_nay()[:4], 'An Cung', ' 2 ')), nguon)
kt('trang số liệu không đổi một byte: lọc, cộng, nạp lại như cũ', z.read('xl/worksheets/sheet1.xml') == zipfile.ZipFile(io.BytesIO(goc.data)).read('xl/worksheets/sheet1.xml'))
wb = z.read('xl/workbook.xml').decode()
kt('trang số liệu vẫn đứng đầu', wb.index('Bảng thử') < wb.index('Nguồn tệp') and re.search(r'rNguon"/></sheets>', wb))
kt('đóng dấu lần hai, tệp lạ, tệp hỏng thì trả nguyên', tep.dau_vet.dong(ra, 'x')[0] == ra and tep.dau_vet.dong(b'khong phai zip', 'x') == (b'khong phai zip', 0))
print('Mở, xuất dữ liệu khác thường, dấu vết tệp:', 'ĐẠT HẾT' if not sai else f'{len(sai)} phép kiểm sai')
sys.exit(bool(sai))
