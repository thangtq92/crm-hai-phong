"""Kiểm phần chọn sẵn ở Lỗi soi ban đêm: chỉ mục đủ hết điều kiện mới được tích sẵn, thiếu một điều hay không đọc ra được thì để trống. Xét trên toàn bộ đường thật, rồi trên mã giả sai từng điều một.
Chạy: python3 -X utf8 -B trung_tam/kiem/kd_chac_kiem.py"""
import json
import os
import subprocess
import sys
import tempfile

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)
kq = [0, 0]


def kt(ten, dung, xem=''):
    kq[not dung] += 1
    if not dung:
        print('  SAI  ', ten, str(xem)[:700])


LANH = """from .nen import route, rows, db
from . import phu
@route('GET', '/tt/api/lanh')
def lanh(x):
    return {'ds': rows(db().execute('SELECT ngay FROM ngay_le WHERE ngay>?', (x.q.get('tu') or '',))), 'k': phu.gon(2)}
"""
PHU = 'def gon(n):\n    return n + 1\n'
SAI = {  # tên điều bị phạm: (đoạn thay ở tệp chính, mã tệp phụ)
    'hỏi người gọi': ("phu.gon(2)", "x.user['id']", PHU), 'hỏi quyền người gọi': ('phu.gon(2)', "x.co('gia')", PHU), 'hỏi vai người gọi': ('phu.gon(2)', "x.la('chu')", PHU), 'đưa cả x cho hàm khác': ('phu.gon(2)', 'phu.gon(x)', PHU),
    'dùng kết nối của lượt gọi': ('phu.gon(2)', 'x.db', PHU), 'giới hạn theo phạm vi, nằm ở tệp khác': ('', '', PHU + 'def pham_vi(u):\n    return u\ngon = pham_vi\n'), 'trả 403 ở tệp khác': ('', '', 'def gon(n):\n    return 403\n'),
    'xóa dữ liệu ở tệp khác': ('', '', "from .nen import db\ndef gon(n):\n    db().execute('DELETE FROM ngay_le')\n"), 'đọc bảng khách ở tệp khác': ('', '', "from .nen import db\ndef gon(n):\n    return db().execute('SELECT id FROM customers')\n"),
    'đọc bảng cài đặt, chữ thường': ('', '', "from .nen import db\ndef gon(n):\n    return db().execute('SELECT 1 from rieng')\n"),
    'nối thêm bảng tài khoản': ('SELECT ngay FROM ngay_le WHERE', 'SELECT ngay FROM ngay_le JOIN tai_khoan WHERE', PHU), 'tên bảng ghép lúc chạy': ('', '', "from .nen import db\ndef gon(n):\n    return db().execute(f'SELECT 1 FROM {n}')\n"),
    'hàm nền chưa khai là lành': ('', '', 'from .nen import ghi\ndef gon(n):\n    return ghi()\n'), 'nạp cả tệp nền rồi gọi hàm chưa khai': ('', '', 'from . import nen\ndef gon(n):\n    return nen.nhat_ky(n)\n'),
    'gọi vào tệp xương sống': ('', '', 'from . import xuong\ndef gon(n):\n    return xuong.f(n)\n'), 'nạp thứ không tìm ra': ('', '', 'from . import la_hoac\ndef gon(n):\n    return la_hoac.f(n)\n'), 'mở tệp trên máy': ('', '', 'def gon(n):\n    return open(n).read()\n'),
    'gọi máy khác': ('', '', 'import urllib.request\ndef gon(n):\n    return urllib.request.urlopen(n)\n'), 'nạp trong hàm': ('', '', 'def gon(n):\n    import os\n    return os\n'), 'mã không đọc được': ('', '', 'def gon(n:\n'), 'hàm gọi tới không có': ('', '', 'x = 1\n')}
CAC_TEP = ('chinh.py', 'phu.py', 'xuong.py', 'nen.py', 'web/js/man.js', 'web/js/core.js')

with tempfile.TemporaryDirectory(prefix='kd-chac-') as T:
    os.environ['HP_DU_LIEU'] = os.path.join(T, 'dl')
    os.makedirs(os.environ['HP_DU_LIEU'])
    from trung_tam import cau_truc, kd_chac as C, kd_soan as S

    # Mọi đường thật
    THAT = json.loads(subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(GOC, 'trung_tam', 'ct_quet.py'), *(os.path.join(GOC, t) for t in ('loi', 'trung_tam', 'du_an'))], stdout=subprocess.PIPE, check=True).stdout)
    cu_doc, cu_day = cau_truc.doc, cau_truc.DAY
    noi = {}
    for a, b, *_ in THAT['day']:
        noi.setdefault(b, set()).add(a)
    for t, x in THAT['tep'].items():
        x['noi'] = len(noi.get(t, ()))
    cau_truc.doc = lambda: (THAT, False)
    that, so = S.ma_that(), ({}, {}, set())

    def muc(ma, khoa, cho=None, **k):
        return {'id': 1, 'ma': ma, 'khoa': khoa, 'yc': None, 'bo_muc': '', 'muc': 'canh', 'cho': json.dumps(cho or {})} | k

    def du_an(vung):
        return 'trung-tam' if vung == 'tt' else 'mau' if vung == 'loi' else vung
    san = sorted(k for k, x in that[0].items() if C.chac(muc(du_an(k[0]), f'hong_duong-{du_an(k[0])}-{k[1]}', {'duong': k[1], 'tep': x[0]}), that, so))
    kt('trong mọi đường thật chỉ một đường được chọn sẵn; thêm đường mới vào đây thì phải có người đọc mã của nó', len(that[0]) > 500 and san == [('tt', 'GET /api/viec/mau')], (len(that[0]), san))
    print(f'  Chọn sẵn {len(san)} trong {len(that[0])} đường: {san}')
    lot = [p for p in ('POST /api/tc/nhom/truong', 'POST /api/tc/nhom/them', 'GET /api/du-an/tinh-nang', 'GET /api/toi/ho-so', 'GET /api/tin-tuc') if ('tt', p) not in that[0] or ('tt', p) in san]
    kt('cấp quyền trưởng nhóm, thêm người, tính năng dự án, hồ sơ, tin tức theo từng người: có thật và không được chọn sẵn', not lot, lot)

    # Mã giả, sai từng điều một
    cau_truc.DAY = os.path.join(T, 'trung_tam')
    os.makedirs(os.path.join(cau_truc.DAY, 'web', 'js'))
    CT = {'chay': {'tt GET /tt/api/lanh': {'tep': 'trung_tam/chinh.py', 'dong': 3, 'ai': '', 'bang': {'tt:ngay_le': 'doc'}}}, 'tep': {f'trung_tam/{t}': {'dong': 100, 'noi': 99 if t in ('xuong.py', 'nen.py', 'web/js/core.js') else 1} for t in CAC_TEP}, 'chung': ['core']}
    cau_truc.doc = lambda: (CT, False)

    def ma(chinh=LANH, phu=PHU):
        C._doc.cache_clear()
        for t, chu in (('chinh.py', chinh), ('phu.py', phu), ('xuong.py', 'def f(n):\n    return n\n')):
            with open(os.path.join(cau_truc.DAY, t), 'w', encoding='utf-8') as f:
                f.write(chu)

    def duoc(so=so, **k):
        return C.chac(muc('trung-tam', 'hong_duong-trung-tam-GET /api/lanh', **k), S.ma_that(), so)
    ma()
    kt('đường đọc chung, bảng lành, hàm phụ lành thì được chọn sẵn', duoc())
    for ten, (cu, moi, phu) in SAI.items():
        ma(LANH.replace(cu, moi) if cu else LANH, phu)
        kt(f'không chọn sẵn: {ten}', not duoc())
    ma()
    for ten, doi in {'khai quyền ở đường': {'ai': "('chu',)"}, 'ghi vào bảng': {'bang': {'tt:ngay_le': 'ghi'}}, 'đọc bảng ngoài danh sách': {'bang': {'tt:tc_tin': 'doc'}}}.items():
        goc = CT['chay']['tt GET /tt/api/lanh']
        CT['chay']['tt GET /tt/api/lanh'] = goc | doi
        kt(f'không chọn sẵn: {ten}', not duoc())
        CT['chay']['tt GET /tt/api/lanh'] = goc
    CT['chay']['tt POST /tt/api/lanh'] = CT['chay']['tt GET /tt/api/lanh']
    kt('cùng đường có thêm cách gọi POST thì thôi', not duoc())
    del CT['chay']['tt POST /tt/api/lanh']
    CT['tep']['trung_tam/chinh.py']['noi'] = 40
    kt('tệp của đường là xương sống thì thôi', not duoc())
    CT['tep']['trung_tam/chinh.py']['noi'] = 1
    kt('từng giao, từng bỏ qua thì thôi', not duoc(yc=5) and not duoc(bo_muc='canh') and duoc())
    cau_truc.doc = lambda: (None, True)
    kt('chưa đọc xong mã thì thôi', not duoc())
    cau_truc.doc = lambda: (CT, False)
    kt('mục không phải lỗi phần mềm thì thôi', not C.chac(muc('trung-tam', 'canh_bao-dia'), S.ma_that(), so))

    # Lỗi ở Sổ lỗi
    S.TEP_MAN = {'trung_tam/web/js/man.js', 'trung_tam/web/js/core.js'}
    E = dict(id=7, ma='trung-tam', nguon='may-chu', loai='KeyError', noi='GET /tt/api/lanh', loi='‹…›', dau=['trung_tam/nen.py:9 chay', 'trung_tam/chinh.py:4 lanh', 'trung_tam/phu.py:2 gon'], cuoi='2026-12-31T01:00:00', lan=9, ban='', tt='moi', nguoi=2)
    W = dict(nguon='trinh-duyet', loai='TypeError', noi='Màn man /api/lanh', dau=['f (man.js:5:1)'])

    def loi(hong=True, **k):
        e = E | k
        return C.chac(muc('trung-tam', 'su_co-7'), S.ma_that(), ({7: e | {'dau': json.dumps(e['dau'])}}, {}, {('trung-tam', '/api/lanh')} if hong else set()))
    kt('lỗi máy chủ đúng chỗ; lỗi trình duyệt hai người gặp và máy chủ cũng thấy hỏng: chọn sẵn', loi() and loi(**W))
    kt('lỗi trình duyệt: một người gặp, hay máy chủ chưa thấy hỏng thì thôi', not loi(**W, nguoi=1) and not loi(False, **W))
    kt('dấu vết ở tệp xương sống, tệp lạ, hay không có thì thôi', not any(loi(**W | {'dau': d}) for d in (['f (core.js:5:1)'], ['f (man.js:5:1)', 'g (core.js:5:1)'], ['f (man.js:5:1)', 'g (la.js:5:1)'], [], ['f']))
       and not any(loi(dau=d) for d in (['trung_tam/chinh.py:4 a', 'trung_tam/xuong.py:1 f'], ['trung_tam/nen.py:9 a'], [])))
    S.TEP_MAN = {'trung_tam/web/js/khac.js'}
    kt('dấu vết .js ngoài TEP_MAN thì thôi, lỗi máy chủ không bị ảnh hưởng', not loi(**W) and loi())
    kt('tái phát, loại lạ, hai đường, không đường, câu lỗi nhạy thì thôi', not any(loi(**k) for k in (dict(tt='tai_phat'), dict(loai='BO QUA'), dict(noi='GET /tt/api/lanh /api/khac'), dict(noi='Màn man'), dict(loi='Sai mật khẩu'))))
    kt('lỗi vừa bị đổi ở Sổ lỗi thì thôi', not C.chac(muc('trung-tam', 'su_co-8'), S.ma_that(), so))
    cau_truc.doc, cau_truc.DAY = cu_doc, cu_day

print(f'kd_chac_kiem.py: {kq[0]}/{sum(kq)} đạt')
sys.exit(1 if kq[1] else 0)
