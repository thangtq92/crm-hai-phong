"""Kiểm thử mẫu có kết luận, mẫu sắp nhàm, ghi có làm theo lời khuyên, kèm quyền. Dữ liệu bịa, thư mục tạm, cổng trống.
Chạy: python -X utf8 -B du_an/msmile/kiem/kiem_mau_qc.py"""
import ast
import datetime as dt
import json
import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kiem_msmile as K  # noqa: E402
from kiem_msmile import DA, LOI, chay_ma, goi, ng, ok, so  # noqa: E402

TINH = """import json
from crm import core, du_an
du_an.nap_api()
from da import mau_nham as n, mau_qc as q
core.db().commit()
A, B, C = 'BD522-M01', 'BD522-M02', 'BD522-M03'
ngay = [f'2026-12-{i:02d}' for i in range(1, 11)]
def thu(can, a, b, **k): return q.tinh(can, [A, B], {A: dict(zip(ngay, a)), B: dict(zip(ngay, b))}, k.get('co', ngay))
deu = lambda don, chi=100000, n=10: [(chi, don, don * 400000)] * n
dao = [(100000, 7, 0)] * 5 + [(100000, 0, 0)] * 5, [(100000, 1, 0)] * 5 + [(100000, 30, 0)] * 5
lech = [(100000, 0, 0)] * 2 + deu(5, n=8)
def bao(f):
    try: f(); return ''
    except core.Loi as e: return e.msg
print(json.dumps(dict(
  ten=[q.mau_tu_ten(t) for t in ('BD522-M03 mặc thử', 'bản 2 bd522_m3', 'BD522 M3', 'clip mới', 'BD522-M01 với BD522-M02', 'BD5221-M01', 'BD522-M01 bản BD522-M1', '')],
  doc=[q.doc_mau(' bd522-m7 '), bao(lambda: q.doc_mau('mẫu 7')), bao(lambda: q.doc_mau(None))],
  xs=[round(q.xac_suat(*v), 4) for v in ((15, 5, .5), (10, 10, .5), (0, 0, .5), (5, 0, .5), (20, 10, 2 / 3))],
  chua=thu(100, deu(4), deu(4)), hoa=thu(60, deu(4), deu(3)), hon=thu(60, deu(9), deu(3)), dao=thu(40, *dao), it=thu(30, deu(9), deu(0, 1000)), chi=thu(60, deu(6, 200000), deu(3)),
  bo=thu(60, deu(4), deu(4), co=ngay[5:]), trong=thu(30, [], []),
  ba=q.ket_luan({A: dict(chi=10**6, don=50), B: dict(chi=10**6, don=48), C: dict(chi=10**6, don=5)}), nhan=[q.nhan_ra(n) for n in (5, 100, 400)],
  nham=[n.xet(v, t) for v, t in (([(1000, 40), (1000, 30), (1000, 20), (1000, 10)], None), ([(1000, 40), (1000, 30), (1000, 20), (1000, 10)], [1.1, 1.2, 1.3, 1.4]), ([(1000, 40), (1000, 30), (1000, 20), (1000, 10)], [1.1, 1.2, 1.2, 1.4]),
    ([(1000, 40), (1000, 30), (1000, 20), (1000, 10)], [1.1, None, 1.3, 1.4]), ([(1000, 40), None, (1000, 20), (1000, 10)], [1.1, 1.2, 1.3, 1.4]), ([(1000, 40), (0, 0), (1000, 20), (1000, 10)], None),
    ([(1000, 40), (1000, 30), (1000, 30), (1000, 10)], None), ([(1000, 40), (400, 10), (1000, 20), (1000, 10)], None))])))
"""


def gieo(c):
    """Bốn người, ba camp, bài đủ kiểu tên, đơn POS Cake gắn ID quảng cáo. Dùng chung cho lúc chụp màn."""
    han = (dt.datetime.now() + dt.timedelta(days=1)).isoformat(timespec='seconds')
    for i, ma, vai in ((1, 'quanly', 'quanly'), (2, 'sale', 'sale'), (3, 'mkt', 'marketing'), (4, 'mkt2', 'marketing'), (5, 'gd', 'giam_doc')):
        c.execute('INSERT INTO users(id,name,username,role,active) VALUES(?,?,?,?,1)', (i, f'Người thử {i}', ma, vai))
        c.execute('INSERT INTO sessions(token,user_id,het_han) VALUES(?,?,?)', ('t-' + ma, i, han))
    for i, ten in (('90001', '101-MSmile-BD522-An-Mess-CBO-Page1'), ('90002', '102-MSmile-BD577-An-Mess-CBO-Page2'), ('90003', '103-MSmile-BD600-An-Mess-CBO-Page1')):
        c.execute("INSERT INTO fb_camp(id,ten,tk,tk_id,ma,page,bat,ngan_sach,mess) VALUES(?,?,'TK 1','111',?,'Page 1',1,200000,1)", (i, ten, ten.split('-')[2]))
    bai = (('800001', 'BD522-M01 mặc thử tại nhà', '90001', 9, (40, 40, 40, 40)), ('800002', 'BD522-M02 quay cận vải', '90001', 3, (40, 30, 20, 10)), ('800003', 'clip mới tháng 12', '90002', 0, (30, 25, 20, 15)),
           ('800004', 'ảnh cũ chạy lại', '90003', 1, (30, None, 20, 10)))
    n = 0
    for qc, ten, camp, don, bam in bai:
        c.execute('INSERT INTO fb_qc(id,ten,nhom_id,camp_id,luc) VALUES(?,?,?,?,?)', (qc, ten, '', camp, ng(0)))
        for d in range(-10, 0):
            b = bam[d + 4] if d >= -4 else 40
            if b is None:
                continue
            c.execute("INSERT INTO fb_qc_ngay(ngay,qc_id,camp_id,chi,hien_thi,click,nguon) VALUES(?,?,?,100000,1000,?,'fb')", (ng(d), qc, camp, b))
            for _ in range(don):
                n += 1
                k = c.execute("INSERT INTO customers(name,phone,created,updated) VALUES('Khách thử',?,?,?)", (f'0900{n:06d}', ng(d), ng(d))).lastrowid
                o = c.execute("""INSERT INTO orders(customer_id,subtotal,total,receiver,phone,address,pay,eta,status,created,hang,so_luong,loai,nguon,cu)
                    VALUES(?,400000,400000,'A','0','x','COD',?,'Chờ giao',?,'BD522 Xanh L',1,'Bán','pancake',1)""", (k, ng(3), ng(d) + 'T09:00:00')).lastrowid
                c.execute("INSERT INTO don_pos(order_id,shop,ma,tt_goc,quang_cao,page) VALUES(?,'1',?,1,?,'')", (o, str(o), qc))
    c.execute("INSERT INTO settings(key,value) VALUES('nguon_ads_that',?)", (json.dumps(dict(luc=ng(0) + 'T08:00:00', nguon='fb')),))
    c.commit()


def mo_may(db):
    """Máy chủ thật của dự án trên dữ liệu tạm, cổng trống. Trả tiến trình."""
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        K.CONG = s.getsockname()[1]
    p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(LOI, 'server.py')], env={**os.environ, 'CRM_DU_AN': DA, 'CRM_DB': db, 'CRM_PORT': str(K.CONG), 'CRM_HOST': '127.0.0.1'},
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(240):
        try:
            if goi('quanly', '/api/me')[0] == 200:
                return p
        except OSError:
            pass
        if p.poll() is not None:
            break
        time.sleep(.25)
    p.kill()
    raise SystemExit('Máy chủ thử không mở được')


def dung(tam):
    db = os.path.join(tam, 'mau.db')
    r = chay_ma(db, 'from crm import core, du_an; du_an.nap_api(); core.db().close()')
    assert r.returncode == 0, r.stderr[-1500:]
    c = sqlite3.connect(db, timeout=20)
    gieo(c)
    return db, c


def phep_tinh(tam):
    r = chay_ma(os.path.join(tam, 'tinh.db'), TINH)
    if r.returncode:
        return ok('chạy được phép tính', False, r.stderr[-1800:])
    k = json.loads(r.stdout.strip().split('\n')[-1])
    ok('đọc mẫu từ tên bài', k['ten'] == ['BD522-M03', 'BD522-M03', '', '', '', '', 'BD522-M01', ''], k['ten'])
    ok('gõ tay phải đúng dạng', k['doc'][0] == 'BD522-M07' and all('ví dụ' in x for x in k['doc'][1:]), k['doc'])
    ok('kiểm nhị thức khớp bảng tra', k['xs'] == [.0414, 1, 1, .0625, 1], k['xs'])
    ok('chưa đủ đơn thì chưa kết luận, nói còn thiếu bao nhiêu', k['chua']['kq'] == 'chua' and not k['chua']['dau'] and 'còn thiếu 20' in k['chua']['chu'], k['chua'])
    ok('đủ đơn, chênh trong dao động mẫu thì hòa', k['hoa']['kq'] == 'hoa' and k['hoa']['dau'] == '' and k['hoa']['don'] == 63, k['hoa'])
    ok('đủ đơn, chênh vượt dao động thì có mẫu hơn', k['hon']['kq'] == 'hon' and k['hon']['dau'] == 'BD522-M01' and k['hon']['chot'] == '2026-12-05', k['hon'])
    ok('kết luận dừng ở ngày đủ đơn, số về sau không lật lại', k['dao']['kq'] == 'hon' and k['dao']['dau'] == 'BD522-M01' and k['dao']['don'] == 40, k['dao'])
    ok('mẫu chưa được chạy đủ tiền thì chưa so', k['it']['kq'] == 'chua' and 'BD522-M02' in k['it']['chu'], k['it'])
    ok('gấp đôi đơn nhưng cũng gấp đôi tiền thì hòa', k['chi']['kq'] == 'hoa', k['chi'])
    ok('ngày chưa có số chi thì bỏ cả đơn của ngày đó', k['bo']['kq'] == 'chua' and k['bo']['don'] == 40, k['bo'])
    ok('chưa có ngày nào thì chưa kết luận', k['trong']['kq'] == 'chua' and k['trong']['don'] == 0, k['trong'])
    ok('ba mẫu: hai mẫu đầu ngang nhau thì hòa, vẫn chỉ ra mẫu kém', k['ba'] == ['hoa', '', ['BD522-M03']], k['ba'])
    ok('càng nhiều đơn càng nhận ra chênh lệch nhỏ', k['nhan'] == [None, 1.8, 1.3], k['nhan'])
    ok('mẫu nhàm: thiếu tần suất thì không kết luận; đủ cả hai mới nhàm; ngày thiếu số không tính là giảm', k['nham'] == ['giam', 'nham', 'giam', 'giam', 'thieu', 'thieu', 'on', 'it'], k['nham'])


def thieu_tai_khoan(c, G, du):
    """Một tài khoản Facebook mấy ngày cuối chưa lấy được số, tài khoản khác vẫn lấy được: đơn của mẫu vẫn về mà tiền chi thì thiếu."""
    cu = c.execute("SELECT value FROM settings WHERE key='nguon_ads_that'").fetchone()[0]
    dong = c.execute("SELECT * FROM fb_qc_ngay WHERE camp_id='90001' AND ngay>=?", (ng(-6),)).fetchall()
    c.execute("DELETE FROM fb_qc_ngay WHERE camp_id='90001' AND ngay>=?", (ng(-6),))
    c.execute("UPDATE settings SET value=? WHERE key='nguon_ads_that'", (json.dumps(json.loads(cu) | dict(luc_tk={'111': ng(-6) + 'T08:00:00', '222': ng(0) + 'T08:00:00'})),)); c.commit()
    t = G('thu')['ds'][0]
    ok('tài khoản chưa lấy được số thì không cộng đơn của ngày đó, nói rõ bỏ mấy ngày', (t['kq']['kq'], t['kq']['don'], t['bo_ngay']) == ('chua', 48, 6), (t['kq'], t['bo_ngay']))
    c.executemany(f"INSERT INTO fb_qc_ngay VALUES({','.join('?' * len(dong[0]))})", dong)
    c.execute("UPDATE settings SET value=? WHERE key='nguon_ads_that'", (cu,)); c.commit()
    ok('lấy lại đủ số thì kết luận như cũ', G('thu')['ds'][0]['kq'] == du)


def thu_mau(c):
    P = lambda ai, d, **b: goi(ai, '/api/mau/' + d, b)  # noqa: E731
    G = lambda d, ai='mkt': goi(ai, '/api/mau/' + d)[1]  # noqa: E731
    b = dict(ten='Vải cận hay mặc thử', can_don=60, cac_mau=['BD522-M01', 'bd522-m2'])
    for ten, k in (('một mẫu', dict(cac_mau=['BD522-M01'])), ('trùng mẫu', dict(cac_mau=['BD522-M01', 'BD522-M1'])), ('số đơn quá nhỏ', dict(can_don=5)), ('số đơn là chữ', dict(can_don='x')), ('không tên', dict(ten=' ')), ('mẫu là chữ', dict(cac_mau='BD522-M01'))):
        ok('không nhận lần thử ' + ten, P('mkt', 'thu/luu', **{**b, **k})[0] == 400)
    s, r = P('mkt', 'thu/luu', **b)
    i = r.get('id')
    ok('tạo nháp', s == 200 and G('thu')['ds'][0]['tt'] == 'nhap' and G('thu')['ds'][0]['cac_mau'] == ['BD522-M01', 'BD522-M02'], r)
    ok('mức dễ nhận ra tính cho hai mẫu, so ba mẫu thì để trống', G('thu')['ds'][0]['nhan_ra'] == 2.1 and P('mkt', 'thu/luu', **b | dict(id=i, cac_mau=['BD522-M01', 'BD522-M02', 'BD522-M03']))[0] == 200 and G('thu')['ds'][0]['nhan_ra'] is None)
    ok('nháp thì sửa được số đơn', P('mkt', 'thu/luu', **b | dict(id=i, can_don=80))[0] == 200 and G('thu')['ds'][0]['can_don'] == 80)
    ok('người khác không sửa, bắt đầu, kết thúc được', [P('mkt2', d, **b | dict(id=i))[0] for d in ('thu/luu', 'thu/bat_dau', 'thu/ket_thuc')] == [403] * 3 and not G('thu', 'mkt2')['ds'][0]['sua'])
    ok('chưa bắt đầu thì không kết thúc được', P('mkt', 'thu/ket_thuc', id=i)[0] == 409)
    s, r = P('mkt', 'thu/bat_dau', id=i)
    t = G('thu')['ds'][0]
    ok('bắt đầu: khóa bài, tính từ ngày mai', s == 200 and r['so_bai'] == 2 and t['tu'] == ng(1) and t['kq']['kq'] == 'chua' and t['kq']['don'] == 0, (r, t))
    ok('bắt đầu rồi thì không đổi được số đơn, kể cả quản lý', [P(a, 'thu/luu', **b | dict(id=i, can_don=30))[0] for a in ('mkt', 'quanly')] == [409] * 2 and G('thu')['ds'][0]['can_don'] == 80)
    ok('bấm bắt đầu lần nữa thì báo', P('mkt', 'thu/bat_dau', id=i)[0] == 409)
    c.execute('UPDATE mau_thu SET tu=? WHERE id=?', (ng(-10), i)); c.commit()
    t = G('thu')['ds'][0]
    m = {x['mau']: (x['chi'], x['don'], x['dt']) for x in t['kq']['mau']}
    ok('đủ 80 đơn ở ngày thứ bảy, số đúng tính tay', t['kq']['chot'] == ng(-4) and m == {'BD522-M01': (700000, 63, 25200000), 'BD522-M02': (700000, 21, 8400000)} and t['kq']['dau'] == 'BD522-M01', t['kq'])
    thieu_tai_khoan(c, G, t['kq'])
    c.execute("UPDATE fb_qc SET ten='BD522-M02 đổi tên' WHERE id='800001'"); c.commit()
    ok('đổi tên bài giữa chừng không đổi lần thử đang chạy', G('thu')['ds'][0]['kq'] == t['kq'])
    c.execute("UPDATE fb_qc SET ten='BD522-M01 mặc thử tại nhà' WHERE id='800001'"); c.commit()
    ok('kết thúc thì cất kết quả', P('mkt', 'thu/ket_thuc', id=i)[1]['kq'] == t['kq'])
    c.execute("UPDATE orders SET status='Hủy đơn'"); c.commit()
    ok('kết thúc rồi thì kết quả đứng yên', G('thu')['ds'][0]['kq'] == t['kq'] and G('thu')['ds'][0]['tt'] == 'xong')
    c.execute("UPDATE orders SET status='Chờ giao'"); c.commit()
    ok('mẫu chưa có bài thì không cho bắt đầu', (lambda j: P('mkt', 'thu/bat_dau', id=j)[0])(P('mkt', 'thu/luu', **b | dict(cac_mau=['BD522-M01', 'BD577-M09']))[1]['id']) == 400)

    ds = G('bai?loc=chua')
    ok('bài tên không theo quy tắc nằm ở nhóm chưa rõ mẫu', [x['id'] for x in ds['ds']] == ['800003', '800004'] and ds['tong'] == 2, ds)
    ok('gắn tay được bài tên không theo quy tắc', P('mkt', 'gan', qc_id='800003', mau='bd577-m9')[0] == 200 and {x['id']: (x['mau'], x['nguon']) for x in G('bai')['ds']}['800003'] == ('BD577-M09', 'tay'))
    ok('tên đã rõ mẫu, bài lạ, mẫu sai dạng thì không gắn', [P('mkt', 'gan', qc_id=q, mau=m)[0] for q, m in (('800001', 'BD522-M05'), ('999', 'BD522-M05'), ('800004', 'xyz'))] == [400, 409, 400])
    ok('bỏ gắn', P('mkt', 'gan', qc_id='800003', mau='')[0] == 200 and G('bai?loc=chua')['tong'] == 2)
    ok('phân trang bài', [len(G('bai?moi_trang=3')['ds']), len(G('bai?moi_trang=3&trang=2')['ds']), G('bai?moi_trang=3')['tong']] == [3, 1, 4] and goi('mkt', '/api/mau/bai?moi_trang=1000')[0] == 400)
    n = G('nham')
    ok('mẫu nhàm: ghi rõ chưa có tần suất, không bài nào bị gọi là nhàm', n['co_tan_suat'] is False and n['dem'] == dict(nham=0, giam=2, on=1, it=0, thieu=1), n['dem'])
    ok('tỷ lệ bấm đúng tính tay, ngày thiếu để trống', {x['id']: x['ty_le'] for x in n['ds']} == {'800001': [4, 4, 4, 4], '800002': [4, 3, 2, 1], '800003': [3, 2.5, 2, 1.5], '800004': [3, None, 2, 1]}, n['ds'])


def theo_loi_khuyen(c):
    U = '/api/camp/theo_khuyen'
    qd = {x['camp']: (x['hanh_dong'], x['pt'], x['noi'], x['nhom']) for x in goi('mkt', '/api/camp/quyet_dinh')[1]['chay']}
    r = goi('mkt', U)[1]
    ok('lời khuyên giống hệt thẻ Quyết định ngày mai', qd and {x['camp']: (x['hanh_dong'], x['pt'], x['noi'], x['nhom']) for x in r['ds']} == qd, (qd, r['ds']))
    ok('chưa có lãi thật thì để trống', r['lai_that'] is None)
    lam = [x for x in r['ds'] if x['can_lam']]
    ok('có lời khuyên cần làm để thử', len(lam) >= 2, r['ds'])
    a, b = ({k: x[k] for k in ('camp', 'tk', 'hanh_dong')} for x in lam[:2])
    KL = lambda ai, **k: goi(ai, '/api/camp/khong_lam', k)[0]  # noqa: E731
    ok('thiếu lý do, camp lạ, lời khuyên khác thì không nhận', [KL('mkt', **a), KL('mkt', **a | dict(camp='lạ'), ly_do='chờ hàng'), KL('mkt', **a | dict(hanh_dong='giu'), ly_do='chờ hàng')] == [400, 409, 409])
    ok('ghi không làm kèm lý do', KL('mkt', **a, ly_do='Chờ hàng về') == 200)
    x = next(x for x in goi('mkt2', U)[1]['ds'] if x['camp'] == a['camp'])
    ok('người khác thấy lý do nhưng không sửa được', x['khong_lam'] and x['khong_lam']['ly_do'] == 'Chờ hàng về' and not x['khong_lam']['sua'] and KL('mkt2', **a, bo=True) == 403 and KL('mkt2', **a, ly_do='khác hẳn') == 403, x)
    c.execute("UPDATE camp_khong_lam SET hanh_dong=? WHERE camp=?", ('giam' if a['hanh_dong'] == 'tang' else 'tang', a['camp'])); c.commit()
    ok('ghi chú cho lời khuyên cũ không chặn người khác trả lời lời khuyên mới, cũng không bị họ xóa', KL('mkt2', **a, bo=True) == 403 and KL('mkt2', **a, ly_do='Để mai xem') == 200)
    c.execute("UPDATE camp_khong_lam SET ly_do='Chờ hàng về',user_id=3 WHERE camp=?", (a['camp'],)); c.commit()
    ok('đã làm thì ghi ở chỗ cũ', goi('mkt', '/api/camp/da_lam', b | dict(da_lam=True))[0] == 200 and KL('mkt', **b, ly_do='đổi ý rồi') == 409)
    d = goi('mkt', U)[1]['dem']
    ok('đếm làm theo, không làm, chưa ghi', (d['theo'], d['khong'], d['chua']) == (1, 1, len(lam) - 2), d)
    ls = goi('mkt', U + '/lich_su')[1]
    ok('lịch sử đủ dòng, đúng trạng thái', ls['tong'] == len(lam) and {(x['camp'], x['tt'], x['vi_sao']) for x in ls['ds']} >= {(a['camp'], 'khong', 'Chờ hàng về'), (b['camp'], 'theo', '')}, ls)
    goi('mkt', '/api/camp/da_lam', a | dict(da_lam=True))
    ok('đổi ý rồi làm thì tính là làm theo', goi('mkt', U)[1]['dem']['theo'] == 2)
    khac = 'giam' if a['hanh_dong'] == 'tang' else 'tang'
    goi('mkt', '/api/camp/da_lam', a | dict(da_lam=True, hanh_dong=khac))
    x = next(x for x in goi('mkt', U)[1]['ds'] if x['camp'] == a['camp'])
    ok('đã làm theo lời khuyên trước, nay lời khuyên khác thì trả đủ cả hai', x['da_lam'] and x.get('da_lam_lenh') == khac and x['hanh_dong'] == a['hanh_dong'], x)
    goi('mkt', '/api/camp/da_lam', a | dict(da_lam=False))
    ok('quản lý bỏ ghi được', KL('quanly', **a, bo=True) == 200 and goi('mkt', U)[1]['dem']['khong'] == 0)


def quyen(c):
    doc = ('/api/mau/thu', '/api/mau/bai', '/api/mau/nham', '/api/camp/theo_khuyen', '/api/camp/theo_khuyen/lich_su')
    ghi = ('/api/mau/thu/luu', '/api/mau/thu/bat_dau', '/api/mau/thu/ket_thuc', '/api/mau/gan', '/api/camp/khong_lam')
    ok('sale bị chặn mọi đường', [goi('sale', d)[0] for d in doc] + [goi('sale', d, {})[0] for d in ghi] == [403] * 10)
    ok('giám đốc xem được, không ghi được', [goi('gd', d)[0] for d in doc] + [goi('gd', d, {})[0] for d in ghi] == [200] * 5 + [403] * 5 and not any(t['sua'] for t in goi('gd', '/api/mau/thu')[1]['ds']))
    ok('chưa đăng nhập thì chặn', [goi('la', d)[0] for d in doc] == [401] * 5)
    ok('không lộ tên, số khách', not any(k in json.dumps([goi('quanly', d)[1] for d in doc], ensure_ascii=False) for k in ('Khách thử', '0900')))
    ok('không sinh lệnh Facebook nào', c.execute('SELECT COUNT(*) FROM fb_lenh').fetchone()[0] == 0)


def khong_cham_facebook():
    """Mã mới không nạp fb_lenh, fb_kho hay phần nối Facebook, kể cả nạp trong hàm."""
    xau = []
    for t in ('mau_qc', 'mau_nham', 'theo_khuyen', 'api_mau_qc'):
        with open(os.path.join(DA, t + '.py'), encoding='utf-8') as f:
            cay = ast.parse(f.read())
        ten = {a.name for n in ast.walk(cay) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names} | {n.module or '' for n in ast.walk(cay) if isinstance(n, ast.ImportFrom)}
        xau += [(t, x) for x in ten if x.startswith('fb_') or 'facebook' in x or 'urllib' in x or 'nguon' == x.split('.')[-1]]
    ok('mã mới không nạp phần gọi Facebook', not xau, xau)


if __name__ == '__main__':
    khong_cham_facebook()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tam:
        phep_tinh(tam)
        db, c = dung(tam)
        p = mo_may(db)
        try:
            thu_mau(c)
            theo_loi_khuyen(c)
            quyen(c)
        finally:
            c.close()
            p.kill()
            p.wait()
    print(f'Đúng {so[0]}, sai {so[1]}')
    sys.exit(bool(so[1]))
