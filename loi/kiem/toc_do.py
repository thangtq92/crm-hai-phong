"""Giao diện gộp và nén, bộ nhớ đệm trình duyệt, nhiều người đọc ghi cùng lúc."""
import datetime as dt
import gzip
import http.client
import json
import os
import re
import sqlite3
from concurrent.futures import ThreadPoolExecutor

from crm import du_an, giao_dien, goi

# Cỡ gói đầu sau nén, tính bằng nghìn byte: số đo 27/12 cộng 10%. Vượt thì chuyển phần ít dùng sang gói tải sau (SAU trong giao_dien.py) trước khi nghĩ tới nâng số
GOI_DAU, GOI_CHAT, GOI_RIENG = 245, 29, 24  # phần chung; thêm khi dự án có hộp chat; thêm khi dự án có tệp riêng

NAY = dt.date.today()


def _lay(t, p, **dau):
    c = http.client.HTTPConnection('127.0.0.1', t.port, timeout=20)
    c.request('GET', p, headers=dau)
    r = c.getresponse()
    d = r.read()
    c.close()
    return r.status, d, r


def kiem(t):
    st, d, r = _lay(t, '/')
    trang = d.decode()
    js = re.findall(r'<script src="(/goi/[^"]+\.js)"', trang)
    css = re.findall(r'href="(/goi/[^"]+\.css)"', trang)
    t.ok('trang chỉ còn css màn, css đuôi, gói nền, gói màn và mã dự phòng', st == 200 and len(css) == 2 and f'href="{css[1]}" data-duoi' in trang and len(js) == 3 and '<script src="/js/' not in trang, (css, js))
    t.ok('trang luôn hỏi lại máy chủ, giữ CSP', r.getheader('Cache-Control') == 'no-cache' and "default-src 'self'" in r.getheader('Content-Security-Policy'))
    goc = giao_dien._doc('index.html')
    tep, noi = giao_dien._JS.findall(goc), {}
    for g in js[:2]:  # màn ít dùng nằm ở gói tải sau: gói đầu chỉ có dòng khai báo trỏ tới gói đó
        noi[g] = _lay(t, g)[1].decode()
    sau = sorted(set(re.findall(r"'(/goi/\w+\.js)'\);", noi[js[1]])))
    for g in sau:
        noi[g] = _lay(t, g)[1].decode()
    giao_dien.trang()
    vt = {g: giao_dien._bo.trong[g] for g in noi}  # máy chủ thử chạy cùng mã nên tên gói trùng nhau
    lo = [g for g, chu in noi.items() if re.search(r'/js/[\w-]+\.js \*/|sourceMappingURL|(?m:^\s*(?://|/\*(?!!)))', chu)]
    t.ok('gói không còn chú thích, tên tệp gốc, có dòng bản quyền', not lo and all('/*! ©' in chu[:60] for chu in noi.values()), lo)
    t.ok('có gói tải sau, gói nào cũng tải được', sau and all(vt[g] for g in sau), sau)
    t.ok('js: đủ tệp, không gói nào đảo thứ tự', {f for ds in vt.values() for _, f in ds} == set(tep) and all([f for _, f in ds] == sorted((f for _, f in ds), key=tep.index) for ds in vt.values()),
         set(tep) ^ {f for ds in vt.values() for _, f in ds})
    can = set(tep) & {*(f'/js/{x}.js' for v in giao_dien.SAU.values() for x in v), *(f'/da/js/{x}' for v in (du_an.D.get('js_sau') or {}).values() for x in v)}
    t.ok('mọi tệp khai tải sau đều tách được, không lặng lẽ quay về gói đầu', can == {f for g in sau for _, f in vt[g]}, can ^ {f for g in sau for _, f in vt[g]})
    that = [f for g in sau for _, f in vt[g]]
    # Tên, icon, quyền của màn tải sau được chép sang gói đầu: dòng đó gọi hàm riêng của tệp thì mọi màn đều hỏng (27/12 suýt lên bản chính)
    ngoai_goi = {f: h for f in that for _, d in goi._MAN.findall(giao_dien._doc(f)) if (h := set(re.findall(r'(?<![\w.$])([a-z_]\w*)\(', goi._GHI_CHU.sub('', d))) - {'quyen', 'if', 'html', 'icon'})}
    t.ok('khai báo màn tải sau không gọi hàm nằm trong gói chưa tải', not ngoai_goi, ngoai_goi)
    goi_ngoai = [(goi.ten(p), h, goi.ten(q)) for g in sau for _, p in vt[g] for h in set(re.findall(r'\bApp\.(\w+) = ', goi._GHI_CHU.sub('', giao_dien._doc(p)))) - {*giao_dien.HAM.get(goi.ten(p), ()), 'cdV'}
                 for q in tep if q not in {f for _, f in vt[g]} and re.search(rf'\bApp\.{h}\b(?!\?\.\()', goi._GHI_CHU.sub('', giao_dien._doc(q)))]
    t.ok('hàm nằm trong gói tải sau mà màn khác gọi thì đã khai ở HAM, hoặc gọi kiểu App.ham?.() nên chưa tải cũng không hỏng', not goi_ngoai, goi_ngoai)
    t.ok('một tệp chỉ nằm ở một gói tải sau', len(that) == len(set(that)), that)
    t.ok('gói tải sau cũng ở chế độ chặt', all(noi[g].startswith("'use strict';") for g in sau))
    kieu = _lay(t, css[0])[1].decode() + _lay(t, css[1])[1].decode()
    # Trước đây lấy gói tải sau đầu tiên theo tên băm: mã đổi là rơi trúng gói vài nghìn byte, nén không tới một nửa. Giờ mọi gói phải giải nén đúng, mức một nửa đo ở gói lớn nhất
    hong = [g for g in sau if gzip.decompress(_lay(t, g, **{'Accept-Encoding': 'gzip'})[1]).decode() != noi[g]]
    t.ok('gói tải sau nào nén cũng giải ra y nguyên', not hong, hong)
    for p in (*css, max(sau, key=lambda g: len(noi[g])), js[0], js[1]):
        st, d, r = _lay(t, p)
        t.ok(p[-4:] + ': giữ lâu ở trình duyệt', st == 200 and 'immutable' in r.getheader('Cache-Control'))
        st, nen, r = _lay(t, p, **{'Accept-Encoding': 'gzip'})
        t.ok(p[-4:] + ': bản nén giải ra y nguyên', r.getheader('Content-Encoding') == 'gzip' and gzip.decompress(nen) == d and len(nen) < len(d) / 2)
        t.ok(p[-4:] + ': 304 khi không đổi', _lay(t, p, **{'If-None-Match': r.getheader('ETag')})[0] == 304)
    t.ok("gói js chạy ở chế độ chặt", d.startswith(b"'use strict';"))
    cs = giao_dien._CSS.findall(goc)
    cho = {f: next(((i, d) for i, g in enumerate(css) for d, p in giao_dien._bo.trong[g] if p == f), -1) for f in cs}
    dau = [v for v in cho.values() if v != -1]
    di = {i for g in sau for m in re.finditer(r'^for \(const \[so, truoc, chu\] of (\[\[.*?\]\])\) \{ const s = ', noi[g], re.M) for i, _, _ in json.loads(m[1])}
    t.ok('css: đủ tệp ở css đầu hoặc trong gói tải sau, đúng thứ tự', dau and dau == sorted(dau) and di == {i for i, f in enumerate(cs) if cho[f] == -1}, [cs[i] for i in di ^ {i for i, f in enumerate(cs) if cho[f] == -1}])
    ngoai = {'nut', 'bang', 'dc-', 'qd-'}.__contains__
    t.ok('css đi cùng màn: chỉ khi mọi luật là của riêng màn', [goi.rieng(c, ngoai) for c in ('.xx .nut{a:b}', '@media print{.nut:has(.xx, .yy .bang){a:b}}', '.xx{a:b}.nut .bang{a:b}', '.nut:not(.xx){a:b}', '.bang:has(.xx, .nut){a:b}', '[data-x]{a:b}')] == [True, True, False, False, False, False])
    co, tran = giao_dien.so_lieu()['tep_dau'] / 1000, GOI_DAU + (GOI_CHAT if '/js/chat.js' in tep else 0) + (GOI_RIENG if du_an.D['js'] or du_an.D['css'] else 0)
    t.ok(f'gói đầu {co:.0f} nghìn byte, trần {tran}', co <= tran, 'chuyển bớt sang gói tải sau')
    lap = [f for f in giao_dien._JS.findall(goc) if re.search(r'''(?:\+\s*['"`]|\})/img/[\w.-]''', giao_dien._doc(f))]  # gói tự thêm đường dẫn dự án, mã thêm nữa là thành hai lần
    t.ok('không tệp nào tự ghép đường dẫn dự án vào /img/<tệp>', not lap, lap)
    thieu = [f for f in giao_dien._JS.findall(goc) if not giao_dien._doc(f).lstrip().startswith("'use strict'")]
    t.ok("mọi tệp js nguồn đều có 'use strict'", not thieu, thieu)
    # Gộp vào một tệp thì hai tệp khai báo trùng tên là lỗi cú pháp của cả gói
    ten = [m for f in giao_dien._JS.findall(goc) for m in re.findall(r'^(?:const|let|class|function|async function)\s+(\w+)', giao_dien._doc(f), re.M)]
    t.ok('không trùng tên khai báo chung giữa các tệp', len(ten) == len(set(ten)), [n for n in set(ten) if ten.count(n) > 1])
    t.ok('tệp gốc vẫn mở được', _lay(t, giao_dien._JS.findall(goc)[0])[0] == 200)
    anh = re.search(r'/img/[\w.-]+\?v=\w+', trang + d.decode() + kieu)
    t.ok('ảnh có mã phiên bản, giữ lâu', not anh or 'immutable' in _lay(t, anh[0])[2].getheader('Cache-Control'))

    # Bộ nhớ báo cáo: bảng nào đổi thì báo cáo đọc bảng đó mới tính lại
    def dem():
        return t.sql("SELECT bang,so FROM nhip_bang ORDER BY 1")
    kh = t.khach()
    truoc = t.ql.get('cham_lai_khach_hang')[1]['khach']
    t.sql("INSERT INTO orders(customer_id,subtotal,total,receiver,phone,address,pay,eta,status,created,hang,so_luong) VALUES(?,500000,500000,'Thử','0900000000','Hà Nội','cod','','Giao thành công',?,'thử',1)", kh, f'{NAY - dt.timedelta(days=20)}T09:00:00')
    t.ok('báo cáo thấy ngay đơn vừa thêm', t.ql.get('cham_lai_khach_hang')[1]['khach'] == truoc + 1)
    t.sql("UPDATE orders SET status='Hủy đơn' WHERE customer_id=?", kh)
    t.ok('báo cáo thấy ngay đơn vừa hủy', t.ql.get('cham_lai_khach_hang')[1]['khach'] == truoc)
    t.sql("UPDATE orders SET status='Giao thành công' WHERE customer_id=?", kh)
    t.sql('DELETE FROM orders WHERE customer_id=?', kh)
    t.ok('báo cáo thấy ngay đơn vừa xóa', t.ql.get('cham_lai_khach_hang')[1]['khach'] == truoc)
    a = dem()
    t.sql('UPDATE customers SET name=name, updated=updated WHERE id=?', kh)
    t.ok('ghi đè đúng số cũ thì không tính là đổi', dem() == a)
    t.sql("INSERT INTO nhat_ky(viec,chi_tiet,created) VALUES('thử','',?)", f'{NAY}T00:00:00')
    khac = {x[0] for x, y in zip(dem(), a) if x != y}
    t.ok('mỗi bảng đếm riêng, ghi bảng này không làm bảng khác tính lại', khac == {'nhat_ky'}, khac)
    bang = {r[0].lower() for r in t.sql("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite%' AND name NOT IN('nhip_bang','so_cho')")}
    t.ok('mọi bảng đều có dấu thay đổi', bang == {r[0] for r in a}, bang ^ {r[0] for r in a})
    t.ok('người khác quyền không lấy nhầm kết quả của quản lý', t.s1.get('cham_lai_khach_hang')[0] == 403)

    # 30 người vừa đọc vừa ghi: không ai bị lỗi, không mất ghi chú nào
    ids = [t.khach() for _ in range(10)]

    def nguoi(i):
        loi = []
        for n in range(6):
            for st, d in (t.s1.post('khach/ghi_chu', id=ids[i % 10], note=f'dồn {i}-{n}'), t.s1.get('khach', q='a', dem=1), t.ql.get('viec/hom_nay'), t.ql.get('bao_cao', tu='2026-01-01', den='2026-12-31')):
                if st != 200:
                    loi.append((st, d))
        return loi
    with ThreadPoolExecutor(30) as ex:
        loi = [x for ds in ex.map(nguoi, range(30)) for x in ds]
    t.ok('30 người đọc ghi cùng lúc không lỗi', not loi, loi[:3])
    so = t.sql("SELECT COUNT(DISTINCT content) FROM activities WHERE type='ghi_chu' AND content LIKE 'dồn %'")[0][0]
    t.ok('ghi đủ 180 ghi chú', so == 180, so)
    c = sqlite3.connect(t.db_path)
    t.ok('dữ liệu còn nguyên vẹn', c.execute('PRAGMA integrity_check').fetchone()[0] == 'ok')
    cm = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='index'")}
    c.close()
    t.ok('chỉ mục mới có, chỉ mục thừa đã bỏ', {'a_lh', 'a_ngay2', 'o_khach2', 'o_dau', 'o_thu', 'c_tt2', 't_ngay', 'c_tao'} <= cm and not {'a_ngay', 'o_c', 'o_khach', 'c_tt'} & cm)
    assert os.path.exists(t.db_path)
