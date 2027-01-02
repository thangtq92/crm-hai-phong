"""Nhóm khách ở Việc hôm nay của Msmile: ranh giới từng nhóm, số trên ô bằng danh sách, phạm vi của sale. Dữ liệu dựng, kho tạm, cổng trống bất kỳ.
Chạy: python -X utf8 -B du_an/msmile/kiem/kiem_nhom_khach.py"""
import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kiem_msmile as km  # noqa: E402
from kiem_msmile import DA, LOI, chay_ma, goi, ng, ok, so  # noqa: E402

NHOM = ('cu', 'moi_nhan', 'vip', 'van_de', 've')


def dung(c):
    """Mỗi khách một việc. Cột: mã, số đơn, tiền, hạng, lần nhận cuối, loại việc, hẹn sau mấy ngày, người giữ, nhóm phải thuộc."""
    kh = [(1, 1, 500000, 'Mới', -31, 'goi', 0, 2, 'cu'),
          (2, 1, 500000, 'Mới', -30, 'goi', 0, 2, 'moi_nhan'),
          (3, 4, 2000000, 'VIP', -60, 'cskh', -2, 2, 'cu vip'),
          (4, 2, 5000000, 'Quen', 0, 'cskh', 0, 1, 'moi_nhan vip'),
          (5, 2, 4999999, 'Quen', -90, 'follow', 0, 1, 'cu'),
          (6, 0, 0, '', None, 'goi', 0, 2, ''),
          (7, 3, 900000, 'Thân thiết', -50, 'giao', 0, 2, ''),         # khách cũ đang chờ hàng: việc giao không phải là chăm lại
          (8, 5, 900000, 'VIP', None, 'goi', 0, 1, 'cu vip'),          # danh sách VIP cũ, không biết ngày mua
          (9, 0, 0, '', None, 'su_co', 0, 2, 'van_de'),
          (10, 0, 0, '', None, 'giao', 2, 2, 'van_de'),                # POS báo giao hụt, việc chưa tới hẹn
          (11, 0, 0, '', None, 'giao', 9, 2, 've'),                    # POS đang chuyển hoàn, việc chưa tới hẹn
          (12, 0, 0, '', None, 'giao', 0, 1, 've'),                    # tệp hãng: đăng ký chuyển hoàn
          (13, 0, 0, '', None, 'giao', 0, 1, 'van_de'),                # tệp hãng: kiện vấn đề, không có ở POS
          (14, 0, 0, '', None, 'giao', 0, 1, ''),                      # vận đơn còn ghi vướng nhưng POS đã cho giao lại
          (15, 0, 0, '', None, 'giao', 0, 2, 've'),                    # hãng báo duyệt hoàn, POS chưa đổi trạng thái
          (16, 1, 500000, 'Mới', -40, 'goi', 0, 2, 'cu'),              # đơn từng chuyển hoàn nay đã giao xong: không còn là chuyển hoàn
          (17, 0, 0, '', None, 'giao', 2, 2, ''),                      # việc giao bình thường chưa tới hẹn: không lẫn vào Cần làm
          (18, 0, 0, '', None, 'giao', 0, 1, ''),                      # từng chuyển hoàn, hãng đã cho giao lại: vận đơn còn kẹt ở Đang chuyển hoàn
          (19, 0, 0, '', None, 'giao', 0, 1, '')]                      # không có ở POS, tệp ghi đăng ký chuyển hoàn nhưng sale tự ghi Đang giao hàng
    for i, don, tien, hang, cuoi, loai, han, ai, _ in kh:
        c.execute("INSERT INTO customers(id,name,phone,owner_id,status,created,updated,so_don_mua,tien_mua,hang,mua_cuoi) VALUES(?,?,?,?,'Đang CSKH',?,?,?,?,?,?)",
                  (i, f'Khách {i}', f'09110000{i:02d}', ai, ng(-200), ng(0), don, tien, hang, '' if cuoi is None else ng(cuoi)))
        c.execute("INSERT INTO tasks(customer_id,owner_id,kind,title,due,order_id,status,created) VALUES(?,?,?,?,?,?,'cho',?)", (i, ai, loai, 'Cập nhật giao hàng' if loai == 'giao' else 'Gọi', ng(han), i if loai == 'giao' else None, ng(-1)))
    c.execute("INSERT INTO incidents(customer_id,product,occurred,severity,description,created) VALUES(9,'x',?,'Vừa','x',?)", (ng(0), ng(0)))
    for i, tt in [(k, 'Đang giao') for k in (7, 10, 11, 12, 13, 14, 15, 17, 18, 19)] + [(16, 'Giao thành công')]:
        c.execute("INSERT INTO orders(id,customer_id,hang,so_luong,subtotal,total,receiver,phone,address,pay,eta,status,created,ma_vd) VALUES(?,?,'x',1,1,1,'x','0','x','COD',?,?,?,?)", (i, i, ng(2), tt, ng(-3), f'V{i}'))
    for i, goc, loi, lai, hang in ((10, 2, 'Không liên lạc được', 0, ''), (11, 4, '', 0, ''), (14, 2, 'x', 1, ''), (15, 2, 'x', 0, 'returning'), (18, 2, 'x', 1, 'out_for_delivery')):
        c.execute("INSERT INTO don_pos(order_id,shop,ma,tt_goc,loi_giao,giao_lai,hang_tt) VALUES(?,'s',?,?,?,?,?)", (i, f'M{i}', goc, loi, lai, hang))
    for i, tt in ((12, 'Đăng ký chuyển hoàn'), (13, 'Kiện vấn đề'), (14, 'Kiện vấn đề'), (16, 'Đang chuyển hoàn'), (18, 'Đang chuyển hoàn'), (19, 'Đăng ký chuyển hoàn')):
        c.execute("INSERT INTO van_don(ma_vd,ngay,tt_goc) VALUES(?,?,?)", (f'V{i}', ng(-2), tt))
    c.execute("UPDATE orders SET buoc_giao='giao' WHERE id=19")
    # Khách đang có đơn hoàn, khách đang khiếu nại, mỗi người thêm một đơn bình thường chưa tới hẹn: không được kéo lên
    for i, k in ((31, 11), (32, 9)):
        c.execute("INSERT INTO orders(id,customer_id,hang,so_luong,subtotal,total,receiver,phone,address,pay,eta,status,created) VALUES(?,?,'x',1,1,1,'x','0','x','COD',?,'Đang giao',?)", (i, k, ng(6), ng(0)))
        c.execute("INSERT INTO tasks(customer_id,owner_id,kind,title,due,order_id,status,created) VALUES(?,2,'giao','Đơn thường',?,?,'cho',?)", (k, ng(6), i, ng(0)))
    return {n: {k[0] for k in kh if n in k[-1].split()} for n in NHOM}, {k[0]: k[7] for k in kh}


def xem(dung_la, giu):
    d = goi('quanly', '/api/viec?muc=can_lam&moi_trang=200')[1]
    o = {n['ma']: n['so'] for n in d['nhom_kh']}
    ok('đủ năm ô, đúng thứ tự', tuple(o) == NHOM and all(n['ten'] and n['phu'] and n['giai'] for n in d['nhom_kh']), d['nhom_kh'])
    ok('chưa lọc thì Cần làm như cũ: không kéo việc chưa tới hẹn vào', d['tong'] == len(d['ds']) == 16 and not {10, 11, 17} & {v['customer_id'] for v in d['ds']}, d['tong'])
    for n in NHOM:
        st, k = goi('quanly', f'/api/viec?muc=can_lam&nhom={n}&moi_trang=200')
        ra = {v['customer_id'] for v in k['ds']}
        ok(f'nhóm {n}: đúng khách', st == 200 and ra == dung_la[n], (n, sorted(ra), sorted(dung_la[n])))
        ok(f'nhóm {n}: không kéo đơn bình thường của cùng khách lên sớm', all(v['title'] != 'Đơn thường' for v in k['ds']))
        ok(f'nhóm {n}: số trên ô bằng danh sách, đếm theo ngày cộng lại bằng tổng', o[n] == k['tong'] == len(k['ds']) == sum(k['uu'].values()), (o[n], k['tong'], k['uu']))
        ok(f'nhóm {n}: đang lọc thì số các ô và số theo loại giữ nguyên', k['nhom_kh'] == d['nhom_kh'] and k['so'] == d['so'])
        ok(f'nhóm {n}: nhãn trên dòng có nhóm đang lọc', all(n in v['nhom_kh'] for v in k['ds']))
        s = goi('sale', f'/api/viec?muc=can_lam&nhom={n}&owner=1')[1]
        ok(f'nhóm {n}: sale chỉ thấy khách của mình, kể cả tự gửi owner', {v['customer_id'] for v in s['ds']} == {i for i in dung_la[n] if giu[i] == 2} and {x['ma']: x['so'] for x in s['nhom_kh']}[n] == s['tong'], s['tong'])
        trang = [v['id'] for i in range(1, k['tong'] + 1) for v in goi('quanly', f'/api/viec?muc=can_lam&nhom={n}&moi_trang=1&trang={i}')[1]['ds']]
        ok(f'nhóm {n}: từng trang ghép lại đủ', trang == [v['id'] for v in k['ds']])
    for m in ('qua_han', 'sap_toi', 'xong'):
        k = goi('quanly', f'/api/viec?muc={m}')[1]
        ok(f'mục {m}: số trên ô bằng danh sách', all(x['so'] == goi('quanly', f"/api/viec?muc={m}&nhom={x['ma']}")[1]['tong'] for x in k['nhom_kh']), k['nhom_kh'])
    ok('quá hạn: chỉ khách 3', [v['customer_id'] for v in goi('quanly', '/api/viec?muc=qua_han&nhom=vip')[1]['ds']] == [3])
    ok('3 ngày tới: đơn vướng chưa tới hẹn vẫn có ở đây', [v['customer_id'] for v in goi('quanly', '/api/viec?muc=sap_toi&nhom=van_de')[1]['ds']] == [10])
    ok('kèm loại việc thì lọc cả hai', {v['customer_id'] for v in goi('quanly', '/api/viec?muc=can_lam&nhom=vip&kind=cskh')[1]['ds']} == {3, 4})
    ok('mã nhóm lạ, chưa đăng nhập thì báo', goi('quanly', "/api/viec?muc=can_lam&nhom=x'")[0] == 400 and goi('la', '/api/viec?muc=can_lam&nhom=vip')[0] == 401)
    can = goi('quanly', '/api/viec/dem')[1]
    ok('số trên menu không đổi', can['can_lam'] == d['tong'], can)


def chinh():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tam:
        db = os.path.join(tam, 't.db')
        r = chay_ma(db, 'from crm import core; core.db().close()')
        if r.returncode:
            print(r.stderr[-1500:])
            return 1
        c = sqlite3.connect(db)
        for i, v in enumerate(('quanly', 'sale'), 1):
            c.execute('INSERT INTO users(id,name,username,role,active) VALUES(?,?,?,?,1)', (i, 'Thử ' + v, v, v))
            c.execute('INSERT INTO sessions(token,user_id,het_han) VALUES(?,?,?)', ('t-' + v, i, ng(1) + 'T00:00:00'))
        kq = dung(c)
        c.commit()
        c.close()
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            km.CONG = int(os.environ.get('GIU_CONG') or s.getsockname()[1])
        nk = os.path.join(tam, 'log')
        with open(nk, 'w', encoding='utf-8') as log:
            p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(LOI, 'server.py')], stdout=log, stderr=log,
                                 env={**os.environ, 'CRM_DU_AN': DA, 'CRM_DB': db, 'CRM_PORT': str(km.CONG), 'CRM_HOST': '127.0.0.1'})
            try:
                for _ in range(60):
                    try:
                        goi('', '/api/me')
                        break
                    except OSError:
                        time.sleep(0.3)
                xem(*kq)
                if os.environ.get('GIU_CONG'):  # giữ máy chủ để mở màn bằng trình duyệt
                    print(f'Đúng {so[0]}, sai {so[1]}', flush=True)
                    p.wait()
            finally:
                p.kill()
                p.wait()
        chu = ''.join(open(f, encoding='utf-8').read() for f in (nk, os.path.join(tam, 'loi.log')) if os.path.exists(f))
        ok('máy chủ không văng lỗi', 'Traceback' not in chu, chu[-1500:])
    print(f'Đúng {so[0]}, sai {so[1]}')
    return so[1]


if __name__ == '__main__':
    raise SystemExit(bool(chinh()))
