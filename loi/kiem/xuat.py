"""Xuất đơn hàng, bảng báo cáo ra .xlsx: đúng bộ lọc, đúng cột, đúng quyền, nhớ cột."""
import io
import json
import os
import re
import shutil
import subprocess
import zipfile
from xml.etree import ElementTree as ET

from crm import quyen

N = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'


def doc(f):
    """[[ô]] của tệp: chữ là str, số là float."""
    z = zipfile.ZipFile(io.BytesIO(f))
    for t in z.namelist():
        ET.fromstring(z.read(t))
    x = z.read('xl/worksheets/sheet1.xml').decode()
    return [[''.join(c.itertext()) if c.get('t') else float(c[0].text) if len(c) else None for c in r] for r in ET.fromstring(x).iter(N + 'row')], x


# Trang giả cho xuat.js: mở hộp xuất, bấm tải với mọi cột, in lại đúng thứ đã gửi lên máy chủ
GIA = r"""
const vm = require('vm'), fs = require('fs'), App = { toast() {}, co: () => true, modal: m => { App.m = m; return {}; } }; let gui;
const html = () => '', $ = () => ({ checked: false }), $$ = () => [], rong = () => {};
vm.runInNewContext(fs.readFileSync(process.argv[2], 'utf8'), { App, html, $, $$, on: rong, ve: rong, icon: rong, fmt: { so: String }, GOC: '', setTimeout: rong, homNay: () => '',
  api: { get: async () => ({ rieng: null, chung: null }), post: async () => ({}) }, URL: { createObjectURL: () => '', revokeObjectURL: rong }, document: { createElement: () => ({ click: rong }) },
  fetch: async (d, t) => { gui = JSON.parse(t.body); return { ok: true, blob: async () => '' }; } });
(async () => {
  await App.xuatBang({ ma: 'thu', ky: '', cot: [{ ten: 'Tên', csv: r => r.a }, { ten: 'Tên', csv: r => r.b }, { ten: 'Tên (2)', csv: r => r.c }, { v: r => r.d }], ds: [{ a: 'x', b: 2, c: 3, d: null }] });
  await App.m.luu(); console.log(JSON.stringify([gui.cot, gui.dong]));
})();
"""


def kiem_js(ok):
    web = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js')
    chu = [f for f in sorted(os.listdir(web)) if f.endswith('.js') and re.search(r'csv: r => [^}]*?fmt\.(pt|so|tien)\(', open(os.path.join(web, f), encoding='utf-8').read())]
    ok('cột số trong tệp không xuất dạng chữ', not chu, chu)
    if shutil.which('node'):
        r = subprocess.run(['node', '-', os.path.join(web, 'xuat.js')], input=GIA, capture_output=True, text=True, encoding='utf-8', timeout=60)
        ok('cột trùng tên không đè mất nhau', r.returncode == 0 and json.loads(r.stdout or '0') == [['Tên', 'Tên (2)', 'Tên (2) (2)', 'Mục'], [['x', 2, 3, None]]], r.stdout + r.stderr[-300:])


def kiem(t):
    kiem_js(t.ok)
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    a, b, c = (t.khach(name=n) for n in ('Xuất Một', '=HYPERLINK("x")', 'Xuất Ba'))
    oa, ob = t.don(a)[1]['id'], t.don(b, goi=1, xa=0, xit=0, pay='Chuyển khoản')[1]['id']
    ql.post('khach/giao', ids=[c], owner_id=t.id2)
    oc = t.don(c, s2)[1]['id']
    t.giao(ob, st='Hủy đơn', reason='đổi ý')
    xuat = lambda m=ql, cot='id,created,name,phone,total', **q: m.get('don/xuat_bang', cot=cot, **q)

    # Tệp đúng dữ liệu
    st, f = xuat()
    d, tho = doc(f)
    ok('tên cột đúng thứ tự đã chọn', st == 200 and d[0] == ['Mã đơn', 'Ngày lên đơn', 'Khách hàng', 'Số điện thoại', 'Tổng tiền'], d[:1])
    ds = ql.get('don')[1]
    ok('đủ đơn, cùng thứ tự với màn', [int(r[0]) for r in d[1:]] == [o['id'] for o in ds['ds']] and len(d) == ds['tong'] + 1, d)
    ok('tiền, ngày là số thật; số điện thoại là chữ, còn số 0 đầu', all(isinstance(r[4], float) and isinstance(r[1], float) and r[1] > 45000 and isinstance(r[3], str) and r[3][0] == '0' for r in d[1:]), d[1:])
    ok('tên có dấu = không thành công thức', '<f>' not in tho and any(r[2].startswith('=') for r in d[1:]))
    ok('hàng đầu đứng yên, có nút lọc', 'state="frozen"' in tho and f'<autoFilter ref="A1:E{len(d)}"/>' in tho)
    ok('đổi thứ tự, bớt cột', doc(xuat(cot='total,id')[1])[0][0] == ['Tổng tiền', 'Mã đơn'])
    ma = lambda **q: {int(r[0]) for r in doc(xuat(cot='id', **q)[1])[0][1:]}
    ok('theo bộ lọc của màn', (ma(status='Hủy đơn'), ma(q='xuat ba'), ma(owner=t.id2), ma(khach=a)) == ({ob}, {oc}, {oc}, {oa}))
    ok('xếp theo tiền như màn', [int(r[0]) for r in doc(xuat(cot='id', xep='tien')[1])[0][1:]] == [o['id'] for o in ql.get('don', xep='tien')[1]['ds']])
    ok('không có đơn khớp thì báo', xuat(q='không ai tên này')[0] == 400)
    ok('cột lạ, không chọn cột, bộ lọc lạ', [xuat(cot=x)[0] for x in ('', 'matkhau', 'id,pw')] == [400] * 3 and xuat(loc='x')[0] == 400)
    het = [x['k'] for x in ql.get('xuat/cot', bang='don')[1]['cot']]
    h, _ = doc(xuat(cot=','.join(het))[1])
    ok('xuất được mọi cột', len(h[0]) == len(het) and all(len(r) == len(het) for r in h), h[0])

    # Quyền
    ok('chưa được bật thì không xuất, không xem cột', [m('xuat/cot', bang='don')[0] for m in (s1.get,)] + [xuat(s1)[0], s1.post('xuat/bang', ten='x', cot=['A'], dong=[[1]])[0], s1.post('xuat/cot', bang='don', chon=['id'])[0]] == [403] * 4)
    q0 = t.sql("SELECT quyen FROM vai_tro WHERE id='sale'")[0][0]
    cu = json.loads(q0)
    st, r = ql.post('vai_tro/luu', id='sale', ten='Nhân viên sale', quyen=[*cu, 'xuat_bc'])
    ok('quản lý bật ở Phân quyền là dùng được ngay', st == 200 and xuat(s1, cot='id')[0] == 200, r)
    ok('sale chỉ xuất đơn khách mình', {int(r[0]) for r in doc(xuat(s2, cot='id')[1])[0][1:]} == {oc} and {int(r[0]) for r in doc(xuat(s2, cot='id', owner=t.id1)[1])[0][1:]} == {oc})
    k = {x['k'] for x in s1.get('xuat/cot', bang='don')[1]['cot']}
    ok('không có quyền xuất khách: không thấy và không lấy được cột tên, số điện thoại, địa chỉ, ghi chú', not k & {'name', 'receiver', 'phone', 'address', 'note'} and all(xuat(s1, cot='id,' + x)[0] == 403 for x in ('name', 'receiver', 'phone', 'address', 'note')))
    ok('sale không đặt được mặc định chung', s1.post('xuat/cot', bang='don', chon=['id'], chung=True)[0] == 403)

    # Nhớ cột
    nho = lambda m=ql, b='don': (lambda d: (d['rieng'], d['chung']))(m.get('xuat/cot', bang=b)[1])
    ok('ban đầu chưa nhớ gì', nho() == (None, None))
    s1.post('xuat/cot', bang='don', chon=['total', 'id'], bo=['hang'])
    ok('nhớ riêng từng người', nho(s1) == ({'chon': ['total', 'id'], 'bo': ['hang']}, None) and nho() == (None, None))
    ok('quản lý đặt mặc định chung', ql.post('xuat/cot', bang='don', chon=['id', 'total'], bo=[], chung=True)[0] == 200 and nho() == (None, {'chon': ['id', 'total'], 'bo': []}) and nho(s1)[0]['chon'] == ['total', 'id'])
    s1.post('xuat/cot', bang='don', chon=[])
    ok('bỏ lựa chọn riêng thì về mặc định chung', nho(s1) == (None, {'chon': ['id', 'total'], 'bo': []}))
    ok('chặn dữ liệu lạ', [ql.post('xuat/cot', **x)[0] for x in (dict(bang='../x', chon=['a']), dict(bang='don', chon='abc'), dict(bang='don', chon=[1]), dict(bang='don', chon=['x' * 101]), dict(bang='don', chon=[], chung=True))] == [400] * 5)
    for i in range(85):
        s1.post('xuat/cot', bang=f'b{i}', chon=['a'])
    ok('mỗi người nhớ có hạn', t.sql('SELECT COUNT(*) FROM settings WHERE key LIKE ?', f'xuat_cot:{t.id1}:%')[0][0] == 80)

    # Bảng báo cáo
    st, f = ql.post('xuat/bang', ten='nguồn', cot=['Nguồn', 'Tiền', 'Tỷ lệ'], dong=[['=1+1', 1500000, 12.5], ['Zalo', None, 0]])
    d, tho = doc(f)
    ok('bảng báo cáo ra .xlsx, số là số', st == 200 and d == [['Nguồn', 'Tiền', 'Tỷ lệ'], ['=1+1', 1500000.0, 12.5], ['Zalo', None, 0.0]] and '<f>' not in tho, d)
    ok('bảng sai dạng thì báo', [ql.post('xuat/bang', **x)[0] for x in (dict(cot=['A'], dong=[]), dict(cot=[], dong=[[1]]), dict(cot=['A'], dong=[[1, 2]]), dict(cot=['A'], dong=[[{}]]), dict(cot=['A'], dong='x'), dict(cot=['A'], dong=[[1]] * 5001))] == [400] * 6)
    nk = [r[0] for r in t.sql("SELECT chi_tiet FROM nhat_ky WHERE viec='Xuất báo cáo'")]
    ok('có nhật ký, nói rõ tệp có thông tin khách', any(re.search('có thông tin khách', n) for n in nk) and any('nguồn' in n for n in nk) and any('khách' not in n for n in nk), nk[:4])

    # Vai trò sẵn có
    ok('giám đốc có sẵn quyền, không có quyền xuất khách', 'xuat_bc' in quyen.CO_SAN['giam_doc'][2] and 'xuat_bc' not in quyen.CO_SAN['sale'][2])
    db = t.sql('SELECT id,quyen FROM vai_tro WHERE id=?', 'giam_doc')
    ok('dữ liệu có vai trò giám đốc được bật', not db or 'xuat_bc' in json.loads(db[0][1]))
