"""Kiểm Phòng Lập Trình: ai xem được, tên 9 agent khớp kho mã, việc về đúng agent, chỗ kẹt có số chứng minh, chưa có tin thì không báo bằng 0, tệp màn tải được.
Chạy: python -X utf8 -B trung_tam/kiem/phong_lap_trinh_kiem.py"""
import datetime as dt
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_t = tempfile.TemporaryDirectory(prefix='phong-lap-trinh-')
TT = os.path.join(_t.name, 'tinh-trang.json')
os.environ.update(HP_LEN_TT=TT, HP_LEN_YC=os.path.join(_t.name, 'len-ban'))  # phải đặt trước khi mở máy thử
from ns_chung import GOC, May  # noqa: E402

D, WEB = '/tt/api/phong-lap-trinh', os.path.join(GOC, 'trung_tam', 'web')


def doc(*p):
    with open(os.path.join(GOC, *p), encoding='utf-8') as f:
        return f.read()


def luc(phut=0):
    return (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds')


with May(8757) as m:
    kt, chu, a = m.kt, m.nguoi('chu'), m.nguoi('a')
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    kt('nhân viên và chủ hệ thống không phải người giao việc đều không xem được', [a.get(D)[0], chu.get(D)[0]] == [403, 403])
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    ma, r = q.get(D)
    vai = {v['ma']: v for v in r.get('vai', [])}
    kt('người giao việc xem được, đủ trưởng dự án và 9 agent', ma == 200 and [v['so'] for v in r['vai']] == list(range(10)), ma)
    tep = {f[:-3] for f in os.listdir(os.path.join(GOC, '.claude', 'agents')) if f.endswith('.md')}
    kt('tên agent trên màn khớp bản mô tả trong .claude/agents', set(vai) - {'truong'} == tep, set(vai) ^ tep)
    # Kiến thức nạp cho đội: đường dẫn nhắc tới phải có thật, agent nào cũng được chỉ tới bộ tri thức và lệnh tra cứu
    bo = '.claude/skills/lap-trinh-chuan/'
    ban = {f'.claude/agents/{x}.md' for x in tep} | {'.claude/commands/doi-ky-thuat.md', 'BAN-DO-MA.md'}
    thieu = {(b, p) for b in ban for p in re.findall(r'`([\w./-]+/[\w.-]+\.(?:md|py|js)|[A-Z][A-Z-]+\.md)`', doc(b)) if not os.path.exists(os.path.join(GOC, p))}
    kt('tài liệu và tệp mã giao cho đội đọc đều có trong kho', not thieu, thieu)
    kt('mỗi agent có phần kiến thức phải nạp và lệnh tra cứu', all(bo + 'references/' in doc(f'.claude/agents/{x}.md') and 'ban-cat/tim_ma.py' in doc(f'.claude/agents/{x}.md') for x in tep))
    nhom = set(re.findall(r'`(\w+)`', ' '.join(d.rsplit('|', 2)[1] for d in doc('BAN-DO-MA.md').split('## Trung tâm')[0].splitlines() if d.startswith('| ') and 'loi/crm/' in d)))
    co = {f[:-3] for f in os.listdir(os.path.join(GOC, 'loi', 'kiem'))} | set(re.findall(r'(?m)^def (\w+)\(t\)', doc('loi', 'kiem_tra.py')))
    kt('nhóm kiểm ghi trong bản đồ mã đều chạy được', len(nhom) > 15 and nhom <= co, nhom - co)
    tra = lambda *a: subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(GOC, 'ban-cat', 'tim_ma.py'), *a], capture_output=True, text=True, encoding='utf-8', timeout=60)  # noqa: E731
    r1, r2, r3 = tra('so', 'yeu', 'cau'), tra('trung_tam/yc_duyet.py'), tra('khongco' + 'chunay')
    kt('lệnh tra cứu tìm ra theo nghiệp vụ, theo tệp, và nói thật khi không thấy', 'trung_tam/so_yeu_cau.py' in r1.stdout and 'trung_tam/kiem/yc_duyet_kiem.py' in r2.stdout and [r1.returncode, r2.returncode, r3.returncode] == [0, 0, 1], (r1.stderr + r2.stderr)[-300:])
    kt('mỗi agent nói rõ nhận gì, trả gì, xong là thế nào, không làm gì', all(v['viec'] and v['nhan'] and v['tra'] and len(v['xong']) == 3 and v['khong'] for v in vai.values()))
    phong = set(re.findall(r"\{ id: '(\w+)'", doc('trung_tam', 'web', 'js', 'pl-mat-bang.js')))
    can = {v['phong'] for v in vai.values()} | {b['phong'] for b in r['buoc']} | {b['phong'] for b in r['cong']}
    kt('phòng của agent, bước, cổng đều có trong mặt bằng', can and can <= phong, can - phong)
    kt('chưa ai báo thì số 7 ngày để trống, không báo bằng 0', r['cu'] and [r['bay_ngay'][k] for k in ('dat', 'hong', 'ghep')] == [None] * 3, r['bay_ngay'])

    # ---------- Việc về đúng agent ----------
    c.execute("INSERT INTO pc_phien VALUES('p1','Phiên thử','chay',9,0,9,?,?)", (luc(), luc()))
    LUONG = (('[bao-mat] Rà nút tải', 'viet', 5, 'bao-mat', False), ('[khong-co] Nối bảng', 'viet', 5, 'lap-trinh-may', True), ('Dựng nút tải trên màn việc', 'viet', 5, 'lap-trinh-man', True), ('Soát quyền tải tệp', 'soat', 5, 'bao-mat', True),
             ('Dùng thử trên điện thoại', 'soat', 5, 'trai-nghiem', True), ('Chạy bộ kiểm', 'kiem', 200, 'kiem-thu', True), ('Đọc yêu cầu', 'doc', 5, 'phan-tich-nghiep-vu', True), ('Đẩy bản mới', 'day', 5, 'dua-len', True), ('[kiem-thu] Bảng lương', 'loi', 5, 'kiem-thu', False))
    for i, (ten, buoc, phut, _, _) in enumerate(LUONG):
        c.execute("INSERT INTO pc_luong VALUES('p1',?,?,?,?,?,'')", (f'l{i}', ten, buoc, luc(phut), luc(phut)))
    bao = lambda phut: c.execute("INSERT OR REPLACE INTO rieng VALUES('phong_claude',?)", (json.dumps({'bao_luc': luc(phut)}),))  # noqa: E731
    bao(0)
    r = q.get(D)[1]
    vai = {v['ma']: v['nay'] for v in r['vai']}
    ra = {(x['ten'], ma_, x['suy']) for ma_, v in vai.items() for x in v['ds']}
    muon = {(re.sub(r'^\[(bao-mat|kiem-thu)\] ', '', t), ai, suy) for t, _, _, ai, suy in LUONG}
    kt('thẻ [mã agent] thì đúng người, không thẻ thì suy ra và nói rõ là suy ra', ra == muon, ra ^ muon)
    kt('đếm theo bước khớp số việc đang chạy', sum(b['dang'] for b in r['buoc']) == sum(v['dang'] for v in vai.values()) == 8, [b['dang'] for b in r['buoc']])
    ng = [n['chu'] for n in r['nghen']]
    kt('chỗ kẹt: việc hỏng đứng trước, việc đứng lâu có tên', 'đang hỏng' in ng[0] and any('Chạy bộ kiểm chưa đổi bước' in n for n in ng), ng)
    bao(30)
    r = q.get(D)[1]
    kt('Claude im 30 phút: không agent nào còn tính là đang làm, không kết luận đứng lâu', r['cu'] and not any(v['nay']['dang'] for v in r['vai']) and not any('chưa đổi bước' in n['chu'] for n in r['nghen']))
    with open(TT, 'w', encoding='utf-8') as f:
        json.dump({'dang': 'a' * 40, 'moi': {'ma': 'b' * 40, 'so': '9.1', 'hoi': 'đụng quyền'}, 'tu': True}, f)
    r = q.get(D)[1]
    kt('bản chờ duyệt hiện ở cổng 2 và ở chỗ kẹt', r['cong'][1]['cho'] == 1 and any('Bản 9.1' in n['chu'] for n in r['nghen']), r['cong'])

    # ---------- Tệp của màn ----------
    man = doc('trung_tam', 'web', 'js', 'phong-lap-trinh.js') + doc('trung_tam', 'web', 'js', 'van-phong.js')
    kt('các tệp màn mở mới tải đều có và được nhắc tới', all(os.path.exists(os.path.join(WEB, *p.split('/'))) and (p.split('/')[1] if p.startswith('img') else p.split('/')[1].rsplit('.', 1)[0]) in man + doc('trung_tam', 'web', 'js', 'pl-san.js') for p in ('js/pl-san.js', 'js/pl-kich-ban.js', 'js/pl-mat-bang.js', 'js/pl-anh.js', 'css/phong-lap-trinh.css', 'img/pl-san.jpg', 'img/pl-dinh.png')))
    ma_js = set(re.findall(r"'((?:phan-tich|trai|kien|thiet|lap-trinh|kiem|bao|dua)-[a-z-]+)'", doc('trung_tam', 'web', 'js', 'pl-kich-ban.js')))
    kt('kịch bản mô phỏng chỉ dùng agent có thật, và luôn ghi là việc mẫu', ma_js and ma_js <= tep and 'Mô phỏng bằng việc mẫu' in doc('trung_tam', 'web', 'js', 'pl-san.js'), ma_js - tep)
