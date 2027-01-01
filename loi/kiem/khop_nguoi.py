"""Số theo từng nhân viên phải cộng lại bằng số của cả đội: khách mới, doanh thu 6 tháng, trung bình đội, phần đơn chưa rõ người bán."""
import json
import os
import re
import shutil
import subprocess

from kiem.toan_canh import goi

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js')
JS = r"""
const [ma, ca] = JSON.parse(process.argv[1]), html = (s, ...v) => String.raw({ raw: s }, ...v), fmt = { tien: n => n + 'đ', so: n => String(n) };
const f = new Function('html', 'fmt', ma + '; return ghiChuaRo;')(html, fmt);
console.log(JSON.stringify(ca.map(a => f(...a).replace(/<[^>]+>/g, ''))));
"""


def _js(ten):
    with open(os.path.join(WEB, ten), encoding='utf-8') as f:
        return f.read()


def kiem(t):
    ok, ql = t.ok, t.ql
    ng = lambda n: t.sql("SELECT date('now','localtime',?)", f'{n:+d} day')[0][0]  # noqa: E731
    dau = ng(0)[:8] + '01'  # mọi số đặt vào hôm nay, để kỳ này và tháng cuối của biểu đồ là một
    ky = dict(tu=dau, den=ng(0))
    for i in range(3, 9):
        ql.post('nhan_vien/luu', name=f'Người {i}', username=f'sale{i}', role='sale', active=True, password=t.mk)
    sale = [r[0] for r in t.sql("SELECT id FROM users WHERE username LIKE 'sale_' ORDER BY username")]
    kh = [t.khach(t.s1) for _ in range(8)]
    t.sql('DELETE FROM tasks')

    def don(k, ai, tien):
        t.sql("""INSERT INTO orders(customer_id,user_id,loai,so_luong,hang,subtotal,total,receiver,phone,address,pay,eta,created)
            VALUES(?,?,'Bán',1,'x',?,?,'A','0900000000','x','COD',?,?)""", k, ai, tien, tien, ng(3), ng(0) + 'T00:00:01')
    for i, s in enumerate(sale[:7]):
        don(kh[i], s, (i + 1) * 100000)
    don(kh[7], None, 5000000)
    # sale8 chỉ xong một việc, không đơn, không gọi, không khách
    t.sql("INSERT INTO tasks(customer_id,owner_id,kind,title,due,status,done_at,created) VALUES(?,?,'goi','x',?,'xong',?,?)", kh[0], sale[7], ng(0), ng(0) + 'T00:00:01', ng(0))

    # ---------- Khách mới ----------
    t.sql('UPDATE customers SET owner_id=?, created=?', sale[0], ng(-400) + 'T08:00:00')
    for k, s in ((kh[0], sale[0]), (kh[1], sale[0]), (kh[2], sale[1])):
        t.sql('UPDATE customers SET created=?, owner_id=? WHERE id=?', ng(0) + 'T00:00:01', s, k)
    o = dict(ky, ttu=ng(-60), tden=ng(-40))
    r, so = goi(t, ['/noi-bo/toan-canh', o], ['/noi-bo/so-ngay', ky])
    moi = {n['id']: (n['khach_moi'], n['khach']) for n in r['nguoi'] if n['id']}
    ok('khách mới của từng người chỉ đếm khách tạo trong kỳ, khách đang giữ vẫn đủ', moi[sale[0]] == (2, 7) and moi[sale[1]] == (1, 1), moi)
    ok('cộng khách mới từng người bằng khách mới của dự án', sum(a for a, _ in moi.values()) == sum(n['khach_moi'] for n in so['ngay'].values()) == 3, (moi, so['ngay']))

    # ---------- Doanh thu 6 tháng ----------
    n = ql.get('bao_cao/nhan_su', **ky)[1]
    dong = {x['id']: x for x in n['thang']['nguoi']}
    ok('biểu đồ 6 tháng: năm người đầu, Người khác và Chưa rõ người bán', len([i for i in dong if i > 0]) == 5 and dong[-2]['name'] == 'Người khác' and dong[-2]['so'][-1] == 300000 and dong[0]['name'] == 'Chưa rõ người bán', n['thang'])
    ok('cộng cột tháng này bằng ô Doanh thu cả đội', sum(x['so'][-1] for x in dong.values()) == n['tong']['doanh_thu'] == 7800000, n['thang'])
    t.sql("UPDATE orders SET created=? WHERE user_id=?", ng(-70) + 'T08:00:00', sale[6])
    t.sql('UPDATE users SET active=0 WHERE id=?', sale[6])
    n = ql.get('bao_cao/nhan_su', **ky)[1]
    ok('người đã nghỉ, kỳ này không có số, vẫn nằm trong Người khác của tháng cũ', sum(sum(x['so']) for x in n['thang']['nguoi']) == 7800000, n['thang'])

    # ---------- Trung bình đội ----------
    m = ql.get('bao_cao/nhan_su', **ky, owner=sale[0])[1]
    ok('trung bình đội: khối so sánh và điểm cuối biểu đồ là một số', (m['tb']['doanh_thu'], m['tb']['lien_he']) == (m['thang'][-1]['tb_doanh_thu'], m['thang'][-1]['tb_lien_he']) and m['tb']['doanh_thu'] == 300000, (m['tb'], m['thang'][-1]))

    # ---------- Ghi chú dưới bảng xếp hạng ----------
    b = ql.get('dashboard', **ky)[1]['nay']
    nn = [x for x in b['theo_sale'] if not x['id']]
    ok('Dashboard và Nhân sự cùng số đơn chưa rõ người bán', [(x['so_don'], x['doanh_thu']) for x in nn] == [(n['chua_ro']['so_don'], n['chua_ro']['doanh_thu'])] == [(1, 5000000)], nn)
    ok('hai màn đều ghi dòng này dưới xếp hạng', 'ghiChuaRo(ds, pos)' in _js('dashboard.js') and 'ghiChuaRo(d.theo_sale)' in _js('bc-tong-quan.js'))
    if not shutil.which('node'):
        return print('  câu ghi chú: CHƯA thử, máy này không có Node')
    ma = re.search(r'^const ghiChuaRo = .*$', _js('dashboard.js'), re.M)[0]
    ca = [[b['theo_sale']], [b['theo_sale'], [{'ten': 'A', 'so_don': 1, 'doanh_thu': 2000000}]], [[x for x in b['theo_sale'] if x['id']]], [[]]]
    r = subprocess.run(['node', '-e', JS, json.dumps([ma, ca])], capture_output=True, text=True, encoding='utf-8', timeout=60)
    kq = json.loads(r.stdout) if r.returncode == 0 else r.stderr[-400:]
    ok('câu ghi chú đúng số, không có phần này thì không hiện', kq == ['Chưa rõ người bán: 5000000đ, 1 đơn. Có trong tổng, không xếp hạng.', 'Chưa rõ người bán: 5000000đ, 1 đơn. Có trong tổng, đã xếp hạng 2000000đ theo tên ghi ở nơi bán.', '', ''], kq)
