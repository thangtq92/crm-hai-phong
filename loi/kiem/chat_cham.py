"""Chấm AI đọc hội thoại bằng đơn thật lên sau đó: chọn đúng lần đọc trước đơn, bỏ mẫu không công bằng, giá khớp danh mục, chỉ quản lý xem.
Dữ liệu dựng trong kho tạm để kiểm phép tính, chạy xong xóa. Không phải điểm của AI."""
import datetime as dt
import json
import os
import shutil
import sqlite3
import subprocess
import time

from .chat import _mo
from .chat_gia import KHOA_AI, KHOA_TK, ChatGia
from .pos_gia_ghi import GiaGhi, cho, noi_day

NAY = dt.datetime.now().replace(microsecond=0)
TRONG = {'dung': 0, 'mau': 0, 'du': 10, 'ty_le': None}
luc = lambda ngay=0, phut=0: (NAY - dt.timedelta(days=ngay, minutes=phut)).isoformat()  # noqa: E731

JS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js')
VE = r"""const fs = require('fs'), vm = require('vm'), w = { console, so: JSON.parse(process.argv[3]), document: { activeElement: null, addEventListener() { } }, addEventListener() { } }; w.window = w; vm.createContext(w);
const core = fs.readFileSync(process.argv[2] + '/core.js', 'utf8');
vm.runInContext(core.slice(0, core.indexOf('/* "Quá hạn 3 ngày"')) + '; const icon = () => "", App = {}, api = { get: async (d, q) => { if (!so.length) throw new Error("Mất mạng"); return so.shift(); } }; tieuDiem.nho = tieuDiem.tra = () => {};', w);
vm.runInContext(fs.readFileSync(process.argv[2] + '/chat-cham.js', 'utf8'), w);
(async () => { const ra = [], o = { dataset: { csThan: 'cham' } }; for (let i = 0; i < 3; i++) { await vm.runInContext('App', w).doChat(o, 14); ra.push(o.innerHTML); } console.log(JSON.stringify(ra)); })();"""


def _man(t, trong, du):
    """Vẽ bằng đúng mã của màn, số lấy từ đường đọc thật."""
    if not shutil.which('node'):
        return print('  BỎ QUA phần vẽ màn: máy này không có node')
    tep = os.path.join(t.tmp.name, 've.js')
    with open(tep, 'w', encoding='utf-8') as f:
        f.write(VE)
    r = subprocess.run(['node', tep, JS, json.dumps([trong, du])], capture_output=True, text=True, encoding='utf-8', timeout=60)
    a, b, hong = json.loads(r.stdout) if not r.returncode else ('', '', '')
    t.ok('chưa có dữ liệu thì một câu Chưa có số, không có phần trăm', a.count('Chưa có số') == 1 and '<dl' not in a and '%' not in a, (r.stderr or a)[-500:])
    t.ok('đủ mẫu thì hiện phần trăm kèm số mẫu, ít mẫu thì ghi chưa đủ', all(x in b for x in ('60%', '6/10 lần hỏi', '24/32 câu', '3/40 lượt', 'mới có 2/10 lần hỏi', 'Chưa đủ số')), (r.stderr or b)[-900:])
    t.ok('tải lỗi thì còn nút chọn ngày và có Thử lại đúng khoảng ngày', hong.count('data-cs-ngay') == 4 and 'Mất mạng' in hong and 'data-cs-ngay="14">Thử lại' in hong, hong)
    t.ok('màn không lọt NaN, undefined, null', a and not any(x in a + b + hong for x in ('NaN', 'undefined', 'null')))


def _tien(ok, db):
    from crm.nguon import ai_cham as c
    for chu, so in (('giá 289.000đ ạ', [289000]), ('289k một bộ', [289000]), ('289 nghìn', [289000]), ('1tr2', [1200000]), ('1tr25 nhé', [1250000]), ('giá 289 ạ', [289000]), ('tổng là 1.250.000', [1250000]),
                    ('chị 52kg cao 1m58', []), ('còn 50 bộ', []), ('lấy 2 đỏ', []), ('giao 2-3 ngày', []), ('size 38', []), ('', []), (None, [])):
        ok(f'đọc số tiền: {chu}', c.tien(chu) == so, c.tien(chu))
    tin = [{'ben': 'khach', 'chu': 'B12 giá sao em, 150k được không'}, {'ben': 'shop', 'chu': 'Phí giao 25k ạ'}]
    mon = [{'ma': 'B12', 'mau_sac': '', 'size': '', 'so_luong': 2}]
    for cau, ma in (('Chị cao bao nhiêu ạ', 0), ('B12 giá 250.000đ ạ', 1), ('Hai bộ 500k ạ', 1), ('Cả phí giao là 275k ạ', 1), ('B12 giá 199.000đ ạ', 2), ('B15 giá 250k ạ', 2), ('Em để chị 150k nhé', 3), ('B12 250k, giảm còn 99k', 2)):
        ok(f'giá câu soạn: {cau}', c.xet_gia(db, {'goi_y': cau, 'mon': mon}, tin) == ma, c.xet_gia(db, {'goi_y': cau, 'mon': mon}, tin))
    db.execute("UPDATE san_pham SET gia_duyet=0 WHERE ma='B12'")
    ok('giá chưa duyệt thì không coi là khớp', c.xet_gia(db, {'goi_y': 'B12 giá 250k ạ', 'mon': mon}, tin) == 2)
    db.rollback()


def kiem(t):
    ok, ql, s1, q, pos, g = t.ok, t.ql, t.s1, t.sql, GiaGhi(), ChatGia()
    for ma in ('B12', 'B15'):
        for mau in ('Đỏ đô', 'Xanh'):
            for size in ('M', 'L'):
                pos.them_bt(ma, mau, size, ton=50)
    noi_day(t, pos)
    _mo(t, pos, g)
    q("UPDATE san_pham SET gia=250000,gia_duyet=1 WHERE ma='B12'")
    q("UPDATE san_pham SET gia=180000,gia_duyet=1 WHERE ma='B15'")

    # ---------- Quyền, kho trống ----------
    ok('sale không xem được, chưa đăng nhập cũng không', s1.get('chat/so_cham')[0] == 403 and t.la.get('chat/so_cham')[0] == 401)
    ok('khoảng ngày lạ bị từ chối', ql.get('chat/so_cham', ngay=9)[0] == 400 and ql.get('chat/so_cham', ngay='a')[0] == 400)
    st, d = ql.get('chat/so_cham')
    trong = d
    ok('kho chưa có gì thì mẫu 0, không ra tỷ lệ', st == 200 and d['ghi_tu'] == '' and all(x == TRONG for x in (*(d['mon'][k] for k in ('ma', 'mau_sac', 'size', 'so_luong')), *(d['muc'][k] for k in ('nong', 'am', 'nguoi', 'chot')), d['hong'])) and d['soan']['ty_le'] is None, d)

    # ---------- Một lần đọc thật của mã thì ghi một dòng, không có chữ ----------
    ql.post('chat/cai/tai_khoan', khoa=KHOA_TK, chon=['p1'])
    g.noi('h-1', 'Khách Một', (-6, 'k', 'Lấy chị B12 đỏ đô M với mẫu hoa lạ nữa'), giao='nv-1')
    g.tra_ai = lambda chu: {'muc': 'nong', 'chot': True, 'tom_tat': 'CHURIENG', 'goi_y': 'CHURIENG B12 giá 250.000đ ạ', 'mon': [{'ma': 'B12', 'mo_ta': 'x', 'mau': 'đỏ đô', 'size': 'M', 'so_luong': 2}, {'ma': None, 'mo_ta': 'CHURIENG', 'mau': 'CHURIENG', 'size': None, 'so_luong': 1}]}
    ql.post('chat/cai/bat', bat=True)
    ql.post('chat/cai/ai', bat=True, khoa=KHOA_AI)
    ok('AI đọc xong thì có dòng chấm', cho(lambda: q('SELECT COUNT(*) FROM chat_cham')[0][0] == 1, 40), q('SELECT hoi_id,loi FROM chat_ai'))
    r = q('SELECT c.muc,c.chot,c.mon,c.mon_la,c.gia,c.luc=a.luc,c.dot=h.dot_tu FROM chat_cham c JOIN chat_ai a USING(hoi_id) JOIN chat_hoi h ON h.id=c.hoi_id')
    ok('ghi mã, số, mức; đúng giờ của lần đọc', r == [('nong', 1, '[["B12", "Đỏ đô", "M", 2]]', 1, 1, 1, 1)], r)
    ok('không chép chữ của câu soạn, lời khách', 'CHURIENG' not in str(q('SELECT * FROM chat_cham')))
    time.sleep(1.1)
    ok('đọc lại thì thêm dòng, không đè', s1.post('chat/doc_ai', id='h-1')[0] == 200 and q('SELECT COUNT(*) FROM chat_cham')[0][0] == 2)
    n = len(g.ai)
    ql.post('chat/cai/ai', bat=False)
    ql.post('chat/cai/bat', bat=False)
    for b in ('chat_cham', 'chat_ai', 'chat_soan', 'chat_tin', 'chat_hoi', 'chat_ai_ngay'):
        q(f'DELETE FROM {b}')

    # ---------- Dựng lần đọc và đơn ----------
    stt = [0]

    def ca(mon, don, doc=(2, 60), tao=(2, 0), muc='nong', chot=1, them=None, cu=False, noi=False, mon_la=0, so_luong=None, loai='Bán', tt='Chờ giao'):
        """mon: AI ghi. don: dòng trong đơn thật, None là không có đơn. doc, tao: (ngày, phút) trước bây giờ. them: khách nhắn thêm lúc nào."""
        stt[0] += 1
        i, hid, so, dot = stt[0], f'c{stt[0]}', f'09000{70000 + stt[0]}', luc(doc[0], doc[1] + 30)
        cid = oid = None
        if don is not None:
            cid = t.khach(s1, phone=so)
            q("INSERT INTO orders(customer_id,so_luong,loai,subtotal,total,receiver,phone,address,pay,eta,status,created) VALUES(?,?,?,0,0,'','','','COD','',?,?)", cid, sum(m[3] for m in don) if so_luong is None else so_luong, loai, tt, luc(*tao))
            oid = q('SELECT MAX(id) FROM orders')[0][0]
            for m in don:
                q('INSERT INTO don_dong(order_id,ma,mau_sac,size,so_luong,tang) VALUES(?,?,?,?,?,?)', oid, *m[:4], m[4] if len(m) > 4 else 0)
        q("INSERT INTO chat_hoi(id,page_id,loai,sdt,can_tai,dot_tu,khach_luc,cap_nhat,don_id) VALUES(?,'p1','INBOX',?,0,?,?,?,?)", hid, so, dot, luc(*doc), luc(), oid if noi else None)
        if cu:
            q("INSERT INTO chat_ai(hoi_id,luc,den_luc,model,kq) VALUES(?,?,?,'claude-opus-5-6',?)", hid, luc(*doc), luc(*doc), json.dumps({'muc': muc, 'chot': bool(chot), 'mon': [dict(ma=m[0], mau_sac=m[1], size=m[2], so_luong=m[3], mo_ta='') for m in mon]}))
        else:
            q("INSERT INTO chat_cham(hoi_id,luc,den_luc,model,dot,muc,chot,mon,mon_la) VALUES(?,?,?,'claude-opus-5-6',?,?,?,?,?)", hid, luc(*doc), luc(*doc), dot, muc, chot, json.dumps(mon), mon_la)
        if them:
            q("INSERT INTO chat_tin(id,hoi_id,luc,ben,chu) VALUES(?,?,?,'khach','x')", f'm{i}', hid, luc(*them))
        return hid, cid, oid
    A, B = ('B12', 'Đỏ đô', 'M', 1), ('B15', 'Xanh', 'L', 2)
    xem = lambda ngay=30: ql.get('chat/so_cham', ngay=ngay)[1]  # noqa: E731
    gon = lambda d: {k: (d['mon'][k]['dung'], d['mon'][k]['mau']) for k in ('ma', 'mau_sac', 'size', 'so_luong')}  # noqa: E731

    for _ in range(5):
        ca([A], [A])
    ca([A, B], [B, A], noi=True)
    ca([A], [A, ('B15', 'Xanh', 'M', 1, 1)], cu=True)   # quà tặng không tính, lần đọc cũ trong chat_ai vẫn dùng
    d = xem()
    ok('đúng hết thì đếm đúng, dưới 10 đơn chưa ra tỷ lệ', gon(d) == {'ma': (7, 7), 'mau_sac': (8, 8), 'size': (8, 8), 'so_luong': (8, 8)} and d['mon']['ma']['ty_le'] is None and d['mon']['tu_hoi'] == 1, d['mon'])
    ca([A], [B])                                        # sai mã
    ca([A], [('B12', 'Xanh', 'L', 3)])                  # sai màu, size, số lượng
    ca([('B12', '', '', 1)], [A])                       # để trống thì không chấm màu, size
    ca([A], [A], mon_la=1)                              # có món không nhận ra mã thì không phải đúng hết
    d = xem()
    ok('sai mã, màu, size, số lượng đều bị bắt', gon(d) == {'ma': (9, 11), 'mau_sac': (9, 10), 'size': (9, 10), 'so_luong': (10, 11)} and d['mon']['ma']['ty_le'] == 81.8 and d['mon']['size']['ty_le'] == 90.0, d['mon'])

    truoc = gon(d)
    ca([A], [A], doc=(2, 0), tao=(2, 60))
    ok('đọc sau khi đã có đơn thì không tính là đoán đúng', gon(xem()) == truoc and xem()['mon']['bo']['sau_don'] == 1, xem()['mon'])
    ca([A], [A], them=(2, 30))                          # khách nói thêm sau lần đọc
    ca([A], [A], so_luong=5)                            # đơn có hàng chưa khớp mã
    ca([], [A])                                         # AI chưa nêu mã nào
    ca([A], [A], tt='Hủy đơn')
    ca([A], [A], loai='Đổi')
    ca([A], [A], doc=(20, 0), tao=(2, 0))               # đơn lên quá lâu sau lần đọc
    ca([A], [A], them=(1, 0))                           # nhắn sau khi đã lên đơn thì vẫn dùng được
    d = xem()
    ok('mẫu không công bằng thì bỏ và nói lý do', gon(d) == {k: (a + 1, b + 1) for k, (a, b) in truoc.items()} and d['mon']['bo'] == {'sau_don': 1, 'noi_them': 1, 'chua_khop': 1, 'khong_mon': 1}, d['mon'])

    hid, cid, _ = ca([B], [A], doc=(3, 0), tao=(2, 0))  # đọc lại trước đơn: lấy lần gần nhất; sau đơn: không lấy
    for n_, p in ((2, 30), (1, 0)):
        q("INSERT INTO chat_cham(hoi_id,luc,den_luc,model,dot,muc,chot,mon) VALUES(?,?,?,'claude-haiku-5-5',?,'nong',1,?)", hid, luc(n_, p), luc(n_, p), luc(3, 30), json.dumps([A if n_ == 2 else B]))
    d2 = xem()
    ok('một đơn chỉ so với lần đọc gần nhất trước nó', gon(d2)['ma'] == (gon(d)['ma'][0] + 1, gon(d)['ma'][1] + 1), (gon(d), gon(d2)))
    ok('tách theo loại AI, tên dễ đọc', [(m['ten'][:8], m['mau']) for m in d2['mon']['model']] == [('Haiku 5.', 1), ('Opus 5.6', gon(d)['ma'][1])], d2['mon']['model'])
    q("INSERT INTO orders(customer_id,so_luong,loai,subtotal,total,receiver,phone,address,pay,eta,status,created) VALUES(?,1,'Bán',0,0,'','','','COD','','Chờ giao',?)", cid, luc(1, 600))
    q("INSERT INTO don_dong(order_id,ma,mau_sac,size,so_luong) VALUES((SELECT MAX(id) FROM orders),'B12','Đỏ đô','M',1)")
    ok('đơn thứ hai không dùng lại lần đọc đã tính', gon(xem())['ma'] == gon(d2)['ma'], (gon(xem()), gon(d2)))
    ca([A], [A], doc=(10, 60), tao=(10, 0))
    ok('khoảng ngày lọc theo lúc lên đơn', gon(xem(7))['ma'] == gon(d2)['ma'] and gon(xem(14))['ma'][1] == gon(d2)['ma'][1] + 1, (gon(xem(7)), gon(xem(14))))

    # ---------- Mức quan tâm ----------
    for b in ('chat_cham', 'chat_ai', 'chat_tin', 'chat_hoi', 'don_dong', 'orders'):
        q(f'DELETE FROM {b}')
    for i in range(10):
        ca([A], [A] if i < 6 else None, doc=(12, 60), tao=(11, 0))
    ca([], None, doc=(12, 0), muc='nguoi', chot=0)
    ca([], [A], doc=(12, 60), tao=(3, 0), muc='am', chot=0)    # mua sau quá 7 ngày
    ca([A], None, doc=(3, 0))                                 # chưa đủ 7 ngày để biết
    ca([A], [A], doc=(12, 0), tao=(12, 10))                   # đọc sau đơn trong cùng lần hỏi
    ca([A], [A], doc=(12, 60), tao=(11, 0), cu=True)          # lần đọc cũ không đủ căn cứ cho mức
    hid = ca([], None, doc=(13, 0), muc='nguoi', chot=0)[0]   # cùng lần hỏi đọc hai lần: chỉ tính lần cuối
    q("INSERT INTO chat_cham(hoi_id,luc,den_luc,dot,muc) VALUES(?,?,?,?,'am')", hid, luc(12), luc(12), luc(13, 30))
    m = xem()['muc']
    ok('khách nóng có mua thật bao nhiêu, mỗi lần hỏi một mẫu', m['nong'] == m['chot'] == {'dung': 6, 'mau': 10, 'du': 10, 'ty_le': 60.0} and m['am'] == {**TRONG, 'mau': 2} and m['nguoi'] == {**TRONG, 'mau': 1}, m)

    # ---------- Câu soạn, giá, lượt hỏng ----------
    q('UPDATE chat_cham SET gia=1')
    q('UPDATE chat_cham SET gia=2 WHERE hoi_id=?', hid)
    q("UPDATE chat_cham SET gia=3 WHERE muc='nguoi' AND hoi_id<>?", hid)
    tong = q('SELECT COUNT(*) FROM chat_cham')[0][0]
    for i, k in enumerate(['nguyen'] * 20 + ['sua'] * 4 + ['bo'] * 8 + ['thay', 'ngoai', 'nguoi', '']):
        q("INSERT INTO chat_soan(hoi_id,luc,den_luc,kq) VALUES(?,?,'',?)", f's{i}', luc(), k)
    q('INSERT INTO chat_ai_ngay(ngay,lan,loi) VALUES(?,40,3)', luc()[:10])
    q('INSERT INTO chat_ai_ngay(ngay,lan,loi) VALUES(?,500,500)', luc(40)[:10])
    d = xem()
    ok('câu soạn lấy đúng kết quả so với tin đã gửi, cùng ngưỡng với phần đo câu soạn', d['soan'] == {'dung': 24, 'mau': 32, 'du': 30, 'ty_le': 75.0} and ql.get('chat/so_soan')[1]['mau'] == 32, d['soan'])
    ok('giá khớp tính trên câu có giá, số khách nói để riêng', (d['gia']['dung'], d['gia']['mau'], d['gia']['khach_noi']) == (tong - 3, tong - 1, 1), (tong, d['gia']))
    ok('lượt hỏng lấy từ sổ lượt gọi', d['hong'] == {'dung': 3, 'mau': 40, 'du': 10, 'ty_le': 7.5}, d['hong'])

    _man(t, trong, d)

    # ---------- Chỉ đọc ----------
    chu = json.dumps(d, ensure_ascii=False)
    ok('trả về chỉ có số đếm, không có khách, hội thoại', not any(x in chu for x in ('09000', 'Khách', '"c1"', 'hoi_id')), chu)
    c = sqlite3.connect(t.db_path)
    c.row_factory = sqlite3.Row
    chup = lambda: [q(f'SELECT * FROM {b}') for b in ('chat_cham', 'chat_ai', 'chat_soan', 'chat_tin', 'chat_hoi', 'chat_ai_ngay', 'orders', 'don_dong', 'customers')]  # noqa: E731
    from crm.nguon import ai_cham
    truoc, ghi = chup(), c.total_changes
    c.execute('PRAGMA query_only=ON')
    ai_cham.so_cham(c, 30)
    c.execute('PRAGMA query_only=OFF')
    xem()
    ok('xem số không ghi gì vào kho, không gọi AI', chup() == truoc and c.total_changes == ghi and len(g.ai) == n, (len(g.ai), n))
    _tien(ok, c)
    c.close()
