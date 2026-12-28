"""Số tin khách nhắn theo thứ, giờ (/noi-bo/gio-nhan): chỉ đếm tin khách, lấy số giữa các tuần, chưa đủ tuần thì không trả số, không lộ nội dung."""
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MA = r"""import sys, json; sys.path.insert(0, sys.argv[1])
from crm import core, du_an, noi_bo
du_an.nap_api()
from crm.nguon import ghi_cau_hinh
s1, s2, ql = map(int, sys.argv[2:5])
db, nay, ng = core.db(), core.hom_nay(), core.cong_ngay
def goi():
    db.commit()
    with core.doc() as d: return noi_bo.DUONG['GET', '/noi-bo/gio-nhan'](d, {}, {})
kq, stt = {'trong': goi()}, [0]
def hoi(h, loai='INBOX'):
    db.execute("INSERT INTO chat_hoi(id,page_id,loai,ten,sdt,khach_luc,cap_nhat) VALUES(?,'p',?,'Tên Kín','0900000123',?,?)", (h, loai, nay, nay))
def tin(h, luc, ben):
    stt[0] += 1
    db.execute("INSERT INTO chat_tin(id,hoi_id,luc,ben,ten,chu) VALUES(?,?,?,?,'Tên Kín','lời kín')", (f'm{stt[0]:06}', h, luc, ben))
for v, q in db.execute("SELECT id,quyen FROM vai_tro WHERE id IN('sale','truong_nhom')").fetchall():
    db.execute('UPDATE vai_tro SET quyen=? WHERE id=?', (json.dumps(sorted({*json.loads(q), 'tin-nhan'})), v))
db.execute("INSERT INTO chat_page(id,ten,luc) VALUES('p','Page',?)", (nay + 'T08:00:00',))
for i in range(50, -1, -1):
    d = ng(nay, -i)
    for k in 'abcd': hoi(f'{k}{i}', 'COMMENT' if k == 'd' else 'INBOX')
    for _ in range(300 if i == 10 else 2): tin(f'a{i}', d + 'T09:05:00', 'khach')   # một ngày khách dồn về bất thường
    tin(f'a{i}', d + 'T09:15:00', 'shop'), tin(f'a{i}', d + 'T09:16:00', 'shop')
    for _ in range(3): tin(f'b{i}', d + 'T20:10:00', 'khach')
    tin(f'b{i}', d + 'T20:10:05', 'may')                                             # tin tự động không phải trả lời
    tin(f'b{i}', d + 'T20:50:00', 'shop')
    tin(f'c{i}', d + 'T21:00:00', 'khach')                                           # không ai trả lời
    tin(f'd{i}', d + 'T15:00:00', 'khach')                                           # bình luận
    hoi(f'e{i}'), tin(f'e{i}', d + 'T23:50:00', 'khach'), tin(f'e{i}', ng(d, 1) + 'T00:20:00', 'shop')
bat = lambda n: ghi_cau_hinh(db, 'chat', {'bat': True, 'ngay': 2, 'bat_luc': ng(nay, -n) + 'T10:00:00'})
bat(40); kq['du'] = goi()
db.execute("UPDATE chat_hoi SET uid=? WHERE id='a3'", (ql,)); db.execute("UPDATE chat_page SET loi='Khóa hỏng'"); kq['ql'] = goi()
db.execute("UPDATE users SET active=0 WHERE id=?", (s2,)); kq['nghi'] = goi()
db.execute('UPDATE chat_page SET luc=?', (ng(nay, -20) + 'T08:00:00',)); kq['ngung'] = goi()
db.execute('UPDATE chat_page SET luc=?', (nay + 'T08:00:00',)); bat(20); kq['moi'] = goi()
print(json.dumps(kq | {'nay': nay, 'tu_du': ng(nay, -35), 'den_du': ng(nay, -1)}))"""


def kiem(t):
    ok = t.ok
    ok('không vào được bằng đường thường', t.ql.goi('GET', '/noi-bo/gio-nhan')[0] in (403, 404))
    tam = tempfile.mkdtemp(prefix='gio-nhan-')
    try:
        da, kho = os.path.join(tam, os.path.basename(t.du_an)), os.path.join(tam, 'crm.db')
        shutil.copytree(t.du_an, da, ignore=shutil.ignore_patterns('__pycache__'))
        with open(os.path.join(da, 'du_an.json'), encoding='utf-8') as f:
            kb = json.load(f)
        ql = t.sql("SELECT id FROM users WHERE role='quanly' AND active=1 ORDER BY id")[0][0]
        kq = {}
        for co in (True, False):
            a, b = sqlite3.connect(t.db_path), sqlite3.connect(kho)
            a.backup(b)
            a.close(), b.close()
            kb.setdefault('ket_noi', {}).pop('chat', None)
            if co:
                kb['ket_noi']['chat'] = {}
            with open(os.path.join(da, 'du_an.json'), 'w', encoding='utf-8') as f:
                json.dump(kb, f)
            p = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', MA, ROOT, str(t.id1), str(t.id2), str(ql)], capture_output=True, text=True, encoding='utf-8', env={**os.environ, 'CRM_DU_AN': da, 'CRM_DB': kho, 'PYTHONUTF8': '1'})
            if p.returncode:
                raise RuntimeError(p.stderr[-1500:])
            kq[co] = json.loads(p.stdout)
    finally:
        shutil.rmtree(tam, ignore_errors=True)
    r, khong = kq[True], kq[False]
    ok('dự án không nối tin nhắn thì nói rõ là không có, không có số', khong['du'] == {'co': False, 'tuan': 0, 'tuan_it': 4, 'phut_lau': 15}, khong['du'])
    ok('chưa có tin nào: không lỗi, 0 tuần, không trả số', r['trong']['co'] and r['trong']['tuan'] == 0 and 'o' not in r['trong'], r['trong'])
    d = r['du']
    ok('chỉ lấy tuần trọn từ lúc bật nối tới hết hôm qua', (d['tuan'], d['tu'], d['den']) == (5, r['tu_du'], r['den_du']), d)
    o = {(x[0], x[1]): x[2:] for x in d['o']}
    ok('đủ bảy thứ, chỉ các giờ khách có nhắn vào hộp thư, không có bình luận', {g for _, g in o} == {9, 20, 21, 23} and len(o) == 28, sorted(o))
    ok('ngày khách dồn 300 tin không làm lệch: vẫn là 2 tin, không ai chờ lâu', all(o[t_, 9] == [2, 5, 0] for t_ in range(1, 8)), d['o'])
    ok('tin tự động không tính là khách nhắn, không tính là đã trả lời', all(o[t_, 20] == [3, 5, 5] for t_ in range(1, 8)), d['o'])
    ok('nhắn cuối ngày, sáng hôm sau trả lời: chờ tính vào giờ khách nhắn', all(o[t_, 23] == [1, 5, 5] for t_ in range(1, 8)), d['o'])
    ok('không ai trả lời thì đếm riêng, không coi là chờ', all(o[t_, 21] == [1, 0, 0] for t_ in range(1, 8)) and d['bo'] == 35, (d['bo'], d['o']))
    ok('người trực là sale, chưa kể quản lý', {t.id1, t.id2} <= set(d['nguoi']) and ql not in d['nguoi'], d['nguoi'])
    ok('quản lý đang được giao hội thoại thì có tính; Page hỏng thì báo', ql in r['ql']['nguoi'] and d['page_loi'] == 0 and r['ql']['page_loi'] == 1, r['ql'])
    ok('người đã khóa thì không tính', t.id2 not in r['nghi']['nguoi'] and t.id1 in r['nghi']['nguoi'], r['nghi']['nguoi'])
    ok('ngừng lấy tin thì không coi các ngày sau là vắng khách', r['ngung']['tuan'] == 3 and 'o' not in r['ngung'], r['ngung'])
    ok('mới nối chưa đủ bốn tuần thì không trả số', r['moi']['tuan'] < 4 and 'o' not in r['moi'], r['moi'])
    chu = json.dumps(r, ensure_ascii=False)
    ok('không có tên, số điện thoại hay lời của khách', not any(x in chu for x in ('Kín', 'kín', '0900000123')) and set(d) == {'co', 'tuan', 'tuan_it', 'phut_lau', 'page_loi', 'tu', 'den', 'o', 'bo', 'nguoi'}, list(d))
