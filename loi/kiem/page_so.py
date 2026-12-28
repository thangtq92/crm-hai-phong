"""Số thứ tự Page (page_so.py), doanh thu theo kênh ở màn Đơn hàng, và cách viết tên gọn, tiền gọn trên màn hình (js/ten-gon.js, cần node)."""
import datetime as dt
import json
import os
import shutil
import subprocess
import sys

from .pancake import Gia, don_gia, noi

N, GOC = 60 * 24, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def kiem(t):
    ok, ql = t.ok, t.ql
    gia = Gia()
    don_gia(gia, '0900000101', 3, tao=-9 * N, page_id='pa', account_name='Đồ Lụa Mặc Nhà Cao Cấp - Hiệu Thử', ad_id='111')
    don_gia(gia, '0900000102', 3, tao=-8 * N, page_id='pb', account_name='Lụa Xinh Mỗi Ngày')
    don_gia(gia, '0900000103', 6, tao=-7 * N, page_id='pb', account_name='Lụa Xinh Mỗi Ngày')
    don_gia(gia, '0900000104', 3, tao=-6 * N, page_id='', account_name='Zalo')
    bang = lambda m=ql: {ma: (ten, so) for ma, ten, so in m.get('meta')[1]['page_so']}
    co = bang()  # kênh có sẵn của dự án, nếu có
    lay = noi(t, gia)
    if t.sql('SELECT 1 FROM page_so LIMIT 1'):
        _cap_so(t, gia, lay, bang, co)
    else:
        ok('dự án tự đánh số Page thì lõi không cấp số khác', not co and not bang(), bang())
    if node := shutil.which('node'):
        kq = subprocess.run([node, '-e', _JS], capture_output=True, text=True, encoding='utf-8', cwd=os.path.join(GOC, 'web', 'js'), timeout=60)
        for ten, dung, ct in json.loads(kq.stdout or '[["chạy được js/ten-gon.js", false, %s]]' % json.dumps(kq.stderr[-400:])):
            ok(ten, dung, ct)


def _cap_so(t, gia, lay, bang, co):
    ok, ql = t.ok, t.ql
    b = bang()
    moi_co = {m: v for m, v in b.items() if m not in co}
    ok('mỗi Page một số, số liền nhau từ 1, Zalo không phải Page', sorted(v for _, v in b.values()) == list(range(1, len(co) + 3)) and set(moi_co) == {'pa', 'pb'}, b)

    truoc = {m: v for m, (_, v) in b.items()}
    for q in ({}, {'page': 'pb'}, {'kenh': 'zalo'}, {'tu': '2020-01-01', 'den': '2020-01-02'}):
        ql.get('don', **q)
    ok('lọc đơn thế nào số cũng không đổi', {m: v for m, (_, v) in bang().items()} == truoc)

    don_gia(gia, '0900000105', 3, tao=-20 * N, page_id='p0', account_name='Page Mới Nối Nhưng Đơn Cũ Hơn')
    lay(True)
    b = bang()
    ok('Page thêm sau nhận số tiếp theo, Page cũ giữ số', {m: b[m][1] for m in truoc} == truoc and b['p0'][1] not in truoc.values(), b)

    t.sql("UPDATE don_pos SET page='Lụa Xinh Đổi Tên' WHERE page_id='pb'")
    t.sql("DELETE FROM so_dau WHERE khoa='dau'")
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', 'import sys; sys.path.insert(0, sys.argv[1]); from crm import core; core.mo_db(core.DB_PATH).close()', GOC],
                       capture_output=True, text=True, timeout=60, env={**os.environ, 'CRM_DU_AN': t.du_an, 'CRM_DB': t.db_path})
    ok('mở lại dữ liệu, dựng lại sổ', r.returncode == 0, r.stderr[-400:])
    b = bang()
    ok('dựng lại sổ, đổi tên Page: số giữ nguyên, tên theo tên mới', {m: b[m][1] for m in truoc} == truoc and b['pb'][0] == 'Lụa Xinh Đổi Tên', b)

    s, r = ql.post('mkt/kenh/luu', ten='Lụa Xinh Đổi Tên', nen='facebook')
    ok('kênh Facebook trùng tên Page thì chung số', s == 200 and {so for _, ten, so in r['page_so'] if ten == 'Lụa Xinh Đổi Tên'} == {truoc['pb']}, r)
    s, r = ql.post('mkt/kenh/luu', ten='Nhóm Lụa Mẹ', nen='facebook')
    moi = [so for _, ten, so in r['page_so'] if ten == 'Nhóm Lụa Mẹ']
    ok('kênh Facebook mới nhận số ngay, không trùng Page khác', s == 200 and len(moi) == 1 and moi[0] not in {so for ma, _, so in r['page_so'] if ma in b}, r)
    s, r2 = ql.post('mkt/kenh/luu', id=r['id'], ten='Nhóm Lụa Mẹ Và Bé', nen='facebook')
    ok('đổi tên kênh giữ số', [so for _, ten, so in r2['page_so'] if ten == 'Nhóm Lụa Mẹ Và Bé'] == moi, r2)
    s, r3 = ql.post('mkt/kenh/luu', ten='Kênh Lụa', nen='tiktok')
    ok('kênh không phải Facebook thì không cấp số', s == 200 and len(r3['page_so']) == len(r2['page_so']), r3)

    s, r4 = ql.post('mkt/kenh/luu', ten='Page 40 - Lụa Thêu Tay', nen='facebook')
    ok('tên đã ghi sẵn "Page 40" thì dùng đúng số 40', s == 200 and [so for _, ten, so in r4['page_so'] if ten == 'Page 40 - Lụa Thêu Tay'] == [40], r4)

    for i, ma in enumerate(('pc', 'pd')):
        t.sql("INSERT OR REPLACE INTO pos_nguon(shop,id,ten) VALUES('77',?,'Nhóm Lụa Mẹ Và Bé')", ma)
        don_gia(gia, f'090000011{i}', 3, tao=-(5 - i) * N, page_id=ma, account_name='Nhóm Lụa Mẹ Và Bé')
    lay(True)
    b2 = bang()
    ok('hai Page khác mã trùng tên một kênh: một Page chung số với kênh, Page kia có số riêng', moi[0] in (b2['pc'][1], b2['pd'][1]) and b2['pc'][1] != b2['pd'][1], b2)

    d = ql.get('don')[1]
    kenh = {k['ma']: (k['so'], k['tien']) for k in d['loc_moi']['kenh']}
    con = {}
    for (k, tien) in t.sql("SELECT x, SUM(total) FROM (SELECT json_extract(n.khoa,'$[9]') x, s.total, json_extract(n.khoa,'$[0]') tt FROM don_so s JOIN don_nhom n ON n.id=s.nhom) WHERE tt NOT IN('Hủy đơn','Hoàn hàng') GROUP BY x"):
        con[k] = tien
    ok('mỗi kênh kèm doanh thu, không tính đơn hủy, cộng lại bằng doanh thu cả màn', {k: v[1] for k, v in kenh.items() if v[1]} == con and sum(v[1] for v in kenh.values()) == d['tinh']['doanh_thu'] > 0, (kenh, con, d['tinh']))
    x = d['ds'][0]
    ok('đơn trả kèm mã Page', all('page_ma' in o for o in d['ds']) and any(o['page_ma'] == 'pa' for o in d['ds']), x)
    r = ql.get('pos/ban/bang', chieu='page', tu=str(dt.date.today() - dt.timedelta(days=30)), den=str(dt.date.today() + dt.timedelta(days=1)))[1]['ds']
    ok('báo cáo Nguồn bán theo Page kèm mã, tên vẫn đủ', any((g['page'], g['ten']) == ('pb', 'Lụa Xinh Đổi Tên') for g in r), r)


_JS = r"""
const fs = require('fs'), vm = require('vm'), nghe = () => {};
const c = { console, addEventListener: nghe, document: { addEventListener: nghe }, matchMedia: () => ({ matches: false }), camUng: () => false };
c.window = c; c.App = { meta: { du_an: { ten: 'Hiệu Thử' }, page_so: [['pa', 'Đồ Lụa Mặc Nhà Cao Cấp - Hiệu Thử', 1], ['pb', 'Lụa Xinh', 2], ['kenh:4', 'Lụa Mẹ Và Bé Mọi Nhà', 3]] } };
vm.createContext(c);
const lay = (t, dau, cuoi) => t.slice(t.indexOf(dau), t.indexOf(cuoi));
const core = fs.readFileSync('core.js', 'utf8'), bd = fs.readFileSync('bieu-do.js', 'utf8');
vm.runInContext(lay(core, 'class An', 'const $'), c); vm.runInContext("const fmt = { tien: n => (n || 0).toLocaleString('vi-VN') + 'đ' };", c);
vm.runInContext(lay(bd, 'const tienGon', '  const DANG') + ';this.gon = tienGon; this.the = tienThe', c);
vm.runInContext(fs.readFileSync('ten-gon.js', 'utf8'), c);
const A = c.App, ra = [], so = (ten, co, mong) => ra.push([ten, JSON.stringify(co) === JSON.stringify(mong), co]);
so('tiền gọn đúng ví dụ của chủ dự án', [1400000, 140000, 14000000, 1250000000, 9000, 0].map(n => c.the(n)), ['1,4tr', '140k', '14tr', '1,3 tỷ', '9.000đ', '0đ']);
so('tên dài rút còn hai chữ, tên ngắn giữ nguyên', ['Đồ Lụa Mặc Nhà Cao Cấp - Hiệu Thử', 'Lụa Xinh', 'Hiệu Thử - Váy Ngủ Hai Dây Lụa', ''].map(A.tenGon), ['Đồ Lụa…', 'Lụa Xinh', 'Váy Ngủ…', '']);
const g = A.tenGonDs(['Đồ Lụa Mặc Nhà Cao Cấp', 'Đồ Lụa Trung Niên Cao Cấp', 'Váy Ngủ Hai Dây']);
so('hai tên khác nhau không ra cùng một chữ', [g('Đồ Lụa Mặc Nhà Cao Cấp'), g('Đồ Lụa Trung Niên Cao Cấp'), g('Váy Ngủ Hai Dây')], ['Đồ Lụa Mặc…', 'Đồ Lụa Trung…', 'Váy Ngủ…']);
const h = A.tenGonDs(['Lụa Thêu Tay Hà Nội - Kho Một', 'Lụa Thêu Tay Hà Nội - Kho Hai']);
so('chỉ khác phần đuôi thì ghi đủ', h('Lụa Thêu Tay Hà Nội - Kho Hai'), 'Lụa Thêu Tay Hà Nội - Kho Hai');
so('Page theo mã, theo tên, theo "Page 1" ghi sẵn', [A.tenPage('Đồ Lụa Mặc Nhà Cao Cấp - Hiệu Thử', 'pa'), A.tenPage('đồ lụa mặc nhà cao cấp - hiệu thử'), A.tenPage('Page 1'), A.tenPage('Lụa Mẹ Và Bé Mọi Nhà'), A.tenPage('Page 9'), A.tenPage('Page 5', '', 'Lụa Thêu Tay')], ['Page1 - Đồ Lụa', 'Page1 - đồ lụa', 'Page1 - Đồ Lụa', 'Page3 - Lụa Mẹ', 'Page9', 'Page5 - Lụa Thêu Tay']);
so('Page chưa có số thì ghi đủ tên, hai Page na ná vẫn phân biệt được', ['Đồ Lụa Trung Niên Cao Cấp', 'Đồ Lụa Cho Bé Mọi Nhà'].map(x => A.tenPage(x)), ['Đồ Lụa Trung Niên Cao Cấp', 'Đồ Lụa Cho Bé Mọi Nhà']);
A.datPage(['Đồ Lụa Trung Niên Cao Cấp', 'Đồ Lụa Cho Bé Mọi Nhà']);
so('màn đã khai danh sách Page thì tên rút gọn, vẫn khác nhau', ['Đồ Lụa Trung Niên Cao Cấp', 'Đồ Lụa Cho Bé Mọi Nhà'].map(x => A.tenPage(x)), ['Đồ Lụa Trung…', 'Đồ Lụa Cho…']);
const p = String(A.oPage('Đồ Lụa Mặc Nhà Cao Cấp - Hiệu Thử', 'pa'));
so('tên đầy đủ của Page luôn nằm kèm', p.includes('title="Page1 - Đồ Lụa Mặc Nhà Cao Cấp - Hiệu Thử"') && p.includes('data-du'), true);
const co = (t, o) => { const s = String(A.oNguon(t, o)); return [/aria-label="([^"]*)"/.exec(s)?.[1] || '', s.replace(/<svg.*?<\/svg>/g, '').replace(/<[^>]+>/g, '')]; };
so('nền tảng quen: chỉ còn logo, tên nằm ở phần đọc', [co('Ads Facebook', { ma: 'ads_fb' }), co('Zalo OA')], [['Ads Facebook', ''], ['Zalo OA', '']]);
so('nguồn không có logo riêng thì hình kèm tên', co('Tự nhiên', { ma: 'tu_nhien' }), ['Tự nhiên', 'Tự nhiên']);
const hai = ['Facebook Ads', 'Facebook tự tìm'];
so('hai nguồn chung logo thì kèm phần tên khác nhau', hai.map(x => co(x, { ds: hai })), [['Facebook Ads', 'Ads'], ['Facebook tự tìm', 'Tự tìm']]);
so('tên lạ vẫn hiện tên, không mất', co('Hội chợ Xuân'), ['', 'Hội chợ Xuân']);
so('tên có dấu ngoặc nhọn không thành mã', String(A.oNguon('zalo <img src=x>')).includes('<img'), false);
process.stdout.write(JSON.stringify(ra));
"""
