"""Kiểm Phòng phát triển hệ thống: ai xem được, tên 14 agent khớp kho mã, việc về đúng agent, chỗ kẹt có số chứng minh, chưa có tin thì không báo bằng 0, tệp màn tải được.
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
    kt('người giao việc xem được, đủ Leader dự án và 14 agent, hai phó dự án rồi điều phối đứng ngay sau Leader dự án', ma == 200 and [v['so'] for v in r['vai']] == [0, 11, 12, 10, *range(1, 10), 13, 14] and [v['ma'] for v in r['vai'][1:4]] == ['pho-xay-dung', 'pho-chat-luong', 'dieu-phoi'], ma)
    tep = {f[:-3] for f in os.listdir(os.path.join(GOC, '.claude', 'agents')) if f.endswith('.md')}
    kt('tên agent trên màn khớp bản mô tả trong .claude/agents', set(vai) - {'truong'} == tep, set(vai) ^ tep)
    # Kiến thức nạp cho đội: đường dẫn nhắc tới phải có thật, agent nào cũng được chỉ tới bộ tri thức và lệnh tra cứu
    bo = '.claude/skills/lap-trinh-chuan/'
    ban = {f'.claude/agents/{x}.md' for x in tep} | {'.claude/commands/doi-ky-thuat.md', 'BAN-DO-MA.md', '.claude/skills/kiem-truoc-khi-day/SKILL.md'}
    thieu = {(b, p) for b in ban for p in re.findall(r'`([\w./-]+/[\w.-]+\.(?:md|py|js)|[A-Z][A-Z-]+\.md)`', doc(b)) if not os.path.exists(os.path.join(GOC, p))}
    kt('tài liệu và tệp mã giao cho đội đọc đều có trong kho', not thieu, thieu)
    kt('mỗi agent có phần kiến thức phải nạp và lệnh tra cứu', all(bo + 'references/' in doc(f'.claude/agents/{x}.md') and 'ban-cat/tim_ma.py' in doc(f'.claude/agents/{x}.md') for x in tep))
    ai = {x for x in tep if 'kiem_truoc.py' in doc(f'.claude/agents/{x}.md') or 'kiem-truoc-khi-day' in doc(f'.claude/agents/{x}.md')}
    kt('việc kiểm trước khi đẩy có đủ người giữ', ai == {'pho-xay-dung', 'lap-trinh-may', 'lap-trinh-man', 'kiem-thu', 'bao-mat', 'dua-len'}, ai)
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
    nha = os.path.join(_t.name, 'nha')
    con = os.path.join(nha, '.claude', 'projects', 'x', 'phien-bia', 'subagents')
    os.makedirs(con)
    luot = lambda i, lai, dai=0: json.dumps({'message': {'id': f'm{i}', 'model': 'model-bia', 'usage': {'input_tokens': 10, 'output_tokens': 1, 'cache_read_input_tokens': lai}, 'content': [{'type': 'tool_use', 'id': f't{i}', 'name': 'Bash'}]}}) + '\n' + (json.dumps({'message': {'content': [{'type': 'tool_result', 'tool_use_id': f't{i}', 'content': 'BIMAT' + 'x' * dai}]}}) + '\n' if dai else '')  # noqa: E731
    with open(os.path.join(nha, '.claude', 'projects', 'x', 'phien-bia.jsonl'), 'w', encoding='utf-8') as f:
        la = [{'model': 5, 'id': {'a': 1}, 'usage': {'input_tokens': 9}}, {'id': ['x'], 'usage': {}, 'content': 5}, {'content': [{'type': 'tool_result', 'tool_use_id': {}, 'content': 5}, 7]}, {'id': 'm1', 'usage': 'x'}, 5]
        f.write(luot(1, 100, 30000) + 'dòng hỏng{\n' + ''.join(json.dumps({'message': x}) + '\n' for x in la) + luot(2, 200))
    with open(os.path.join(con, 'agent-a.jsonl'), 'w', encoding='utf-8') as f:
        f.write(''.join(luot(i, 1000) for i in range(30)))
    do_phien = lambda n, ma='': subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(GOC, 'ban-cat', 'do_token.py'), '--phien'], capture_output=True, text=True, encoding='utf-8', timeout=60, env={**os.environ, 'HOME': n, 'USERPROFILE': n, 'CLAUDE_CODE_SESSION_ID': ma, 'CLAUDE_SESSION_ID': ''})  # noqa: E731
    d = do_phien(nha)
    do = json.loads((re.search(r'"do": (\{.*\})', d.stdout) or [0, '{}'])[1])
    kt('đo phiên: cộng cả phiên chính lẫn agent, ra đúng trường do', do == {'moi': 320, 'lai': 30300, 'ra': 32, 'luot': 32, 'agent': 1}, d.stdout + d.stderr[-300:])
    kt('đo phiên: chỉ ra kết quả quá dài và agent chạy quá nhiều lượt, không in nội dung', d.stdout.count('Phí:') == 2 and '30.005' in d.stdout and 'dài nhất 30' in d.stdout and 'BIMAT' not in d.stdout, d.stdout)
    kt('biết mã phiên mà không có nhật ký của nó thì không lấy số của phiên khác', do_phien(nha, 'phien-bia').returncode == 0 and do_phien(nha, 'phien-la').returncode == 1)
    r0 = do_phien(os.path.join(_t.name, 'khong-co'))
    kt('máy không lưu nhật ký thì nói thật, không bịa số', r0.returncode == 1 and 'không đo được' in r0.stdout and '"do"' not in r0.stdout, r0.stdout + r0.stderr[-300:])
    nhom = set(re.findall(r'`(\w+)`', ' '.join(d.rsplit('|', 2)[1] for d in doc('BAN-DO-MA.md').split('## Trung tâm')[0].splitlines() if d.startswith('| ') and 'loi/crm/' in d)))
    co = {f[:-3] for f in os.listdir(os.path.join(GOC, 'loi', 'kiem'))} | set(re.findall(r'(?m)^def (\w+)\(t\)', doc('loi', 'kiem_tra.py')))
    kt('nhóm kiểm ghi trong bản đồ mã đều chạy được', len(nhom) > 15 and nhom <= co, nhom - co)
    tra = lambda *a: subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(GOC, 'ban-cat', 'tim_ma.py'), *a], capture_output=True, text=True, encoding='utf-8', timeout=60)  # noqa: E731
    r1, r2, r3 = tra('so', 'yeu', 'cau'), tra('trung_tam/yc_duyet.py'), tra('zq' * 9)
    kt('lệnh tra cứu tìm ra theo nghiệp vụ, theo tệp, và nói thật khi không thấy', 'trung_tam/so_yeu_cau.py' in r1.stdout and 'trung_tam/kiem/yc_duyet_kiem.py' in r2.stdout and [r1.returncode, r2.returncode, r3.returncode] == [0, 0, 1], (r1.stderr + r2.stderr)[-300:])
    b1, b2 = tra('ban-cat/kiem_truoc.py'), tra('gitignore')
    kt('tra mã thì bài học dính tới tệp, tới chữ đó in ra trước tiên, tệp không dính thì không in', all(x.returncode == 0 and x.stdout.startswith('BÀI HỌC') and 'Lần sau:' in x.stdout for x in (b1, b2)) and 'BÀI HỌC' not in tra('trung_tam/cai_tien.py').stdout, b1.stdout[:300] + b2.stdout[:300])
    kt('mỗi agent nói rõ nhận gì, trả gì, xong là thế nào, không làm gì', all(v['viec'] and v['nhan'] and v['tra'] and len(v['xong']) == 3 and v['khong'] for v in vai.values()))
    phong = set(re.findall(r"\{ id: '(\w+)'", doc('trung_tam', 'web', 'js', 'pl-mat-bang.js')))
    can = {v['phong'] for v in vai.values()} | {b['phong'] for b in r['buoc']} | {b['phong'] for b in r['cong']}
    kt('phòng của agent, bước, cổng đều có trong mặt bằng', can and can <= phong, can - phong)
    kt('chưa ai báo thì số 7 ngày để trống, không báo bằng 0', r['cu'] and [r['bay_ngay'][k] for k in ('dat', 'hong', 'ghep')] == [None] * 3, r['bay_ngay'])

    # ---------- Quân số theo khối lượng ----------
    sys.path.insert(0, GOC)
    from trung_tam import pl_chia, pl_dinh_bien as B  # noqa: E402
    ng = lambda **k: {x: v['nguoi'] for x, v in B.tinh({a.replace('_', '-'): n for a, n in k.items()}).items()}  # noqa: E731
    khong, mot, dong_ = ng(), ng(lap_trinh_may=1, kiem_thu=1), ng(lap_trinh_may=8, lap_trinh_man=7, kiem_thu=15, bao_mat=1)
    kt('không có việc thì chỉ còn Leader dự án, một luồng thì chưa cần phó', {k for k, n in khong.items() if n} == {'truong'} and {k for k, n in mot.items() if n} == {'truong', 'lap-trinh-may', 'kiem-thu'}, mot)
    kt('nhiều luồng thì đủ hai phó, thêm người viết và người kiểm, không cắt bảo mật', [dong_[k] for k in ('pho-xay-dung', 'pho-chat-luong', 'lap-trinh-may', 'lap-trinh-man', 'kiem-thu', 'bao-mat')] == [1, 1, 2, 1, 2, 1], dong_)
    t_ = B.tinh({'lap-trinh-may': 9}, B.tach([{'a'}, {'a', 'b'}, {'b'}, set(), set()]))['lap-trinh-may']
    kt('việc chung chỗ sửa hoặc chưa rõ chỗ thì không tính là tách được, nên không thêm người vô ích', B.tach([{'a'}, {'b'}, {'c'}]) == 3 and B.tach([{'a'}, {'b'}, {'a', 'b'}]) == 1 and B.tach([]) == 0 and t_['nguoi'] == 2 and 'chung chỗ sửa' in t_['vi'], t_)
    kt('thời gian một việc: chưa đủ ba việc đã xong thì không có số', B.moi_viec({'kiem-thu': [10, 20], 'bao-mat': [5, 90, 10]}) == {'bao-mat': 10} and B.tinh({'kiem-thu': 1})['kiem-thu']['phut'] is None)
    thu = [ng(lap_trinh_may=i, lap_trinh_man=j, kiem_thu=i + j, bao_mat=j) for i in range(0, 40, 3) for j in range(0, 40, 4)]
    kt('không bao giờ quá trần người viết, vai nào có việc cũng có người', all(t['lap-trinh-may'] + t['lap-trinh-man'] <= pl_chia.TRAN_CHAY for t in thu) and all((t[k] > 0) == (n > 0) for (i, j), t in zip([(i, j) for i in range(0, 40, 3) for j in range(0, 40, 4)], thu) for k, n in (('lap-trinh-may', i), ('lap-trinh-man', j), ('kiem-thu', i + j), ('bao-mat', j))))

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
    c.execute("INSERT INTO pc_luong VALUES('p1','n1','[lap-trinh-man 2] Dựng bảng','viet',?,?,''),('p1','n2','[lap-trinh-man] Dựng thẻ','viet',?,?,''),('p1','n3','Ghép hai luồng','ghep',?,?,'')", [luc()] * 6)
    r2 = {v['ma']: v for v in q.get(D)[1]['vai']}
    kt('hai người cùng vai thì đếm là hai, việc ghép về phó dự án', r2['lap-trinh-man']['quan']['co'] == 2 and r2['lap-trinh-man']['nay']['dang'] == 3 and r2['pho-xay-dung']['nay']['xong'] == 1 and r2['pho-xay-dung']['quan']['nguoi'] == 1, r2['lap-trinh-man']['quan'])
    c.execute("DELETE FROM pc_luong WHERE ma IN('n1','n2','n3')")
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
    kt('đội theo cỡ việc: sửa chữ thì ít người, nhiều ý thì đủ 12', len(cua[910000]['doi']['vai']) == 3 and len(cua[910002]['doi']['vai']) == 12 and all(set(v['doi']['vai']) <= tep and v['doi']['vai'][-1] == 'dua-len' and 'kiem-thu' in v['doi']['vai'] and v['doi']['vi'] for v in r['ds']))
    kt('việc đụng quyền, lương, giá thì có bảo mật và nhắc hỏi trước', 'bao-mat' in cua[910001]['doi']['vai'] and cua[910001]['doi']['hoi'] and cua[910003]['doi']['hoi'] and not cua[910000]['doi']['hoi'])
    kt('lọc sai thì từ chối', [q.get(V + d)[0] for d in ('?ngan=la', '?mang=la', '?moi=0', '?trang=0', '?moi=101')] == [400] * 5)
    kt('chỉ việc đã duyệt mới giao được, danh sách sai kiểu bị chặn', [q.post(V, {'ids': i})[0] for i in ([910002], [], 'x', [910000, 910000], [True], list(range(1, 32)))] == [400] * 6 and q.get('/tt/api/so-yeu-cau/duyet?ma=YC-910000')[1]['tt'] == 'hang')
    can = q.get(D)[1]
    kt('việc sẵn sàng giao được tính vào quân số', can['quan_so']['sap'] >= 2 and next(v for v in can['vai'] if v['ma'] == 'pho-chat-luong')['quan']['nguoi'] == 1, can['quan_so'])
    ma, k = q.post(V, {'ids': [910000, 910001]})
    kt('lệnh giao kèm nguyên văn và đội của từng việc, việc sang Đã gửi', ma == 200 and k['so'] == 2 and '<<< YC-910001' in k['chu'] and '- YC-910000: cỡ nhỏ, lap-trinh-man, kiem-thu, dua-len.' in k['chu'] and 'Hỏi chủ dự án trước' in k['chu'] and 'Quân số cho cả lượt: pho-' in k['chu'] and q.get('/tt/api/so-yeu-cau/duyet?ma=YC-910000')[1]['tt'] == 'gui', k)
    for i in (910010, 910011):
        c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,uu) VALUES(?,?,'tay','Sửa chữ trên nút tải bảng chấm công của từng phòng','hang',?,2)", (i, f'trung{i}', luc()))
    ma, k = q.post(V, {'ids': [910010, 910011]})
    kt('hai việc trùng câu: lệnh giao vẫn có chỉ dẫn cho từng việc', ma == 200 and all(f'- YC-{i}: cỡ ' in k['chu'] for i in (910010, 910011)), k)
    toi = [u.get('/tt/api/toi')[1]['user']['quyen'] for u in (q, a)]
    kt('đủ thẻ cho người giao việc, nhân viên không có thẻ nào', {'phong-lap-trinh', 'so-yeu-cau', 'lo-trinh', 'cau-truc'} <= set(toi[0]) and not {'phong-lap-trinh', 'cau-truc'} & set(toi[1]), toi)

    # ---------- Tệp của màn ----------
    man = doc('trung_tam', 'web', 'js', 'phong-lap-trinh.js') + doc('trung_tam', 'web', 'js', 'van-phong.js')
    kt('các tệp màn mở mới tải đều có và được nhắc tới', all(os.path.exists(os.path.join(WEB, *p.split('/'))) and (p.split('/')[1] if p.startswith('img') else p.split('/')[1].rsplit('.', 1)[0]) in man + doc('trung_tam', 'web', 'js', 'pl-san.js') for p in ('js/pl-san.js', 'js/pl-kich-ban.js', 'js/pl-mat-bang.js', 'js/pl-anh.js', 'css/phong-lap-trinh.css', 'img/pl-san.jpg', 'img/pl-dinh.png')))
    hinh = {v['ma']: doc('trung_tam', 'web', 'img', f"dt-{v['ma']}.svg") for v in q.get(D)[1]['vai'] if os.path.exists(os.path.join(WEB, 'img', f"dt-{v['ma']}.svg"))}
    kt('mỗi agent có gương mặt riêng, không lẫn mã chạy, biết đứng yên khi máy tắt chuyển động', len(hinh) == 15 == len(set(hinh.values())) and all('<script' not in s and 'http' not in s.replace('http://www.w3.org/2000/svg', '') and 'prefers-reduced-motion' in s for s in hinh.values()), sorted(hinh))
    # Nhận diện: màu bước ở mặt bằng và ở css là một, đều nằm trong bảng màu thương hiệu; gương mặt không còn áo, nền ngoài bộ màu
    hop = lambda x: int(x[1:3], 16) <= int(x[3:5], 16) <= int(x[5:7], 16)  # noqa: E731  dải xanh Hải Phong: đỏ ít nhất, lam nhiều nhất
    goc_mau = dict(re.findall(r"(\w+): '(#\w{6})'", re.search(r'VP\.MAU = \{(.*?)\}', doc('trung_tam', 'web', 'js', 'vp-do.js'))[1]))
    mb = {k: b or goc_mau[a] for k, a, b in re.findall(r"(\d|truong): (?:M\.(\w+)|'(#\w{6})')", re.search(r'PL\.MAU = \{(.*?)\}', doc('trung_tam', 'web', 'js', 'pl-mat-bang.js'))[1])}
    css_ = doc('trung_tam', 'web', 'css', 'phong-lap-trinh.css')
    cs = {k: re.search(re.escape(v) + r': (#\w{6});', css_)[1] for k, v in re.findall(r'\.pl-mat\.b(\d) \{ --m: var\((--[\w-]+)\)', css_)}
    nen_ = {k: re.findall(r'stop-color="(#\w{6})"', s) for k, s in hinh.items()}
    kt('đội agent theo nhận diện Hải Phong: năm bước dải xanh, vàng Bình minh cho ban dự án, đồng phục navy', mb == {('truong' if k == '0' else k): v for k, v in cs.items()} and mb['truong'] == '#C99D3E' and all(hop(mb[str(i)]) for i in range(1, 6)) and all('fill="#0D2B4D" d="M14 122' in s for s in hinh.values()) and all(hop(x) for k, ds in nen_.items() if k != 'truong' for x in ds) and 'VP.dongPhuc(' in doc('trung_tam', 'web', 'js', 'pl-san.js'), (mb, cs))
    # Màn Hệ thống gọi hàm nằm ở gói Phòng phát triển hệ thống mà quên tải gói đó thì bấm vào không chạy. taiJs đi qua skTaiPhong ở golive.js
    from trung_tam import tep as goi_tt  # noqa: E402
    js = lambda g: {t: re.sub(r'/\*.*?\*/', '', doc('trung_tam', 'web', 'js', t + '.js'), flags=re.S) for t in goi_tt.SAU[g] if os.path.exists(os.path.join(WEB, 'js', t + '.js'))}  # noqa: E731
    phong_js, he = js('phong-lap-trinh'), js('he-thong')
    khai = {n for x in phong_js.values() for n in re.findall(r'^(?:const|let|(?:async )?function|class)\s+([\w$]{3,})', x, re.M)}
    goi = {t: n for t, x in he.items() if (n := sorted(n for n in khai if re.search(r"(?<![\w$.'\"-])" + re.escape(n) + r"(?![\w$'-])", x)))}
    kt('màn Hệ thống dùng hàm của gói Phòng phát triển hệ thống thì tải gói đó trước', khai and goi and all('skTaiPhong()' in he[t] for t in goi), {t: n for t, n in goi.items() if 'skTaiPhong()' not in he[t]})
    san = doc('trung_tam', 'web', 'js', 'vp-san.js')
    kt('phòng 3D cuộn khuất thì ngừng vẽ, dọn thì thôi canh', 'new IntersectionObserver' in san and 'if (khuat) { chay = false; return; }' in san and 'theoMan.disconnect()' in san)
    ma_js = set(re.findall(r"'((?:pho|dieu|phan-tich|trai|kien|thiet|lap-trinh|kiem|bao|dua)-[a-z-]+)'", doc('trung_tam', 'web', 'js', 'pl-kich-ban.js')))
    kt('kịch bản mô phỏng chỉ dùng agent có thật, và luôn ghi là việc mẫu', ma_js and ma_js <= tep and 'Mô phỏng bằng việc mẫu' in doc('trung_tam', 'web', 'js', 'pl-san.js'), ma_js - tep)
