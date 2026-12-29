"""Gọi khách từ số điện thoại và biểu tượng sau tên: chạy đúng mã trên màn (core.js) trong Node. Khách không liên hệ thì không có nút, chọn cách gọi thì vẫn báo chỗ ghi kết quả."""
import json
import os
import re
import shutil
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THU = r"""
const kq = {}, k = { ten: 'Lan "A"', id: 7, viec: 9 }, S = '0900000001';
kq.so = String(soMang(S, k)); kq.ten = String(tenGoi(html`<b>Lan</b>`, S, k)); kq.chu = String(soMang(S)); kq.trong = String(soMang('', k));
kq.dnc = [soMang(S, { ...k, dnc: 1 }), tenGoi('Lan', S, { ...k, dnc: 1 })].map(String); kq.che = [soMang('0900***001', k), soMang('09001', k)].map(String); kq.khongQuyen = String(tenGoi('Lan', S, false));
kq.hai = [soMang('0900000001 / 0900000002', k), tenGoi('Lan', '0900000001, 0900000002', k)].map(String);
kq.gon = ['+84900000001', '84900000001', '0900 000 001', '+66900000001'].map(soGon);
let ds; const phat = [], mo = [], chep = [], location = { href: '' }, open = (...a) => mo.push(a), nut = { isConnected: true, dispatchEvent: e => phat.push(e.detail) };
class CustomEvent { constructor(t, o) { this.type = t; Object.assign(this, o); } }
const App = { menu: (n, d) => { ds = d; }, chep: s => chep.push(s), /*BANG*/ };
App.bangGoi({ ...nut, dataset: { goiSo: S, goiK: '7', goiV: '9' } }); kq.muc = ds.map(x => x.ten); kq.truoc = [phat.length, mo.length, location.href];
ds[0].lam(); ds[1].lam(); ds[2].lam(); Object.assign(kq, { phat, mo, chep, tel: location.href });
App.bangGoi(nut, { goiSo: S }); ds[0].lam(); kq.phatThem = phat.length;
console.log(JSON.stringify(kq));
"""


def _doc(*p):
    with open(os.path.join(*p), encoding='utf-8') as f:
        return f.read()


def kiem(t):
    ok, js = t.ok, os.path.join(ROOT, 'web', 'js')
    core = _doc(js, 'core.js')
    con = [f for d in (js, os.path.join(t.du_an, 'web', 'js')) if os.path.isdir(d) for f in sorted(os.listdir(d)) if f.endswith('.js') and re.search(r'href="tel:', _doc(d, f))]
    ok('mọi chỗ gọi khách đều qua bảng chọn, không còn đường gọi riêng', not con, con)
    phim = re.search(r"'keydown', 'tr\[data-id\]', \(tr, e\) => \{(.*)", _doc(js, 'bc-khach-hang.js'))[1]
    ok('danh sách khách sau con số: phím Enter ở nút gọi không mở hồ sơ thay cho bảng chọn', 'e.target === tr' in phim, phim)
    cid = t.khach(t.s1)
    t.sql('UPDATE customers SET dnc=1 WHERE id=?', cid)
    ds = t.ql.get('khach')[1]['ds']
    ok('danh sách khách có dấu không liên hệ để màn bỏ nút gọi', next(c for c in ds if c['id'] == cid)['dnc'] == 1, ds[:1])
    node = shutil.which('node') or next((p for p in (r'C:\Program Files\nodejs\node.exe',) if os.path.isfile(p)), None)
    if not node:
        return print('  Bảng chọn cách gọi: CHƯA thử phần trên màn, máy này không có Node')
    dau, bang = core[:core.index('/* Bắt trước dòng')], re.search(r'\n  (bangGoi\(.*?\n  \}),', core, re.S)[1]
    r = subprocess.run([node, '-'], input='const document = {}, addEventListener = () => {};' + dau + "const icon = k => '';" + THU.replace('/*BANG*/', bang), capture_output=True, text=True, encoding='utf-8', timeout=60)
    ok('chạy được mã trên màn', r.returncode == 0, r.stderr[-500:])
    k = json.loads(r.stdout) if r.returncode == 0 else {}
    if not k:
        return
    ok('số là nút bấm, in đậm, có tên cho trình đọc màn hình', all(c in k['so'] for c in ('<button', 'type="button"', 'aria-haspopup="menu"', '<strong class="so-dt">0900 000 001', 'data-goi-k="7"', 'data-goi-v="9"', 'aria-label="Gọi Lan &quot;A&quot;, số 0900 000 001"')), k['so'])
    ok('biểu tượng gọi nằm ngay sau tên', re.search(r'<b>Lan</b><button class="nut-goi"', k['ten']), k['ten'])
    ok('chỗ chỉ xem số vẫn là chữ, không có số thì trống', '<button' not in k['chu'] and k['trong'] == '', k['chu'])
    ok('khách không liên hệ, số bị che, người không có quyền: không có nút gọi', not any('data-goi-so' in x for x in [*k['dnc'], *k['che'], k['khongQuyen']]) and '0900 000 001' in k['dnc'][0], [k['dnc'], k['che']])
    ok('ô ghi hai số thì hiện nguyên chữ, không dính liền thành một số để gọi', not any('data-goi-so' in x for x in k['hai']) and '0900000001 / 0900000002' in k['hai'][0], k['hai'])
    ok('số có mã nước được đưa về dạng gọi được', k['gon'] == ['0900000001'] * 3 + ['+66900000001'], k['gon'])
    ok('bảng chọn đủ ba mục, chưa bấm thì chưa đưa số đi đâu', k['muc'] == ['Gọi 0900 000 001', 'Mở Zalo để gọi', 'Chép số'] and k['truoc'] == [0, 0, ''], k['muc'])
    ok('gọi máy, mở Zalo, chép số đúng số, Zalo không biết trang đang mở', k['tel'] == 'tel:0900000001' and k['mo'] == [['https://zalo.me/0900000001', '_blank', 'noopener,noreferrer']] and k['chep'] == ['0900000001'], k)
    ok('gọi và mở Zalo báo đúng khách, đúng việc để ghi kết quả; chép số thì không', k['phat'] == [dict(id=7, viec=9)] * 2 and k['phatThem'] == 2, k['phat'])
