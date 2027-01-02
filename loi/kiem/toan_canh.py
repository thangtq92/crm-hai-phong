"""Số cho Tổng quan 360 (/noi-bo/toan-canh): khớp so_ngay, chia theo người cộng lại bằng tổng, chưa có nguồn thì None."""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MA = """import sys, json; sys.path.insert(0, sys.argv[1])
from crm import core, du_an, noi_bo
du_an.nap_api()
import crm.api_don
def goi(duong, q, m='GET'):
    try:
        with core.doc() as db: return noi_bo.DUONG[m, duong](db, {}, q)
    except core.Loi as e: return {'loi': e.msg}
print(json.dumps([goi(*x) for x in json.loads(sys.argv[2])]))"""


def goi(t, *ds):
    p = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', MA, ROOT, json.dumps(ds)], capture_output=True, text=True, encoding='utf-8', env={**os.environ, 'CRM_DU_AN': t.du_an, 'CRM_DB': t.db_path, 'PYTHONUTF8': '1'})
    if p.returncode:
        raise RuntimeError(p.stderr[-1500:])
    return json.loads(p.stdout)


def kiem(t):
    ok, s1, s2 = t.ok, t.s1, t.s2
    ng = lambda n: t.sql("SELECT date('now','localtime',?)", f'{n:+d} day')[0][0]  # noqa: E731
    DUONG = '/noi-bo/toan-canh'
    ky = dict(tu=ng(-6), den=ng(0), ttu=ng(-13), tden=ng(-7))
    trong = goi(t, [DUONG, ky])[0]
    ok('chưa có gì: không lỗi, không chia cho 0', trong['nay']['tien'] == trong['nay']['don_dem'] == 0 and trong['khach'] == dict(tong=0, da_mua=0, mua_lai=0, ngu=0, chua_giao=0), trong)
    ok('chưa có nguồn thì None, không phải 0', [trong['nay'][k] for k in ('ads', 'hoa_hong', 'phi_vc')] == [None] * 3 and trong['pos'] is None and trong['ads_nguon'] == '', trong)
    ok('đủ hai sale đang làm dù chưa có số', [n['id'] for n in trong['nguoi']] == [t.id1, t.id2] or {n['id'] for n in trong['nguoi']} == {t.id1, t.id2}, trong['nguoi'])
    ok('không vào được bằng đường thường', t.ql.goi('GET', DUONG)[0] in (403, 404))

    # ---------- Dựng đơn ----------
    a, b, c, d, e = (t.khach(s1) for _ in range(5))
    f = t.khach(s2)

    def don(k, ai=t.id1):
        t.sql("INSERT INTO orders(customer_id,user_id,subtotal,total,receiver,phone,address,pay,eta,created) VALUES(?,?,0,0,'x','0','x','COD',?,?)", k, ai, ng(3), ng(0))
        return t.sql('SELECT MAX(id) FROM orders')[0][0]
    dat = lambda i, **k: t.sql(f"UPDATE orders SET {','.join(x + '=?' for x in k)} WHERE id=?", *k.values(), i)  # noqa: E731
    xong = lambda i, n, st='Giao thành công': dat(i, status=st, closed_at=ng(n) + 'T10:00:00', delivered=ng(n) if st == 'Giao thành công' else '')  # noqa: E731
    a0, a1 = don(a), don(a)          # a: mua kỳ trước, mua lại kỳ này
    dat(a0, created=ng(-9) + 'T08:00:00', total=500000)
    dat(a1, created=ng(-2) + 'T08:00:00', total=700000)
    xong(a0, -8), xong(a1, 0)
    dat(a1, paid_at=ng(0) + 'T11:00:00')
    b0, b1 = don(b), don(b)          # b: đơn cũ nạp từ tệp từ lâu, mua lại kỳ này. Đơn cũ vào sau mà ngày trước vẫn là đơn đầu
    dat(b1, created=ng(-200) + 'T08:00:00', total=900000, cu=1)
    xong(b1, -199)
    dat(b0, created=ng(-1) + 'T08:00:00', total=300000)
    c0, c1 = don(c), don(c)          # c: một đơn hủy, một đơn hoàn: không phải lần mua
    dat(c0, created=ng(-3) + 'T08:00:00', total=110000)
    dat(c1, created=ng(-3) + 'T09:00:00', total=120000)
    xong(c0, -2, 'Hủy đơn'), xong(c1, -1, 'Hoàn hàng')
    d0 = don(d)                      # d: khách cũ ngủ quên
    dat(d0, created=ng(-150) + 'T08:00:00', total=400000, cu=1)
    xong(d0, -149)
    e0 = don(e)                      # e: đơn đổi hàng, đang giao
    dat(e0, created=ng(-1) + 'T07:00:00', total=50000, loai='Đổi', status='Đang giao')
    f0 = don(f, None)                # f: không rõ người bán
    dat(f0, created=ng(0) + 'T00:00:01', total=250000)
    t.sql('UPDATE orders SET discount=0'), dat(a1, discount=20000)
    co_cot = 'mua_dau' in [r[1] for r in t.sql('PRAGMA table_info(customers)')]
    if co_cot:
        t.sql("UPDATE customers SET mua_dau='', mua_cuoi='', so_don_mua=0")

    # ---------- Việc ----------
    t.sql('DELETE FROM tasks')
    for han, tt, ai, x in ((0, 'cho', t.id1, None), (-1, 'cho', t.id1, None), (-5, 'cho', t.id1, None), (3, 'cho', t.id1, None), (0, 'tam_dung', t.id1, None),
                           (-1, 'xong', t.id1, ng(-1) + 'T09:00:00'), (-9, 'xong', t.id1, ng(-9) + 'T09:00:00'), (0, 'huy', t.id2, None), (0, 'cho', None, None), (-2, 'cho', None, None)):
        t.sql("INSERT INTO tasks(customer_id,owner_id,kind,title,due,status,done_at,created) VALUES(?,?,'goi','x',?,?,?,?)", a, ai, ng(han), tt, x, ng(-9))
    t.sql('DELETE FROM activities')
    for n in (0, -6, -7):
        t.sql("INSERT INTO activities(customer_id,user_id,type,created) VALUES(?,?,'lien_he',?)", a, t.id1, ng(n) + 'T08:00:00')
    t.sql('UPDATE customers SET owner_id=NULL WHERE id=?', d)
    t.sql("INSERT INTO incidents(customer_id,product,occurred,severity,description,created) VALUES(?,'x',?,'nhẹ','x',?)", a, ng(0), ng(0))

    kq, so, so_cu, tu_tinh = goi(t, [DUONG, ky], ['/noi-bo/so-ngay', dict(tu=ky['tu'], den=ky['den'])], ['/noi-bo/so-ngay', dict(tu=ky['ttu'], den=ky['tden'])], [DUONG, dict(tu=ky['tu'], den=ky['den'])])
    nay, cu = kq['nay'], kq['truoc']
    tong = lambda s, k: sum(n[k] for n in s['ngay'].values())  # noqa: E731
    for ten, x, s in (('kỳ này', nay, so), ('kỳ trước', cu, so_cu)):
        ok(f'{ten} khớp so_ngay', [x[k] for k in ('don', 'tien', 'da_giao', 'da_thu', 'tien_hoan')] == [tong(s, k) for k in ('don_moi', 'doanh_so', 'tien_giao', 'tien_thu')] + [tong(s, 'tien_hoan') - x['tien_huy']]
           and x['hoan'] + x['huy'] == tong(s, 'don_hoan'), x)
    ok('đúng số tự tính tay', (nay['tien'], nay['don'], nay['da_thu'], cu['tien'], cu['don']) == (1300000, 3, 700000, 500000, 1), (nay, cu))
    ok('hủy và hoàn tách riêng', [nay[k] for k in ('huy', 'tien_huy', 'hoan', 'tien_hoan')] == [1, 110000, 1, 120000], nay)
    ok('tiền giảm', nay['giam'] == 20000 and cu['giam'] == 0, nay)
    ok('không gửi kỳ trước thì tự lấy khoảng liền trước', tu_tinh == kq)

    p = {n['id']: n for n in kq['nguoi']}
    ok('người cộng chưa gán bằng tổng', all(sum(n[k] for n in kq['nguoi']) + kq['chua_gan'][k] == nay[k] for k in ('tien', 'don')) and kq['chua_gan']['tien'] == 250000, (kq['nguoi'], kq['chua_gan']))
    m = p[t.id1]
    ok('số của một người', [m[k] for k in ('tien', 'don', 'tien_truoc', 'lai', 'khach', 'lien_he')] == [1050000, 2, 500000, 2, 4, 2], m)
    ok('việc đúng cột', [m[k] for k in ('viec_nay', 'qua_han', 'sap', 'xong')] == [1, 2, 1, 1] and [p[t.id2][k] for k in ('viec_nay', 'qua_han', 'sap', 'xong')] == [0] * 4 and kq['chua_gan']['viec'] == 2, kq)

    ok('khách cũ mua lại: tính cả đơn cũ, không tính hủy, hoàn, đổi', [nay[k] for k in ('don_dem', 'don_cu', 'tien_cu', 'khach_mua')] == [3, 2, 1000000, 3] and cu['don_cu'] == 0 and cu['don_dem'] == 1, (nay, cu))
    ok('khách: tổng, đã mua, mua lại, ngủ quên, chưa giao', kq['khach'] == dict(tong=6, da_mua=3, mua_lai=1, ngu=2, chua_giao=1), kq['khach'])
    ton = kq['ton']
    ok('tồn lúc này', ton['cho_giao'] == dict(so=2, tien=550000) and ton['dang_giao'] == dict(so=1, tien=50000) and ton['su_co'] == 1 and ton['chua_thu'] == dict(so=1, tien=500000), ton)
    # ---------- Văn phòng: từng việc trong ngày cộng lại bằng doanh số ngày đó ----------
    VP = '/noi-bo/van-phong'
    ngay = [goi(t, *([VP, dict(ngay=ng(-i))] for i in range(14)))][0]
    ban = lambda x: [sum(len(x[k]) for k in ('don',)) + sum(r[1] for r in x['khong_gio']), sum(r[2] for k in ('don', 'doi', 'khong_gio') for r in x[k])]  # noqa: E731
    ok('văn phòng: đơn, tiền từng ngày bằng so_ngay', all(ban(x) == [(so if i < 7 else so_cu)['ngay'][ng(-i)][k] for k in ('don_moi', 'doanh_so')] for i, x in enumerate(ngay)), [ban(x) for x in ngay])
    ok('văn phòng: đủ giờ, người, liên hệ, việc xong, đơn giao', ngay[2]['don'] == [['08:00:00', t.id1, 700000]] and ngay[1]['doi'] == [['07:00:00', t.id1, 50000]] and ngay[0]['lien_he'] == [['08:00:00', t.id1, 0]]
       and ngay[1]['viec'] == [['09:00:00', t.id1, 0]] and ngay[0]['giao'] == [['10:00:00', t.id1, 700000]] and [0, None] == [len(ngay[3]['don']), ngay[0]['don'][0][1]], ngay[:4])
    t.sql("INSERT INTO tasks(customer_id,owner_id,kind,title,due,gio,status,created) SELECT customer_id,?,'su_co','x',?,'','cho',created FROM tasks LIMIT 1", t.id2, ng(0))
    t.sql("INSERT INTO tasks(customer_id,owner_id,kind,title,due,gio,status,created) SELECT customer_id,?,'goi','x',?,'00:00','cho',created FROM tasks LIMIT 1", t.id2, ng(0))
    t.sql("INSERT INTO tasks(customer_id,owner_id,kind,title,due,gio,status,created) SELECT customer_id,?,'goi','x',?,'','cho',created FROM tasks LIMIT 1", t.id2, ng(-1))
    x = goi(t, [VP, dict(ngay=ng(0))])[0]
    tn, bc = dict(x['tung_nguoi']), {n['id']: n for n in t.ql.goi('GET', f'/api/bao_cao/nhan_su?tu={ng(-6)}&den={ng(0)}')[1]['ds']}
    ok('văn phòng: việc đang giữ xếp sự cố, đến giờ hẹn, quá hạn', [v[:2] for v in tn[t.id2]['viec']][:3] == [[0, 'su_co'], [1, 'goi'], [2, 'goi']], tn[t.id2])
    ok('văn phòng: 7 ngày từng người bằng báo cáo Nhân sự', bool(bc) and all(tn[i]['bay'][k] == n[k] for i, n in bc.items() if i in tn for k in ('viec_han', 'dung_hen', 'lien_he', 'ngay_lam', 'nhan', 'chot')), (tn, bc))
    ok('văn phòng: doanh số 7 ngày từng người bằng Tổng quan', all(tn.get(n['id'], {'bay': {'tien': 0}})['bay']['tien'] == n['tien'] for n in goi(t, ['/noi-bo/toan-canh', dict(tu=ng(-6), den=ng(0), ttu=ng(-13), tden=ng(-7))])[0]['nguoi'] if n['id']), tn)
    ok('văn phòng: ngày cũ không kèm việc lúc này', 'tung_nguoi' not in ngay[1])
    t.sql("DELETE FROM tasks WHERE title='x' AND owner_id=?", t.id2)
    ok('văn phòng: ngày sai bị từ chối, không lộ khách, không vào được bằng đường thường', 'loi' in goi(t, [VP, dict(ngay='2026-02-30')])[0] and '09000' not in json.dumps(ngay) and t.ql.goi('GET', VP + '?ngay=' + ng(0))[0] in (403, 404))

    ok('không lộ khách', '09000' not in json.dumps(kq) and 'Khách' not in json.dumps(kq, ensure_ascii=False))

    if co_cot:  # dự án giữ số gộp của khách cũ không có trong bảng đơn
        t.sql("UPDATE customers SET mua_dau=?, mua_cuoi=?, so_don_mua=3 WHERE id=?", ng(-300), ng(-120), f)
        x = goi(t, [DUONG, ky])[0]
        ok('khách cũ chỉ có trong hồ sơ vẫn là khách cũ', x['nay']['don_cu'] == 3 and x['khach']['da_mua'] == 4 and x['khach']['mua_lai'] == 2 and x['khach']['ngu'] == 3, (x['nay'], x['khach']))

    # ---------- Người đã khóa, người đã xóa ----------
    t.sql('UPDATE users SET active=0 WHERE id IN(?,?)', t.id1, t.id2)
    x = goi(t, [DUONG, ky])[0]
    ok('người đã khóa chỉ hiện khi còn tiền, việc', t.id1 in [n['id'] for n in x['nguoi']] and t.id2 not in [n['id'] for n in x['nguoi']], x['nguoi'])
    dat(a1, user_id=99999)
    x = goi(t, [DUONG, ky])[0]
    ok('người bán không còn trong danh sách thì vào chưa gán, tổng vẫn khớp', sum(n['tien'] for n in x['nguoi']) + x['chua_gan']['tien'] == x['nay']['tien'] and x['chua_gan']['tien'] == 950000, x['chua_gan'])

    # ---------- POS Cake, phí vận chuyển ----------
    if 'pancake' in t.kb.get('ket_noi', {}):
        t.sql("INSERT INTO don_pos(order_id,shop,ma,tt_goc,phi_vc) VALUES(?,'1','x',3,25000)", a1)
        t.sql("INSERT OR REPLACE INTO settings(key,value) VALUES('nguon_pancake',?)", json.dumps(dict(bat=True, dung='Khóa hỏng')))
        for luc, loi in (('T08:00:00', ''), ('T09:00:00', 'Mất mạng')):
            t.sql("INSERT INTO nguon_chay(nguon,bat_dau,xong,loi) VALUES('pancake',?,?,?)", ng(0) + luc, ng(0) + luc, loi)
        x = goi(t, [DUONG, ky])[0]
        ok('phí vận chuyển, kỳ không có thì None', (x['nay']['phi_vc'], x['truoc']['phi_vc']) == (25000, None), x['nay'])
        ok('đơn lấy từ POS Cake thì chưa biết tiền đã thu', x['nay']['da_thu'] is None and x['nay']['da_giao'] is not None, x['nay'])
        ok('POS: lượt chạy trọn gần nhất và lỗi đang có', x['pos'] == dict(luc=ng(0) + 'T08:00:00', loi='Khóa hỏng'), x['pos'])

    # ---------- Quảng cáo nhập tay ----------
    if t.kb['ma'] != 'msmile':
        t.sql("INSERT INTO mkt_camp(id,ma,ten,nen,created,updated) VALUES(1,'C1','Camp thử','Facebook','','')")
        t.sql("INSERT INTO mkt_chi(camp_id,ngay,chi,luc) VALUES(1,?,150000,?)", ng(-1), ng(0) + 'T07:30:00')
        x = goi(t, [DUONG, ky])[0]
        ok('có chi phí nhập tay thì có quảng cáo, kỳ trước không có thì None, không bịa hoa hồng', x['nay']['ads'] and x['nay']['ads']['chi'] == 150000 and x['truoc']['ads'] is None and x['nay']['hoa_hong'] is None and '07:30' in x['ads_nguon'], x['nay'])

        qc = lambda: goi(t, ['/noi-bo/quang-cao', {}])[0]
        t.sql("INSERT INTO mkt_camp(id,ma,ten,nen,created,updated) VALUES(2,'C2','Camp hai','Facebook','','')")
        for n in range(-7, 0):
            t.sql("INSERT OR IGNORE INTO mkt_chi(camp_id,ngay,chi,luc) VALUES(1,?,150000,'')", ng(n))
            if n < -2:
                t.sql("INSERT INTO mkt_chi(camp_id,ngay,chi,luc) VALUES(2,?,90000,'')", ng(n))
        x = [qc()]
        t.sql("UPDATE mkt_camp SET trang_thai='Tạm dừng' WHERE id=2")
        x.append(qc())
        ok('Phòng Quảng cáo: camp chưa nhập chi hai ngày cuối thì kỳ dừng ở ngày đủ; camp đã tạm dừng thì không chờ', [(i['den'], i['du'], i['cu']) for i in x] == [(ng(-3), 5, False), (ng(-1), 7, False)], [(i['den'], i['du'], i['cu']) for i in x])

    sai = goi(t, [DUONG, dict(tu=ng(0), den=ng(-1))], [DUONG, dict(tu=ng(-400), den=ng(0))], [DUONG, dict(tu='x', den=ng(0))], [DUONG, dict(ky, ttu=ng(-900))], [DUONG, dict(tu='2020-01-01', den='2020-01-02')])
    ok('khoảng ngày sai hoặc quá dài thì từ chối, khoảng trống không lỗi', all('loi' in x for x in sai[:4]) and sai[4]['nay']['tien'] == 0, sai[:4])
