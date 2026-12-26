"""Giao diện gộp và nén, bộ nhớ đệm trình duyệt, nhiều người đọc ghi cùng lúc."""
import gzip
import http.client
import os
import re
import sqlite3
from concurrent.futures import ThreadPoolExecutor

from crm import giao_dien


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
    css, js = re.findall(r'href="(/goi/[^"]+\.css)"', trang), re.findall(r'<script src="(/goi/[^"]+\.js)"', trang)
    t.ok('trang chỉ còn một css, một js và mã dự phòng', st == 200 and len(css) == 1 and len(js) == 2 and '<script src="/js/' not in trang, (css, js))
    t.ok('trang luôn hỏi lại máy chủ, giữ CSP', r.getheader('Cache-Control') == 'no-cache' and "default-src 'self'" in r.getheader('Content-Security-Policy'))
    goc = giao_dien._doc('index.html')
    for p, mau in ((css[0], giao_dien._CSS), (js[0], giao_dien._JS)):
        st, d, r = _lay(t, p)
        t.ok(p[-4:] + ': giữ lâu ở trình duyệt', st == 200 and 'immutable' in r.getheader('Cache-Control'))
        st, nen, r = _lay(t, p, **{'Accept-Encoding': 'gzip'})
        t.ok(p[-4:] + ': bản nén giải ra y nguyên', r.getheader('Content-Encoding') == 'gzip' and gzip.decompress(nen) == d and len(nen) < len(d) / 2)
        t.ok(p[-4:] + ': 304 khi không đổi', _lay(t, p, **{'If-None-Match': r.getheader('ETag')})[0] == 304)
        vt = [d.decode().find(f'/* {f} */') for f in mau.findall(goc)]
        t.ok(p[-4:] + ': đủ tệp, đúng thứ tự', vt and -1 not in vt and vt == sorted(vt))
    t.ok("gói js chạy ở chế độ chặt", d.startswith(b"'use strict';"))
    lap = [f for f in giao_dien._JS.findall(goc) if re.search(r'''(?:\+\s*['"`]|\})/img/[\w.-]''', giao_dien._doc(f))]  # gói tự thêm đường dẫn dự án, mã thêm nữa là thành hai lần
    t.ok('không tệp nào tự ghép đường dẫn dự án vào /img/<tệp>', not lap, lap)
    thieu = [f for f in giao_dien._JS.findall(goc) if not giao_dien._doc(f).lstrip().startswith("'use strict'")]
    t.ok("mọi tệp js nguồn đều có 'use strict'", not thieu, thieu)
    # Gộp vào một tệp thì hai tệp khai báo trùng tên là lỗi cú pháp của cả gói
    ten = [m for f in giao_dien._JS.findall(goc) for m in re.findall(r'^(?:const|let|class|function|async function)\s+(\w+)', giao_dien._doc(f), re.M)]
    t.ok('không trùng tên khai báo chung giữa các tệp', len(ten) == len(set(ten)), [n for n in set(ten) if ten.count(n) > 1])
    t.ok('tệp gốc vẫn mở được', _lay(t, giao_dien._JS.findall(goc)[0])[0] == 200)
    anh = re.search(r'/img/[\w.-]+\?v=\w+', trang + d.decode())
    t.ok('ảnh có mã phiên bản, giữ lâu', not anh or 'immutable' in _lay(t, anh[0])[2].getheader('Cache-Control'))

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
