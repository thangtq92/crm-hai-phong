"""Đổi hàng thu thấp hơn tiền chênh phải có lý do và người duyệt; Giám đốc xem được mẫu quảng cáo mà không sửa được gì.
Dữ liệu tự sinh, thư mục tạm. Chạy: python -X utf8 -B du_an/msmile/kiem/kiem_doi_thieu.py"""
import os
import sqlite3
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kiem_msmile as M  # noqa: E402
from kiem_msmile import goi, ng, ok, so  # noqa: E402

QC = '/api/ads/pos_fb'


def quang_cao():
    """Chỉ hai đường đọc mẫu được miễn quyền Thêm và sửa dữ liệu; quyền xem quảng cáo vẫn phải có."""
    mau, cay = (QC + '/mau', dict(ids=['100000001'])), (QC + '/cay', dict(ten='Chiến dịch thử', tk=''))
    for ten, (d, b) in (('ảnh mẫu', mau), ('chiến dịch và mẫu', cay)):
        st, r = goi('giam_doc', d, b)
        ok(f'Giám đốc xem được {ten}', st == 200, (st, r))
        ok(f'người không có quyền xem quảng cáo bị chặn ở {ten}', goi('sale', d, b)[0] == 403)
        ok(f'chưa đăng nhập bị chặn ở {ten}', goi('la', d, b)[0] == 401)
        ok(f'marketing vẫn xem được {ten}', goi('marketing', d, b)[0] == 200)
    for d, b in ((QC + '/dong_bo', dict(phan='fb')), (QC + '/khoa', dict(khoa='x')), (QC + '/tk', dict(tk=[])), ('/api/ads/phan_tich/sao', dict(loai='camp', ten='x', bat=True)), ('/api/don/doi', {})):
        st, r = goi('giam_doc', d, b)
        ok('Giám đốc không sửa được: ' + d, st == 403, (st, r))


def doi_hang(db):
    c = sqlite3.connect(db, timeout=20)
    q = lambda s, *a: c.execute(s, a).fetchone()  # noqa: E731
    d1, d3, d5 = (q('SELECT id FROM don_dong WHERE order_id=?', i)[0] for i in (1, 3, 5))
    gia = {d['id']: d['gia'] for d in goi('sale', '/api/don/doi?goc_id=1')[1]['dong']}[d1]
    c.execute("UPDATE san_pham SET gia=? WHERE ma='BD600'", (gia + 120000,)); c.commit()
    mon = dict(ma='BD600', mau_sac='Đen', size='M', so_luong=1)
    gui = lambda ma, thu, goc=1, dong=d1, moi=mon, **k: dict(goc_id=goc, tra=[dict(dong_id=dong, so_luong=1)], dong=[moi], thu_them=thu, ship=0, eta=ng(2), ly_do='Không vừa size', ma_gui=ma, **k)  # noqa: E731
    tra = lambda i=d1: q('SELECT tra FROM don_dong WHERE id=?', i)[0]  # noqa: E731
    tt = lambda i, st, ai='sale', **k: goi(ai, '/api/don/trang_thai', dict(id=i, status=st, **k))  # noqa: E731
    cho = lambda ai='quanly': [g for g in goi(ai, '/api/giam')[1]['ds'] if g.get('don_id')]  # noqa: E731
    xem = lambda i, ai='sale': goi(ai, f'/api/don/xem?id={i}')[1]  # noqa: E731
    so_don = lambda: q("SELECT COUNT(*) FROM orders WHERE loai='Đổi'")[0]  # noqa: E731

    st, r = goi('sale', '/api/don/doi', gui('t1', 50000))
    ok('chênh 120.000đ thu 50.000đ mà không ghi lý do: không tạo đơn, không trừ món', st == 400 and 'lý do thu thiếu' in r['loi'] and so_don() == 0 and tra() == 0, (st, r))
    st, r = goi('sale', '/api/don/doi', gui('t1', 50000, ly_do_thu='Khách quen'))
    oid = r.get('id')
    ok('có lý do thì tạo đơn và đứng chờ duyệt', st == 200 and r.get('cho_duyet') is True and tra() == 1, r)
    ok('gửi lại cùng mã: vẫn một đơn, một phiếu', goi('sale', '/api/don/doi', gui('t1', 50000, ly_do_thu='Khách quen')) == (200, r) and so_don() == 1 and len(cho()) == 1, cho())
    p = (cho() or [{}])[0]
    ok('người duyệt thấy phiếu của đơn đổi, đúng số thu thiếu, có lý do', (p.get('don_id'), p.get('discount')) == (oid, 70000) and 'Khách quen' in p.get('ly_do', ''), p)
    for b in ('Đang giao', 'Giao thành công'):
        st, r = tt(oid, b, 'quanly', ngay=ng(0))
        ok(f'chờ duyệt thì chưa sang {b} được, có nói ai duyệt', st == 400 and 'chờ duyệt' in r['loi'] and 'Thử quanly' in r['loi'] and q('SELECT status FROM orders WHERE id=?', oid)[0] == 'Chờ giao', (st, r))
    st, r = goi('quanly', '/api/don/loat', dict(viec='giao', ids=[oid], ngay=ng(0)))
    ok('làm hàng loạt cũng không lách được', q('SELECT status FROM orders WHERE id=?', oid)[0] == 'Chờ giao', (st, r))
    ok('màn đơn biết đơn đang giữ vì sao', 'chờ duyệt' in ((xem(oid).get('giu') or {}).get('chu') or '') and xem(oid)['giu']['thieu'] == 70000, xem(oid).get('giu'))
    ds = goi('sale', '/api/don')[1]['ds']
    ok('bảng đơn: chỉ đơn đang giữ có dấu chờ duyệt', [d['id'] for d in ds if d.get('giu')] == [oid])
    ok('sale không tự duyệt được', goi('sale', '/api/giam/duyet', dict(id=p.get('id'), ok=True))[0] == 403)
    st, r = goi('sale', '/api/giam/xin', dict(customer_id=1, discount=20000, ly_do='mua nhiều'))
    ok('xin giảm giá đơn khác không đụng phiếu đổi hàng', st == 200 and len(cho()) == 1 and goi('sale', '/api/giam?customer_id=1')[1]['phieu']['discount'] == 20000)
    ok('duyệt thì đơn đi tiếp, ghi người duyệt', goi('quanly', '/api/giam/duyet', dict(id=p.get('id'), ok=True))[0] == 200 and not cho() and q('SELECT duyet_boi FROM orders WHERE id=?', oid)[0] == 1 and not xem(oid).get('giu'))
    ok('phiếu đổi hàng đã duyệt không dùng để giảm giá đơn khác', q('SELECT status FROM xin_giam WHERE don_id=?', oid)[0] == 'da_dung')
    ok('giao được sau khi duyệt', tt(oid, 'Đang giao')[0] == 200 and tt(oid, 'Giao thành công', ngay=ng(0))[0] == 200)
    ok('duyệt lần hai thì báo đã xử lý', goi('quanly', '/api/giam/duyet', dict(id=p.get('id'), ok=True))[0] == 409)

    # không được duyệt, hủy, mở lại
    _, r = goi('sale', '/api/don/doi', gui('t2', 0, 3, d3, ly_do_thu='Hàng lỗi'))
    o2, p2 = r['id'], cho()[0]['id']
    goi('quanly', '/api/giam/duyet', dict(id=p2, ok=False))
    st, r = tt(o2, 'Đang giao', 'quanly')
    ok('không được duyệt: đơn vẫn đứng, câu báo chỉ cách làm tiếp', st == 400 and 'Hủy đơn đổi này' in r['loi'], r)
    ok('hủy được đơn bị từ chối, trả lại món', tt(o2, 'Hủy đơn', reason='Tạo lại')[0] == 200 and tra(d3) == 0)
    _, r = goi('sale', '/api/don/doi', gui('t3', 0, 3, d3, ly_do_thu='Hàng lỗi'))
    o3 = r['id']
    ok('hủy đơn đang chờ thì phiếu hết chờ', tt(o3, 'Hủy đơn', reason='Khách đổi ý')[0] == 200 and not cho())
    ok('mở lại đơn thì phiếu chờ duyệt lại, đơn vẫn bị giữ', goi('quanly', '/api/don/lui', dict(id=o3, ly_do='Bấm nhầm'))[0] == 200 and [g['don_id'] for g in cho()] == [o3] and tt(o3, 'Đang giao')[0] == 400, cho())
    c.execute("UPDATE xin_giam SET status='huy' WHERE don_id=?", (o3,)); c.execute('UPDATE customers SET dnc=0'); c.commit()
    ok('phiếu hết hiệu lực không mở cửa cho đơn', tt(o3, 'Đang giao')[0] == 400)

    # thu đủ, thu hơn, chưa so được, quản lý
    for ma, thu in (('t4', 120000), ('t5', 150000)):
        st, r = goi('sale', '/api/don/doi', gui(ma, thu, 5, d5))
        ok(f'thu {thu}đ: tạo như cũ, không cần lý do, không chờ duyệt', st == 200 and r == {'id': r.get('id')} and tt(r['id'], 'Hủy đơn', reason='Thử xong')[0] == 200, r)
    st, r = goi('sale', '/api/don/doi', gui('t6', 0, 5, d5, dict(ma='BD522', mau_sac='Đen', size='L', so_luong=1)))
    ok('đổi màu cùng mã: không chênh, không chờ duyệt', st == 200 and not r.get('cho_duyet') and tt(r['id'], 'Hủy đơn', reason='Thử xong')[0] == 200, r)
    c.execute('UPDATE don_dong SET gia=0 WHERE id=?', (d5,)); c.commit()
    st, r = goi('sale', '/api/don/doi', gui('t7', 0, 5, d5))
    ok('món trả không có giá thì chưa so được: như cũ, nhật ký nói rõ', st == 200 and not r.get('cho_duyet') and 'Chưa so được giá' in q("SELECT chi_tiet FROM nhat_ky WHERE viec='Đổi hàng' ORDER BY id DESC LIMIT 1")[0], r)
    tt(r['id'], 'Hủy đơn', reason='Thử xong')
    c.execute('UPDATE don_dong SET gia=450000 WHERE id=?', (d5,)); c.commit()
    ok('người có quyền giảm giá cũng phải ghi lý do', goi('quanly', '/api/don/doi', gui('t8', 50000, 5, d5))[0] == 400)
    st, r = goi('quanly', '/api/don/doi', gui('t8', 50000, 5, d5, ly_do_thu='Bù khách'))
    ok('người có quyền giảm giá tạo thì đi thẳng, ghi tên người duyệt', st == 200 and not r.get('cho_duyet') and q('SELECT duyet_boi FROM orders WHERE id=?', r['id'])[0] == 1 and tt(r['id'], 'Đang giao')[0] == 200, r)
    c.close()


def chinh():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tam:
        db = M.chuyen(tam)
        sys.path.insert(0, M.LOI)
        from kiem_tra import cong_trong
        M.CONG = cong_trong()
        c = sqlite3.connect(db)
        c.execute("INSERT INTO users(id,name,username,role,active) VALUES(4,'Thử giám đốc','giamdoc','giam_doc',1)")
        c.execute("INSERT INTO sessions(token,user_id,het_han) VALUES('t-giam_doc',4,?)", (ng(1) + 'T00:00:00',))
        c.commit()
        c.close()
        with open(os.path.join(tam, 'log'), 'w+', encoding='utf-8') as log:
            p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(M.LOI, 'server.py')], stdout=log, stderr=log,
                                 env={**os.environ, 'CRM_DU_AN': M.DA, 'CRM_DB': db, 'CRM_PORT': str(M.CONG), 'CRM_HOST': '127.0.0.1'})
            try:
                for _ in range(100):
                    try:
                        goi('', '/api/me')
                        break
                    except OSError:
                        if p.poll() is not None:
                            break
                        time.sleep(.3)
                quang_cao()
                doi_hang(db)
                log.seek(0)
                t = log.read()
                ok('máy chủ không lỗi', 'Traceback' not in t, t[-1500:])
            finally:
                p.kill()
                p.wait()
    print(f'Đúng {so[0]}, sai {so[1]}')
    return so[1]


if __name__ == '__main__':
    sys.exit(bool(chinh()))
