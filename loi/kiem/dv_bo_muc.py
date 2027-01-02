"""Bỏ người, đổi hạn, bỏ mục giữ đúng dữ liệu và báo rõ: kênh của người đã bỏ, đổi ngày hẹn, lịch sử chấm, bỏ từ màn cũ, đếm vượt phạm vi khi rất nhiều hạng mục, chia cho khách."""
import glob
import os
import re
import time
from urllib.parse import urlencode

from kiem.dich_vu import ng, sua_khai
from kiem.dv_so_nhac import _khop, _thu

CU = '2026-01-01 08:00:00'
# đường bỏ: (danh sách, tên khóa danh sách, đường xem một mục hoặc None khi màn bỏ thẳng từ danh sách, tham số)
MUC = {'hd': ('dv/hd', 'ds', 'dv/hd/mot', {}), 'dk': ('dv/dk', 'ds', 'dv/dk/mot', {}), 'dot': ('dv/dot', 'ds', None, {}), 'goi': ('dv/goi', 'ds', 'dv/goi/mot', {}), 'kenh': ('dv/kenh', 'ds', 'dv/kenh/mot', {}), 'dich': ('dv/dich', 'ds', 'dv/dich/mot', {}),
       'ag': ('dv/ag', 'ds', 'dv/ag/mot', {}), 'yc': ('dv/yc', 'ds', 'dv/yc/mot', {}), 'phoi/dt': ('dv/phoi/nguoi', 'khach', 'dv/phoi/dt/mot', {}), 'bai': ('dv/bai', 'ds', 'dv/bai/mot', {}), 'cd': ('dv/cd', 'ds', 'dv/cd/mot', {}), 'kpi': ('dv/kpi', 'ds', None, {}),
       'hop': ('dv/hop', 'ds', None, {}), 'rr': ('dv/rr', 'ds', 'dv/rr/mot', {}), 'sx': ('dv/sx', 'ds', 'dv/sx/mot', dict(loai='case')), 'sk': ('dv/sk', 'ds', 'dv/sk/mot', {}), 'nh': ('dv/nh', 'ds', 'dv/nh/mot', {}), 'abm': ('dv/abm', 'ds', 'dv/abm/mot', {}),
       'abm/tra': ('dv/abm/tra', 'ds', None, dict(loai='td')), 'ap': ('dv/ap', 'ds', 'dv/ap/mot', {})}


def _nguoi_khach(t):
    """H-20"""
    ok, ql = t.ok, t.ql
    d, d2 = (ql.post('dv/phoi/dt', ten=n, vai='dau_moi')[1]['id'] for n in ('Người sắp bỏ', 'Người ở lại'))
    k1, k2 = (_thu(t, 'dv/kenh', ten=f'Kênh {n}', mo_hinh='b2b', chang='biet', tt=1, ben='khach', dt_id=i) for n, i in ((1, d), (2, d2)))
    ok('có người giữ thì không vào ô Không ai giữ', ql.get('dv/kenh')[1]['so']['giu'] == 0)
    t.sql('UPDATE dv_dt SET bo=1 WHERE id=?', d)  # dữ liệu cũ: người đã bỏ từ trước, kênh còn ghi mã
    r = ql.get('dv/kenh', tt='giu')[1]
    ok('người đã bỏ từ trước: kênh vào ô Không ai giữ, không còn hiện tên', r['so']['giu'] == r['tong'] == 1 and not r['ds'][0]['dt'] and not r['ds'][0]['dt_id'], r['ds'])
    _khop(t, 'kênh không ai giữ', 'không ai giữ', 1)
    t.sql('UPDATE dv_dt SET bo=0 WHERE id=?', d)
    ok('người không có quyền không bỏ được, kênh còn nguyên', t.s1.post('dv/phoi/dt/bo', id=d)[0] == 403 and t.sql('SELECT dt_id FROM dv_kenh WHERE id=?', k1) == [(d,)])
    st, r = ql.post('dv/phoi/dt/bo', id=d)
    ok('bỏ người thì gỡ khỏi kênh, lịch sử kênh ghi tên, kênh của người khác giữ nguyên', st == 200 and t.sql('SELECT id,dt_id FROM dv_kenh ORDER BY id') == [(k1, None), (k2, d2)] and any('Người sắp bỏ' in n['nd'] for n in ql.get('dv/kenh/mot', id=k1)[1]['lich_su']), (st, r))


def _doi_hen(t):
    """H-22"""
    ok, ql = t.ok, t.ql
    yc = lambda: ql.get('dv/yc/mot', id=y)[1]  # noqa: E731
    y = _thu(t, 'dv/yc', ten='Làm trang mới', nd='Khách cần trang giới thiệu')
    st, r = ql.post('dv/yc/buoc', id=y, viec='nhan', pham_vi='ngoai', lam_them=True, ly_do='Tặng khách một trang', hen=ng(10), hm={'ten': 'Dựng trang', 'lam_id': t.id1, 'han': ng(10)})
    ok('nhận yêu cầu hẹn 10 ngày', st == 200, r)
    doi = lambda n: ql.post('dv/yc/buoc', id=y, viec='doi_hen', hen=ng(n), nd='Khách cần sớm hơn')  # noqa: E731
    r = doi(2)
    ok('hẹn sớm hơn hạn hạng mục thì báo ngay, nêu tên việc, ngày hẹn cũ giữ nguyên', r[0] == 400 and 'Dựng trang' in r[1]['loi'] and yc()['hen'] == ng(10), r)
    ok('hẹn muộn hơn vẫn đổi được', doi(12)[0] == 200 and yc()['hen'] == ng(12))
    t.sql('UPDATE dv_hm SET han=? WHERE yc_id=?', ng(2), y)
    ok('đổi hạn hạng mục trước thì đổi được hẹn', doi(3)[0] == 200 and yc()['hen'] == ng(3))
    t.sql("UPDATE dv_hm SET han=?,tt=3,xong_luc=? WHERE yc_id=?", ng(9), ng(0), y)
    ok('hạng mục đã xong thì không cản', doi(2)[0] == 200)


def _cham(t):
    """H-23"""
    ok, ql = t.ok, t.ql
    nl, K = 'dv/nl', [dict(ten='Viết bài', mang='Nội dung', can=3, hoi='Viết được không')]
    ql.post(nl + '/khung', luc='', ds=K)
    d = ql.post('dv/phoi/dt', ten='Người được chấm', vai='dau_moi')[1]['id']
    for loai, ai in (('u', t.id1), ('dt', d)):
        mot = lambda: ql.get(nl + '/mot', id=f'{loai}-{ai}')[1]  # noqa: E731
        cham = lambda muc: ql.post(nl, loai=loai, ai=ai, ds=[dict(ky_nang='Viết bài', muc=muc, can=3, bang='Bài tháng này sửa nhiều', updated=mot()['ds'][0]['updated'])])  # noqa: E731
        ok(f'{loai}: chấm được', cham(1)[0] == 200 and len(mot()['lich_su']) == 1, mot())
        r = cham('')
        ls = [n['viec'] for n in mot()['lich_su']]
        ok(f'{loai}: bỏ đánh giá thì về chưa đánh giá, lịch sử còn và có thêm dòng đã bỏ', r[0] == 200 and mot()['ds'][0]['muc'] is None and len(ls) == 2 and 'bỏ đánh giá' in ls[0] and 'mức 1' in ls[1], ls)
        cham(2)
        ok(f'{loai}: chấm lại thì nối tiếp lịch sử cũ', len(mot()['lich_su']) == 3, mot()['lich_su'])
    ok('lịch sử của người này không lẫn sang người khác', ql.get(nl + '/mot', id=f'u-{t.id2}')[1]['lich_su'] == [])


def _man_cu(t):
    """H-24"""
    ok, ql = t.ok, t.ql
    h = _thu(t, 'dv/hd', loai='hd', so='BO-1', ten='Hợp đồng bỏ', ky=ng(-5), tu=ng(-5), den=ng(200), bao_truoc=10)
    t.sql('UPDATE dv_hd SET updated=? WHERE id=?', CU, h)
    ten = ql.get('me')[1]['user']['name']
    ql.post('dv/hd', id=h, loai='hd', so='BO-1', ten='Hợp đồng vừa sửa', ky=ng(-5), tu=ng(-5), den=ng(200), bao_truoc=10, updated=CU)
    r = ql.post('dv/hd/bo', id=h, updated=CU)
    ok('người khác vừa sửa: báo tên người sửa, chưa bỏ', r[0] == 409 and ten in r[1]['loi'] and t.sql('SELECT bo FROM dv_hd WHERE id=?', h) == [(0,)], r)
    ok('mở lại bản mới thì bỏ được', ql.post('dv/hd/bo', id=h, updated=ql.get('dv/hd/mot', id=h)[1]['updated'])[0] == 200 and t.sql('SELECT bo FROM dv_hd WHERE id=?', h) == [(1,)])
    st, r = ql.post('dv/mau')
    ok('mở được kho mẫu để thử mọi loại mục', st == 200, r)
    mau = {'X-Mau': '1'}
    lay = lambda duong, **q: ql.goi('GET', f'/api/{duong}?{urlencode(q)}', dau=mau)[1]  # noqa: E731
    bo = lambda duong, **b: ql.goi('POST', f'/api/dv/{duong}/bo', b, dau=mau)  # noqa: E731
    for loai, (ds, khoa, mot, q) in MUC.items():
        if loai == 'hd':  # đã thử riêng ở trên; hợp đồng trong kho mẫu có phụ lục, cam kết nên vướng lý do khác trước
            continue
        co, thu = lay(ds, **q, moi_trang=100).get(khoa) or [], []
        for d in co:  # mục đang có dữ liệu gắn vào thì không bỏ được vì lý do khác, thử mục kế
            m = lay(mot, id=d['id']) if mot else d
            ban = m.get('don', m).get('updated')
            thu.append((ban, bo(loai, id=d['id'], updated=CU, **q)))
            if 'vừa được' in thu[-1][1][1].get('loi', ''):
                break
        ok(f'{loai}: màn nhận được dấu bản, bỏ từ màn cũ thì báo', thu and thu[-1][0] and thu[-1][1][0] == 409 and 'vừa được' in thu[-1][1][1].get('loi', ''), thu[-1:] or co)
        if thu:
            ok(f'{loai}: đúng bản thì bỏ được', bo(loai, id=d['id'], updated=thu[-1][0], **q)[0] == 200, thu[-1])
    web = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js', 'dv-*.js')
    js = ''.join(open(f, encoding='utf-8').read() for f in glob.glob(web))
    thieu = [loai for loai in MUC if loai not in ('goi', 'kenh', 'dich', 'ap', 'abm/tra') and not re.search(rf"boMuc\((?:(?!boMuc\().)*?'/api/dv/{loai}/bo'(?:(?!boMuc\().)*?, \w+(?:\(\))?\.updated\)", js, re.S)]
    ok('màn nào bỏ mục cũng gửi dấu bản', not thieu and 'r.don.updated' in js and re.search(r'/api/dv/\$\{loai\}/bo`.*?, r\(\)\.updated\)', js) and "id: r.id, updated: r.updated" in js, thieu)


def _nhieu_hang_muc(t):
    """H-25"""
    ok, ql = t.ok, t.ql
    h = _thu(t, 'dv/hd', loai='hd', so='NH-1', ten='Hợp đồng lớn', ky=ng(-5), tu=ng(-5), den=ng(200), bao_truoc=10)
    dk = _thu(t, 'dv/dk', hd_id=h, ten='Phạm vi', nhom='pham_vi')
    ql.post('dv/hd/tt', id=h, tt=1)
    truoc = ql.get('dv/vuot', loai='hm')[1]['so']['cho']
    t.sql("INSERT INTO dv_hm(ten,ben,tt,dk_id,created,updated) WITH RECURSIVE n(i) AS(SELECT 1 UNION ALL SELECT i+1 FROM n WHERE i<1200) SELECT 'Việc '||i,'hp',0,CASE WHEN i<=50 THEN ? END,datetime('now'),datetime('now') FROM n", dk)
    bd = time.time()
    st, d = ql.get('dv/vuot', loai='hm', moi_trang=100)
    lau = time.time() - bd
    ok('1.150 hạng mục chưa gắn điều khoản: ô đếm đủ, không tính 50 việc đã gắn', st == 200 and d['so']['cho'] - truoc == 1150 and d['tong'] == d['so']['cho'] and len(d['ds']) == 100, (truoc, d.get('so'), d.get('tong')))
    trang = ql.get('dv/vuot', loai='hm', moi_trang=100, trang=12)[1]
    ok('mở được tới trang cuối', len(trang['ds']) == 50 + truoc, len(trang['ds']))
    ok('đọc nhanh, dưới 2 giây', lau < 2, round(lau, 2))


def _chia(t):
    """H-26"""
    ok, ql = t.ok, t.ql
    g = _thu(t, 'dv/goi', ten='Gói thử')
    k = _thu(t, 'dv/kenh', ten='Kênh thử', mo_hinh='b2b', chang='biet')
    i = _thu(t, 'dv/dich', tam='quy', ky=f'{ng(0)[:4]}-Q1', ten='Mục tiêu thử')
    for loai, ma in (('goi', g), ('kenh', k), ('dich', i)):
        r = ql.post('dv/hs/chia', loai=loai, id=ma, chia=1)
        ok(f'{loai}: cổng chưa hiện nên không nhận chia, nói rõ vì sao', r[0] == 400 and 'Cổng đối tác' in r[1]['loi'] and t.sql(f'SELECT chia FROM dv_{loai} WHERE id=?', ma) == [(0,)], r)
        t.sql(f'UPDATE dv_{loai} SET chia=1 WHERE id=?', ma)
        ok(f'{loai}: dấu chia cũ vẫn tắt được', ql.post('dv/hs/chia', loai=loai, id=ma, chia=0)[0] == 200 and t.sql(f'SELECT chia FROM dv_{loai} WHERE id=?', ma) == [(0,)])
    ql.post('dv/mc', id='dn', nd='Doanh nghiệp mẫu', nguon='Họp')
    ok('phần hồ sơ vẫn chia được', ql.post('dv/hs/chia', loai='mc', id='dn', chia=1, pb=1)[0] == 200 and t.sql("SELECT chia FROM dv_mc WHERE phan='dn'") == [(1,)])


def kiem(t):
    for f in (_nguoi_khach, _doi_hen, _cham, _chia, _nhieu_hang_muc, _man_cu):
        try:
            f(t)
        except (KeyError, IndexError, StopIteration, TypeError) as e:
            t.ok(f'{f.__name__} chạy hết', False, repr(e))


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
