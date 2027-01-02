"""Kiểm Phòng AI trong Hình phòng máy: ai nhận được số, số khớp Phòng Claude và Sổ yêu cầu, duyệt xong thấy ngay, hỏng thì hình vẫn chạy, Phòng Claude có số máy chủ.
Chạy: python -X utf8 -B trung_tam/kiem/phong_ai_kiem.py"""
import json
import os
import re
import sqlite3
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

N, PC, D = '/tt/api/suc-khoe/nhip', '/tt/api/phong-claude', '/tt/api/so-yeu-cau/duyet'
with May(8767) as m:
    kt = m.kt
    kt('Chủ hệ thống khác không nhận số Phòng AI', (lambda r: r[0] == 200 and r[1]['ai'] is None)(m.nguoi('chu').get(N)))
    kt('Lãnh đạo không nhận số Phòng AI, không thấy câu yêu cầu', (lambda r: r[0] == 200 and r[1]['ai'] is None and not any(t['loai'] == 'ai' for t in r[1]['tin']))(m.nguoi('gd').get(N)))
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    ai = lambda: q.get(N)[1]['ai']  # noqa: E731
    a0 = ai()
    kt('người giao việc nhận đủ phần', set(a0) == {'cu', 'bao_luc', 'lam', 'phien', 'hong', 'den', 'moi', 'duyet', 'gap', 'ban', 'dang', 'cho_len', 'kiem', 'golive', 'viec'}, sorted(a0))
    kt('Claude chưa báo gì thì không có đèn luồng nào', a0['cu'] and a0['den'] == [] and a0['lam'] == 0, a0['den'])
    for i, (tt, uu) in enumerate((('moi', 3), ('moi', 1), ('moi', 3), ('moi', 3), ('hang', 3))):
        c.execute('INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,uu) VALUES(?,?,?,?,?,?,?)', (90000 + i, f'tay:ai{i}', 'tay', f'Việc thử {i} ' + 'x' * 300, tt, f'2026-12-29T07:0{i}:00', uu))
    a, p = ai(), q.get(PC)[1]
    kt('thêm việc là thấy ngay, không chờ hết giờ nhớ', (a['moi'] - a0['moi'], a['duyet'] - a0['duyet'], a['gap'] - a0['gap']) == (4, 1, 1), a)
    kt('số khớp Phòng Claude', {k: a[k] for k in ('moi', 'duyet', 'gap')} == p['chang']['yeu_cau'] and a['golive'] == p['chang']['golive'] and a['lam'] == p['tom']['dang_lam'], (a, p['chang']))
    kt('số khớp Duyệt việc', a['moi'] == q.get(D)[1]['dem']['moi'], a['moi'])
    v = a['viec']
    kt('thẻ có tối đa sáu việc, ba việc chờ duyệt, việc gấp đứng đầu, câu được cắt', len(v) <= 6 and [r['tt'] for r in v[:4]].count('moi') == 3 and v[0]['gap'] and v[0]['ma'] == 'YC-90001' and all(len(r['chu']) <= 160 for r in v), v)
    kt('chỉ việc chờ duyệt có mã để duyệt ngay', all(('id' in r) == (r['tt'] == 'moi') for r in v), v)
    kt('duyệt ngay từ thẻ, số đổi liền', q.post(D, {'viec': 'dat', 'ids': [v[0]['id']], 'tt': 'hang'})[0] == 200 and (lambda b: (b['moi'], b['duyet']) == (a['moi'] - 1, a['duyet'] + 1))(ai()))
    kt('giám đốc không duyệt được', m.nguoi('gd').post(D, {'viec': 'dat', 'ids': [90002], 'tt': 'hang'})[0] == 403)
    # Ca thật 02/01/2027: 69 việc ghi đang làm mà không phiên nào làm
    b = ai()
    for i, phut in ((90010, 5), (90011, 300)):
        g = time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(time.time() - phut * 60))
        c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,gui,phien,uu) VALUES(?,?,'tay','Việc đã giao','gui',?,?,'https://claude.ai/code/session_x',3)", (i, f'tay:ai{i}', g, g))
    d = ai()
    kt('việc giao lâu không dấu vết ai làm thì không đếm là đang làm, việc vừa giao thì có', d['dang'] - b['dang'] == 1, (b['dang'], d['dang']))
    s = p['may_chu']
    kt('Phòng Claude có số máy chủ, cùng số nơi với Sức khỏe hệ thống', set(s) == {'luc', 'phut', 'nguoi', 'canh_bao', 'muc', 'noi'} and len(s['noi']) == len(q.get(N)[1]['noi']) and s['muc'] in ('tot', 'canh', 'nguy'), s)
    kt('không lộ khóa', 'hpn_' not in json.dumps(a) and 'hpy_' not in json.dumps(a))
    c.execute('ALTER TABLE yc_muc RENAME TO yc_muc_x')
    r = q.get(N)
    kt('phần AI hỏng thì hình phòng máy vẫn có số', r[0] == 200 and r[1]['ai'] is None and r[1]['noi'], r[1])
    c.execute('ALTER TABLE yc_muc_x RENAME TO yc_muc')
    kt('hết hỏng thì có lại', ai() is not None)
    c.close()

    doc = lambda t: open(os.path.join(GOC, t), encoding='utf-8').read()  # noqa: E731
    # ---------- Hình: đủ ảnh cho mọi cảnh, đúng cỡ, nhẹ ----------
    ma = re.findall(r"\{ ma: '([\w-]+)', ten:", doc('trung_tam/web/js/sa-ban-canh.js'))
    anh = lambda t: os.path.join(GOC, 'trung_tam', 'web', 'img', t)  # noqa: E731
    kt('bốn bối cảnh, mã khớp bộ tính ánh sáng', len(ma) == 4 and ma == re.findall(r'^  (\w+): \{(?: tranh|\})', doc('ban-cat/phong-may-tranh.js'), re.M), ma)
    co = {f'{k}-{x}': os.path.getsize(anh(f'phong-{k}{"" if x == "goc" else "-" + x}.webp')) // 1024 for k in ('ngang', 'doc') for x in ma}
    kt('ảnh phòng mỗi cảnh dưới 200 KB', max(co.values()) < 200, co)

    def khung(t):
        with open(anh(t), 'rb') as f:
            b = f.read(30)
        return int.from_bytes(b[26:28], 'little') & 0x3fff, int.from_bytes(b[28:30], 'little') & 0x3fff
    kt('mọi cảnh cùng cỡ ảnh, vì dùng chung tọa độ', all(len({khung(f'phong-{k}{"" if x == "goc" else "-" + x}.webp') for x in ma}) == 1 for k in ('ngang', 'doc')))
    for k in ('ngang', 'doc'):
        so = json.loads(re.search(r' = (\{.*\});', doc(f'trung_tam/web/js/pm-{k}.js'))[1])
        kt(f'{k}: có chỗ và đèn của Phòng AI ở cả ba mức', len(so['ai']) == 4 and len(so['aiDen']) == 14 and all('ai' in so['den'][t] for t in ('tot', 'canh', 'nguy')) and 'che' in so['den']['tot'], list(so['den']['tot']))
        w, h = khung(f'phong-{k}.webp')
        kt(f'{k}: tỷ lệ ảnh khớp tọa độ', abs(w / h - so['tl']) < .01, (w, h, so['tl']))
