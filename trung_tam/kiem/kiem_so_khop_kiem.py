"""Kiểm phép đối chiếu giữa các nơi và việc tự tạo từ chỗ lệch (kiem_so_khop.py, kiem_so_viec.py). Chạy: python -X utf8 -B trung_tam/kiem/kiem_so_khop_kiem.py
Kho tạm, giờ giả. Dự án là hàm giả trả số dựng sẵn, lượt gom là hàm thật. Phần quyền mở máy chủ thật."""
import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import threading
import traceback
from types import SimpleNamespace

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TAM = tempfile.mkdtemp(prefix='so-khop-')
os.environ.update(HP_DU_LIEU=TAM, HP_DU_AN=os.path.join(TAM, 'du_an'))
DU_AN = {'mot': (1, 'Dự án Một'), 'hai': (2, 'Dự án Hai'), 'ba': (3, 'Dự án Ba')}
os.makedirs(os.path.join(TAM, 'trung-tam'))
for _ma, (_, _ten) in DU_AN.items():
    os.makedirs(os.path.join(TAM, 'du_an', _ma))
    with open(os.path.join(TAM, 'du_an', _ma, 'du_an.json'), 'w', encoding='utf-8') as f:
        json.dump({'ma': _ma, 'ten': _ten}, f)
sys.path[:0] = [GOC, os.path.join(GOC, 'trung_tam', 'kiem')]
from trung_tam import nen  # noqa: E402

GIO = ['2026-12-16T11:00:00']
nen.bay_gio, nen.hom_nay = lambda: GIO[0], lambda: GIO[0][:10]  # đặt trước khi các tệp khác chép tên hàm
from ns_chung import May  # noqa: E402
from trung_tam import du_an, gom, kiem_so as K, kiem_so_khop as KH, kiem_so_phep as P, kiem_so_viec as V, ns_nen, toan_canh as tc, yc_duyet as Y, yc_sua  # noqa: E402

so, sai, TR = 0, [], 1_000_000


def kt(ten, dung, ct=''):
    global so
    so += 1
    if not dung:
        sai.append(ten)
        print('  HỎNG ', ten, str(ct)[:700])


def ng(n):
    return (dt.date.fromisoformat(GIO[0][:10]) + dt.timedelta(n)).isoformat()


def toi(phut):
    GIO[0] = (dt.datetime.fromisoformat(GIO[0]) + dt.timedelta(minutes=phut)).isoformat()


# ---------- Dự án giả ----------
SO_DA, TAT, GOM_HONG, PHEP, LECH360 = {}, set(), set(), {}, {}


def goi(ma, method, duong, body=None, cho=10):
    if db.in_transaction:
        raise AssertionError('đang giữ khóa ghi mà hỏi dự án')
    if ma in TAT:
        raise nen.Loi('Dự án đang tắt', 503)
    if duong.startswith('/noi-bo/so-ngay'):
        tu, den = duong.split('tu=')[1].split('&den=')
        return {'ngay': {n: dict(o) for n, o in SO_DA[ma].items() if tu <= n <= den}, 'nay': {}}
    if duong.startswith('/noi-bo/toan-canh'):
        o = SO_DA[ma][GIO[0][:10]]
        return {'nay': {'don': o['don_moi'], 'tien': o['doanh_so'] + LECH360.get(ma, 0)}, 'nguoi': []}
    return PHEP.get(ma) or {'luc': GIO[0], 'dang': False, 'ds': []}


def lay(ma, tu=None):
    def lam():
        if ma not in GOM_HONG and ma not in TAT:
            gom._lay(ma, tu or ng(-44))
    t = threading.Thread(target=lam)
    t.start()
    return t


nen.khoi_tao()
ns_nen.khoi_tao()
Y.khoi_tao()
db = nen.db()
du_an.goi, gom.lay, K.CHO_DA, KH._MO = goi, lay, 1, -10**6
du_an._khai.update({ma: {'ma': ma, 'ten': ten} for ma, (_, ten) in DU_AN.items()})
for i, v in ((1, 'chu'), (2, 'lanh_dao')):
    db.execute('INSERT INTO tai_khoan(id,ten,ten_dang_nhap,vai_he_thong,tao) VALUES(?,?,?,?,?)', (i, v, v, v, 'x'))
for ma, (i, ten) in DU_AN.items():
    db.execute('INSERT OR REPLACE INTO du_an(id,ma,ten,bat) VALUES(?,?,?,1)', (i, ma, ten))
db.execute('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id,mo) VALUES(2,1,1,1)')
db.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc) VALUES(900000,'moc','tay','mốc','loai','2026-01-01')")  # mã nhỏ trùng việc thật Sổ yêu cầu đã ghi xong
KHAC = {m: P.SO.pop(m) for m in list(P.SO) if not m.startswith('khop_')}  # phép nhân sự, quyền có bài riêng
X = {v: SimpleNamespace(user={'id': i, 'vai_he_thong': v, 'ten_dang_nhap': v, 'ten': v}, db=db, q={}, body={}, la=lambda *a, v=v: v in a) for i, v in ((1, 'chu'), (2, 'lanh_dao'))}


def dung():
    """Ba dự án bán đều, đã gom đủ tới lúc này. Đặt lại 11 giờ để không lượt nào trôi qua nửa đêm."""
    GIO[0] = '2026-12-16T11:00:00'
    for t in ('so_ngay', 'so_nay', "rieng WHERE khoa LIKE 'kiem_so%'", 'yc_muc WHERE id<>900000'):
        db.execute(f"DELETE FROM {t}")
    for d in (TAT, GOM_HONG, PHEP, LECH360):
        d.clear()
    for ma in DU_AN:
        SO_DA[ma] = {ng(n): {'khach_moi': 4, 'don_moi': 3, 'doanh_so': 3 * TR} for n in range(-120, 1)}
        gom._lay(ma, gom.TU_DAU)


def dong(ma):
    kq = P.SO[ma].ham()
    return kq if isinstance(kq, tuple) else (kq, {})


def viec(tt='moi'):
    return nen.rows(db.execute('SELECT * FROM yc_muc WHERE id<>900000 AND tt=? ORDER BY id', (tt,)))


def luot(phut=60):
    """Tới lượt sau: dự án nào không hỏng thì đã tự gom lại, như vòng gom mỗi 5 phút."""
    toi(phut)
    for ma in DU_AN:
        lay(ma).join()
    K.chay()
    return viec()


def sua_bang(ma, ngay, khoa, n):
    db.execute('UPDATE so_ngay SET gia_tri=gia_tri+? WHERE du_an_id=? AND ngay=? AND khoa=?', (n, DU_AN[ma][0], ngay, khoa))


try:
    # ---------- 1. Từng phép: im khi khớp, báo khi lệch ----------
    dung()
    for ma in P.SO:
        kt(f'{ma}: khớp thì im', dong(ma) == ([], {}), dong(ma))
    sua_bang('mot', ng(-3), 'doanh_so', TR)
    sua_bang('hai', ng(-90), 'khach_moi', -1)
    sua_bang('hai', ng(-91), 'khach_moi', -1)
    ds = dong('khop_ngay')[0]
    kt('D3: bắt đúng hai chỗ trong 90 ngày', [(r['da'], r['ngay']) for r in ds] == [('mot', ng(-3)), ('hai', ng(-90))], ds)
    kt('D3: nêu hai nơi, hai số, lệch bao nhiêu, ngày, dự án', all(c in ds[0]['ten'] + ds[0]['ct'] for c in ('13/12/2026', 'Dự án Một', 'Trung tâm đã gom: 4.000.000đ', 'Hỏi lại dự án: 3.000.000đ', 'Lệch 1.000.000đ')), ds[0])
    TAT.add('hai')
    ds, loi = dong('khop_ngay')
    kt('D3: dự án không hỏi được là chưa kiểm được, không phải khớp', len(ds) == 1 and list(loi) == ['hai'], loi)
    dung()
    LECH360['ba'] = 2 * TR
    ds = dong('khop_hom_nay')[0]
    kt('D4: số hôm nay hai nơi khác nhau', [r['khoa'] for r in ds] == [f'ba:{ng(0)}:doanh_so'] and 'Lệch 2.000.000đ' in ds[0]['ct'], ds)
    LECH360.clear()
    SO_DA['ba'][ng(0)]['doanh_so'] += TR
    kt('D4: vừa lên đơn sau lượt gom thì gom tươi rồi mới so, không báo nhầm', dong('khop_hom_nay') == ([], {}))
    SO_DA['ba'][ng(0)]['doanh_so'] += TR
    GOM_HONG.add('ba')
    toi(5)
    ds, loi = dong('khop_hom_nay')
    kt('D4: không lấy được số mới để so thì nói chưa kiểm được', not ds and list(loi) == ['ba'], (ds, loi))
    dung()
    cu, tc.du_bao = tc.du_bao, lambda *a: TR
    ds = dong('khop_du_bao')[0]
    tc.du_bao = cu
    kt('D8: dự báo nhỏ hơn số đã bán, từng dự án và cả công ty', [r['da'] for r in ds] == ['mot', 'hai', 'ba', 'tt'] and 'Từ đầu tháng: 48.000.000đ' in ds[0]['ct'], ds)
    GOM_HONG.add('hai')
    toi(KH.TRE)
    kt(f'D9: đúng {KH.TRE} phút chưa báo', dong('khop_gom')[0] == [])
    toi(1)
    lay('mot').join()
    lay('ba').join()
    ds = dong('khop_gom')[0]
    kt(f'D9: quá {KH.TRE} phút thì báo đúng dự án đó', [r['da'] for r in ds] == ['hai'] and 'từ 11:00 ngày 16/12/2026' in ds[0]['ten'], ds)
    db.execute('UPDATE du_an SET bat=0 WHERE id=2')
    kt('D9: dự án đã tắt thì không kể', dong('khop_gom')[0] == [])
    db.execute('UPDATE du_an SET bat=1 WHERE id=2')
    db.execute('DELETE FROM so_nay WHERE du_an_id=2')
    kt('D9: chưa gom lần nào cũng báo', 'chưa gom số lần nào' in dong('khop_gom')[0][0]['ten'])
    KH._MO = KH.time.monotonic()
    kt('D9: Trung tâm vừa mở lại thì chưa kiểm được, không báo nhầm', dong('khop_gom') == ([], {'hai': 'Vừa mở lại, chờ lượt gom'}))
    KH._MO = -10**6

    # ---------- 2. Gốc chung, một việc ----------
    dung()
    GOM_HONG.add('hai')
    sua_bang('hai', ng(-30), 'don_moi', 1)  # lệch cũ, không phải do ngừng gom hôm nay
    SO_DA['hai'][ng(0)] = {'khach_moi': 9, 'don_moi': 7, 'doanh_so': 8 * TR}
    ds = luot()
    d = K.tom_tat(X['chu'])
    kt('ngừng gom: một gốc kèm hai số lệch hôm nay', [(g['da'], g['so'], len(g['con'])) for g in d['goc']] == [('hai', 2, 2)], d['goc'])
    kt('đúng một việc, ở ngăn Chờ duyệt, chưa ai duyệt', len(ds) == 1 and ds[0]['tt'] == 'moi' and ds[0]['phien'] == ds[0]['gui'] == '' and ds[0]['tieu'].startswith('Dự án Hai chưa gom số từ 11:'), ds)
    kt('câu việc có mã phép và số dòng của cả gốc', 'khop_gom (1 dòng), khop_hom_nay (2 dòng)' in ds[0]['hoi'], ds[0]['hoi'])
    ds = luot()
    kt('lệch cũ hơn đứng riêng: mức canh qua hai lượt mới thành việc', len(ds) == 2 and 'khop_ngay (1 dòng)' in ds[1]['hoi'] and '16/11/2026' in ds[1]['hoi'], ds)
    kt('lượt ba không tạo lại', [r['id'] for r in luot()] == [r['id'] for r in ds])
    d = K.tom_tat(X['chu'])
    kt('màn có hai việc, kèm mã việc', [v['yc'] for v in d['viec']] == [Y.ma(r['id']) for r in ds] and d['viec'][0]['phep'] == ['khop_gom', 'khop_hom_nay'], d['viec'])

    # ---------- 3. Hết lệch, lệch lại, không kiểm được ----------
    Y.dat(1, [ds[0]['id']], 'hang')
    TAT.add('hai')
    luot()
    kt('dự án tắt thì vẫn là chưa gom, không ghi đã khớp', 'Máy kiểm lại' not in viec('hang')[0]['hoi'])
    TAT.clear()
    GOM_HONG.clear()
    luot()
    r, r2 = viec('hang')[0], viec()[0]
    kt('gom lại xong thì ghi đã khớp kèm giờ, việc giữ nguyên ngăn', r['hoi'].endswith(f'Máy kiểm lại: đã khớp lúc {V._gio(GIO[0])}.') and 'đã khớp' in r2['hoi'], r['hoi'][-120:])
    luot()
    kt('vẫn khớp thì không ghi thêm', viec('hang')[0]['hoi'] == r['hoi'])
    GOM_HONG.add('hai')
    luot()
    r = viec('hang')[0]
    kt('lệch trở lại thì ghi vào đúng việc cũ', r['hoi'].count('Máy kiểm lại') == 1 and 'lệch trở lại' in r['hoi'] and len(viec()) == 1, r['hoi'][-120:])
    Y.dat(1, [r['id']], 'loai')
    luot()
    kt('đã loại trừ mà vẫn lệch thì không tạo lại', len(viec()) == 1 and not viec('hang'))
    yc_sua.xoa(1, [r['id']])
    luot()
    kt('đã xóa mà vẫn lệch thì không tạo lại', len(viec()) == 1)
    GOM_HONG.clear()
    luot()
    GOM_HONG.add('hai')
    kt('khớp rồi lệch lần mới thì được tạo việc mới', len(luot()) == 2, viec())
    cu, Y._da_xong = Y._da_xong, lambda: {viec()[-1]['id']}
    luot()
    Y._da_xong = cu
    kt('đội báo xong mà vẫn lệch thì tạo việc mới', len(viec()) == 3)

    # ---------- 4. Phép của dự án, trần mỗi lượt, không lộ dữ liệu ----------
    dung()

    def phep(ma, muc='nguy', tt='co', n=2, nhom='tien'):
        return {'ma': ma, 'ten': 'Phép của 0912 345 678', 'nhom': nhom, 'muc': muc, 'tt': tt, 'so': n, 'tien': 98765432, 'loi': '', 'vi_sao': 'Nguyễn Văn Khách', 'cach_sua': ''}
    PHEP['mot'] = {'luc': GIO[0], 'dang': False, 'ds': [phep(f'p{i}') for i in range(7)] + [phep('goi', 'goi_y'), phep('canh', 'canh')]}
    ds = luot()
    kt('mỗi lượt tối đa 5 việc', len(ds) == V.MOI_LUOT == 5, len(ds))
    ds = luot()
    kt('lượt sau tạo tiếp phần còn lại; gợi ý không thành việc; mức canh chờ dự án kiểm lượt mới', len(ds) == 7 and not any('goi (' in r['hoi'] or 'canh (' in r['hoi'] for r in ds), [r['hoi'] for r in ds[5:]])
    PHEP['mot'] = PHEP['mot'] | {'luc': GIO[0]}
    kt('dự án kiểm lượt mới vẫn còn thì mức canh thành việc', len(luot()) == 8)
    chu = json.dumps([[r['tieu'], r['hoi']] for r in viec()], ensure_ascii=False)
    kt('câu việc không có số điện thoại, tên khách, số tiền', not any(c in chu for c in ('0912', '345 678', 'Nguyễn', '98765432', '98.765.432')), chu)
    n = len(viec())
    PHEP['hai'] = {'luc': GIO[0], 'dang': False, 'ds': [phep(f'n-{a}', nhom=a) for a in ('khach', 'ns', 'quyen', 'cau_hinh', 'dung')]}
    kt('chăm khách, nhân sự, quyền, cấu hình chỉ hiện trên màn, không thành việc của đội', len(luot()) == n, viec()[n:])
    PHEP.pop('hai')
    PHEP['mot'] = {'luc': GIO[0], 'dang': False, 'ds': [phep('p0', tt='hong', n=None)]}
    luot()
    kt('phép hỏng, phép biến mất thì không ghi đã khớp', 'Máy kiểm lại' not in json.dumps([r['hoi'] for r in viec()], ensure_ascii=False))
    dung()
    LECH360['hai'] = TR
    luot()
    ds = luot()
    chu = ds[0]['tieu'] + ds[0]['hoi'] if ds else ''
    kt('lệch tiền: câu việc chỉ có số dòng và ngày, không có số tiền', len(ds) == 1 and 'đ.' not in chu and '000' not in chu and '16/12/2026' in chu, chu)
    dung()
    sua_bang('hai', ng(-50), 'don_moi', 1)
    K.chay()
    p, r = P.SO['khop_ngay'], K._doc(K.KHOA_KQ)['khop_ngay']['ds'][0]
    K.bo_qua(SimpleNamespace(**{**vars(X['chu']), 'body': {'ma': p.ma, 'khoa': r['khoa'], 'ly_do': 'Đã xem, đúng'}}))
    luot()
    kt('dòng đã ghi là đúng thì không thành việc', not luot() and K.tom_tat(X['chu'])['lich_su'][-1]['so'] == [], viec())

    # ---------- 5. Lịch sử, người xem ----------
    dung()
    K.chay()
    d = K.tom_tat(X['chu'])
    kt('lịch sử bắt đầu từ hôm nay, không dựng ngày cũ', [s['ngay'] for s in d['lich_su']] == [ng(0)] and d['lich_su'][0]['so'] == [], d['lich_su'])
    TAT.update(('ba',))
    GOM_HONG.update(('ba', 'hai'))
    LECH360['mot'] = TR
    toi(24 * 60)
    for ma in DU_AN:
        SO_DA[ma][ng(0)] = {'khach_moi': 1, 'don_moi': 1, 'doanh_so': TR}
    lay('mot').join()
    K.chay()
    toi(60)
    lay('mot').join()
    K.chay()
    d, g = K.tom_tat(X['chu']), K.tom_tat(X['lanh_dao'])
    nay = d['lich_su'][-1]
    kt('mỗi ngày một dòng, số dòng bằng số trên danh sách, ghi dự án không lấy được', len(d['lich_su']) == 2 and sum(o['n'] for o in nay['so']) == sum(p['so'] or 0 for p in d['ds'] if p['tt'] == 'co') and nay['thieu'] == ['ba'], nay)
    kt('lãnh đạo chỉ thấy số, việc, gốc của dự án mình', {o['da'] for o in g['lich_su'][-1]['so']} == {'mot'} and {v['da'] for v in g['viec']} == {'mot'} and {v['da'] for v in d['viec']} == {'mot', 'hai', 'ba'} and not g['goc'] and d['goc'] and not g['lich_su'][-1]['thieu'], (g['viec'], d['goc']))
    kt('người không vào được Duyệt việc thì không có đường mở', all(not v['duong'] for v in g['viec']))
    V.goi_thue.LA_KHACH, n = True, len(viec())
    db.execute("DELETE FROM rieng WHERE khoa='kiem_so_viec'")
    K.chay()
    V.goi_thue.LA_KHACH = False
    kt('máy chủ khách thuê không tạo việc', len(viec()) == n)
except Exception:  # noqa: BLE001
    kt('bài chạy tới cuối', False, traceback.format_exc()[-900:])
shutil.rmtree(TAM, ignore_errors=True)

with May(0) as m:
    m.so, m.sai = so, sai
    for v in ('hr', 'tn', 'a', 'la'):
        n = m.nguoi(v)
        m.kt(f'{v} không xem được số liệu, không bấm Kiểm lại được', n.get('/tt/api/kiem-so')[0] == n.get('/tt/api/kiem-so/dong?ma=khop_gom')[0] == n.post('/tt/api/kiem-so/chay')[0] == 403)
    ma, d = m.nguoi('chu').get('/tt/api/kiem-so')
    m.kt('chủ xem được, đủ trường cũ và mới', ma == 200 and {'ds', 'du_an', 'luc', 'dang', 'duoc_bo', 'han_bo', 'goc', 'viec', 'lich_su'} <= set(d), d)
