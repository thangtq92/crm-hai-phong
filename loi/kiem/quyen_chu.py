"""Bốn chỗ phân quyền chủ dự án quyết ngày 31/12/2026: vai nhạy chỉ Chủ cấp; không ai khóa, hạ vai Chủ; trần tiền, bật tắt là quyền Chủ giữ; người viết không tự duyệt bài.
Gọi thẳng đường dẫn bằng danh tính Trung tâm ký, không qua màn."""
import base64
import hashlib
import hmac
import json
import os
import secrets
import time

from .hang import _chep, _may_chu, _thu_muc


def kiem(t):
    ok, db, khoa = t.ok, os.path.join(_thu_muc(t, 'quyen-chu'), 'crm.db'), secrets.token_bytes(32)
    c = _chep(t.db_path, db)
    ql = t.ql.get('me')[1]['user']['id']
    dv = c.execute("SELECT 1 FROM vai_tro WHERE id='nv'").fetchone() is not None
    thuong, nhay = ('nv', 'pho_ql') if dv else ('sale', 'truong_nhom')
    c.execute("INSERT INTO vai_tro(id,ten,quyen,thu_tu) VALUES('ns_thu','Nhân sự thử',?,90)", (json.dumps(['dashboard', 'cd_nhan_vien', 'ghi']),))
    chu, nv, nv2, xem, ns = (c.execute('INSERT INTO users(name,role,active) VALUES(?,?,?)', (n, r, a)).lastrowid
                             for n, r, a in (('Chủ', 'quanly', 1), ('Một', thuong, 1), ('Hai', thuong, 1), ('Ba', nhay, 0), ('Bốn', 'ns_thu', 1)))
    c.commit()

    def doc(cau, *a):
        return c.execute(cau, a).fetchone()[0]
    with _may_chu(t, db, t.du_an, CRM_KHOA=khoa.hex()) as port:
        def goi(ai, m, p, body=None, **them):
            the = dict(n=ai, m=m, p=p, h=time.time() + 60, ip='127.0.0.1', cs=[chu], **them)
            nd = base64.urlsafe_b64encode(json.dumps({k: v for k, v in the.items() if v is not None}).encode()).decode().rstrip('=')
            return type(t.ql)(port).goi(m, p, body, dau={'X-HP-Danh-Tinh': nd + '.' + hmac.new(khoa, nd.encode(), hashlib.sha256).hexdigest()})
        la_chu, luu, vai = dict(chu=True), '/api/nhan_vien/luu', '/api/vai_tro/luu'

        # ---- 1. Vai nhạy chỉ Chủ cấp ----
        r = [goi(a, 'POST', luu, {'id': nv, 'role': v})[0] for a in (ql, ns) for v in ('quanly', nhay)]
        ok('quản lý dự án, nhân sự không gán được vai Quản lý, vai xem cả đội', r == [403] * 4 and doc('SELECT role FROM users WHERE id=?', nv) == thuong, r)
        ok('gửi kèm cờ chu trong thân lệnh cũng không qua', goi(ql, 'POST', luu, {'id': nv, 'role': 'quanly', 'chu': True})[0] == 403)
        ok('không mở khóa được người giữ vai nhạy', goi(ql, 'POST', luu, {'id': xem, 'active': True})[0] == 403 and doc('SELECT active FROM users WHERE id=?', xem) == 0)
        d = goi(ql, 'GET', '/api/nhan_vien')[1]
        ok('màn chỉ đưa ra vai được gán, đánh dấu ai là Chủ', not {'quanly', nhay} & {v['id'] for v in d['vai_tro']} and thuong in {v['id'] for v in d['vai_tro']} and [u['id'] for u in d['ds'] if u['chu']] == [chu], d['vai_tro'])
        q0 = ['dashboard', 'ghi']
        r = [goi(ql, 'POST', vai, {'ten': f'Vai {i}', 'quyen': q0 + them})[0] for i, them in enumerate([['xem_het']] + ([] if dv else [['xem_het', 'khach_xuat']]) + [['cd_du_lieu', 'cd_tien']])]
        ok('không tạo được vai có quyền xem hết, xuất khách, trần tiền', set(r) == {403}, r)
        r = goi(ql, 'POST', vai, {'ten': 'Vai thường', 'quyen': q0})
        ok('quản lý vẫn tạo, chia các quyền khác như cũ', r[0] == 200 and goi(ql, 'POST', vai, {'id': r[1]['id'], 'ten': 'Vai thường', 'quyen': [*q0, 'cd_nhat_ky']})[0] == 200, r)
        ok('không thêm quyền xem hết vào vai đang có', goi(ql, 'POST', vai, {'id': r[1]['id'], 'ten': 'Vai thường', 'quyen': [*q0, 'xem_het']})[0] == 403)
        cu = next(v for v in goi(ql, 'GET', '/api/vai_tro')[1]['ds'] if v['id'] == nhay)
        ok('vai đang có sẵn quyền đó thì vẫn sửa phần khác được', goi(ql, 'POST', vai, {'id': nhay, 'ten': cu['ten'], 'quyen': [k for k in cu['quyen'] if k != 'dashboard']})[0] == 200)
        r = [goi(chu, 'POST', luu, {'id': nv, 'role': nhay}, **la_chu)[0], goi(ql, 'POST', luu, {'id': nv, 'name': 'Một mới'})[0], goi(ql, 'POST', luu, {'id': nv, 'role': thuong})[0]]
        ok('Chủ cấp được; quản lý vẫn đổi tên, hạ vai được người thường', r == [200] * 3 and doc('SELECT role FROM users WHERE id=?', nv) == thuong, r)

        # ---- 2. Chủ hệ thống không bị khóa, hạ vai ----
        r = [goi(a, 'POST', luu, {'id': chu, **b})[0] for a in (ql, ns) for b in ({'active': False}, {'role': thuong})]
        ok('quản lý không khóa, không hạ vai được Chủ', r == [403] * 4 and tuple(c.execute('SELECT role,active FROM users WHERE id=?', (chu,)).fetchone()) == ('quanly', 1), r)
        nd = dict(n=ql, m='POST', p=luu, h=time.time() + 60, ip='127.0.0.1')
        the = base64.urlsafe_b64encode(json.dumps(nd).encode()).decode().rstrip('=')
        r = type(t.ql)(port).goi('POST', luu, {'id': chu, 'active': False}, dau={'X-HP-Danh-Tinh': the + '.' + hmac.new(khoa, the.encode(), hashlib.sha256).hexdigest()})
        ok('danh tính thiếu danh sách Chủ thì chặn, không bỏ qua', r[0] == 403, r)
        goi(ql, 'POST', luu, {'id': nv2, 'active': False})
        ok('dự án khóa thì ghi là dự án khóa', doc('SELECT khoa_boi FROM users WHERE id=?', nv2) == 'da')
        nb = lambda b: goi(None, 'POST', '/noi-bo/nguoi', b, nb=1)  # noqa: E731
        r = nb({'id': nv2, 'active': 1, 'mo_lai': True})
        ok('Trung tâm mở khóa: hồ sơ dự án khóa vẫn khóa', r[0] == 200 and r[1].get('giu_khoa') is True and doc('SELECT active FROM users WHERE id=?', nv2) == 0, r)
        nb({'id': nv, 'active': 0})
        r = nb({'id': nv, 'active': 1, 'mo_lai': True})
        ok('Trung tâm khóa thì Trung tâm mở lại được', not r[1].get('giu_khoa') and doc('SELECT active FROM users WHERE id=?', nv) == 1, r)
        ok('dự án tự mở lại được người mình khóa', goi(ql, 'POST', luu, {'id': nv2, 'active': True})[0] == 200 and doc('SELECT khoa_boi FROM users WHERE id=?', nv2) == '')

        # ---- 3. Trần tiền, bật tắt ----
        kn, lenh = t.kb.get('ket_noi', {}), []
        if 'pancake' in kn:
            lenh += [('/api/nguon/pancake/tat', {}), ('/api/nguon/pancake/bat', {'shop': '1', 'ngay': 7})]
            if isinstance(kn['pancake'], dict) and kn['pancake'].get('day') is True:
                lenh += [('/api/dong-bo/bat', {'bat': True, 'kho': '1'}), ('/api/dong-bo/bat', {'bat': False}), ('/api/dong-bo/doi', {'bat': True})]
        if 'chat' in kn:
            lenh += [('/api/chat/cai/' + p, b) for p, b in (('bat', {'bat': False}), ('gui', {'bat': True}), ('page_doi', {'id': 'x', 'bat': True}), ('ai', {'tran_usd': 99}), ('ai', {'tran_lan': 4999}), ('ai', {'bat': True}))]
        if 'facebook' in kn:
            lenh += [('/api/fb/cai_dat', {'bat': True, 'tk': ['1'], 'tran': 10**8})]
        if dv:
            lenh += [('/api/dv/tc/cong/tran', {'tran_usd': 99}), ('/api/dv/tc/cong/tran', {'tran_lan': 999}), ('/api/dv/tc/cong', {'ma': 'gpt', 'gia_vao': 0, 'gia_ra': 0})]
        r = [(p, b, goi(ql, 'POST', p, b)[0]) for p, b in lenh]
        ok('quản lý gọi thẳng: bật tắt, trần tiền đều bị chặn', all(x[2] == 403 for x in r), [x for x in r if x[2] != 403])
        r = [(p, goi(chu, 'POST', p, b, **la_chu)) for p, b in lenh]
        ok('Chủ đi qua được cửa này', all(x[1][0] != 403 for x in r), [x for x in r if x[1][0] == 403])
        if 'chat' in kn:
            ok('quản lý vẫn sửa cách tư vấn và tắt AI được', [goi(ql, 'POST', '/api/chat/cai/ai', b)[0] for b in ({'cach': 'Nói ngắn'}, {'bat': False})] == [200, 200])
        if 'facebook' in kn:
            ok('quản lý vẫn khóa lại phần điều khiển Facebook được', goi(ql, 'POST', '/api/fb/cai_dat', {'bat': False})[0] == 200)
        if dv:
            ok('quản lý vẫn đặt điểm đạt được', goi(ql, 'POST', '/api/dv/tc/cong/tran', {'nguong': 90})[0] == 200)
        co = lambda a, **k: 'cd_tien' in goi(a, 'GET', '/api/me', **k)[1]['user']['quyen']  # noqa: E731
        du = next(v['quyen'] for v in goi(chu, 'GET', '/api/vai_tro', **la_chu)[1]['ds'] if v['id'] == 'quanly')
        truoc = (co(ql), co(chu, **la_chu), goi(ql, 'POST', vai, {'id': 'quanly', 'ten': 'Quản lý', 'quyen': [*du, 'cd_tien']})[0], co(ql))
        bat = goi(chu, 'POST', vai, {'id': 'quanly', 'ten': 'Quản lý', 'quyen': [*du, 'cd_tien']}, **la_chu)[0]
        ok('ban đầu chỉ Chủ có; quản lý không tự bật; Chủ bật cho thì có', truoc == (False, True, 400, False) and bat == 200 and co(ql), (truoc, bat, co(ql)))
        goi(chu, 'POST', vai, {'id': 'quanly', 'ten': 'Quản lý', 'quyen': du}, **la_chu)
        ok('Chủ tắt lại; vai Quản lý vẫn đủ các quyền khác', not co(ql) and {'xem_het', 'ghi', 'cd_nhan_vien'} <= set(goi(ql, 'GET', '/api/me')[1]['user']['quyen']))

        if not dv and 'mkt-noi-dung' in goi(ql, 'GET', '/api/me')[1]['user']['quyen']:
            tu_duyet(ok, c, goi, ql, chu, la_chu)
    c.close()


def tu_duyet(ok, c, goi, ql, chu, la_chu):
    if c.execute('SELECT 1 FROM mkt_kenh').fetchone() is None:  # dự án chưa khai kênh nào
        c.executemany("INSERT INTO mkt_kenh(ten,nen) VALUES(?,'facebook')", [('Kênh thử 1',), ('Kênh thử 2',)])
        c.commit()
    kenh = c.execute("SELECT id FROM mkt_kenh WHERE nen<>'youtube' ORDER BY id LIMIT 2").fetchall()

    def bai(chu_de, cap, **them):
        return dict(chu_de=chu_de, link='https://drive.google.com/' + chu_de, gui=True, dang=[dict(kenh_id=k[0], caption=f'{cap} {i}', hen='2099-01-01T09:00') for i, k in enumerate(kenh)], **them)
    b = goi(ql, 'POST', '/api/mkt/bai/luu', bai('mot', 'Gội dịu nhẹ'))[1]['id']
    v = goi(ql, 'GET', f'/api/mkt/bai/mot?id={b}')[1]
    ds = lambda v: [{'id': d['id'], 'ban': d['ban']} for d in v['dang']]  # noqa: E731
    tt = lambda i: {r[0] for r in c.execute('SELECT trang_thai FROM mkt_dang WHERE bai_id=?', (i,))}  # noqa: E731
    b2 = goi(chu, 'POST', '/api/mkt/bai/luu', bai('hai', 'Tóc mềm hơn'), **la_chu)[1]['id']
    v2 = goi(ql, 'GET', f'/api/mkt/bai/mot?id={b2}')[1]
    r = [goi(ql, 'POST', '/api/mkt/dang/duyet', {'ds': x, 'dat': True})[0] for x in (ds(v)[:1], ds(v), ds(v2) + ds(v))]
    ok('người viết không tự duyệt được: từng bài, hàng loạt, trộn với bài người khác', r == [403] * 3 and tt(b) == tt(b2) == {'Chờ duyệt'} and v['tu_duyet'] == 'chan' and v2['tu_duyet'] == '', (r, tt(b), tt(b2)))
    ok('người khác duyệt được', goi(chu, 'POST', '/api/mkt/dang/duyet', {'ds': ds(v), 'dat': True}, **la_chu)[0] == 200 and tt(b) == {'Đã duyệt'})
    r = goi(ql, 'POST', '/api/mkt/bai/luu', {**bai('mot', 'Chữ mới hẳn'), 'id': b, 'gui': False})
    ok('người viết sửa bài đã duyệt thì phải duyệt lại', r[0] == 200 and tt(b) == {'Chưa đăng'}, (r, tt(b)))
    c.execute("UPDATE users SET active=0 WHERE id<>? AND role IN(SELECT id FROM vai_tro WHERE id='quanly' OR quyen LIKE '%mkt_duyet%')", (ql,))
    c.commit()
    goi(ql, 'POST', '/api/mkt/bai/luu', {**bai('mot', 'Chữ mới hẳn'), 'id': b})
    r = goi(ql, 'POST', '/api/mkt/dang/duyet', {'ds': ds(goi(ql, 'GET', f'/api/mkt/bai/mot?id={b}')[1]), 'dat': True})
    nk = c.execute("SELECT chi_tiet FROM nhat_ky WHERE viec='Duyệt bài đăng' ORDER BY id DESC LIMIT 1").fetchone()
    ok('không còn ai khác thì tự duyệt được, lịch sử ghi rõ', r[0] == 200 and tt(b) == {'Đã duyệt'} and nk and 'không còn ai khác' in nk[0], (r, nk and nk[0]))


kiem.dich_vu = True
