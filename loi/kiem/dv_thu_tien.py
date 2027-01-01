"""Thu tiền theo hợp đồng của dự án Dịch vụ: tiến độ, quá hạn, sổ nhắc, tin nhắc, chuông; việc vượt phạm vi; mời gia hạn; ai thấy số tiền."""
import datetime as dt
import json
import os
import subprocess
import sys

from kiem.dich_vu import ng, sua_khai

LOI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIEN = '87.654.321'


def _tin(t):
    ra = subprocess.run([sys.executable, '-X', 'utf8', '-c', 'import json,sys; from crm import core, dv_noi_bo; print(json.dumps(dv_noi_bo.tin(core._noi(sys.argv[1]))["tin"]))', t.db_path], cwd=LOI, env={**os.environ, 'CRM_DU_AN': t.du_an}, capture_output=True, text=True, encoding='utf-8')
    return [x for x in json.loads(ra.stdout) if x['khoa'] == 'dv_hd'] if ra.stdout else t.ok('chuông chạy được', False, ra.stderr[-400:]) or []


def _soan(ok):
    from crm import dv_thu as T
    d = dict(ten='Đợt 1', hd_so='01', hd_ten='Khung', tien=5_000_000, han='2026-05-10', con=-3)
    ok('tin quá hạn nói rõ số tiền, hạn, số ngày', all(s in T.soan(d, '') for s in ('5.000.000đ', '10/05/2026', 'quá 3 ngày')), T.soan(d, ''))
    ok('tin trước hạn không nói quá hạn', 'quá' not in T.soan(d | dict(con=4), '') and '10/05/2026' in T.soan(d | dict(con=4), ''))
    ok('tin lỡ hẹn nhắc đúng ngày đã hẹn', '15/05/2026' in T.soan(d, '2026-05-15'))
    ok('đợt chưa có tiền, chưa có hạn vẫn soạn được', 'None' not in T.soan(d | dict(tien=None, han='', con=None), ''))
    ok('tin không có gạch dài', not any(c in T.soan(d, h) for h in ('', '2026-05-15') for c in '\u2013\u2014'))


def kiem(t):
    ok, ql, a, la, A = t.ok, t.ql, t.s1, t.la, t.id1
    _soan(ok)
    nay = dt.date.today()

    def ko(ten, kq, ma=(400,)):
        ok(ten, kq[0] in ma and kq[1].get('loi'), kq)

    def moi(duong, **k):
        st, r = ql.post(duong, **k)
        ok(f'thêm được {duong}', st == 200 and r.get('id'), (st, r, k))
        return (r or {}).get('id')

    def vai(role):
        ql.post('nhan_vien/luu', name=role, username=role.replace('_', ''), role=role, active=True, password=t.mk)
        m = type(ql)(t.port)
        ok(f'đăng nhập vai {role}', m.post('login', username=role.replace('_', ''), password=t.mk)[0] == 200)
        return m, m.get('me')[1]['user']['id']
    (cmo, cmo_id), (kt, kt_id), (ph, _) = vai('cmo'), vai('ke_toan'), vai('pho_ql')
    kh = moi('dv/phoi/dt', ten='Người khách', vai='duyet')
    dau = (nay.replace(day=1) - dt.timedelta(1)).replace(day=1).isoformat()
    h1 = moi('dv/hd', ten='Hợp đồng khung', so='01', tu=dau, den=ng(45), bao_truoc=10, tien='200.000.000', lam_id=cmo_id)
    ql.post('dv/hd/tt', id=h1, tt=1)

    # ---------- Tiến độ, quá hạn ----------
    dot = lambda ten, tien, han, hd=h1: moi('dv/dot', hd_id=hd, ten=ten, tien=tien, han=han)  # noqa: E731
    d1, d2, d3, d4 = dot('Đợt 1', '50.000.000', ng(-20)), dot('Đợt 2', TIEN, ng(-9)), dot('Đợt 3', '10.000.000', ng(5)), dot('Đợt 4', '', ng(40))
    ql.post('dv/dot/xong', id=d1, ngay=ng(-1))
    td = ql.get('dv/dot/tien-do')[1]
    ok('tiến độ: đã thu trên giá trị hợp đồng, đếm đợt quá hạn và đợt chưa có tiền', td['tong'] == 1 and [td['ds'][0][k] for k in ('thu', 'tong', 'dot', 'xong', 'trong', 'qua', 'tien_qua')] == [50_000_000, 200_000_000, 4, 1, 1, 1, 87_654_321], td)
    h2 = moi('dv/hd', ten='Hợp đồng chưa ghi giá trị')
    moi('dv/dot', hd_id=h2, ten='Đợt a', tien='7.000.000')
    ok('hợp đồng chưa ghi giá trị thì tổng là các đợt cộng lại, hợp đồng nợ quá hạn đứng trước', [(r['id'], r['tong']) for r in ql.get('dv/dot/tien-do')[1]['ds']] == [(h1, 200_000_000), (h2, 7_000_000)])
    ok('tiến độ có phân trang', len(ql.get('dv/dot/tien-do', moi_trang=1, trang=2)[1]['ds']) == 1)
    dong = lambda i, m=ql: next(d for d in m.get('dv/dot')[1]['ds'] if d['id'] == i)  # noqa: E731
    ok('số ngày quá hạn, số ngày còn lại', (dong(d2)['con'], dong(d3)['con'], dong(d2)['nhac']) == (-9, 5, None), dong(d2))
    ok('lọc đợt quá hạn chưa nhắc', [d['id'] for d in ql.get('dv/dot', loc='chua_nhac')[1]['ds']] == [d2] and ql.get('dv/dot')[1]['so']['so_chua_nhac'] == 1)

    # ---------- Chuông ----------
    def ma(u):
        return sorted(i for x in _tin(t) if u in x['ai'] for i in x['ids'] if i.startswith('dot'))
    ok('chuông báo trước hạn và khi quá hạn, cho kế toán và người theo dõi hợp đồng', ma(kt_id) == ma(cmo_id) == sorted([f'dot{d3}', f'dotq{d2}:1']), (ma(kt_id), ma(cmo_id)))
    duong = {u: next(x['duong'] for x in _tin(t) if u in x['ai']) for u in (kt_id, cmo_id)}
    loc = lambda u: dict(p.split('=') for p in duong[u].partition('?')[2].split('&') if p).get('loc', '')  # noqa: E731
    ok('bấm chuông mở được màn: có quyền tiền thì vào đợt quá hạn, không có thì vào danh sách hợp đồng', kt.get('dv/dot', loc=loc(kt_id))[0] == 200 and 'tab=tien' in duong[kt_id] and 'tab=tien' not in duong[cmo_id] and cmo.get('dv/hd', loc=loc(cmo_id))[0] == 200, duong)
    chu = json.dumps(_tin(t), ensure_ascii=False)
    ok('chuông không có số tiền, tên hợp đồng, tên đợt', not any(s in chu for s in (TIEN, '87654321', 'Hợp đồng khung', 'Đợt 2')), chu)

    # ---------- Sổ nhắc ----------
    r = ql.get('dv/dot/nhac', id=d2)[1]
    ok('mở nhắc có tin soạn sẵn, người phía khách để chọn', TIEN + 'đ' in r['tin'] and 'quá 9 ngày' in r['tin'] and r['dt'] == [{'id': kh, 'ten': 'Người khách'}] and not r['ds'], r)
    k = dict(id=d2, cach='zalo', ngay=ng(-6), hen=ng(-2), dt_id=kh, ghi_chu='Kế toán hẹn')
    kq = [ql.post('dv/dot/nhac', **k, ma_gui='n1') for _ in range(2)]
    r = ql.get('dv/dot/nhac', id=d2)[1]
    ok('ghi lần nhắc, bấm hai lần chỉ có một', kq[0] == kq[1] and kq[0][0] == 200 and len(r['ds']) == 1, (kq, r))
    ok('sổ nhắc có ai nhắc, lúc nào, cách nào, nhắc ai, hẹn ngày nào', [r['ds'][0][c] for c in ('ngay', 'cach', 'hen', 'dt_ten', 'ghi_chu')] == [ng(-6), 'zalo', ng(-2), 'Người khách', 'Kế toán hẹn'] and r['ds'][0]['boi'] and r['ds'][0]['luc'], r['ds'])
    ok('qua ngày hẹn mà chưa trả thì là lỡ hẹn, tin đổi theo, chuông báo lỡ hẹn', r['lo_hen'] and 'có hẹn thanh toán' in r['tin'] and dong(d2)['lo_hen'] and dong(d2)['nhac']['so'] == 1 and f'doth{d2}:{ng(-2)}' in ma(kt_id), (r['tin'], ma(kt_id)))
    n2 = ql.post('dv/dot/nhac', id=d2, cach='goi', hen=ng(3))[1]['id']
    ok('đối tác hẹn ngày mới chưa tới thì thôi báo, danh sách vẫn hiện quá hạn', ma(kt_id) == [f'dot{d3}'] and dong(d2)['tre'] and not dong(d2)['lo_hen'] and dong(d2)['nhac']['so'] == 2, ma(kt_id))
    for ten, x in (('ngày nhắc ở tương lai', dict(ngay=ng(1))), ('hẹn trước ngày nhắc', dict(hen=ng(-1))), ('cách lạ', dict(cach='fax')), ('người lạ', dict(dt_id=9999))):
        ko('sổ nhắc sai bị chặn: ' + ten, ql.post('dv/dot/nhac', **{'id': d2, 'cach': 'goi', **x}))
    ko('đã trả thì không nhắc nữa', ql.post('dv/dot/nhac', id=d1, cach='goi'))
    ok('đợt đã trả thì không còn tin nhắc', ql.get('dv/dot/nhac', id=d1)[1]['tin'] == '')
    ok('ghi nhầm thì bỏ được, quay về lần nhắc trước', ql.post('dv/dot/nhac/bo', id=n2)[0] == 200 and dong(d2)['nhac']['so'] == 1 and dong(d2)['lo_hen'])
    t.sql('UPDATE dv_hd SET tt=3 WHERE id=?', h1)
    ok('hợp đồng đã thanh lý mà tiền chưa về vẫn báo', f'dot{d3}' in ma(kt_id), ma(kt_id))
    t.sql('UPDATE dv_hd SET tt=1 WHERE id=?', h1)

    # ---------- Một cách tính nợ quá hạn ----------
    qua = lambda: (lambda d, td: (d['tong'], d['so']['so_qua'], d['so']['tien_qua'], sum(r['qua'] for r in td['ds']), sum(r['tien_qua'] for r in td['ds']), d['so']['so_chua_nhac']))(ql.get('dv/dot', loc='qua')[1], ql.get('dv/dot/tien-do')[1])  # noqa: E731
    cu = qua()
    nhap = dot('Đợt nháp', '9.000.000', ng(-3), h2)
    ok('hợp đồng nháp không tính nợ quá hạn, giống chuông', cu[:5] == (1, 1, 87_654_321, 1, 87_654_321) and qua() == cu and not any(i.startswith(f'dotq{nhap}:') for i in ma(kt_id)), (cu, qua(), ma(kt_id)))
    d = ql.get('dv/dot', loc='nhap')[1]
    ok('đợt của bản nháp vẫn mở ra sửa được ở mục riêng, mọi mục cộng lại đủ', {r['ten'] for r in d['ds']} == {'Đợt a', 'Đợt nháp'} and d['tong'] == d['so']['so_nhap'] == 2 and not any(r['tre'] for r in d['ds']) and d['so']['so_mo'] + d['so']['so_xong'] + d['so']['so_nhap'] == d['so']['so_tat_ca'], d)
    mu = lambda: [m['chu'] for m in ql.get('dv/hd')[1]['mu'] if 'quá hạn chưa ghi' in m['chu']]  # noqa: E731
    for tt in (1, 3):
        t.sql('UPDATE dv_hd SET tt=? WHERE id=?', tt, h1)
        ok(f'hợp đồng ở trạng thái {tt}: ô Quá hạn, tiến độ, chuông, Chỗ dễ bỏ sót cùng ra một đợt', qua() == cu and len(mu()) == 1 and '1 đợt' in mu()[0] and sum(i.startswith((f'dotq{d2}:', f'doth{d2}:')) for i in ma(kt_id)) == 1, (qua(), mu(), ma(kt_id)))
    t.sql('UPDATE dv_hd SET tt=1 WHERE id=?', h1)
    trong = dot('Đợt quá hạn chưa nhập tiền', '', ng(-4))
    s = ql.get('dv/dot')[1]['so']
    ok('đợt quá hạn chưa nhập tiền được đếm riêng theo từng mục', (s['so_qua'], s['trong_qua'], s['tien_qua'], s['trong_xong']) == (2, 1, 87_654_321, 0) and s['trong_mo'] == 2, s)
    ql.post('dv/dot/bo', id=trong)
    pl = moi('dv/hd', ten='Phụ lục 1', loai='pl', cha_id=h1, tien='50.000.000')
    ql.post('dv/hd/tt', id=pl, tt=1)
    d5 = dot('Đợt của phụ lục', '50.000.000', ng(30), pl)
    td = {r['id']: r for r in ql.get('dv/dot/tien-do')[1]['ds']}
    for i in (h1, pl):
        d = ql.get('dv/dot', hd_id=i)[1]
        ok('bấm một dòng đã thu: ra đúng các đợt, đúng số đã thu của dòng đó', {r['hd_id'] for r in d['ds']} == {i} and (d['so']['so_tat_ca'], d['so']['so_xong'], d['so']['tien_xong'], d['so']['so_qua']) == tuple(td[i][k] for k in ('dot', 'xong', 'thu', 'qua')), (td[i], d['so']))
    for i in (d5, nhap):
        ql.post('dv/dot/bo', id=i)
    t.sql('UPDATE dv_hd SET bo=1 WHERE id=?', pl)

    # ---------- Ai thấy tiền ----------
    ok('không có quyền xem tiền thì không vào được đợt, tiến độ, sổ nhắc, kể cả người theo dõi hợp đồng', all(m.get(p, id=d2)[0] == 403 for m in (cmo, a, ph) for p in ('dv/dot', 'dv/dot/tien-do', 'dv/dot/nhac')) and all(m.post(p, id=d2, cach='goi')[0] == 403 for m in (cmo, a, ph) for p in ('dv/dot/nhac', 'dv/dot/nhac/bo')))
    ok('kế toán xem được, vai chỉ xem thì không ghi được', kt.get('dv/dot/nhac', id=d2)[0] == 200 and kt.get('dv/dot/tien-do')[0] == 200 and kt.post('dv/dot/nhac', id=d2, cach='goi')[0] == 403)
    ok('chưa đăng nhập thì không vào được', all(la.get(p)[0] == 401 for p in ('dv/dot/tien-do', 'dv/dot/nhac', 'dv/vuot')))

    # ---------- Vượt phạm vi ----------
    ky = dau[:7]
    t.sql('UPDATE dv_hm SET bo=1')  # bỏ hạng mục có sẵn trong dữ liệu nền
    g = moi('dv/dk', hd_id=h1, ten='Bài đăng', nhom='pham_vi', chu_ky='thang', sl=10, don_vi='bài', lam_id=A)
    ql.post('dv/dk/ky', id=g, ky=ky, giao=13)
    hm = moi('dv/hm', ten='Việc lạ', lam_id=A, han=ng(3), khach_duyet=False)
    hm2 = moi('dv/hm', ten='Việc có điều khoản', lam_id=A, han=ng(3), khach_duyet=False, dk_id=g)
    v = ql.get('dv/vuot')[1]
    ok('vượt phạm vi: cam kết làm quá số và hạng mục không gắn điều khoản, việc đã gắn thì không', {(x['loai'], x['doi_id']) for x in v['ds']} == {('ky', g), ('hm', hm)} and v['so']['cho'] == 2 and hm2 and 'vượt 3 bài' in str(v['ds']), v)
    vm = lambda: [i for x in _tin(t) for i in x['ids'] if i.startswith('vuot')]  # noqa: E731
    ok('chuông báo cam kết làm vượt cho người duyệt, không kêu vì việc mình tự đặt', set(vm()) == {f'vuotky{g}:{ky}:3'}, vm())
    k = dict(loai='ky', doi_id=g, ky=ky, quyet='bao_phi', ly_do='Đã báo khách tính thêm 3 bài')
    ko('quyết phải có lý do', ph.post('dv/vuot', **{**k, 'ly_do': ''}))
    ko('nhân viên không quyết được', a.post('dv/vuot', **k), (403,))
    ko('việc không vượt thì không quyết', ph.post('dv/vuot', **{**k, 'doi_id': 999}), (404,))
    ok('người có quyền duyệt quyết được, hết báo', ph.post('dv/vuot', **k)[0] == 200 and ql.get('dv/vuot')[1]['so'] == {'cho': 1, 'nhan': 0, 'tu_choi': 0, 'bao_phi': 1} and not vm() and 'làm vượt' not in str(ql.get('dv/hd')[1]['mu']))
    ko('hai người cùng mở một việc: người lưu sau được báo, không đè quyết định trước', ql.post('dv/vuot', **{**k, 'quyet': 'nhan'}, luc='', so=3), (409,))
    v = ql.get('dv/vuot', loc='bao_phi')[1]['ds'][0]
    ko('phần vượt đã khác lúc mở thì phải xem lại', ql.post('dv/vuot', **k, luc=v['luc'], so=2), (409,))
    ok('mở bản mới thì đổi được quyết định', ql.post('dv/vuot', **k, luc=v['luc'], so=v['so'])[0] == 200)
    ok('quyết định nằm trong lịch sử điều khoản', 'báo phí' in str(ql.get('dv/dk/mot', id=g)[1]['lich_su']))
    ql.post('dv/dk/ky', id=g, ky=ky, giao=15)
    ok('vượt thêm sau khi quyết thì phải quyết lại', ql.get('dv/vuot')[1]['so']['cho'] == 2 and vm())
    ph.post('dv/vuot', loai='hm', doi_id=hm, quyet='nhan', ly_do='Làm giúp một lần')
    ok('quyết hạng mục, bỏ quyết định được', ql.get('dv/vuot', loc='nhan')[1]['tong'] == 1 and ph.post('dv/vuot', loai='hm', doi_id=hm, quyet='')[0] == 200 and ql.get('dv/vuot', loc='nhan')[1]['tong'] == 0)

    # ---------- Gia hạn ----------
    gh = ql.get('dv/hd/mot', id=h1)[1]['gia_han']
    ok('còn dưới 60 ngày thì có phần mời gia hạn kèm kết quả đã giao', gh['con'] == 45 and gh['bao'] == ng(35) and gh['ds'][0]['giao'] == 15 and gh['ds'][0]['cam'] == 10 and 'đã giao 15 bài, đã nghiệm thu 0' in gh['tin'], gh)
    ok('phần gia hạn không có số tiền', '000' not in str(gh) and 'để báo gia hạn' in str(cmo.get('dv/hd')[1]['mu']))
    ok('chuông đổi mã khi còn 60 ngày để được báo lại', any(f'han{h1}g' in x['ids'] and cmo_id in x['ai'] for x in _tin(t)))
    t.sql('UPDATE dv_hd SET den=? WHERE id=?', ng(90), h1)
    ok('còn xa thì chưa mời gia hạn', ql.get('dv/hd/mot', id=h1)[1]['gia_han'] is None)

    _mau(t, ok)
    xau = ('x', -1, None, [], {}, 1e99, True)
    sai = [(p, v) for p in ('dv/dot/nhac', 'dv/dot/nhac/bo', 'dv/vuot') for v in xau if ql.post(p, id=v, cach=v, ngay=v, hen=v, dt_id=v, loai=v, doi_id=v, ky=v, quyet=v, ly_do=v)[0] >= 500]
    sai += [(p, v) for p in ('dv/dot/nhac', 'dv/dot/tien-do', 'dv/vuot') for v in ('x', '-1', '', '9' * 30) if ql.get(p, id=v, loc=v, trang=v, moi_trang=v)[0] >= 500]
    ok('gửi sai kiểu không làm hỏng máy chủ', not sai, sai)


def _mau(t, ok):
    import sqlite3
    from crm import mau_dv_hd as M
    dem = lambda: [t.sql(f'SELECT COUNT(*) FROM {b}')[0][0] for b in ('dv_dot', 'dv_nhac', 'dv_vuot')]  # noqa: E731
    truoc, c = dem(), sqlite3.connect(t.db_path, timeout=10)
    c.row_factory = sqlite3.Row
    M.tao(c, t.id1, [t.id1, t.id2])
    i = c.execute('SELECT id FROM dv_dk WHERE mau=1').fetchone()[0]
    c.execute("INSERT INTO dv_vuot(loai,doi_id,ky,quyet,ly_do,luc) VALUES('ky',?,'2026-01','nhan','x','')", (i,))
    c.commit()
    ok('dữ liệu mẫu có đợt quá hạn đã nhắc', dem()[1] > truoc[1])
    M.xoa(c)
    c.commit()
    c.close()
    ok('xóa mẫu thì sạch cả sổ nhắc, quyết định', dem() == truoc, (truoc, dem()))


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
