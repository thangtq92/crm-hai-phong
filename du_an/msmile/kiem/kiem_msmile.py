"""Kiểm phần riêng của Msmile trên dữ liệu tự sinh, thư mục tạm, cổng 8779. Chạy: python -X utf8 -B du_an/msmile/kiem/kiem_msmile.py"""
import datetime as dt
import json
from urllib.parse import quote
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOI = os.path.join(os.path.dirname(os.path.dirname(DA)), 'loi')
CONG = 8779
nay = dt.date.today()
ng = lambda n: (nay + dt.timedelta(days=n)).isoformat()  # noqa: E731
so = [0, 0]


def ok(ten, dk, them=''):
    so[not dk] += 1
    if not dk:
        print('SAI ', ten, them)


def goi(ai, duong, body=None):
    r = urllib.request.Request(f'http://127.0.0.1:{CONG}{duong}', None if body is None else json.dumps(body).encode(),
                               {'Cookie': f'crm=t-{ai}', 'X-CRM': '1', 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(r, timeout=30) as f:
            return f.status, json.loads(f.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'{}')


def chay_ma(db, ma, moc=''):
    """moc: ngày bắt đầu lấy số từ POS (tinh_tu). Trống là cách tính trên bảng cũ, vẫn dùng cho các ngày trước mốc."""
    dau = f"import sys; sys.path.insert(0, {LOI!r})\nfrom crm import du_an as _da; _da.D['ket_noi']['pancake']['tinh_tu'] = {moc!r}\n"
    return subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', dau + ma], env={**os.environ, 'CRM_DU_AN': DA, 'CRM_DB': db},
                          capture_output=True, text=True, encoding='utf-8')


def tao_ban_cu(db):
    """Dựng dữ liệu nhỏ có hình dạng của CRM Msmile bản cũ (đơn có cột so_bo, màu thích là chữ)."""
    r = chay_ma(db, 'from crm import core; core.db().close()')
    assert r.returncode == 0, r.stderr
    c = sqlite3.connect(db)
    for ten in ('d_ma', 'vai_tro'):
        c.execute(f"DROP {'INDEX' if ten == 'd_ma' else 'TABLE'} IF EXISTS {ten}")
    c.execute('ALTER TABLE orders RENAME COLUMN so_luong TO so_bo')
    c.execute('CREATE INDEX d_ma ON don_dong(ma,size,mau_sac)')
    han = (dt.datetime.now() + dt.timedelta(days=1)).isoformat(timespec='seconds')
    for i, vt in ((1, 'quanly'), (2, 'sale'), (3, 'marketing')):
        c.execute('INSERT INTO users(id,name,username,role,active) VALUES(?,?,?,?,1)', (i, 'Thử ' + vt, vt, vt))
        c.execute('INSERT INTO sessions(token,user_id,het_han) VALUES(?,?,?)', ('t-' + vt, i, han))
    for i in range(1, 7):
        c.execute("INSERT INTO customers(id,name,phone,mau_thich,size,trong_kho,owner_id,status,created,updated) VALUES(?,?,?,?,?,1,?,'Đang CSKH',?,?)",
                  (i, f'Khách thử {i}', f'09000000{i:02d}', ['Xanh, Đen', '', 'Xanh than'][i % 3], ['L', ''][i % 2], 2 if i % 2 else None, ng(-60), ng(-60)))
        c.execute("""INSERT INTO orders(id,customer_id,so_bo,hang,subtotal,total,receiver,phone,address,pay,eta,status,created,delivered,cu,ma_don_cu)
            VALUES(?,?,2,?,900000,900000,'Thử','0900000001','Số 1','COD',?,'Giao thành công',?,?,1,?)""", (i, i, 'BD522 Xanh L x2' if i > 1 else '', ng(-40), ng(-40) + 'T00:00:00', ng(-40), f'D{i}'))
        c.execute("INSERT INTO don_dong(order_id,ma,mau_sac,size,so_luong,gia) VALUES(?,'BD522','Xanh','L',2,450000)", (i,))
    for ma, duyet in (('BD522', 1), ('BD600', 1), ('BD700', 0)):
        c.execute("INSERT INTO san_pham(ma,gia,gia_duyet,mau_sac,size) VALUES(?,?,?,?,?)", (ma, 500000, duyet, '["Xanh","Đen"]', '["M","L"]'))
    for d, chot, doi, tien in ((-2, 1, 0, 500000), (-2, 1, 0, 400000), (-2, 0, 1, 50000), (-2, 0, 0, 999999), (-1, 1, 0, 300000)):
        c.execute('INSERT INTO ds_dong(dong_so,ngay,so_luong,doanh_thu,chot,doi) VALUES(1,?,1,?,?,?)', (ng(d), tien, chot, doi))
    c.execute("INSERT INTO van_don(ma_vd,ngay,noi_dung,cod,tt_goc,ds_id,customer_id) VALUES('VD1',?,'BD522XAL 0912345678',500000,'Đang chuyển hoàn',NULL,1)", (ng(-1),))
    c.commit()
    c.close()


def chuyen(tam):
    db = os.path.join(tam, 'chuyen.db')
    tao_ban_cu(db)
    hong = sqlite3.connect(db)
    hong.execute("CREATE TRIGGER pha AFTER UPDATE OF thu_tu ON san_pham WHEN new.thu_tu=1 BEGIN UPDATE orders SET total=total+1 WHERE id=1; END")
    hong.commit()
    r = chay_ma(db, 'from crm import core; core.db()')
    ok('lệch tổng tiền thì dừng', r.returncode != 0 and 'không khớp' in r.stderr, r.stderr[-300:])
    cot = [x[1] for x in hong.execute('PRAGMA table_info(orders)')]
    ok('lệch thì trả lại nguyên bản cũ', 'so_bo' in cot and hong.execute('SELECT SUM(total) FROM orders').fetchone()[0] == 5400000)
    hong.execute('DROP TRIGGER pha')
    hong.commit()
    for _ in range(2):  # lần hai không được chuyển lại
        r = chay_ma(db, 'from crm import core; core.db()')
        ok('chuyển được', r.returncode == 0, r.stderr[-500:])
    q = lambda s: hong.execute(s).fetchall()  # noqa: E731
    ok('giữ số món, số tiền', q('SELECT COUNT(*),SUM(so_luong),SUM(total) FROM orders') == [(6, 12, 5400000)])
    ok('bổ sung mô tả đơn', q('SELECT hang FROM orders WHERE id=1') == [('BD522 Xanh L x2',)], q('SELECT hang FROM orders WHERE id=1'))
    ok('màu thích thành khóa', q('SELECT mau_thich FROM customers WHERE id<4 ORDER BY id') == [('[]',), ('["xanh-than"]',), ('["xanh", "den"]',)])
    ok('tên và thứ tự sản phẩm', q("SELECT ma,ten FROM san_pham ORDER BY thu_tu LIMIT 1") == [('BD522', 'BD522')])
    ok('có vai trò marketing', q("SELECT COUNT(*) FROM vai_tro WHERE id='marketing'") == [(1,)])
    hong.close()
    return db


def nghiep_vu(db):
    c = sqlite3.connect(db, timeout=20)
    q = lambda s, *a: c.execute(s, a).fetchone()  # noqa: E731
    mon = {'ma': '600', 'mau_sac': 'den', 'size': 'M', 'so_luong': 1}
    dong_id = q('SELECT id FROM don_dong WHERE order_id=1')[0]
    gui = dict(goc_id=1, tra=[dict(dong_id=dong_id, so_luong=1)], dong=[mon], thu_them=50000, ship=0, eta=ng(2), ly_do='Không vừa size', ma_gui='g1')
    tra = lambda: q('SELECT tra FROM don_dong WHERE id=?', dong_id)[0]  # noqa: E731
    # đơn có ưu đãi: món trả tính theo tiền khách thật trả, không theo giá lẻ
    cu, gia_le = q('SELECT subtotal,uu_dai_ct FROM orders WHERE id=1'), lambda: {d['id']: d['gia'] for d in goi('sale', '/api/don/doi?goc_id=1')[1]['dong']}
    truoc, le = gia_le(), q('SELECT SUM(gia*so_luong) FROM don_dong WHERE order_id=1')[0]
    c.execute("UPDATE orders SET subtotal=?,uu_dai_ct='[{}]' WHERE id=1", (le * 9 // 10,)); c.commit()
    sau = gia_le()
    ok('món trả của đơn có ưu đãi tính sau ưu đãi', le > 0 and truoc and all(abs(sau[i] - truoc[i] * .9) <= 1 for i in truoc), (truoc, sau))
    c.execute('UPDATE orders SET subtotal=?,uu_dai_ct=? WHERE id=1', cu); c.commit()
    s, r = goi('sale', '/api/don/doi', gui)
    ok('tạo đơn đổi', s == 200, r)
    oid = r.get('id')
    ok('bấm hai lần không sinh đơn đôi', goi('sale', '/api/don/doi', gui) == (200, {'id': oid}))
    ok('trừ món ở đơn gốc', tra() == 1)
    ok('tiền chỉ gồm phần thu thêm', q('SELECT loai,goc_id,total,so_luong,hang FROM orders WHERE id=?', oid)[:4] == ('Đổi', 1, 50000, 1))
    ok('trả quá số còn giữ', goi('sale', '/api/don/doi', {**gui, 'ma_gui': 'g2', 'tra': [dict(dong_id=dong_id, so_luong=2)]})[0] == 400)
    ok('sale không đổi sang mã chưa duyệt giá', goi('sale', '/api/don/doi', {**gui, 'ma_gui': 'g3', 'dong': [{**mon, 'ma': 'BD700'}]})[0] == 400)
    ok('sale không đổi đơn của khách người khác', goi('sale', '/api/don/doi', {**gui, 'goc_id': 2, 'ma_gui': 'g4'})[0] == 404)
    ok('marketing không đổi hàng được', goi('marketing', '/api/don/doi', gui)[0] == 403)
    tt = lambda i, st, **k: goi('quanly', '/api/don/trang_thai', dict(id=i, status=st, **k))  # noqa: E731
    lui = lambda i: goi('quanly', '/api/don/lui', dict(id=i, ly_do='Bấm nhầm'))  # noqa: E731
    ok('đơn gốc chưa hoàn được khi còn đơn đổi', tt(1, 'Hoàn hàng', reason='x')[0] == 400 and q('SELECT status FROM orders WHERE id=1')[0] == 'Giao thành công')
    ok('hủy đơn đổi thì trả lại món', tt(oid, 'Hủy đơn', reason='Khách đổi ý')[0] == 200 and tra() == 0, tra())
    ok('mở lại thì trừ lại', lui(oid)[0] == 200 and tra() == 1, tra())
    ok('giao xong', tt(oid, 'Giao thành công', ngay=ng(0))[0] == 200 and tra() == 1)
    k = q('SELECT so_don_mua,so_doi,tien_mua,hang,ma_hay_mua FROM customers WHERE id=1')
    ok('số gộp sau đổi', k == (1, 1, 950000, 'Mới', 'BD600, BD522') or k[:4] == (1, 1, 950000, 'Mới'), k)

    s, r = goi('quanly', '/api/hoan/can_cuu')
    ok('quản lý thấy khách của đơn hoàn', s == 200 and r['ds'][0]['khach']['id'] == 1 and r['ds'][0]['khong_goi'] is False)
    c.execute('UPDATE customers SET dnc=1 WHERE id=1'); c.commit()
    ok('khách không liên hệ thì màn cứu đơn không cho bấm gọi', goi('quanly', '/api/hoan/can_cuu')[1]['ds'][0]['khong_goi'] is True)
    c.execute('UPDATE customers SET dnc=0 WHERE id=1'); c.commit()
    s, r = goi('marketing', '/api/hoan/can_cuu')
    x = json.dumps(r, ensure_ascii=False)
    ok('marketing không thấy tên, số', s == 200 and len(r['ds']) == 1 and 'Khách thử' not in x and '0912345678' not in x and '09000000' not in x)
    ok('marketing không ghi kết quả gọi', goi('marketing', '/api/hoan/cuu', dict(ma_vd='VD1', cuu_tt='Không nghe máy'))[0] == 403)
    ok('sale ghi kết quả gọi', goi('sale', '/api/hoan/cuu', dict(ma_vd='VD1', cuu_tt='Không nghe máy'))[0] == 200)
    for d in ('/api/ads/phan_tich', '/api/ads/dao', '/api/camp/quyet_dinh', '/api/hoan/tong', '/api/nap_ads', '/api/nhap_sheet?loai=du_an'):
        ok('sale bị chặn ' + d, goi('sale', d)[0] == 403)
    for d in ('/api/khai_thac/goi_hom_nay', '/api/khai_thac/loc', '/api/nap_ads', '/api/nhap_sheet?loai=du_an', '/api/don'):
        ok('marketing bị chặn ' + d, goi('marketing', d)[0] == 403)
    for d in ('/api/khach?trong_kho=1', '/api/khach', '/api/viec'):
        ok('marketing không thấy khách ở ' + d, '09000000' not in json.dumps(goi('marketing', d)[1]))

    # Khách tách hai đơn trong một ngày: số đơn là 2 mà chỉ một lần mua, như Dashboard
    lai = lambda: (goi('quanly', '/api/khai_thac/goi_hom_nay')[1]['thong_ke']['mua_lai'], goi('quanly', f'/api/bao_cao?tu={ng(-60)}&den={ng(0)}')[1]['tong']['khach_mua_lai'])  # noqa: E731
    truoc = lai()
    c.execute("INSERT INTO customers(id,name,phone,owner_id,status,created,updated,so_don_mua,tien_mua,mua_cuoi) VALUES(990,'Khách thử','0',2,'Đang CSKH',?,?,2,500000,?)", (ng(-9), ng(-9), ng(-9)))
    for i in (990, 991):
        c.execute("INSERT INTO orders(id,customer_id,user_id,subtotal,total,receiver,phone,address,pay,eta,status,created,delivered,hang) VALUES(?,990,2,250000,250000,'A','0','x','COD',?,'Giao thành công',?,?,'x')", (i, ng(-9), ng(-9) + 'T10:00:00', ng(-9)))
    c.commit()
    mot_ngay = lai()
    c.execute('UPDATE orders SET created=? WHERE id=991', (ng(-5) + 'T10:00:00',)); c.commit()
    hai_ngay = lai()
    ok('hai đơn cùng ngày: Khai thác và Dashboard đều chưa tính là mua lại, khác ngày thì cả hai tính', mot_ngay == truoc and hai_ngay == (truoc[0] + 1, truoc[1] + 1), (truoc, mot_ngay, hai_ngay))
    c.execute('DELETE FROM orders WHERE customer_id=990'); c.execute('DELETE FROM customers WHERE id=990'); c.commit()

    s, r = goi('sale', '/api/khai_thac/goi_hom_nay')
    ok('khai thác chỉ khách của mình', s == 200 and all(k['owner_id'] == 2 for k in r['ds']) and r['ds'])
    t = r['thong_ke']
    ok('thống kê đúng khách của sale', t['khach'] == r['tong'] and t['chua_giao'] == 0 and sum(m['khach'] for m in t['thang']) <= r['tong'], t)
    ok('thống kê: tiền theo size, màu, mã bằng nhau', len({sum(x['tien'] for x in t[k]) for k in ('size', 'mau_sac', 'ma')}) == 1 and t['ma'], t)
    L = next(x for x in t['size'] if x['ten'] == 'L')
    s, r = goi('sale', '/api/khai_thac/goi_hom_nay?size=L&ma=BD522&mau_sac=Xanh')
    ok('bấm size, màu, mã ra đúng số khách ghi trên dòng', s == 200 and 0 < r['tong'] <= L['khach'] and r['thong_ke']['khach'] == r['tong'], r.get('tong'))
    ok('ba điều kiện phải trên cùng một món', goi('sale', '/api/khai_thac/goi_hom_nay?size=S&ma=BD522')[1]['tong'] == 0)
    ok('size, khoảng ngày sai thì báo', [goi('sale', '/api/khai_thac/goi_hom_nay?' + d)[0] for d in ('size=ZZ', 'ky_mon=5', 'ky_mon=x')] == [400] * 3)
    cu_page = c.execute('SELECT id,page FROM customers').fetchall()
    c.execute("UPDATE customers SET page=CASE id%3 WHEN 0 THEN 'Page 2' WHEN 1 THEN 'Lụa thật' ELSE 'Zalo' END")
    c.execute("INSERT INTO fb_page(ten,so) VALUES('Lụa thật','Page 2')"); c.commit()
    s, r = goi('quanly', '/api/khai_thac/loc')
    ok('một Page ghi hai kiểu chỉ còn một dòng, kèm tên thật', s == 200 and sorted(r['page']) == ['Page 2', 'Zalo'] and r['ten_page'].get('Page 2') == 'Lụa thật', r)
    ps = goi('quanly', '/api/meta')[1]['page_so']
    ok('số Page trên màn là số dự án đang dùng, lõi không tự cấp số khác', ['', 'Lụa thật', 2] in ps and c.execute('SELECT COUNT(*) FROM page_so').fetchone()[0] == 0, ps)
    dem_p = {p: goi('quanly', '/api/khai_thac/goi_hom_nay?page=' + quote(p))[1]['tong'] for p in ('Page 2', 'Lụa thật', 'Zalo')}
    ok('lọc Page 2 ra khách của cả hai cách ghi', dem_p['Page 2'] == dem_p['Lụa thật'] and dem_p['Page 2'] + dem_p['Zalo'] == goi('quanly', '/api/khai_thac/goi_hom_nay')[1]['tong'], dem_p)
    c.executemany('UPDATE customers SET page=? WHERE id=?', [(p, i) for i, p in cu_page]); c.execute("DELETE FROM fb_page WHERE ten='Lụa thật'"); c.commit()
    s, r = goi('quanly', '/api/khai_thac/hang_moi?ma=BD600')
    ok('màu thích hiện thành chữ', s == 200 and all('[' not in k['mau_thich'] for k in r['ds']))
    s, r = goi('sale', '/api/khai_thac/len_viec', dict(ids=[3, 5], title='Báo hàng mới', due=ng(0)))
    ok('lên việc hàng loạt', r == {'so': 2, 'bo_qua': 0}, r)

    chia_khach(c, q)
    c.execute("INSERT INTO orders(customer_id,so_luong,hang,subtotal,total,receiver,phone,address,pay,eta,created) VALUES(1,1,'x',700000,700000,'a','b','c','COD',?,?)", (ng(0), ng(-1) + 'T08:00:00'))
    c.commit()
    c.close()


def chia_khach(c, q):
    """Chia khách cũ và chuỗi việc sau mua. Khách tạo riêng (id từ 100), xong thì xóa để không ảnh hưởng phép kiểm sau."""
    han = (dt.datetime.now() + dt.timedelta(days=1)).isoformat(timespec='seconds')
    c.execute("INSERT INTO users(id,name,username,role,active) VALUES(50,'Trần Thị Lan','lan','sale',1)")
    c.execute("INSERT INTO users(id,name,username,role,active) VALUES(51,'Đã khóa','khoa','sale',0)")
    c.execute("INSERT INTO sessions(token,user_id,het_han) VALUES('t-lan',50,?)", (han,))
    # (id, số đơn, mua cách đây, sale cũ, từ chối): mỗi khách một nhóm
    mau = [(100, 1, 8, 'LAN', 0), (101, 1, 30, '', 0), (102, 3, 50, '', 0), (103, 1, 120, '', 0), (104, 1, 300, '', 0), (105, 1, 2, '', 0), (106, 1, 10, '', 1), (107, 0, 0, '', 0)]
    mau += [(i, 1, 12, '', 0) for i in range(110, 120)]
    for i, n, cach, cu, dnc in mau:
        c.execute("""INSERT INTO customers(id,name,phone,trong_kho,status,created,updated,so_don_mua,tien_mua,mua_cuoi,hang,sale_cu,dnc) VALUES(?,?,?,1,'Đang CSKH',?,?,?,?,?,?,?,?)""",
                  (i, f'Chia thử {i}', f'0911000{i}', ng(-cach), ng(-cach), n, n * 500000, ng(-cach) if n else '', ['', 'Mới', 'Quen', 'Thân thiết'][n], cu, dnc))
        if n:
            c.execute("""INSERT INTO orders(id,customer_id,so_luong,hang,subtotal,total,receiver,phone,address,pay,eta,status,created,delivered,cu)
                VALUES(?,?,1,'x',500000,500000,'a','b','c','COD',?,'Giao thành công',?,?,1)""", (i + 1000, i, ng(-cach), ng(-cach) + 'T00:00:00', ng(-cach)))
    c.commit()
    b = dict(nhom=['vua_mua', 'keo', 'quen'], nguoi=[2, 50], moi_ngay=100, so_ngay=1, tu=ng(1), ve_sale_cu=True, ca_chu_nhat=True)
    xem = lambda **k: goi('quanly', '/api/chia_khach/xem', b | k)  # noqa: E731
    luu = lambda dau, **k: goi('quanly', '/api/chia_khach/luu', b | k | {'dau': dau})  # noqa: E731
    for ai in ('sale', 'marketing'):
        ok(f'{ai} không chia được khách', [goi(ai, '/api/chia_khach')[0], goi(ai, '/api/chia_khach/xem', b)[0], goi(ai, '/api/chia_khach/luu', b)[0], goi(ai, '/api/chia_khach/thu_hoi', {'dot': 1})[0]] == [403] * 4)
    s, r = goi('quanly', '/api/chia_khach')
    n = {k['khoa']: k['so'] for k in r['nhom']}
    ok('chia khách: đếm nhóm', s == 200 and (n['vua_mua'], n['quen'], n['nguoi'], n['lau'], n['chua_mua'], r['cho']) == (11, 1, 1, 1, 4, 1), (n, r['cho']))
    ok('chia khách: người đã khóa không nhận', {u['id'] for u in r['nguoi']} == {2, 50}, r['nguoi'])
    for ten, k in (('người lạ', dict(nguoi=[999])), ('người đã khóa', dict(nguoi=[51])), ('chưa chọn nhóm', dict(nhom=[])), ('nhóm lạ', dict(nhom=['x'])), ('số khách 0', dict(moi_ngay=0)),
                   ('ngày đã qua', dict(tu=ng(-1))), ('chữ thay danh sách', dict(nguoi='2')), ('danh sách lồng', dict(nhom=[['keo']])), ('31 ngày', dict(so_ngay=31))):
        ok('chia khách: chặn ' + ten, xem(**k)[0] == 400, xem(**k))
    s, r = xem()
    so = r['so']
    ok('chia khách: xem trước không ghi gì', s == 200 and so == r['co'] and q('SELECT COUNT(*) FROM customers WHERE id>=100 AND owner_id IS NOT NULL')[0] == 0 and q('SELECT COUNT(*) FROM chia_dot')[0] == 0, r)
    ok('chia khách: chia đều', abs(r['nguoi'][0]['so'] - r['nguoi'][1]['so']) <= 1, r['nguoi'])
    ok('chia khách: vừa mua gọi trước', r['dau_ds'][0]['nhom'] == 'Vừa mua lần đầu', r['dau_ds'][0])
    s, r2 = xem(moi_ngay=3, so_ngay=2)
    ok('chia khách: không quá số khách mỗi ngày', all(k['so'] <= 6 for k in r2['ngay']) and r2['so'] <= 12, r2['ngay'])
    ok('chia khách: lưu mà chưa xem thì chặn', luu('')[0] == 409)
    s, kq = luu(r['dau'])
    ok('chia khách: lưu được', s == 200 and kq['so'] == so, kq)
    ok('chia khách: bấm hai lần không chia thêm', luu(r['dau'])[0] in (400, 409) and q('SELECT COUNT(*) FROM chia_dot')[0] == 1)
    ok('chia khách: về đúng sale cũ', q('SELECT owner_id,trong_kho FROM customers WHERE id=100') == (50, 0))
    ok('chia khách: khách chưa chọn giữ nguyên', q('SELECT COUNT(*) FROM customers WHERE id IN(103,104,105,106,107) AND owner_id IS NULL AND trong_kho=1')[0] == 5)
    v = c.execute("SELECT milestone,due,owner_id,order_id FROM tasks WHERE customer_id=100 AND status='cho' ORDER BY due").fetchall()
    ok('chuỗi sau mua: mua 8 ngày thì hỏi mốc 7, rồi 15, 30, 45, 90', v == [(7, ng(1), 50, 1100)] + [(m, ng(m - 8), 50, 1100) for m in (15, 30, 45, 90)], v)
    v = c.execute("SELECT milestone,due FROM tasks WHERE customer_id=101 AND status='cho' ORDER BY due").fetchall()
    ok('chuỗi sau mua: mua 30 ngày thì hỏi mốc 30, rồi 45, 90', v == [(30, ng(1)), (45, ng(15)), (90, ng(60))], v)
    s, r = goi('lan', '/api/khai_thac/goi_hom_nay')
    ok('chia khách: sale thấy khách vừa nhận', s == 200 and 100 in [k['id'] for k in r['ds']] and all(k['owner_id'] == 50 for k in r['ds']))
    time.sleep(1.1)  # mốc thời gian tính tới giây
    ok('chia khách: sale gọi được khách vừa nhận', goi('lan', '/api/khach/ghi_nhan', dict(customer_id=100, result='Đã nói chuyện', channel='Gọi điện'))[0] == 200)
    d = goi('quanly', '/api/chia_khach')[1]['dot'][0]
    ok('chia khách: đợt đếm đúng người đã gọi', (d['so'], d['da_goi'], d['da_mua']) == (so, 1, 0), d)
    s, r = goi('quanly', '/api/chia_khach/thu_hoi', {'dot': kq['dot']})
    ok('thu hồi: giữ khách đã gọi', r == {'so': so - 1, 'giu': 1} and q('SELECT owner_id FROM customers WHERE id=100')[0] == 50, r)
    ok('thu hồi: khách về kho, hết việc chờ', q("SELECT COUNT(*) FROM customers WHERE id BETWEEN 101 AND 119 AND (owner_id IS NOT NULL OR trong_kho=0)")[0] == 0
       and q("SELECT COUNT(*) FROM tasks WHERE customer_id BETWEEN 101 AND 119 AND status='cho'")[0] == 0)
    ok('thu hồi lần hai không làm gì', goi('quanly', '/api/chia_khach/thu_hoi', {'dot': kq['dot']})[1]['so'] == 0)
    ok('thu hồi đợt lạ', goi('quanly', '/api/chia_khach/thu_hoi', {'dot': 999})[0] == 404)
    s, r = goi('quanly', '/api/khai_thac/lan_2')
    ok('kéo lần 2 gồm khách mua 8 đến 12 ngày', r['keo'] == [5, 75] and {110, 111} & {k['id'] for k in r['can_keo']}, r.get('keo'))
    for bang in ('tasks', 'activities', 'don_dong', 'chia_khach', 'nhat_ky'):
        if bang == 'don_dong':
            c.execute('DELETE FROM don_dong WHERE order_id>=1100')
        else:
            c.execute(f'DELETE FROM {bang} WHERE customer_id>=100')
    c.execute('DELETE FROM orders WHERE customer_id>=100'); c.execute('DELETE FROM customers WHERE id>=100'); c.execute('DELETE FROM chia_dot')
    c.execute("DELETE FROM sessions WHERE user_id>=50"); c.execute('UPDATE users SET active=0 WHERE id>=50')
    c.execute("UPDATE customers SET owner_id=NULL,trong_kho=1 WHERE id IN(2,4,6)"); c.commit()


def sheet_bia():
    """Sheet bịa đủ các tab như Sheet cũ của Msmile."""
    vn = lambda n: '/'.join(reversed(ng(n).split('-')))  # noqa: E731
    dt_ = lambda i: f'09880000{i:02d}'  # noqa: E731
    return {
        'Ghi chú riêng': [['không liên quan']],
        'Data Ads MSmile': [['Ngày', 'Tài khoản', 'Chiến dịch', 'Mã SP', 'Chi phí (đ)', 'Tin nhắn mới']]
        + [[vn(-n), 'TK1', f'{c}. BD522 mess', 'BD522', '1.200.000', '10'] for n in (12, 11, 10) for c in (1, 2)],
        'Ngân sách Ads': [['Khóa (chiến dịch|nhóm)', 'Tài khoản', 'Chiến dịch', 'Nhóm quảng cáo', 'Ngân sách đặt ở', 'Ngân sách/ngày (đ)', 'Trạng thái', 'Cập nhật'],
                          ['1. BD522 mess|', 'TK1', '1. BD522 mess', '', 'Chiến dịch (CBO)', '300.000', 'Đang chạy', '']],
        'Data Doanh số': [['Ngày', 'Họ Tên', 'SĐT', 'Địa chỉ', 'Màu', 'Mã sản phẩm', 'Doanh thu', 'Xác nhận', 'Page']]
        + [[vn(-n), f'Khách {n}', dt_(n), 'Số 1', 'BD522XAL', 'BD522', f'5{n}.000', 'Đã chốt', 'Page 1'] for n in (12, 11, 10)] + [['', '', '', '', '', '', '', '', '']],
        'Du_lieu_phan_loai': [['Mã vận đơn', 'Ngày tạo', 'Nội dung hàng hóa', 'Tiền thu hộ (COD)', 'COD thực thu', 'Trạng thái gốc']]
        + [[f'GG{n}', vn(-n), 'BD522XAL', f'5{n}.000', '500.000', 'Giao thành công'] for n in (12, 11)],
        'Khách hàng CRM': [['Mã KH', 'SĐT', 'Họ tên', 'Tỉnh/TP', 'Số đơn chốt', 'Tổng doanh thu', 'Doanh thu sau hoàn', 'Số bộ đã mua', 'Số đơn hoàn', 'Ngày mua gần nhất']]
        + [[f'KH{n}', dt_(n), f'Khách {n}', 'Hà Nội', '1', '500000', '500000', '1', '0', vn(-n)] for n in (12, 11)] + [['KH99', '12', 'Sai số', '', '0', '0', '0', '0', '0', '']],
        'Đơn hàng': [['Mã đơn', 'Mã KH', 'SĐT', 'Ngày', 'Kỳ', 'Trạng thái đơn', 'Doanh thu', 'Số bộ', 'Nội dung đặt gốc', 'Họ tên']]
        + [[f'DC{n}', f'KH{n}', dt_(n), vn(-n), 'T', 'Đã chốt', '500000', '1', 'BD522XAL', f'Khách {n}'] for n in (12, 11)],
        'Khách tiềm năng': [['Mã KH', 'SĐT', 'Họ tên'], ['TN1', dt_(50), 'Hỏi giá']],
        'Khách chỉ có ở tab VIP': [['Mã KH', 'SĐT', 'Họ tên']],
    }


def google(db, g):
    """Nạp từ Google Sheet qua máy chủ Google giả."""
    link = 'https://docs.google.com/spreadsheets/d/1' + 'a' * 43 + '/edit'
    p = lambda viec, ai='quanly', **b: goi(ai, '/api/nhap_sheet/' + viec, dict(loai='du_an', **b))  # noqa: E731
    muc = lambda ds: {m['ten']: (m['moi'], m['doi'], m['giu'], m['bo']) for m in ds}  # noqa: E731

    def sql(s, *a):
        c = sqlite3.connect(db, timeout=20)
        r = c.execute(s, a).fetchall()
        c.commit()
        c.close()
        return r
    tong = lambda: sql('SELECT (SELECT COUNT(*) FROM ads_ngay),(SELECT COUNT(*) FROM ds_dong),(SELECT COUNT(*) FROM van_don),(SELECT COUNT(*) FROM customers),(SELECT COUNT(*) FROM orders)')[0]  # noqa: E731
    truoc = tong()
    ok('sale, marketing không nạp được từ Sheet', p('xem', 'sale', link=link)[0] == 403 and p('nap', 'marketing', link=link, bat='')[0] == 403)
    s, r = p('xem', link=link)
    can = {'Quảng cáo': (6, 0, 0, 0), 'Doanh số': (3, 0, 0, 1), 'Vận đơn': (2, 0, 0, 0), 'Ngân sách': (1, 0, 0, 0), 'Khách hàng': (3, 0, 0, 1), 'Đơn cũ': (2, 0, 0, 0)}
    ok('xem trước tự nhận các tab, đếm đúng', s == 200 and muc(r['muc']) == can, r)
    ok('xem trước không ghi gì', tong() == truoc)
    s, r = p('nap', link=link, bat='gio')
    ok('nạp đúng như đã xem trước', s == 200 and muc(r['vua_nap']) == can and not r['loi'], r)
    sau = tong()
    ok('số dòng tăng đúng', [b - a for a, b in zip(truoc, sau)] == [6, 3, 2, 3, 2], (truoc, sau))
    ok('vận đơn nối với đơn và khách', sql("SELECT COUNT(*) FROM van_don WHERE ma_vd LIKE 'GG%' AND ds_id IS NOT NULL AND customer_id IS NOT NULL") == [(2,)])
    sql("UPDATE customers SET name='Sửa tay', area='Huế' WHERE phone='0988000012'")
    sql("UPDATE van_don SET cuu_tt='Đã gọi' WHERE ma_vd='GG12'")
    s, r = p('nap')
    ok('nạp hai lần không nhân đôi', s == 200 and tong() == sau and not any(m['moi'] or m['doi'] for m in r['vua_nap']), r)

    id_cu = dict(sql('SELECT ngay,MIN(id) FROM ds_dong GROUP BY ngay'))
    sql("DELETE FROM customers WHERE phone='0988000050'")
    g.bang['Data Doanh số'][1][6] = '550.000'
    g.bang['Data Doanh số'].insert(1, [*g.bang['Data Doanh số'][3][:1], 'Mới', '0988000077', '', 'BD600DEM', 'BD600', '400.000', 'Đã chốt', 'Page 1'])
    g.bang['Du_lieu_phan_loai'][1][5] = 'Ký nhận chuyển hoàn'
    g.bang['Khách hàng CRM'][1][2] = 'Tên trong Sheet'
    s, r = p('nap')
    m = muc(r['vua_nap'])
    ok('chỉ nạp phần mới và phần đổi', (m['Quảng cáo'], m['Doanh số'], m['Vận đơn']) == ((0, 0, 6, 0), (1, 1, 2, 1), (0, 1, 1, 0)), m)
    id_moi = dict(sql('SELECT ngay,MIN(id) FROM ds_dong GROUP BY ngay'))
    ok('ngày không đổi thì không ghi lại', id_cu[ng(-11)] == id_moi[ng(-11)] and id_cu[ng(-12)] != id_moi[ng(-12)])
    ok('không đè chỗ nhân viên đã sửa', sql("SELECT name,area FROM customers WHERE phone='0988000012'") == [('Sửa tay', 'Huế')]
       and sql("SELECT tt_goc,cuu_tt FROM van_don WHERE ma_vd='GG12'") == [('Ký nhận chuyển hoàn', 'Đã gọi')])
    ok('khách đã xóa không quay lại', sql("SELECT COUNT(*) FROM customers WHERE phone='0988000050'") == [(0,)], r)
    ok('lịch sử mỗi ngày một dòng cho mỗi bảng', sql("SELECT COUNT(*) FROM nap_ads WHERE tep='Google Sheet' AND bang='ds'") == [(1,)])

    vd = g.bang.pop('Du_lieu_phan_loai')
    s, r = p('nap')
    ok('mất tab thì báo, số cũ còn nguyên', 'Vận đơn' in r['loi'] and sql("SELECT COUNT(*) FROM van_don WHERE ma_vd LIKE 'GG%'") == [(2,)], r)

    # Kết nối kiểu cũ: tệp phẳng, đoạn mã đời đầu gửi khóa ads/ds/vd
    b, g.bang, g.khoa = g.bang, {'ads': g.bang['Data Ads MSmile'], 'ds': g.bang['Data Doanh số'], 'vd': vd}, 'khoa-cu-bi-mat'
    with open(os.path.join(os.path.dirname(db), 'ket-noi-sheet.json'), 'w', encoding='utf-8') as f:
        json.dump({'link': 'https://script.google.com/macros/s/' + 'c' * 40 + '/exec', 'khoa': g.khoa, 'bat': True, 'the': {'ads': 'x'}, 'kiem_luc': dt.datetime.now().isoformat(timespec='seconds')}, f)
    s, r = goi('quanly', '/api/nhap_sheet?loai=du_an')
    ok('giữ kết nối đã làm trước đây', (r['da_noi'], r['kieu'], r['bat']) == (True, 'rieng', 'gio') and g.khoa not in json.dumps(r), r)
    s, r = p('nap')
    ok('đoạn mã đời đầu vẫn chạy', s == 200 and not r['loi'] and {'Quảng cáo', 'Doanh số', 'Vận đơn'} == set(muc(r['vua_nap'])), r)
    s, r = p('ma')
    ok('mã mới không mang khóa đang dùng', s == 200 and g.khoa not in r['ma'] and 'Data Ads MSmile' in r['ma'])


def trung_tam(db):
    r = chay_ma(db, f"""import json
from crm import core, du_an
print(json.dumps(du_an.luat().so_ngay(core.db(), '{ng(-3)}', '{ng(0)}')))""")
    k = json.loads(r.stdout.strip().split('\n')[-1])
    so_ = [(k['ngay'][ng(i)]['don_moi'], k['ngay'][ng(i)]['doanh_so']) for i in (-3, -2, -1, 0)]
    ok('Trung tâm: không cộng trùng hai nguồn', so_[:3] == [(0, 0), (2, 950000), (1, 300000)], so_)
    ok('Trung tâm: nói rõ nguồn', 'bảng Doanh số cũ' in k['ghi_chu']['doanh_so'] and 'CRM' in k['tu_nguon'])


def chinh():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tam:
        db = chuyen(tam)
        os.environ.update(CRM_DU_AN=DA, CRM_DB=db)
        sys.path.insert(0, LOI)
        from kiem.google_sheet import Google
        g = Google(sheet_bia())
        with open(os.path.join(tam, 'log'), 'w+', encoding='utf-8') as log:
            p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(LOI, 'server.py')], stdout=log, stderr=log,
                                 env={**os.environ, 'CRM_DU_AN': DA, 'CRM_DB': db, 'CRM_PORT': str(CONG), 'CRM_HOST': '127.0.0.1', 'HP_THU_SHEET': g.url})
            try:
                for _ in range(60):
                    try:
                        goi('', '/api/me')
                        break
                    except OSError:
                        if p.poll() is not None:
                            break
                        time.sleep(0.3)
                if p.poll() is not None:
                    log.seek(0)
                    ok('mở được máy chủ', False, log.read()[-1500:])
                    return 1
                nghiep_vu(db)
                google(db, g)
                log.seek(0)
                t = log.read()
                ok('máy chủ không lỗi, khóa không vào nhật ký', 'Traceback' not in t and 'khoa-cu-bi-mat' not in t, t[-1500:])
            finally:
                p.kill()
                p.wait()
        trung_tam(db)
    print(f'Đúng {so[0]}, sai {so[1]}')
    return so[1]


if __name__ == '__main__':
    sys.exit(bool(chinh()))
