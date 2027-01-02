"""Kiểm phép đối chiếu giữa các nơi và việc tự tạo từ chỗ lệch (kiem_so_khop.py, kiem_so_viec.py, kiem_so_su.py). Chạy: python -X utf8 -B trung_tam/kiem/kiem_so_khop_kiem.py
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
from trung_tam import du_an, gom, kiem_so as K, kiem_so_khop as KH, kiem_so_phep as P, kiem_so_viec as V, ns_nen, yc_duyet as Y, yc_sua  # noqa: E402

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
SO_DA, TAT, GOM_HONG, PHEP, LECH360, SAI_GOM = {}, set(), set(), {}, {}, {}  # SAI_GOM {(mã, ngày, chỉ số): lệch}: lấy số về lần nào cũng sai chừng đó, tức lỗi thật của phần lấy số


def goi(ma, method, duong, body=None, cho=10):
    if db.in_transaction:
        raise AssertionError('đang giữ khóa ghi mà hỏi dự án')
    if ma in TAT:
        raise nen.Loi('Dự án đang tắt', 503)
    if duong.startswith('/noi-bo/so-ngay'):
        tu, den = duong.split('tu=')[1].split('&den=')
        return {'ngay': {n: dict(o) for n, o in SO_DA[ma].items() if tu <= n <= den}, 'nay': {}}
    if duong.startswith('/noi-bo/toan-canh'):
        o = SO_DA[ma][duong.split('tu=')[1][:10]]
        return {'nay': {'don': o['don_moi'], 'tien': o['doanh_so'] + LECH360.get(ma, 0)}, 'nguoi': []}
    return PHEP.get(ma) or {'luc': GIO[0], 'dang': False, 'ds': []}


LAY_THAT, LAY_MO = gom._lay, gom.lay


def lay_sai(ma, tu):
    LAY_THAT(ma, tu)
    for (m, ngay, khoa), n in SAI_GOM.items():
        if m == ma and ngay >= tu:
            db.execute('INSERT INTO so_ngay VALUES(?,?,?,?,?) ON CONFLICT DO UPDATE SET gia_tri=gia_tri+?', (DU_AN[ma][0], ngay, khoa, n, GIO[0], n))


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
gom._lay, du_an.goi, gom.lay, K.CHO_DA, KH._MO = lay_sai, goi, lay, 1, -10**6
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
    for d in (TAT, GOM_HONG, PHEP, LECH360, SAI_GOM):
        d.clear()
    for ma in DU_AN:
        SO_DA[ma] = {ng(n): {'khach_moi': 4, 'don_moi': 3, 'doanh_so': 3 * TR} for n in range(-120, 1)}
        gom._lay(ma, gom.TU_DAU)


def dong(ma):
    """(dòng lệch, chưa so được)."""
    return P.SO[ma].ham()[:2]


def bang(ma):
    """{dự án: số ngày đã so lại và bằng nhau}."""
    return {da: len(ds) for da, ds in P.SO[ma].ham()[2].items()}


def cuoi(r):
    """Dòng Máy kiểm lại của việc, '' nếu chưa có."""
    return r['hoi'].split('Máy kiểm lại: ')[1] if 'Máy kiểm lại: ' in r['hoi'] else ''


def o_phep(ma, v='chu'):
    return next(p for p in K.tom_tat(X[v])['ds'] if p['ma'] == ma and not p.get('da'))


def di(phut):
    """Chờ `phut` phút, các dự án vẫn được lấy số đều."""
    toi(phut)
    for ma in DU_AN:
        lay(ma).join()


def gom_tron(phut=60):
    """Lượt lấy trọn lúc 2 giờ sáng."""
    toi(phut)
    for ma in DU_AN:
        lay(ma, gom.TU_DAU).join()


def bo(ma, v='lanh_dao'):
    r = K._doc(K.KHOA_KQ)[ma]['ds'][0]
    K.bo_qua(SimpleNamespace(**{**vars(X[v]), 'body': {'ma': ma, 'khoa': r['khoa'], 'ly_do': 'Đã xem, đúng'}}))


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
    kt('trả rõ đã so bằng nhau những dự án, ngày nào', [bang(m) for m in ('khop_gom', 'khop_ngay', 'khop_hom_nay')] == [dict.fromkeys(DU_AN, n) for n in (1, 90, 1)], [bang(m) for m in P.SO])
    SAI_GOM['mot', ng(-3), 'doanh_so'] = TR
    lay('mot').join()
    sua_bang('hai', ng(-90), 'khach_moi', -1)
    sua_bang('hai', ng(-91), 'khach_moi', -1)
    ds = dong('khop_ngay')[0]
    kt('D3: bắt đúng hai chỗ trong 90 ngày', [(r['da'], r['ngay']) for r in ds] == [('mot', ng(-3)), ('hai', ng(-90))], ds)
    kt('D3: nêu hai nơi, hai số, lệch bao nhiêu, ngày, dự án', all(c in ds[0]['ten'] + ds[0]['ct'] for c in ('13/12/2026', 'Dự án Một', 'Trung tâm đã lấy về: 4.000.000đ', 'Hỏi lại dự án: 3.000.000đ', 'Lệch 1.000.000đ')), ds[0])
    sot = []
    for k in gom.KHOA:
        for n in (-1, -44, -45, -90):
            dung()
            SAI_GOM['ba', ng(n), k] = 1
            gom_tron()
            sot += [(k, n)] if [(r['ngay'], r['da']) for r in dong('khop_ngay')[0]] != [(ng(n), 'ba')] else []
    kt('D3: cả tám chỉ số, từ hôm qua tới 90 ngày, sai chỗ nào bắt chỗ đó', not sot, sot)
    dung()
    sua_bang('hai', ng(-90), 'khach_moi', -1)
    SAI_GOM['mot', ng(-3), 'doanh_so'] = TR
    lay('mot').join()
    TAT.add('hai')
    ds, loi = dong('khop_ngay')
    kt('D3: ngày lệch, dự án không hỏi được thì không nằm trong phần đã bằng nhau', bang('khop_ngay') == {'mot': 89, 'ba': 90}, bang('khop_ngay'))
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
    kt('D8: phép dự báo đã bỏ, vì dự báo luôn cộng cả phần đã bán nên không bao giờ kêu', 'khop_du_bao' not in P.SO)
    GOM_HONG.add('hai')
    toi(KH.TRE)
    kt(f'D9: đúng {KH.TRE} phút chưa báo', dong('khop_gom')[0] == [])
    toi(1)
    lay('mot').join()
    lay('ba').join()
    ds = dong('khop_gom')[0]
    kt(f'D9: quá {KH.TRE} phút thì báo đúng dự án đó', [r['da'] for r in ds] == ['hai'] and 'kể từ 11:00 ngày 16/12/2026' in ds[0]['ten'], ds)
    db.execute('UPDATE du_an SET bat=0 WHERE id=2')
    kt('D9: dự án đã tắt thì không kể', dong('khop_gom')[0] == [])
    db.execute('UPDATE du_an SET bat=1 WHERE id=2')
    db.execute('DELETE FROM so_nay WHERE du_an_id=2')
    kt('D9: chưa gom lần nào cũng báo', 'Chưa lấy được số từ Dự án Hai lần nào' == dong('khop_gom')[0][0]['ten'])
    KH._MO = KH.time.monotonic()
    kt('D9: Trung tâm vừa mở lại thì chưa kiểm được, không báo nhầm', dong('khop_gom') == ([], {'hai': 'Vừa mở lại, chờ lượt lấy số'}))
    KH._MO = -10**6

    # ---------- 2. Gốc chung, một việc ----------
    dung()
    GOM_HONG.add('hai')
    sua_bang('hai', ng(-30), 'don_moi', 1)  # lệch cũ, không phải do ngừng gom hôm nay
    SO_DA['hai'][ng(0)] = {'khach_moi': 9, 'don_moi': 7, 'doanh_so': 8 * TR}
    kt('lượt đầu thấy lệch: chưa tạo việc, màn ghi đang chờ, không tính là sai', not luot() and [(o_phep(m)['tt'], o_phep(m)['so'], o_phep(m)['cho']) for m in ('khop_gom', 'khop_hom_nay', 'khop_ngay')] == [('cho', 0, 1), ('cho', 0, 2), ('cho', 0, 1)], K.tom_tat(X['chu'])['ds'])
    ds = luot()
    d = K.tom_tat(X['chu'])
    kt('ngừng gom: một gốc kèm hai số lệch hôm nay', [(g['da'], g['so'], len(g['con'])) for g in d['goc']] == [('hai', 2, 2)], d['goc'])
    kt('hai gốc hai việc, ở ngăn Chờ duyệt, chưa ai duyệt', len(ds) == 2 and all(r['tt'] == 'moi' and r['phien'] == r['gui'] == '' for r in ds) and ds[0]['tieu'] == 'Chưa lấy được số từ Dự án Hai kể từ 11:00 ngày 16/12/2026', ds)
    kt('câu việc có mã phép và số dòng của cả gốc', 'khop_gom (1 dòng), khop_hom_nay (2 dòng)' in ds[0]['hoi'], ds[0]['hoi'])
    kt('lệch cũ hơn ngày ngừng lấy số thì đứng riêng', 'khop_ngay (1 dòng)' in ds[1]['hoi'] and '16/11/2026' in ds[1]['hoi'], ds)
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
    luot()
    kt('khớp rồi lệch lần mới thì được tạo việc mới', len(luot()) == 2, viec())
    cu, Y._da_xong = Y._da_xong, lambda: {viec()[-1]['id']}
    luot()
    Y._da_xong = cu
    kt('đội báo xong mà vẫn lệch thì tạo việc mới', len(viec()) == 3)

    # ---------- 4. Phép của dự án, trần mỗi lượt, không lộ dữ liệu ----------
    dung()

    def phep(ma, muc='nguy', tt='co', n=2, nhom='tien'):
        return {'ma': ma, 'ten': 'Phép của 0912 345 678', 'nhom': nhom, 'muc': muc, 'tt': tt, 'so': n, 'tien': 98765432, 'loi': '', 'vi_sao': 'Nguyễn Văn Khách', 'cach_sua': ''}

    def dat(ma, *ds):
        PHEP[ma] = {'luc': GIO[0], 'dang': False, 'ds': list(ds)}

    def luot_da(*ds, ma='mot', lan=2):
        """Dự án kiểm lại rồi Trung tâm lập việc, `lan` lượt cách nhau 60 phút."""
        for _ in range(lan):
            di(60)
            dat(ma, *ds)
            K.chay()
        return viec()
    kt('hai danh sách phép được thành việc đúng như đã chốt', (V.VIEC_TT, V.VIEC_DA) == (('khop_gom', 'khop_tron', 'khop_ngay', 'khop_hom_nay'), ('tong_lech', 'mon_lech', 'pos_lech_ngay', 'pos_chua_doc')))
    hang_ngay = [phep(m) for m in ('don_tre', 'don_trung', 'chua_gan_ban', 'chua_thu', 'giao_vuong', 'pos_dung', 'thieu_hang', 'ads_khong_ra_don', 'phep_moi_them')] + [phep('khach_qua_han', nhom='khach'), phep('luong_thieu', nhom='ns')]
    kt('việc hằng ngày và phép mới thêm không thành việc, vẫn hiện trên màn', not luot_da(*hang_ngay) and sum(p['tt'] == 'co' for p in K.tom_tat(X['chu'])['ds'] if p.get('da') == 'mot') == len(hang_ngay), viec())
    P.phep('khop_moi', 'Phép so mới thêm', 'khop', 'nguy')(lambda: ([P.dong('mot:x', 'x', 'y', da='mot', ngay=ng(-1))], {}, {}))
    kt('phép so giữa các nơi mới thêm ở Trung tâm cũng không thành việc', not luot() and not luot() and o_phep('khop_moi')['so'] == 1, viec())
    del P.SO['khop_moi']
    dung()
    kt('phép của dự án: lượt đầu chưa thành việc', not luot_da(phep('tong_lech'), lan=1))
    K.chay()
    kt('dự án chưa kiểm lượt mới thì vẫn chờ', not viec())
    kt('dự án kiểm lượt hai vẫn còn thì thành việc', len(luot_da(phep('tong_lech'), lan=1)) == 1, viec())
    r = luot_da(phep('tong_lech', n=6), lan=1)[0]
    kt('việc đang mở cập nhật số dòng', 'tong_lech (6 dòng)' in r['hoi'] and '(2 dòng)' not in r['hoi'], r['hoi'])
    r = luot_da(phep('tong_lech', tt='dat', n=0), lan=1)[0]
    kt('dự án báo hết dòng: chỉ có số đếm nên không ghi đã khớp', 'đã khớp' not in r['hoi'] and 'chỉ gửi số đếm' in cuoi(r), r['hoi'])
    r = luot_da(phep('tong_lech', tt='hong', n=None), lan=1)[0]
    kt('phép hỏng, phép biến mất thì không ghi đã khớp', 'đã khớp' not in r['hoi'] and 'chưa chạy được' in cuoi(r) and 'đã khớp' not in luot_da(lan=1)[0]['hoi'], r['hoi'])
    luot_da(phep('tong_lech', n=3), lan=1)
    Y.dat(1, [r['id']], 'loai')
    kt('đã loại mà số dòng không tăng thì không tạo lại, tăng thì được tạo', not luot_da(phep('tong_lech', n=3)) and len(luot_da(phep('tong_lech', n=4), lan=1)) == 1, viec())
    dung()
    V.VIEC_DA, cu = tuple(f'p{i}' for i in range(20)), V.VIEC_DA
    ds = luot_da(*[phep(f'p{i}') for i in range(20)])
    kt('mỗi ngày tối đa 5 việc', len(ds) == V.MOI_NGAY == 5, len(ds))
    for _ in range(4):
        ds = luot_da(*[phep(f'p{i}') for i in range(20)], lan=1)
    c = K.tom_tat(X['chu'])['chua_viec']
    kt('bấm Kiểm lại nhiều lần trong ngày vẫn 5, màn ghi còn mấy chỗ', len(ds) == 5 and c == {'so': 15, 'dong': 30, 'ly': 'ngay', 'da': ['mot'], 'ngay': 5, 'mo': 10}, c)
    yc_sua.xoa(1, [ds[0]['id']])
    kt('xóa bớt trong ngày cũng không được tạo thêm', len(luot_da(*[phep(f'p{i}') for i in range(20)], lan=1)) == 4)
    chu = json.dumps([[r['tieu'], r['hoi']] for r in viec()], ensure_ascii=False)
    kt('câu việc không có số điện thoại, tên khách, số tiền', not any(c in chu for c in ('0912', '345 678', 'Nguyễn', '98765432', '98.765.432')), chu)
    for _ in range(4):
        toi(24 * 60)
        for ma in DU_AN:
            SO_DA[ma][ng(0)] = {'khach_moi': 1, 'don_moi': 1, 'doanh_so': TR}
        gom_tron(0)
        ds = luot_da(*[phep(f'p{i}', muc='canh') for i in range(20)], lan=1)
    c = K.tom_tat(X['chu'])['chua_viec']
    kt('sang các ngày sau vẫn không quá 10 việc còn lệch', len(ds) == V.MO_TOI_DA == 10 and c['ly'] == 'mo' and c['so'] == 9, (len(ds), c))
    ds = luot_da(*[phep(f'p{i}', muc='nguy' if i == 9 else 'canh') for i in range(20)], lan=1)
    kt('đủ 10 việc rồi thì mức cần xử lý ngay vẫn được tạo', len(ds) == 11 and 'p9 (' in ds[-1]['hoi'] and K.tom_tat(X['chu'])['chua_viec']['so'] == 8, len(ds))
    kt('lãnh đạo dự án khác không thấy số chỗ chưa thành việc', K.SU.cho_man(X['lanh_dao'], {'hai': 'Dự án Hai'}, {})['chua_viec'] is None)
    V.VIEC_DA = cu
    dung()
    LECH360['hai'] = TR
    luot()
    ds = luot()
    chu = ds[0]['tieu'] + ds[0]['hoi'] if ds else ''
    kt('lệch tiền: câu việc chỉ có số dòng và ngày, không có số tiền', len(ds) == 1 and 'đ.' not in chu and '000' not in chu and '16/12/2026' in chu, chu)
    dung()
    SAI_GOM['hai', ng(-50), 'don_moi'] = 1
    gom_tron()
    K.chay()
    bo('khop_ngay', 'chu')
    gom_tron()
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
    for _ in range(2):
        toi(60)
        lay('mot').join()
        K.chay()
    d, g = K.tom_tat(X['chu']), K.tom_tat(X['lanh_dao'])
    nay = d['lich_su'][-1]
    kt('mỗi ngày một dòng, số dòng bằng số trên danh sách, ghi dự án không lấy được', len(d['lich_su']) == 2 and sum(o['n'] for o in nay['so']) == sum(p['so'] or 0 for p in d['ds'] if p['tt'] == 'co') and nay['thieu'] == ['ba'], nay)
    kt('lãnh đạo chỉ thấy số, việc, gốc của dự án mình', {o['da'] for o in g['lich_su'][-1]['so']} == {'mot'} and {v['da'] for v in g['viec']} == {'mot'} and {v['da'] for v in d['viec']} == {'mot', 'hai', 'ba'} and not g['goc'] and d['goc'] and not g['lich_su'][-1]['thieu'], (g['viec'], d['goc']))
    kt('người không vào được Duyệt việc thì không có đường mở', all(not v['duong'] for v in g['viec']))
    st = K._doc(V.KHOA)
    st['viec']['tt:khop_hom_nay:'] = st['viec'].pop('tt:khop_gom:hai')
    with nen.ghi() as c:
        V.ghi_rieng(c, V.KHOA, st)
    kt('người chỉ quản một dự án không thấy việc của cả công ty', {v['da'] for v in K.tom_tat(X['lanh_dao'])['viec']} == {'mot'} and '' in {v['da'] for v in K.tom_tat(X['chu'])['viec']})
    K.goi_thue.LA_KHACH, n = True, len(viec())
    db.execute("DELETE FROM rieng WHERE khoa='kiem_so_viec'")
    K.chay()
    kt('máy chủ khách thuê không tạo việc, màn được báo để không hiện câu thành việc', len(viec()) == n and K.tom_tat(X['chu'])['tao_viec'] is False)
    K.goi_thue.LA_KHACH = False
    dung()
    for ma in DU_AN:
        for n in range(46, 91):
            for k in ('tien_giao', 'tien_thu', 'don_hoan', 'tien_hoan', 'lien_he'):
                SAI_GOM[ma, ng(-n), k] = 1
    gom_tron()
    K.chay()
    gom_tron()
    K.chay()
    d = K.tom_tat(X['chu'])
    kt('quá 500 dòng: màn và lịch sử cùng đủ số dòng', o_phep('khop_ngay')['so'] == 675 == sum(o['n'] for o in d['lich_su'][-1]['so']), (o_phep('khop_ngay'), d['lich_su'][-1]))
    kt('lãnh đạo cũng thấy đủ số dòng của dự án mình', o_phep('khop_ngay', 'lanh_dao')['so'] == 225 == sum(o['n'] for o in K.tom_tat(X['lanh_dao'])['lich_su'][-1]['so']), o_phep('khop_ngay', 'lanh_dao'))
    kt('màn ghi đang so những gì', d['pham_vi'] == {'nay': ['Đơn mới', 'Doanh số'], 'cu': list(KH.TEN.values()), 'so_ngay': 90, 'cho': 30}, d['pham_vi'])

    # ---------- 6. Chỉ nói đã khớp khi đã so lại thấy bằng nhau ----------
    def ngay_moi():
        toi(24 * 60)
        for ma in DU_AN:
            SO_DA[ma][ng(0)] = {'khach_moi': 1, 'don_moi': 1, 'doanh_so': TR}

    def lech_cu(ma='mot', n=-60):
        """Một việc đang mở về một ngày cũ mà lấy trọn lại vẫn lệch."""
        dung()
        SAI_GOM[ma, ng(n), 'doanh_so'] = TR
        gom_tron()
        K.chay()
        gom_tron()
        K.chay()
        return viec()
    ds = lech_cu()
    kt('lệch ngày cũ còn nguyên sau lượt lấy trọn thì thành việc', len(ds) == 1 and '17/10/2026' in ds[0]['hoi'], ds)
    bo('khop_ngay')
    r, gio = luot()[0], K._doc(K.KHOA_BO)['khop_ngay'].popitem()[1]['luc']
    v = K.tom_tat(X['chu'])['viec'][0]
    kt('có người bấm Đúng là vậy: việc còn mở, ghi lúc xác nhận, không ghi đã khớp', 'đã khớp' not in r['hoi'] and cuoi(r) == f'có người xác nhận dòng này đúng lúc {V._gio(gio)}, việc còn mở.' and (v['kiem'], v['khop']) == ('xac_nhan', ''), (r['hoi'], v))
    SAI_GOM.clear()
    gom_tron()
    K.chay()
    kt('sau đó so lại thấy bằng nhau thì mới ghi đã khớp', cuoi(viec()[0]).startswith('đã khớp lúc'), viec()[0]['hoi'])
    lech_cu('hai')
    db.execute('UPDATE du_an SET bat=0 WHERE id=2')
    r = luot()[0]
    kt('dự án tắt: việc còn mở, ghi lý do', 'đã khớp' not in r['hoi'] and 'chưa kiểm lại được' in cuoi(r) and 'dự án đang tắt' in cuoi(r), r['hoi'])
    n = db.execute("SELECT COUNT(*) FROM nhat_ky").fetchone()[0]
    kt('lý do không đổi thì không ghi thêm', luot()[0]['hoi'] == r['hoi'] and db.execute("SELECT COUNT(*) FROM nhat_ky").fetchone()[0] == n)
    db.execute('UPDATE du_an SET bat=1 WHERE id=2')
    kt('bật lại mà còn lệch thì ghi vẫn còn lệch', cuoi(luot()[0]).startswith('vẫn còn lệch'), viec())
    TAT.add('hai')
    r = luot()[0]
    kt('dự án không trả lời: việc còn mở, ghi lý do', 'đã khớp' not in r['hoi'] and 'Dự án đang tắt' in cuoi(r), r['hoi'])
    cu, du_an.goi = du_an.goi, lambda *a, **k: 1 / 0
    r = luot()[0]
    du_an.goi = cu
    kt('hỏi dự án bị lỗi lạ: việc còn mở', 'đã khớp' not in r['hoi'] and 'chưa kiểm lại được' in cuoi(r), r['hoi'])
    lech_cu(n=-90)
    for _ in range(3):
        ngay_moi()
        gom_tron()
        K.chay()
    r = viec()[0]
    kt('ngày trôi quá 90 ngày vẫn được so lại, còn lệch thì không ghi đã khớp', 'đã khớp' not in r['hoi'] and dong('khop_ngay')[0][0]['ngay'] < ng(-90), (r['hoi'], dong('khop_ngay')))
    SAI_GOM.clear()
    gom_tron()
    K.chay()
    kt('ngày quá 90 ngày đã bằng nhau thì ghi đã khớp', cuoi(viec()[0]).startswith('đã khớp'), viec()[0]['hoi'])
    dung()
    LECH360['hai'] = TR
    luot()
    luot()
    D = ng(0)
    ngay_moi()
    r = luot()[0]
    kt('lệch hôm nay, sang ngày mới vẫn lệch: so lại đúng ngày đó, việc còn mở', 'đã khớp' not in r['hoi'] and D in {d['ngay'] for d in dong('khop_hom_nay')[0]}, r['hoi'])
    LECH360.clear()
    luot()
    kt('so lại đúng ngày đó thấy bằng nhau thì ghi đã khớp', cuoi(viec()[0]).startswith('đã khớp') and len(viec()) == 1, [r['hoi'] for r in viec()])
    dung()
    LECH360['hai'] = TR
    luot()
    luot()
    LECH360.clear()
    TAT.add('hai')
    ngay_moi()
    TAT.discard('hai')
    cu, K.P.SO['khop_hom_nay'].ham = K.P.SO['khop_hom_nay'].ham, lambda: 1 / 0
    r = luot()[0]
    K.P.SO['khop_hom_nay'].ham = cu
    kt('phép hỏng qua ngày mới: việc còn mở, ghi phép hỏng', 'đã khớp' not in r['hoi'] and 'phép kiểm đang hỏng' in cuoi(r), r['hoi'])
    kt('phép chạy lại thì vẫn nhớ ngày phải so', cuoi(luot()[0]).startswith('đã khớp'), viec()[0]['hoi'])
    dung()
    LAY_CU, KH.gom.co_phan = gom.co_phan, lambda luc, ngay: False
    SO_DA['mot'] = {n: dict.fromkeys(o, 0) for n, o in SO_DA['mot'].items()}
    kt('Trung tâm chưa có số mà dự án trả 0: chưa so được, không phải bằng nhau', bang('khop_ngay').get('mot', 0) == 0 and 'mot' in dong('khop_ngay')[1])
    gom.co_phan = LAY_CU

    # ---------- 7. Chờ đồng bộ, số tươi, cập nhật việc ----------
    dung()
    GIO[0] = '2026-12-16T23:57:00'
    for ma in DU_AN:
        lay(ma).join()
    SO_DA['mot'][ng(0)] = {'khach_moi': 4, 'don_moi': 4, 'doanh_so': 4 * TR}
    GIO[0] = '2026-12-17T00:02:00'
    for ma in DU_AN:
        SO_DA[ma][ng(0)] = {'khach_moi': 0, 'don_moi': 0, 'doanh_so': 0}
    kt('đơn lên lúc 23:59, kiểm lúc 0:02: lấy số tươi rồi mới so, không báo lệch giả', dong('khop_ngay') == ([], {}) and dong('khop_hom_nay') == ([], {}), dong('khop_ngay'))
    dung()
    toi(3)
    SO_DA['mot'][ng(-10)]['don_hoan'] = 1
    kt('sửa đơn 10 ngày trước giữa hai lượt lấy số: không báo lệch', dong('khop_ngay') == ([], {}))
    toi(3)
    SO_DA['mot'][ng(-10)]['don_hoan'] = 2
    GOM_HONG.add('mot')
    ds, loi = dong('khop_ngay')
    kt('không lấy được số mới thì nói chưa so được, ngày đó không tính là bằng nhau', not ds and list(loi) == ['mot'] and bang('khop_ngay')['mot'] == 89, (ds, loi))
    dung()
    SO_DA['mot'][ng(-60)]['don_hoan'] = 1
    for _ in range(3):
        luot()
    kt('sửa đơn cũ 60 ngày: chưa qua lượt lấy trọn thì còn chờ, không thành việc, không tính là sai', not viec() and (o_phep('khop_ngay')['tt'], o_phep('khop_ngay')['so'], o_phep('khop_ngay')['cho']) == ('cho', 0, 1) and not K.tom_tat(X['chu'])['lich_su'][-1]['so'], o_phep('khop_ngay'))
    gom_tron()
    K.chay()
    kt('lấy trọn xong thì tự khớp, không có việc thừa', not viec() and o_phep('khop_ngay')['tt'] == 'dat')
    dung()
    LECH360['hai'] = TR
    K.chay()
    di(KH.CHO_DB - 1)
    K.chay()
    n = len(viec())
    di(1)
    K.chay()
    kt(f'chưa đủ {KH.CHO_DB} phút thì chưa thành việc dù đã qua hai lượt, đủ thì thành', n == 0 and len(viec()) == 1, (n, viec()))
    dung()
    LECH360['hai'] = TR
    K.chay()
    di(KH.CHO_DB - 1)
    n = K.kiem_luot_hai()
    di(1)
    kt('máy tự kiểm lượt hai khi đủ thời gian chờ, xong thì thôi', n is False and K.kiem_luot_hai() is True and len(viec()) == 1 and K.kiem_luot_hai() is False, viec())
    lech_cu('mot', -60)
    SAI_GOM['mot', ng(-61), 'don_moi'] = SAI_GOM['mot', ng(-61), 'doanh_so'] = 5
    gom_tron()
    K.chay()
    gom_tron()
    K.chay()
    r = viec()
    kt('việc đang mở cập nhật ngày và số chỗ lệch, không thêm việc', len(r) == 1 and 'khop_ngay (3 dòng)' in r[0]['hoi'] and 'Ngày bị lệch: 16/10/2026 tới 17/10/2026, 2 ngày.' in r[0]['hoi'], [i['hoi'] for i in r])
    Y.dat(1, [r[0]['id']], 'loai')
    luot()
    kt('ngày cũ đã bị loại thì không tạo lại', not viec())
    SAI_GOM['mot', ng(-70), 'don_moi'] = 1
    gom_tron()
    K.chay()
    gom_tron()
    K.chay()
    r = viec()
    kt('đã loại mà có ngày lệch mới thì tạo việc mới, chỉ ghi ngày mới', len(r) == 1 and '07/10/2026' in r[0]['hoi'] and '10/2026 tới' not in r[0]['hoi'] and '(1 dòng)' in r[0]['hoi'], [i['hoi'] for i in r])
    yc_sua.xoa(1, [r[0]['id']])
    luot()
    SAI_GOM['mot', ng(-71), 'don_moi'] = 1
    gom_tron()
    K.chay()
    gom_tron()
    K.chay()
    kt('đã xóa mà có ngày lệch mới cũng vậy', len(viec()) == 1 and '06/10/2026' in viec()[0]['hoi'] and '07/10/2026' not in viec()[0]['hoi'], viec())
    tu = []
    gom._lay = lambda ma, a: tu.append(a)
    LAY_MO('mot').join()
    kt('cửa sổ lấy số thường đúng bằng GAN ngày', tu == [ng(-KH.GAN)], tu)
    gom._lay = lay_sai

    # ---------- 8. Chỗ chờ có hạn, trần chỉ đếm việc còn lệch, một chuyện một việc, lượt hai đúng một lần ----------
    def nhieu_ngay(n, tron=False):
        for _ in range(n):
            ngay_moi()
            for ma in DU_AN:
                lay(ma, gom.TU_DAU if tron else None).join()
            K.chay()
            di(31)
            K.chay()
    dung()
    SO_DA['mot'][ng(-60)]['doanh_so'] += TR
    D = ng(-60)
    nhieu_ngay(1)
    kt('A: lượt lấy trọn chưa quá hạn thì ngày cũ còn chờ', o_phep('khop_ngay')['tt'] == 'cho' and o_phep('khop_gom')['tt'] == 'dat' and not viec(), o_phep('khop_ngay'))
    nhieu_ngay(2)
    r = [r for r in viec() if 'Dự án Một' in r['tieu']]
    kt('A: lượt lấy trọn hỏng ba đêm: ngày cũ tính là sai', (o_phep('khop_ngay')['tt'], o_phep('khop_ngay')['so']) == ('co', 1), o_phep('khop_ngay'))
    kt('A: có phép báo riêng, khop_gom không xanh và nói rõ vì sao', o_phep('khop_tron')['so'] == 3 and o_phep('khop_gom')['tt'] == 'hong' and 'Lượt lấy trọn số đang quá hạn: Dự án Một' in o_phep('khop_gom')['loi'], (o_phep('khop_tron'), o_phep('khop_gom')))
    kt('A: một việc chung cho lượt lấy trọn hỏng và ngày cũ bị lệch', len(r) == 1 and 'khop_tron (1 dòng), khop_ngay (1 dòng)' in r[0]['hoi'] and V._vn(D) in r[0]['hoi'] and 'chưa chạy xong kể từ 11:00 ngày 16/12/2026' in r[0]['tieu'], [i['hoi'] for i in r])
    kt('A: màn gom ngày cũ dưới gốc đó', [(g['goc'], g['so']) for g in K.tom_tat(X['chu'])['goc']] == [('tt:khop_tron:mot', 1)], K.tom_tat(X['chu'])['goc'])
    gom_tron()
    K.chay()
    kt('A: lấy trọn xong thì hết lệch, việc ghi đã khớp', all(cuoi(i).startswith('đã khớp') for i in viec()) and o_phep('khop_gom')['tt'] == o_phep('khop_tron')['tt'] == o_phep('khop_ngay')['tt'] == 'dat', [cuoi(i) for i in viec()])
    dung()
    SO_DA['mot'][ng(-60)]['doanh_so'] += TR
    nhieu_ngay(3)
    for i in viec():
        Y.dat(1, [i['id']], 'loai')
    SO_DA['mot'][ng(-62)]['doanh_so'] += TR
    D = ng(-62)
    K.chay()
    di(31)
    K.chay()
    kt('A: việc lượt lấy trọn bị loại thì ngày cũ lệch mới vẫn có việc riêng', len(viec()) == 1 and V._vn(D) in viec()[0]['hoi'] and 'khop_ngay' in viec()[0]['hoi'], [i['hoi'] for i in viec()])
    dung()
    GOM_HONG.add('hai')
    for _ in range(3):
        ngay_moi()
        lay('mot', gom.TU_DAU).join()
        lay('ba', gom.TU_DAU).join()
        K.chay()
    kt('A: dự án ngừng hẳn thì chỉ một gốc, không thêm gốc lấy trọn', o_phep('khop_tron')['so'] in (0, None) and [V._sach(i['tieu'])[:22] for i in viec()] == ['Chưa lấy được số từ Dự'], [i['tieu'] for i in viec()])

    def dat_bo(ma, bo_, *ds):
        dat(ma, *ds)
        if bo_ is not None:
            PHEP[ma]['bo'] = bo_

    def muoi(bo_):
        """Mười việc mức cần chú ý của dự án, hết dòng cả mười, rồi phép thứ mười một lệch."""
        dung()
        V.VIEC_DA, cu = tuple(f'p{i:02}' for i in range(11)), V.VIEC_DA
        for _ in range(3):
            ngay_moi()
            gom_tron(0)
            for _ in range(2):
                di(31)
                dat('mot', *[phep(f'p{i:02}', muc='canh') for i in range(10)])
                K.chay()
        n = len(viec())
        for _ in range(2):
            di(31)
            dat_bo('mot', bo_, *[phep(f'p{i:02}', muc='canh', tt='dat', n=0) for i in range(10)], phep('p10', muc='canh'))
            K.chay()
        V.VIEC_DA = cu
        return n, viec()
    n, ds = muoi({f'p{i:02}': 0 for i in range(11)})
    kt('B: dự án báo hết dòng, không dòng nào bỏ qua thì việc thôi chiếm trần', n == 10 and len(ds) == 11, (n, len(ds)))
    kt('B: việc đó ghi chờ người đóng, không ghi đã khớp', cuoi(ds[0]).startswith('dự án báo không còn dòng lệch, chờ người đóng') and 'đã khớp' not in ds[0]['hoi'] and {v['khop'] for v in K.tom_tat(X['chu'])['viec']} == {''}, ds[0]['hoi'])
    kt('B: câu Xong khi nói đúng điều đó', 'Xong khi dự án kiểm lại và báo không còn dòng lệch, cũng không có dòng nào đang bỏ qua' in ds[0]['hoi'], ds[0]['hoi'])
    n, ds = muoi({f'p{i:02}': 1 for i in range(11)})
    kt('B: còn dòng đang bỏ qua thì vẫn đếm vào trần, ghi mấy dòng', (n, len(ds)) == (10, 10) and 'ngoài 1 dòng đang bỏ qua' in cuoi(ds[0]), (len(ds), cuoi(ds[0])))
    n, ds = muoi(None)
    kt('B: dự án bản cũ không gửi số dòng bỏ qua thì coi là chưa biết, vẫn đếm', (n, len(ds)) == (10, 10) and 'chỉ gửi số đếm' in cuoi(ds[0]), (len(ds), cuoi(ds[0])))
    di(31)
    dat_bo('mot', {'p00': 0}, phep('p00', muc='canh', tt='dat', n=0))
    K.chay()
    di(31)
    dat('mot', phep('p00', muc='canh'))
    K.chay()
    kt('B: dự án báo hết rồi lệch lại thì ghi lệch trở lại', cuoi(viec()[0]).startswith('lệch trở lại'), cuoi(viec()[0]))

    def sai_hom_nay(k='doanh_so'):
        """Lượt lấy số sai ở hôm nay, có việc khop_hom_nay, rồi sang ngày mới."""
        dung()
        SAI_GOM['ba', ng(0), 'doanh_so'] = TR
        di(0)
        K.chay()
        di(31)
        K.chay()
        d, n = ng(0), len(viec())
        if k != 'doanh_so':
            SAI_GOM.clear()
            SAI_GOM['ba', d, k] = 1
        ngay_moi()
        for _ in range(2):
            di(31)
            K.chay()
        return n, viec()
    n, ds = sai_hom_nay()
    kt('C: cùng ngày, cùng chỉ số thì nối vào việc của hôm trước', n == len(ds) == 1 and 'khop_hom_nay (1 dòng), khop_ngay (1 dòng)' in ds[0]['hoi'], [i['hoi'] for i in ds])
    SAI_GOM.clear()
    di(31)
    K.chay()
    kt('C: chỉ ghi đã khớp khi cả hai phép đều bằng nhau', cuoi(viec()[0]).startswith('đã khớp'), cuoi(viec()[0]))
    n, ds = sai_hom_nay('khach_moi')
    kt('C: cùng ngày mà chỉ số khác thì là chuyện khác, việc riêng', n == 1 and len(ds) == 2 and 'khop_ngay (1 dòng)' in ds[1]['hoi'], [i['hoi'] for i in ds])

    def loai_roi(k):
        """Việc hôm nay bị loại, sang ngày mới thì phép của ngày cũ thấy chỉ số k lệch."""
        dung()
        SAI_GOM['ba', ng(0), 'doanh_so'] = TR
        di(0)
        K.chay()
        di(31)
        K.chay()
        d, n = ng(0), len(viec())
        for i in viec():
            Y.dat(1, [i['id']], 'loai')
        K.chay()
        SAI_GOM.clear()
        SAI_GOM['ba', d, k] = TR
        ngay_moi()
        for _ in range(2):
            di(31)
            K.chay()
        return n, len(viec())
    n, m = loai_roi('doanh_so')
    kt('C: việc hôm nay đã loại thì sang ngày không tạo lại cho cùng chỉ số', (n, m, o_phep('khop_ngay')['so']) == (1, 0, 1), (n, m))
    n, m = loai_roi('khach_moi')
    kt('C: loại chỉ số này không giấu chỉ số khác cùng ngày', (n, m) == (1, 1), (n, m))
    dung()
    with nen.ghi() as d:
        d.execute("UPDATE so_nay SET toan_bo=NULL WHERE du_an_id=(SELECT id FROM du_an WHERE ma='hai')")
    K.chay()
    di(31)
    lay('hai').join()
    K.chay()
    kt('A: dự án mới chưa lấy trọn lần nào: chưa quá 36 giờ thì chờ, không có việc', o_phep('khop_tron')['tt'] == 'cho' and not viec(), (o_phep('khop_tron'), [i['tieu'] for i in viec()]))
    di(36 * 60)
    for ma in DU_AN:
        lay(ma).join()
    K.chay()
    kt('A: quá 36 giờ vẫn chưa lấy trọn thì có việc', any('Dự án Hai chưa chạy xong lần nào' in i['tieu'] for i in viec()), [i['tieu'] for i in viec()])

    goi_cu, hoi = du_an.goi, []

    def ghi_hoi(ma, method, duong, *a, **k):
        hoi.append((ma, method, duong.split('?')[0]))
        return goi_cu(ma, method, duong, *a, **k)
    du_an.goi = ghi_hoi

    def tu_chay(lan=12):
        """Số lần máy tự kiểm trong `lan` nhịp 10 phút."""
        n = 0
        for _ in range(lan):
            di(10)
            hoi.clear()
            n += K.kiem_luot_hai()
            da_hoi.extend(h for h in hoi if '/so-ngay' not in h[2] or len(hoi) > 3)
        return n
    for ten, doi in (('dự án ngừng trả lời', lambda: TAT.add('mot')), ('phép ở dự án hỏng', lambda: dat('mot', phep('tong_lech', tt='hong', n=None))), ('phép ở dự án biến mất', lambda: dat('mot'))):
        dung()
        da_hoi = []
        dat('mot', phep('tong_lech'))
        K.chay()
        doi()
        n = tu_chay()
        kt(f'D: {ten}: hai giờ chỉ tự kiểm một lần, chỉ hỏi đúng dự án đó', n == 1 and {h[0] for h in da_hoi if 'kiem-so' in h[2]} <= {'mot'} and sum(h[1] == 'POST' for h in da_hoi) == 1, (n, da_hoi))
    TAT.clear()
    dat('mot', phep('tong_lech'))
    K.chay()
    kt('D: dự án trả lời lại mà còn lệch thì lượt thường tạo việc', len(viec()) == 1, viec())
    dung()
    SAI_GOM['mot', ng(-3), 'doanh_so'] = TR
    dat('ba', phep('don_tre'))
    di(0)
    K.chay()
    da_hoi, chay_phep, that = [], [], {m: P.SO[m].ham for m in P.SO}
    for m in P.SO:
        P.SO[m].ham = lambda *a, m=m: chay_phep.append((m, *a)) or that[m](*a)
    truoc = K.N.doc_kq()
    n = tu_chay()
    kt('D: lệch giữa các nơi: một lần, chỉ chạy phép đó cho dự án đó, không hỏi phép của dự án nào', n == 1 and chay_phep == [('khop_ngay', {'mot'})] and len(viec()) == 1 and not any('kiem-so' in h[2] for h in da_hoi), (n, chay_phep, da_hoi))
    sau = K.N.doc_kq()
    kt('D: kết quả của dự án khác, phép khác giữ nguyên', all(sau[m] == truoc[m] for m in P.SO if m != 'khop_ngay') and {k: v for k, v in sau['khop_ngay']['bang'].items() if k != 'mot'} == {k: v for k, v in truoc['khop_ngay']['bang'].items() if k != 'mot'})
    kt('D: lịch sử vẫn đủ số của dự án khác', ['da', 'don_tre', 'ba', 'tien', 2] in K._doc(K.SU.KHOA)[ng(0)]['so'], K._doc(K.SU.KHOA))
    SAI_GOM['mot', ng(-5), 'doanh_so'] = TR
    P.SO['khop_ngay'].ham = that['khop_ngay']
    di(1)
    K.chay()
    P.SO['khop_ngay'].ham = lambda *a: 1 / 0
    n = tu_chay()
    kt('D: phép của Trung tâm hỏng thì cũng chỉ thử một lần, không mất chỗ đang chờ', n == 1 and f'mot:{ng(-5)}:doanh_so' in K.N.doc_kq()['khop_ngay']['o'] and 'hai' in K.N.doc_kq()['khop_ngay']['bang'], n)
    for m in P.SO:
        P.SO[m].ham = that[m]

    # ---------- 9. Kho nhớ thiếu khóa, ngày quá cũ ----------
    dung()
    SAI_GOM['mot', ng(-3), 'doanh_so'] = TR
    di(0)
    with nen.ghi() as c:
        V.ghi_rieng(c, V.KHOA, {'viec': {'tt:khop_ngay:hai': {'khoa': 'tay:ks#x', 'luc': GIO[0], 'phep': ['khop_ngay']}, 'hỏng': 1}, 'thay': {'da:tong_lech:mot': {'luc': GIO[0], 'dau': ['*']}, 'da:mon_lech:mot': 3}, 'con': [{}], 'loai': None})
        V.ghi_rieng(c, K.KHOA_KQ, {'khop_ngay': {'tt': 'xong', 'luc': GIO[0], 'loi': '', 'loi_da': {}, 'ds': []}, 'khop_gom': {}})
        V.ghi_rieng(c, K.SU.KHOA, {ng(-1): {}})
    db.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tieu,tt,luc) VALUES(900001,'tay:ks#x','tay','Việc cũ','Việc cũ','moi','2026-12-15')")
    K.tom_tat(X['chu'])
    di(31)
    kt('N9: lượt hai đọc được kho nhớ bản cũ, không ném lỗi', K.kiem_luot_hai() is True)
    K.chay()
    di(31)
    K.chay()
    r = next(i for i in viec() if i['id'] == 900001)
    kt('N9: việc cũ không nhớ ngày lệch thì không tự ghi đã khớp', 'đã khớp' not in r['hoi'] and 'cần người xem lại' in cuoi(r) and len(viec()) == 2, [i['hoi'] for i in viec()])
    dung()
    so_ngay = [n for n in range(-KH.XA - 3, -120)]
    SO_DA['mot'].update({ng(n): {'khach_moi': 4, 'don_moi': 3, 'doanh_so': 3 * TR} for n in so_ngay})
    lay('mot', gom.TU_DAU).join()
    st = K.N.doc_viec()
    st['viec']['tt:khop_ngay:mot'] = {'khoa': 'tay:ks#y', 'luc': GIO[0], 'cho': [['khop_ngay', ng(n)] for n in (-KH.XA, -KH.XA - 1, -200, -190)]}
    with nen.ghi() as c:
        V.ghi_rieng(c, V.KHOA, st)
    db.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tieu,tt,luc) VALUES(900002,'tay:ks#y','tay','Việc cũ','Việc cũ','moi','2026-12-15')")
    cac, du_an.goi = [], lambda ma, m, duong, *a, **k: (cac.append(duong.split('?')[1]) if ma == 'mot' and 'so-ngay' in duong else None) or goi_cu(ma, m, duong, *a, **k)
    loi = dong('khop_ngay')[1]
    kt('ngày cũ gần nhau hỏi chung một câu, xa nhau thì tách, không quá 400 ngày', cac == [f'tu={ng(a)}&den={ng(b)}' for a, b in ((-90, -1), (-200, -190), (-KH.XA, -KH.XA))], cac)
    kt('ngày quá 400 ngày: nói không kiểm lại được', loi == {'mot': KH.QUA_XA}, loi)
    du_an.goi = goi_cu
    K.chay()
    r = next(i for i in viec() if i['id'] == 900002)
    kt('việc ghi không kiểm lại được, còn mở, không ghi đã khớp', 'đã quá 400 ngày, không kiểm lại được' in cuoi(r) and K.N.doc_viec()['viec']['tt:khop_ngay:mot']['cho'] == [['khop_ngay', ng(-KH.XA - 1)]], r['hoi'])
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
