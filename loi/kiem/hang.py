"""Sản phẩm và dòng đơn: danh mục, duyệt giá từng mã, nhiều dòng, biến thể, đơn đổi, nâng cấp dữ liệu cũ, chạy sau Trung tâm."""
import base64
import datetime as dt
import hashlib
import hmac
import json
import os
import random
import secrets
import http.client
import sqlite3
import subprocess
import sys
import time
from contextlib import contextmanager
from urllib.parse import urlencode

from crm import core, du_an

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAY = dt.date.today().isoformat()


@contextmanager
def _may_chu(t, db, du_an, **moi):
    """Máy chủ phụ trên dữ liệu tạm khác. Trả cổng."""
    for _ in range(5):
        port = random.randrange(20000, 32000)  # ngoài dải máy tự cấp cho kết nối đi, như cong_trong ở kiem_tra.py
        env = {**os.environ, 'CRM_DU_AN': du_an, 'CRM_DB': db, 'CRM_PORT': str(port), 'CRM_HOST': '127.0.0.1', 'PYTHONUTF8': '1', **moi}
        sv = subprocess.Popen([sys.executable, os.path.join(ROOT, 'server.py')], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if _cho_len(sv, port):
            break
        sv.kill()
        if sv.wait() != 3:  # mã 3 là cổng vừa bị máy khác chiếm, thử cổng khác. Lý do khác thì báo ngay, không che
            raise RuntimeError(f'Máy chủ phụ không lên được, mã {sv.returncode}, cổng {port}')
    else:
        raise RuntimeError('Năm cổng liền đều bị chiếm')
    try:
        yield port
    finally:
        sv.terminate()
        sv.wait()


def _cho_len(sv, port):
    """Cổng mở trước khi nâng cấp dữ liệu xong, nên đợi máy chủ trả lời chứ không chỉ đợi nối được."""
    het = time.time() + 60
    while time.time() < het and sv.poll() is None:
        try:
            c = http.client.HTTPConnection('127.0.0.1', port, timeout=20)
            c.request('GET', '/api/me')
            c.getresponse().read()
            c.close()
            time.sleep(.05)
            return sv.poll() is None  # máy mình đã tắt thì vừa rồi là máy khác trả lời
        except (OSError, http.client.HTTPException):
            time.sleep(.1)
    return False


def _thu_muc(t, ten):
    d = os.path.join(t.tmp.name, ten)
    os.makedirs(d, exist_ok=True)
    return d


def _chep(tu, toi):
    a, b = sqlite3.connect(tu), sqlite3.connect(toi)
    a.backup(b)
    a.close()
    return b


def kiem(t):
    danh_muc(t)
    don_doi(t)
    if any(s['ma'] == 'goi' for s in t.kb.get('san_pham', [])):  # CSDL kiểu cũ có cột goi, xa, xit
        nang_cap(t)
    bien_the(t)
    trung_tam(t)


def danh_muc(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    ds = lambda **q: ql.get('san_pham', **q)[1]
    d = ds()
    ok('danh mục gốc theo du_an.json', [s['ma'] for s in d['ds']] == ['goi', 'xa', 'xit'] and d['dem'] == dict(tat_ca=3, ban=3, chua_duyet=0, thieu_anh=3, ngung=0), d['dem'])
    st, r = ql.post('san_pham/luu', moi=True, ma='kem', ten='Kem ủ', gia=150000)
    ok('thêm mã mới thì chưa duyệt giá', st == 200 and r == dict(ma='kem', gia_duyet=0), r)
    ok('trùng mã khác hoa thường, mã sai, thiếu tên', all(ql.post('san_pham/luu', moi=True, **b)[0] == 400 for b in (
        dict(ma='KEM', ten='A'), dict(ma='a b', ten='A'), dict(ma='ab', ten=''))))
    co_dau = ql.post('san_pham/luu', moi=True, ma='ỦTÓC', ten='Ủ tóc')[0], ql.post('san_pham/luu', moi=True, ma='ủtóc', ten='Ủ tóc hai')
    ok('trùng mã có dấu khác hoa thường', co_dau[0] == 200 and co_dau[1][0] == 400 and 'ỦTÓC đã có' in co_dau[1][1]['loi'], co_dau)
    t.sql("DELETE FROM san_pham WHERE ma IN('ỦTÓC','ủtóc')")
    t.sql("UPDATE san_pham SET thuoc_tinh='{hỏng', mau_sac='5' WHERE ma='kem'")
    st, r = ql.get('san_pham')
    ok('một sản phẩm hỏng dữ liệu thì màn vẫn mở, các mã khác đủ', st == 200 and {'goi', 'xa', 'xit', 'kem'} <= {s['ma'] for s in r['ds']}, (st, str(r)[:200]))
    t.sql("UPDATE san_pham SET thuoc_tinh='[]', mau_sac='[]' WHERE ma='kem'")
    ok('sửa mã không có', ql.post('san_pham/luu', ma='khong-co', ten='A')[0] == 404)
    ok('tìm không dấu, lọc chưa duyệt', [s['ma'] for s in ds(q='kem u')['ds']] == ['kem'] and [s['ma'] for s in ds(loc='chua_duyet')['ds']] == ['kem'])

    # giá chưa duyệt chỉ chặn đúng mã đó
    c = t.khach()
    st, r = t.don(c, dong=[dict(ma='goi', so_luong=1), dict(ma='kem', so_luong=1)])
    ok('sale không bán được mã chưa duyệt giá', st == 400 and 'Giá kem ủ chưa được quản lý duyệt' in r['loi'], r)
    ok('mã khác đã duyệt vẫn bán', t.don(c, dong=[dict(ma='goi', so_luong=1)])[0] == 200)
    ok('người duyệt giá thì lên đơn được', t.don(t.khach(ql), ql, dong=[dict(ma='kem', so_luong=1)])[0] == 200)
    ok('duyệt lệch giá đang thấy', ql.post('san_pham/duyet', ds=[dict(ma='kem', gia=100000)])[0] == 409 and ds(loc='chua_duyet')['tong'] == 1)
    ql.post('san_pham/luu', ma='xa', gia=310000)
    st, r = ql.post('san_pham/duyet', ds=[dict(ma='kem', gia=150000), dict(ma='xa', gia=310000), dict(ma='goi', gia=320000)])
    ok('duyệt nhiều mã một lượt', st == 200 and r['so'] == 2 and ds()['dem']['chua_duyet'] == 0, r)
    ok('đổi tên không bỏ duyệt, đổi giá thì bỏ', ql.post('san_pham/luu', ma='kem', ten='Kem ủ mới')[1]['gia_duyet'] == 1 and ql.post('san_pham/luu', ma='kem', gia=160000)[1]['gia_duyet'] == 0
       and ql.post('san_pham/luu', ma='kem', gia=170000, duyet=True)[1]['gia_duyet'] == 1)

    # nhiều dòng
    c = t.khach()
    st, r = t.don(c, ship=0, dong=[dict(ma='goi', so_luong=2, gia=1), dict(ma='kem', so_luong=1), dict(ma='goi', so_luong=1), dict(ma='xa', so_luong=0)])
    o = ql.get('don', khach=c)[1]['ds'][0]
    ok('gộp dòng trùng, bỏ dòng 0, giá theo danh mục', st == 200 and [(d['ma'], d['so_luong'], d['gia']) for d in o['dong']] == [('goi', 3, 320000), ('kem', 1, 170000)] and o['total'] == 3 * 320000 + 170000
       and o['so_luong'] == 4 and o['hang'] == 'Dầu gội x3, Kem ủ mới x1', o)
    ok('dòng sai', all(t.don(c, them_don=True, dong=b)[0] == 400 for b in ([], 'x', [1], [dict(ma='la', so_luong=1)], [dict(ma='goi', so_luong=-1)], [dict(ma='goi', so_luong=0)])))
    ok('xem đơn đúng phạm vi', s1.get('don/xem', id=o['id'])[1]['dong'] == o['dong'] and t.s2.get('don/xem', id=o['id'])[0] == 404 and s1.get('don/xem', id=99999)[0] == 404)
    ql.post('san_pham/luu', ma='kem', gia=200000, duyet=True)
    ok('đổi giá không đổi đơn cũ', s1.get('don/xem', id=o['id'])[1]['dong'][1]['gia'] == 170000)

    # xếp, ngừng bán, xóa
    ok('xếp lên đầu', ql.post('san_pham/xep', ma='kem', vi_tri=1)[0] == 200 and [s['ma'] for s in ql.get('meta')[1]['san_pham']] == ['kem', 'goi', 'xa', 'xit'])
    ql.post('san_pham/luu', ma='kem', dang_ban=False)
    ok('ngừng bán thì không lên đơn được, đơn cũ còn tên', t.don(t.khach(), dong=[dict(ma='kem', so_luong=1)])[0] == 400 and all(s['ma'] != 'kem' for s in ql.get('meta')[1]['san_pham'])
       and s1.get('don/xem', id=o['id'])[1]['dong'][1]['ten'] == 'Kem ủ mới')
    ql.post('san_pham/luu', moi=True, ma='nham', ten='Nhầm')
    ok('chỉ xóa mã chưa bán', ql.post('san_pham/xoa', ma='kem')[0] == 400 and ql.post('san_pham/xoa', ma='nham')[0] == 200 and ds(loc='ngung')['tong'] == 1)
    ok('mã chưa có giá không duyệt được', ql.post('san_pham/luu', moi=True, ma='khong-gia', ten='Không giá')[0] == 200 and ql.post('san_pham/duyet', ds=[dict(ma='khong-gia', gia=0)])[0] == 400)
    ql.post('san_pham/xoa', ma='khong-gia')


def _so(t):
    """Các con số cùng nói về hôm nay ở nhiều màn, kèm phép kiểm chúng khớp nhau."""
    q = dict(tu=NAY, den=NAY)
    a, b, s = (t.ql.get(p, **q)[1] for p in ('bao_cao', 'bao_cao/doanh_so', 'bao_cao/san_pham'))
    a, b, n = a['tong'], b['tong']['nay'], s['tong']['nay']
    khop = a['doanh_thu'] == b['doanh_thu'] == n['tien'] + n['ship'] and a['so_don'] == b['so_don'] == n['so_don'] and sum(r['mon'] for r in s['bang']) == n['mon']
    return dict(dt=a['doanh_thu'], don=a['so_don'], chot=a['chot'], lai=b['so_lai'], doi=b['tien_doi'], mon=n['mon']), khop, (a, b, n)


def don_doi(t):
    """Đơn đổi: tiền thu thêm vào doanh thu, không thêm số đơn, không thành khách mua lại; hàng trả về bị trừ."""
    ok, c = t.ok, t.khach()
    g = t.don(c, ship=0, dong=[dict(ma='goi', so_luong=2)])[1]['id']
    t.giao(g)
    truoc, khop, them = _so(t)
    ok('ba báo cáo khớp nhau trước khi đổi', khop, them)
    did = t.sql('SELECT id FROM don_dong WHERE order_id=?', g)[0][0]
    t.sql('UPDATE don_dong SET tra=1 WHERE id=?', did)
    t.sql("""INSERT INTO orders(customer_id,user_id,created_by,loai,goc_id,subtotal,discount,ship,total,so_luong,hang,receiver,phone,address,pay,eta,status,delivered,created)
             SELECT customer_id,user_id,created_by,'Đổi',id,50000,0,0,50000,1,'Xịt dưỡng x1',receiver,phone,address,pay,eta,'Giao thành công',?,created FROM orders WHERE id=?""", NAY, g)
    doi = t.sql('SELECT MAX(id) FROM orders')[0][0]
    t.sql("INSERT INTO don_dong(order_id,ma,so_luong,gia) VALUES(?,'xit',1,299000)", doi)
    sau, khop, them = _so(t)
    ok('đơn đổi cộng doanh thu, không cộng số đơn', sau == {**truoc, 'dt': truoc['dt'] + 50000, 'doi': truoc['doi'] + 50000}, (truoc, sau))
    ok('ba báo cáo khớp nhau sau khi đổi', khop, them)
    db = sqlite3.connect(t.db_path)
    db.row_factory = sqlite3.Row
    n = du_an.luat().so_ngay(db, NAY, NAY)['ngay'][NAY]
    db.close()
    ok('số nộp Trung tâm khớp màn Báo cáo', (n['don_moi'], n['doanh_so']) == (sau['don'], sau['dt']), (n, sau))
    d = t.s1.get('don/xem', id=g)[1]
    ok('đơn gốc thấy món đã trả và đơn đổi', d['dong'][0]['tra'] == 1 and [(x['id'], x['total']) for x in d['doi']] == [(doi, 50000)], d)
    ok('đổi hàng không thành khách mua lại', t.xem(c)['khach']['status'] not in ('Khách mua lại', 'Khách trung thành'), t.tt(c))


def nang_cap(t):
    """Dựng lại CSDL kiểu cũ (cột goi, xa, xit trên đơn, giá trong cài đặt) từ dữ liệu của nhóm này, mở lên và so từng đơn."""
    ok, cu = t.ok, os.path.join(_thu_muc(t, 'cu'), 'crm.db')
    c = _chep(t.db_path, cu)
    c.execute("DELETE FROM orders WHERE loai='Đổi' OR id IN(SELECT order_id FROM don_dong WHERE ma NOT IN('goi','xa','xit'))")
    for k in ('goi', 'xa', 'xit'):
        c.execute(f'ALTER TABLE orders ADD COLUMN {k} INTEGER NOT NULL DEFAULT 0')
        c.execute(f'ALTER TABLE orders ADD COLUMN gia_{k} INTEGER NOT NULL DEFAULT 0')
        c.execute(f"UPDATE orders SET {k}=COALESCE((SELECT SUM(so_luong) FROM don_dong WHERE order_id=orders.id AND ma='{k}'),0), gia_{k}=COALESCE((SELECT gia FROM don_dong WHERE order_id=orders.id AND ma='{k}'),0)")
        c.execute('INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)', ('gia_' + k, json.dumps(dict(goi=311000, xa=312000, xit=313000)[k])))
    c.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('gia_da_xac_nhan','true')")
    truoc = c.execute('SELECT id,total,goi,xa,xit,gia_goi,gia_xa,gia_xit FROM orders ORDER BY id').fetchall()
    core._bo_dau_bang(c)  # bản cũ chưa có trigger đếm thay đổi
    c.executescript('DROP INDEX IF EXISTS o_trong; DROP TABLE don_dong; DROP TABLE san_pham; ALTER TABLE orders DROP COLUMN so_luong; ALTER TABLE orders DROP COLUMN hang;')
    c.commit()
    c.close()
    ok('có đơn cũ để thử', len(truoc) >= 2, len(truoc))
    # Tắt ngang ở nhiều thời điểm trong lúc đang nâng cấp: lần mở sau vẫn phải ra đủ từng đơn
    for cho in (.12, .2, .28, .36, .45, .6):
        env = {**os.environ, 'CRM_DB': cu, 'CRM_PORT': '0', 'CRM_HOST': '127.0.0.1', 'PYTHONUTF8': '1'}
        sv = subprocess.Popen([sys.executable, os.path.join(ROOT, 'server.py')], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(cho)
        sv.kill()
        sv.wait()
    for lan in ('lần đầu', 'mở lại lần nữa'):
        with _may_chu(t, cu, os.environ['CRM_DU_AN']):
            pass
        c = sqlite3.connect(cu)
        dong = {}
        for o, ma, n, gia in c.execute('SELECT order_id,ma,so_luong,gia FROM don_dong'):
            dong.setdefault(o, {})[ma] = (n, gia)
        sau = [(i, tong, *(dong.get(i, {}).get(k, (0, 0))[0] for k in ('goi', 'xa', 'xit')), *(dong.get(i, {}).get(k, (0, 0))[1] for k in ('goi', 'xa', 'xit'))) for i, tong in c.execute('SELECT id,total FROM orders ORDER BY id')]
        sp = c.execute('SELECT ma,gia,gia_duyet FROM san_pham ORDER BY thu_tu').fetchall()
        cot = {r[1] for r in c.execute('PRAGMA table_info(orders)')}
        c.close()
        ok(f'nâng cấp giữ nguyên từng đơn, {lan}', truoc == sau, [x for x in zip(truoc, sau) if x[0] != x[1]][:3])
        ok(f'giá và dấu duyệt sang danh mục, bỏ cột cũ, {lan}', sp == [('goi', 311000, 1), ('xa', 312000, 1), ('xit', 313000, 1)] and not cot & {'goi', 'xa', 'xit', 'gia_goi'}, sp)


def bien_the(t):
    """Dự án khác, có màu và size, không có sản phẩm khai sẵn."""
    ok, d = t.ok, _thu_muc(t, 'do-thu')
    with open(os.path.join(d, 'du_an.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(ma='do-thu', ten='Dự án thử', don_vi='bộ', bien_the=['mau_sac', 'size']), f)
    with _may_chu(t, os.path.join(_thu_muc(t, 'do-thu-db'), 'crm.db'), d) as port:
        m = type(t.ql)(port)
        m.post('setup', name='Quản lý', username='quanly', password=t.mk)
        ok('dự án trống chưa có sản phẩm, còn tạo được dữ liệu mẫu', m.get('meta')[1]['san_pham'] == [] and m.get('mau/co')[1] | {'co': 0, 'tao_duoc': True} == m.get('mau/co')[1], m.get('mau/co'))
        st, r = m.post('san_pham/luu', moi=True, ma='A1', ten='Bộ lụa A1', gia=500000, mau_sac=['Đỏ', ' Đỏ ', 'Đen', ''], size=['M', 'L'], duyet=True)
        sp = m.get('san_pham')[1]['ds'][0]
        ok('màu, size bỏ trùng, bỏ trống', st == 200 and sp['mau_sac'] == ['Đỏ', 'Đen'] and sp['size'] == ['M', 'L'], sp)
        m.post('san_pham/luu', moi=True, ma='B2', ten='Bộ B2', gia=400000, duyet=True)
        c = m.post('khach/luu', name='Khách', phone='0900000001')[1]['id']
        don = lambda dong: m.post('don/tao', customer_id=c, discount=0, ship=0, receiver='Hoa', phone='0900000001', address='1 Phố Mẫu', pay='COD', eta=NAY, checklist=[True] * 8, them_don=True, dong=dong)
        st, r = don([dict(ma='A1', mau_sac='Đỏ', size='M', so_luong=1), dict(ma='A1', mau_sac='Đen', size='M', so_luong=2), dict(ma='A1', mau_sac='Đỏ', size='M', so_luong=1), dict(ma='B2', size='XL', so_luong=1)])
        o = m.get('don')[1]['ds'][0]
        ok('mỗi màu size một dòng, trùng thì gộp', st == 200 and [(x['ma'], x['mau_sac'], x['size'], x['so_luong']) for x in o['dong']] == [('A1', 'Đỏ', 'M', 2), ('A1', 'Đen', 'M', 2), ('B2', '', 'XL', 1)]
           and o['total'] == 4 * 500000 + 400000 and o['hang'].startswith('Bộ lụa A1 Đỏ M x2'), o)
        ok('màu không có trong danh sách', don([dict(ma='A1', mau_sac='Tím', size='M', so_luong=1)])[0] == 400)
        q = dict(tu=NAY, den=NAY)
        r = m.get('bao_cao/san_pham', **q)[1]
        bt = {k: {x['ten']: x['mon'] for x in v} for k, v in r['bien_the'].items()}
        ok('báo cáo theo màu, size', all(bt['size'].get(k) == n for k, n in (('M', 4), ('XL', 1))) and bt['mau_sac'].get('Đỏ') == bt['mau_sac'].get('Đen') == 2 and r['nhom'] is None, bt)
        ok('cặp mua cùng', [(sorted(x['mon']), x['so_don']) for x in r['to_hop']] == [(['A1', 'B2'], 1)], r['to_hop'])
        ok('mọi báo cáo mở được', all(m.get(p, **q)[0] == 200 for p in ('bao_cao', 'bao_cao/doanh_so', 'bao_cao/khach_hang', 'bao_cao/nhan_su', 'bao_cao/hieu_qua')))


def trung_tam(t):
    """Chạy sau Trung tâm: tài khoản và mật khẩu do Trung tâm giữ, dự án chỉ sửa tên, vai trò, khóa."""
    ok, db, khoa = t.ok, os.path.join(_thu_muc(t, 'tt'), 'crm.db'), secrets.token_bytes(32)
    _chep(t.db_path, db).close()
    qid = t.ql.get('me')[1]['user']['id']
    with _may_chu(t, db, os.environ['CRM_DU_AN'], CRM_KHOA=khoa.hex()) as port:
        def goi(m, p, body=None, ky=khoa):
            nd = base64.urlsafe_b64encode(json.dumps(dict(n=qid, m=m, p=p, h=time.time() + 60, ip='127.0.0.1', cs=[qid])).encode()).decode().rstrip('=')
            return type(t.ql)(port).goi(m, p, body, dau={'X-HP-Danh-Tinh': nd + '.' + hmac.new(ky, nd.encode(), hashlib.sha256).hexdigest()})
        luu = lambda **b: goi('POST', '/api/nhan_vien/luu', b)
        st, d = goi('GET', '/api/me')
        ok('vào bằng danh tính Trung tâm ký', st == 200 and d['trung_tam'] is True and d['user']['id'] == qid, d)
        ok('chữ ký sai bị chặn', goi('GET', '/api/me', ky=secrets.token_bytes(32))[0] in (401, 403))
        ok('không tạo người, không đặt mật khẩu, tên đăng nhập', all(luu(**b)[0] == 403 for b in (
            dict(name='Mới', username='moi', role='sale', password=t.mk), dict(id=t.id1, password=t.mk), dict(id=t.id1, username='khac'))))
        ok('vẫn sửa tên, vai trò, khóa', luu(id=t.id1, name='Tên mới')[0] == 200 and luu(id=t.id1, role='cskh')[0] == 200 and luu(id=t.id1, active=False)[0] == 200)
        u = next(x for x in goi('GET', '/api/nhan_vien')[1]['ds'] if x['id'] == t.id1)
        ok('sửa đúng người, giữ tên đăng nhập', (u['name'], u['username'], u['role'], u['active']) == ('Tên mới', 'sale1', 'cskh', 0), u)
        ok('danh mục đọc qua Trung tâm', goi('GET', '/api/san_pham?' + urlencode(dict(loc='ban')))[1]['tong'] == 3)
