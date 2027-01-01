"""Số trên ô phải bằng bảng, biểu đồ, tệp xuất bên dưới, ở báo cáo Sản phẩm và Doanh số."""
import json
import os
import re
import shutil
import subprocess

from .bc_doanh_so import ng

JS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js')


def doc(ten):
    with open(os.path.join(JS, ten), encoding='utf-8') as f:
        return f.read()


def node(ma, *vao):
    r = subprocess.run([shutil.which('node'), '-e', ma, *(json.dumps(v) for v in vao)], capture_output=True, text=True, encoding='utf-8', timeout=60)
    if r.returncode:
        raise RuntimeError(r.stderr[-800:])
    return json.loads(r.stdout)


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    ky = dict(tu=ng(-6), den=ng(0))
    a, b = t.khach(), t.khach()

    def don(c, dong=(('goi', 1),), luc=-1, tien=320000, pay='COD'):
        t.sql("INSERT INTO orders(customer_id,user_id,subtotal,total,receiver,phone,address,pay,eta,status,created) VALUES(?,?,?,?,'x','0900000001','x',?,?,'Chờ giao',?)", c, t.id1, tien, tien, pay, ng(3), ng(luc) + 'T08:00:00')
        i = t.sql('SELECT MAX(id) FROM orders')[0][0]
        for ma, n in dong:
            t.sql('INSERT INTO don_dong(order_id,ma,so_luong,gia) VALUES(?,?,?,?)', i, ma, n, tien)
    don(a)
    don(b, ())                               # đơn không ghi món nào
    don(b, (('xit', 1),), -8)                # kỳ trước
    ql.post('su_co/tao', customer_id=a, product='Nhiều sản phẩm', occurred=ng(0), severity='Nhẹ', description='rát')
    x = ql.get('bao_cao/san_pham', **ky)[1]
    p = x['tong']['nay']
    ok('biểu đồ cộng lại bằng ô Tiền hàng', sum(c[1] for d in x['ngay'] for c in d[1:]) == p['tien'] == 640000, (x['sp'], p))
    ok('cột thêm gọi đúng tên, không quá 5 cột', x['sp'][-1][:2] == ['*', 'Chưa ghi mã'] and len(x['sp']) <= 5, x['sp'])
    ok('kiểu mua cộng lại bằng số đơn', sum(r['so_don'] for r in x['kieu']) == p['so_don'] == 2 and x['kieu'][2]['ten'] == 'Một loại' and x['kieu'][3]['so_don'] == 1, x['kieu'])
    ok('số mã có bán không gồm mã chỉ bán kỳ trước, dòng chưa ghi mã', x['ma_ban'] == 1 < x['so_ma'], (x['ma_ban'], x['so_ma']))
    if t.kb.get('ma') == 'an-cung':
        for i in range(3):  # đủ 5 mã và có dòng chưa ghi mã: vẫn 5 cột
            t.sql("INSERT INTO san_pham(ma,ten,gia,gia_duyet) VALUES(?,?,100000,1)", f'them{i}', f'Món thêm {i}')
            don(a, ((f'them{i}', 1),), tien=100000)
        y = ql.get('bao_cao/san_pham', **ky)[1]
        ok('từ 5 mã trở lên: 4 mã và Khác, vẫn cộng đủ', len(y['sp']) == 5 and y['sp'][-1][1] == 'Khác' and sum(c[1] for d in y['ngay'] for c in d[1:]) == y['tong']['nay']['tien'] == 940000, y['sp'])
    if shutil.which('node'):
        s = doc('bc-san-pham.js')
        cau = s[s.index('const suCo = '):]
        ds = node('const d=JSON.parse(process.argv[1]);' + cau[:cau.index('\n')] + 'console.log(JSON.stringify(suCo))', x)
        ok('một sự cố chỉ hiện một dòng, cộng lại bằng ô Sự cố', sum(r['so'] for r in ds) == p['su_co'] == 1 and len(ds) == 1, ds)

    # ---------- Đơn chưa thu: bảng, tệp xuất ----------
    t.sql("""WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM n WHERE i<1005)
        INSERT INTO orders(customer_id,user_id,subtotal,total,receiver,phone,address,pay,eta,status,created) SELECT ?,?,1000,1000,'x','0900000001','x','Chuyển khoản',?,'Chờ giao',? FROM n""", a, t.id1, ng(0), ng(0) + 'T01:00:00')
    lay = lambda m=ql, **k: m.get('bao_cao/doanh_so', **{**ky, **k})  # noqa: E731
    n = lay()[1]['no']
    trang = [lay(no_trang=i)[1] for i in (1, 2, 3)]
    ok('bảng có tối đa 100 đơn, ô ghi đủ số', (n['so'], n['tien'], len(n['ds'])) == (1005, 1005000, 100), (n['so'], len(n['ds'])))
    ok('các trang không trùng, không sót, trang đầu bắt đầu như bảng', [list(x) for x in trang] == [['no']] * 3 and trang[0]['no']['ds'][:100] == n['ds'] and [len(x['no']['ds']) for x in trang] == [1000, 5, 0] and len({d['id'] for x in trang for d in x['no']['ds']}) == 1005)
    ok('số trang sai bị từ chối', [lay(no_trang=v)[0] for v in ('0', '-1', 'x', '999999')] == [400] * 4)
    ok('sale: chỉ đơn mình bán, không xem được của người khác', lay(s1, no_trang=1)[1]['no']['so'] == 1005 and lay(t.s2, no_trang=1, owner=t.id1)[1]['no']['so'] == 0 and lay(t.la, no_trang=1)[0] == 401)
    if shutil.which('node'):
        s = doc('bc-doanh-so.js')
        dong = re.search(r'const noDu = .*', s)[0]
        ma = ("const [d, tra] = process.argv.slice(1).map(JSON.parse), st = {owner: ''}, api = { _layMoi: async u => tra[+new URL('http://x' + u).searchParams.get('no_trang') - 1] };"
              + dong + "noDu().then(ds => console.log(JSON.stringify(ds.map(r => r.id))));")
        gon = lambda no: no | {'ds': [{'id': d['id']} for d in no['ds']]}  # dòng lệnh Node có hạn  # noqa: E731
        ds = node(ma, dict(tu=ky['tu'], den=ky['den'], no=gon(n)), [{'no': gon(x['no'])} for x in trang])
        ok('tệp Excel có đủ mọi đơn, cộng lại bằng ô Chưa thu', len(ds) == len(set(ds)) == n['so'], len(ds))
        ok('nút xuất dùng danh sách đủ', re.search(r"no: \['don-chua-thu', COT_NO, noDu,", s) is not None)
