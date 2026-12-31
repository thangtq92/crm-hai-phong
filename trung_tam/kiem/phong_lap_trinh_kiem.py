"""Kiểm Phòng phát triển hệ thống: ai xem được, tên 10 agent khớp kho mã, việc về đúng agent, chỗ kẹt có số chứng minh, chưa có tin thì không báo bằng 0, tệp màn tải được.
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
    kt('người giao việc xem được, đủ trưởng dự án và 10 agent, điều phối đứng ngay sau trưởng dự án', ma == 200 and [v['so'] for v in r['vai']] == [0, 10, *range(1, 10)] and r['vai'][1]['ma'] == 'dieu-phoi', ma)
    tep = {f[:-3] for f in os.listdir(os.path.join(GOC, '.claude', 'agents')) if f.endswith('.md')}
    kt('tên agent trên màn khớp bản mô tả trong .claude/agents', set(vai) - {'truong'} == tep, set(vai) ^ tep)
    # Kiến thức nạp cho đội: đường dẫn nhắc tới phải có thật, agent nào cũng được chỉ tới bộ tri thức và lệnh tra cứu
    bo = '.claude/skills/lap-trinh-chuan/'
    ban = {f'.claude/agents/{x}.md' for x in tep} | {'.claude/commands/doi-ky-thuat.md', 'BAN-DO-MA.md', '.claude/skills/kiem-truoc-khi-day/SKILL.md'}
    thieu = {(b, p) for b in ban for p in re.findall(r'`([\w./-]+/[\w.-]+\.(?:md|py|js)|[A-Z][A-Z-]+\.md)`', doc(b)) if not os.path.exists(os.path.join(GOC, p))}
    kt('tài liệu và tệp mã giao cho đội đọc đều có trong kho', not thieu, thieu)
    kt('mỗi agent có phần kiến thức phải nạp và lệnh tra cứu', all(bo + 'references/' in doc(f'.claude/agents/{x}.md') and 'ban-cat/tim_ma.py' in doc(f'.claude/agents/{x}.md') for x in tep))
    ai = {x for x in tep if 'kiem_truoc.py' in doc(f'.claude/agents/{x}.md') or 'kiem-truoc-khi-day' in doc(f'.claude/agents/{x}.md')}
    kt('việc kiểm trước khi đẩy có đủ người giữ', ai == {'lap-trinh-may', 'lap-trinh-man', 'kiem-thu', 'bao-mat', 'dua-len'}, ai)
    # Đo token: nhật ký bịa, một lượt lặp hai dòng và một liên kết trỏ cùng tệp đều chỉ tính một lần
    nk = os.path.join(_t.name, 'agent-bia.jsonl')
    dung_ = lambda i, o, c: {'message': {'id': i, 'model': 'model-bia', 'usage': {'input_tokens': 10, 'cache_creation_input_tokens': 1000, 'cache_read_input_tokens': 5000, 'output_tokens': o}, 'content': c}}  # noqa: E731
    goi = [{'type': 'tool_use', 'id': 't1', 'name': 'Bash', 'input': {'command': 'BIMAT-lenh'}}]
    dong = [dung_('m1', 3, [{'type': 'text', 'text': 'BIMAT-chu'}]), dung_('m1', 70, goi), dung_('m1', 70, goi), {'message': {'content': [{'type': 'tool_result', 'tool_use_id': 't1', 'content': 'BIMAT' * 300}]}}, dung_('m2', 30, [])]
    with open(nk, 'w', encoding='utf-8') as f:
        f.write('không phải json\n' + '\n'.join(map(json.dumps, dong)))
    with open(nk[:-6] + '.meta.json', 'w', encoding='utf-8') as f:
        json.dump({'description': 'Việc bịa'}, f)
    lk = os.path.join(_t.name, 'lien-ket.output')
    try:
        os.symlink(nk, lk)
    except OSError:
        if os.name != 'nt':
            raise
        lk = os.path.join(_t.name, '.', 'agent-bia.jsonl')  # Windows đòi quyền riêng mới tạo được liên kết: đưa cùng tệp hai lần bằng đường khác. Liên kết thật thì GitHub kiểm
    d = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(GOC, 'ban-cat', 'do_token.py'), nk, lk], capture_output=True, text=True, encoding='utf-8', timeout=60)
    kt('đo token ra số đúng, không đếm trùng', d.returncode == 0 and 'Việc bịa' in d.stdout and 'model model-bia | lượt 2 | lệnh 1 | token mới 2.020 | đọc lại 10.000 | ra 100' in d.stdout and 'Bash 1.500 ký tự' in d.stdout and 'Tổng 1 agent' in d.stdout, d.stdout + d.stderr[-300:])
    kt('đo token không in nội dung lệnh hay kết quả', 'BIMAT' not in d.stdout + d.stderr)
    nhom = set(re.findall(r'`(\w+)`', ' '.join(d.rsplit('|', 2)[1] for d in doc('BAN-DO-MA.md').split('## Trung tâm')[0].splitlines() if d.startswith('| ') and 'loi/crm/' in d)))
    co = {f[:-3] for f in os.listdir(os.path.join(GOC, 'loi', 'kiem'))} | set(re.findall(r'(?m)^def (\w+)\(t\)', doc('loi', 'kiem_tra.py')))
    kt('nhóm kiểm ghi trong bản đồ mã đều chạy được', len(nhom) > 15 and nhom <= co, nhom - co)
    tra = lambda *a: subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(GOC, 'ban-cat', 'tim_ma.py'), *a], capture_output=True, text=True, encoding='utf-8', timeout=60)  # noqa: E731
    r1, r2, r3 = tra('so', 'yeu', 'cau'), tra('trung_tam/yc_duyet.py'), tra('zq' * 9)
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

    # ---------- Đầu vào ----------
    def lat_het(duong):
        """Danh sách Đầu vào đủ mọi trang: một trang tối đa 100 dòng, sổ thật dài hơn thì phải lật hết."""
        r, t = q.get(duong)[1], 2
        while len(r['ds']) < r['tong'] and (them_ := q.get(f'{duong}&trang={t}')[1]['ds']):
            r['ds'], t = r['ds'] + them_, t + 1
        return r

    V = D + '/dau-vao'
    kt('đầu vào: người không giao việc cho Claude thì không xem, không giao được', [a.get(V)[0], a.post(V, {'ids': [1]})[0]] == [403, 403])
    for i, (h, tt, uu) in enumerate((('Sửa chữ trên nút tải bảng công việc', 'hang', 2), ('Thêm bộ lọc cho Bảng lương, phân quyền ai được xem', 'hang', 1), ('- Xây dựng màn báo cáo mới\n- Có biểu đồ và bảng xuất Excel\n- Gửi thông báo khi trễ hạn', 'moi', 3), ('Đổi giá sản phẩm từ Excel', 'tam', 3))):
        c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,uu) VALUES(?,?,'tay',?,?,?,?)", (910000 + i, f'dv{i}', h, tt, luc(), uu))
    r = lat_het(V + '?moi=100')
    cua = {v['id']: v for v in r['ds'] if v.get('id')}
    kt('mỗi việc một dòng, đúng ngăn, tổng các ngăn bằng tổng việc', [cua[910000 + i]['ngan'] for i in range(4)] == ['san', 'san', 'duyet', 'sau'] and sum(n['so'] for n in r['ngan']) == r['tong'] and len({v['ma'] for v in r['ds']}) == len(r['ds']), r['ngan'])
    kt('đội theo cỡ việc: sửa chữ thì ít người, nhiều ý thì đủ 10', len(cua[910000]['doi']['vai']) == 3 and len(cua[910002]['doi']['vai']) == 10 and all(set(v['doi']['vai']) <= tep and v['doi']['vai'][-1] == 'dua-len' and 'kiem-thu' in v['doi']['vai'] and v['doi']['vi'] for v in r['ds']))
    kt('việc đụng quyền, lương, giá thì có bảo mật và nhắc hỏi trước', 'bao-mat' in cua[910001]['doi']['vai'] and cua[910001]['doi']['hoi'] and cua[910003]['doi']['hoi'] and not cua[910000]['doi']['hoi'])
    kt('lọc sai thì từ chối', [q.get(V + d)[0] for d in ('?ngan=la', '?mang=la', '?moi=0', '?trang=0', '?moi=101')] == [400] * 5)
    kt('chỉ việc đã duyệt mới giao được, danh sách sai kiểu bị chặn', [q.post(V, {'ids': i})[0] for i in ([910002], [], 'x', [910000, 910000], [True], list(range(1, 32)))] == [400] * 6 and q.get('/tt/api/so-yeu-cau/duyet?ma=YC-910000')[1]['tt'] == 'hang')
    ma, k = q.post(V, {'ids': [910000, 910001]})
    kt('lệnh giao kèm nguyên văn và đội của từng việc, việc sang Đã gửi', ma == 200 and k['so'] == 2 and '<<< YC-910001' in k['chu'] and '- YC-910000: cỡ nhỏ, lap-trinh-man, kiem-thu, dua-len.' in k['chu'] and 'Hỏi chủ dự án trước' in k['chu'] and q.get('/tt/api/so-yeu-cau/duyet?ma=YC-910000')[1]['tt'] == 'gui', k)
    toi = [u.get('/tt/api/toi')[1]['user']['quyen'] for u in (q, a)]
    kt('đủ thẻ cho người giao việc, nhân viên không có thẻ nào', {'phong-lap-trinh', 'so-yeu-cau', 'lo-trinh', 'cau-truc'} <= set(toi[0]) and not {'phong-lap-trinh', 'cau-truc'} & set(toi[1]), toi)

    # ---------- Tệp của màn ----------
    man = doc('trung_tam', 'web', 'js', 'phong-lap-trinh.js') + doc('trung_tam', 'web', 'js', 'van-phong.js')
    kt('các tệp màn mở mới tải đều có và được nhắc tới', all(os.path.exists(os.path.join(WEB, *p.split('/'))) and (p.split('/')[1] if p.startswith('img') else p.split('/')[1].rsplit('.', 1)[0]) in man + doc('trung_tam', 'web', 'js', 'pl-san.js') for p in ('js/pl-san.js', 'js/pl-kich-ban.js', 'js/pl-mat-bang.js', 'js/pl-anh.js', 'css/phong-lap-trinh.css', 'img/pl-san.jpg', 'img/pl-dinh.png')))
    hinh = {v['ma']: doc('trung_tam', 'web', 'img', f"dt-{v['ma']}.svg") for v in q.get(D)[1]['vai'] if os.path.exists(os.path.join(WEB, 'img', f"dt-{v['ma']}.svg"))}
    kt('mỗi agent có gương mặt riêng, không lẫn mã chạy, biết đứng yên khi máy tắt chuyển động', len(hinh) == 11 == len(set(hinh.values())) and all('<script' not in s and 'http' not in s.replace('http://www.w3.org/2000/svg', '') and 'prefers-reduced-motion' in s for s in hinh.values()), sorted(hinh))
    # Màn Hệ thống gọi hàm nằm ở gói Phòng phát triển hệ thống mà quên tải gói đó thì bấm vào không chạy. taiJs đi qua skTaiPhong ở golive.js
    sys.path.insert(0, GOC)
    from trung_tam import tep as goi_tt  # noqa: E402
    js = lambda g: {t: re.sub(r'/\*.*?\*/', '', doc('trung_tam', 'web', 'js', t + '.js'), flags=re.S) for t in goi_tt.SAU[g] if os.path.exists(os.path.join(WEB, 'js', t + '.js'))}  # noqa: E731
    phong_js, he = js('phong-lap-trinh'), js('he-thong')
    khai = {n for x in phong_js.values() for n in re.findall(r'^(?:const|let|(?:async )?function|class)\s+([\w$]{3,})', x, re.M)}
    goi = {t: n for t, x in he.items() if (n := sorted(n for n in khai if re.search(r"(?<![\w$.'\"-])" + re.escape(n) + r"(?![\w$'-])", x)))}
    kt('màn Hệ thống dùng hàm của gói Phòng phát triển hệ thống thì tải gói đó trước', khai and goi and all('skTaiPhong()' in he[t] for t in goi), {t: n for t, n in goi.items() if 'skTaiPhong()' not in he[t]})
    san = doc('trung_tam', 'web', 'js', 'vp-san.js')
    kt('phòng 3D cuộn khuất thì ngừng vẽ, dọn thì thôi canh', 'new IntersectionObserver' in san and 'if (khuat) { chay = false; return; }' in san and 'theoMan.disconnect()' in san)
    ma_js = set(re.findall(r"'((?:dieu|phan-tich|trai|kien|thiet|lap-trinh|kiem|bao|dua)-[a-z-]+)'", doc('trung_tam', 'web', 'js', 'pl-kich-ban.js')))
    kt('kịch bản mô phỏng chỉ dùng agent có thật, và luôn ghi là việc mẫu', ma_js and ma_js <= tep and 'Mô phỏng bằng việc mẫu' in doc('trung_tam', 'web', 'js', 'pl-san.js'), ma_js - tep)
