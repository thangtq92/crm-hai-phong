"""Kiểm bảng Việc của từng agent chỉ nói điều có bằng chứng: hook ghi lượt chạy thật, claude_nhip gửi đi, CRM nhận, việc chờ chưa ai nhận không đổ cho Leader dự án, phiên im thì là mất tin.
Chạy: python3 -X utf8 -B trung_tam/kiem/pl_bang_chung_kiem.py"""
import datetime as dt
import http.client
import json
import os
import re
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

if os.name != 'nt':  # phần mềm và Sổ tính theo giờ Việt Nam, máy cloud chạy UTC thì lệch 7 tiếng. Windows đọc tên múi giờ này thành UTC nên giữ giờ máy
    os.environ['TZ'] = 'Asia/Ho_Chi_Minh'
    time.tzset()
_t = tempfile.TemporaryDirectory(prefix='bang-chung-')
GHI = os.path.join(_t.name, 'rieng', 'agent-chay.jsonl')
os.environ['HP_AGENT_CHAY'] = GHI
os.environ.pop('HP_NHIP', None)
sys.path[:0] = [GOC, os.path.join(GOC, 'ban-cat')]
import agent_chay as A  # noqa: E402
import claude_nhip as C  # noqa: E402
from trung_tam import pl_bang_chung as BC, pl_hang as H, so_yeu_cau as SO  # noqa: E402

D, N = '/tt/api/phong-lap-trinh', '/tt/api/phong-claude/nhip'
HOOK = [sys.executable, '-X', 'utf8', '-B', os.path.join(GOC, 'ban-cat', 'agent_chay.py')]


def luc(phut=0):
    return (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds')


def hook(b, **k):
    return subprocess.run(HOOK, input=b if isinstance(b, str) else json.dumps(b), capture_output=True, text=True, encoding='utf-8', timeout=30, env={**os.environ, **k})


def su(ten, ma, loai, **k):
    """Dữ liệu đúng dạng tài liệu code.claude.com/docs/en/hooks."""
    return {'session_id': 'phien-bi-mat', 'transcript_path': '/x', 'cwd': '/x', 'hook_event_name': ten, 'agent_id': ma, 'agent_type': loai, **k}


def cong_cu(ma, mo_ta, loai='general-purpose'):
    return {'hook_event_name': 'PostToolUse', 'tool_name': 'Agent', 'tool_input': {'prompt': 'LENH-RIENG', 'description': mo_ta, 'subagent_type': loai}, 'tool_response': {'status': 'async_launched', 'agentId': ma}}


with May(8763) as m:
    kt = m.kt
    # ---------- Hook ----------
    ra = [hook(b) for b in (su('SubagentStart', 'agent-a1', 'kiem-thu'), su('SubagentStop', 'a1', 'kiem-thu', last_assistant_message='TRA-LOI-RIENG'), su('SubagentStart', 'a2', 'general-purpose'), cong_cu('a2', '[lap-trinh-may 2] VIEC-RIENG'),
                            su('SubagentStart', 'a3', 'Explore'), su('SubagentStop', 'a4', ''), cong_cu('a3', '[khong-co] Việc'))]
    ds = {r['id']: r for r in A.doc()}
    kt('mã agent lấy từ loại agent, loại chung thì từ thẻ, không rõ thì để trống, agent nội bộ không tính', {i: (r['ma'], bool(r['den'])) for i, r in ds.items()} == {A.bam('a1'): ('kiem-thu', True), A.bam('a2'): ('lap-trinh-may', False), A.bam('a3'): ('', False)}, ds)
    with open(GHI, encoding='utf-8') as f:
        tho = f.read()
    kt('tệp ghi không có câu lệnh, câu trả lời, tên việc, mã phiên; chỉ chủ máy đọc được', not any(x in tho for x in ('RIENG', 'bi-mat', 'a1"')) and (os.name == 'nt' or stat.S_IMODE(os.stat(GHI).st_mode) == 0o600))
    hook(su('SubagentStart', 'a1', 'kiem-thu'))
    kt('agent được gọi chạy tiếp thì lại là đang chạy, vẫn là một lượt', len(A.doc()) == 3 and not next(r for r in A.doc() if r['id'] == A.bam('a1'))['den'])
    hook(su('SubagentStop', 'a1', 'kiem-thu'))
    hong = [hook(b) for b in ('', 'không phải json', '[]', '{}', '{"hook_event_name":"SubagentStart","agent_id":{"x":1},"agent_type":[1]}', json.dumps(cong_cu('a9', 7)))] + [hook(su('SubagentStart', 'b1', 'kiem-thu'), HP_AGENT_CHAY='/proc/khong/ghi/duoc.jsonl')]
    kt('hook im lặng, thoát 0 kể cả khi dữ liệu lạ hay không ghi được', all((r.returncode, r.stdout, r.stderr) == (0, '', '') for r in ra + hong), [(r.returncode, r.stdout, r.stderr[-200:]) for r in ra + hong])
    lau = []
    for _ in range(3):
        bd = time.time()
        hook(su('SubagentStop', 'a4', ''))
        lau.append(time.time() - bd)
    kt('hook nhẹ, dưới nửa giây', min(lau) < .5, lau)
    with open(os.path.join(GOC, '.claude', 'settings.json'), encoding='utf-8') as f:
        cd = json.load(f)
    chan = cd['hooks'].pop('PreToolUse')  # chốt phiếu chuẩn, cố ý chặn: chỉ đúng một lệnh này, hành vi kiểm ở chan_giao_kiem.py
    kt('hook được chặn phiên chỉ có một: chốt phiếu chuẩn trước khi giao agent', [(g['matcher'], [h['command'] for h in g['hooks']]) for g in chan] == [
        ('Agent|Task', ['f="$CLAUDE_PROJECT_DIR"/ban-cat/chan_giao.py; [ ! -f "$f" ] || python3 -X utf8 -B "$f"'])], chan)
    gon = cd['hooks']['PostToolUse'].pop(0)  # rút gọn kết quả lệnh: phải chạy trước khi kết quả vào phiên nên không chạy nền, hành vi kiểm ở gon_ra_kiem.py
    kt('hook rút gọn kết quả lệnh: đúng một lệnh, hỏng thì bỏ qua, không chặn phiên', (gon['matcher'], [h['command'] for h in gon['hooks']]) == (
        'Bash', ['f="$CLAUDE_PROJECT_DIR"/ban-cat/gon_ra.py; [ ! -f "$f" ] || python3 -I -X utf8 -B "$f" 2>/dev/null || true']), gon)
    lenh = [h for k in cd['hooks'].values() for g in k for h in g['hooks']]
    kt('hook khai đúng sự kiện, chạy nền, không chặn phiên', set(cd) == {'$schema', 'hooks'} and set(cd['hooks']) == {'SubagentStart', 'SubagentStop', 'PostToolUse'} and cd['hooks']['PostToolUse'][0]['matcher'] == 'Agent|Task' and all(h['async'] is True and h['command'].endswith('|| true') and 'ban-cat/agent_chay.py' in h['command'] for h in lenh))
    if os.name != 'nt':
        r = subprocess.run(['sh', '-c', lenh[0]['command']], input=json.dumps(su('SubagentStart', 'qua-vo', 'bao-mat')), capture_output=True, text=True, env={**os.environ, 'CLAUDE_PROJECT_DIR': GOC}, timeout=30)
        thieu = subprocess.run(['sh', '-c', lenh[0]['command']], input='{}', capture_output=True, text=True, env={**os.environ, 'CLAUDE_PROJECT_DIR': '/khong/co'}, timeout=30)
        kt('đúng câu lệnh trong settings.json ghi được, kho thiếu tệp vẫn im lặng', any(x['ma'] == 'bao-mat' for x in A.doc()) and (r.returncode, r.stdout, r.stderr, thieu.returncode, thieu.stdout, thieu.stderr) == (0, '', '', 0, '', ''), (r, thieu))
    goi = []
    that_popen, that_doc, A.subprocess.Popen = A.subprocess.Popen, sys.stdin, lambda *a, **k: goi.append(a[0])
    for co in ('', '1'):
        os.environ['HP_NHIP'] = co
        with open(os.path.join(_t.name, 'vao.json'), 'w+', encoding='utf-8') as sys.stdin:
            json.dump(su('SubagentStop', 'a1', 'kiem-thu'), sys.stdin)
            sys.stdin.seek(0)
            A.main()
    A.subprocess.Popen, sys.stdin = that_popen, that_doc
    os.environ.pop('HP_NHIP')
    kt('chưa khai khóa thì hook không gọi mạng, khai rồi mới tự báo', len(goi) == 1 and goi[0][-2:] == ['--agent', '--gom'], goi)
    C.GOM = 0
    kt('nhiều agent cùng xong thì một tiến trình báo, tiến trình sau nhường', C.giu_cho_gom() is False and (open(os.path.join(os.path.dirname(GHI), C.TREN), 'w').close(), C.giu_cho_gom())[1] is True)
    # Nhật ký phiên con, cho phiên không nạp hook
    cc = os.environ['CLAUDE_CONFIG_DIR'] = os.path.join(_t.name, 'cau-hinh')
    cua_kho = A.thu_muc_kho(cc)
    nk = os.path.join(cua_kho[0], 'phien', 'subagents')
    os.makedirs(nk)
    gio = lambda p: (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=p)).isoformat().replace('+00:00', 'Z')  # noqa: E731
    for ten, meta, dong in (('n1', {'agentType': 'general-purpose', 'description': '[thiet-ke] VIEC-RIENG', 'finished': True}, [90, 60]), ('n2', {'agentType': 'bao-mat'}, [5, 1]), ('n3', {'agentType': 'bao-mat'}, [300, 200]), ('a1', {'agentType': 'kiem-thu'}, [5, 1])):
        with open(os.path.join(nk, f'agent-{ten}.jsonl'), 'w', encoding='utf-8') as f:
            f.write('\n'.join(json.dumps({'timestamp': gio(p), 'type': k, 'message': 'RIENG'}) for p, k in [(900, 'user')] + [(p, 'assistant') for p in dong]) + '\n{"do dang')
        with open(os.path.join(nk, f'agent-{ten}.meta.json'), 'w', encoding='utf-8') as f:
            json.dump(meta, f)
    x = {r['id']: r for r in A.doc(True)}
    kt('phiên không nạp hook thì đọc giờ từ nhật ký phiên con, trùng lượt hook đã ghi thì không đếm hai lần', (x[A.bam('n1')]['ma'], bool(x[A.bam('n1')]['den']), x[A.bam('n2')]['den'], bool(x[A.bam('n3')]['den'])) == ('thiet-ke', True, '', True) and luc(92) < x[A.bam('n1')]['tu'][:19] < luc(88) and len(x) == len(A.doc()) + 3 and 'RIENG' not in json.dumps(x), x)

    # Hook ghi lúc bắt đầu mà mất tin xong: lấy giờ xong ở nhật ký. Được gọi chạy tiếp thì vẫn là đang chạy
    def nhat_ky(ten, dong, **meta):
        with open(os.path.join(nk, f'agent-{ten}.jsonl'), 'w', encoding='utf-8') as f:
            f.write('\n'.join(json.dumps({'timestamp': gio(p), 'type': 'assistant'}) for p in dong))
        with open(os.path.join(nk, f'agent-{ten}.meta.json'), 'w', encoding='utf-8') as f:
            json.dump({'agentType': 'kiem-thu', **meta}, f)

    def hook_luc(ten, *cac):
        for su_, phut in cac:
            A.ghi({'id': A.bam(ten), 'su': su_, 'ma': 'kiem-thu', 'luc': (dt.datetime.now(A.VN) - dt.timedelta(minutes=phut)).isoformat(timespec='seconds')})
    truoc_ = open(GHI, encoding='utf-8').read()
    nhat_ky('h1', [60, 40], finished=True)
    hook_luc('h1', ('tu', 60))
    nhat_ky('h2', [60, 40], finished=True)
    hook_luc('h2', ('tu', 60), ('den', 40), ('tu', 3))
    nhat_ky('h3', [60, 40, 1])
    hook_luc('h3', ('tu', 60), ('den', 40), ('tu', 3))
    nhat_ky('h4', [60, 50, 10], finished=True)
    hook_luc('h4', ('tu', 60), ('den', 50), ('tu', 20))
    nhat_ky('h5', [20, 1])
    hook_luc('h5', ('tu', 20))
    nhat_ky('h6', [60, 30], finished=True)
    hook_luc('h6', ('tu', 60), ('den', 40))
    x = {r['id']: r for r in A.doc(True)}
    h = {t: x[A.bam(t)]['den'][:16] for t in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6')}
    kt('hook mất tin xong thì lấy giờ xong ở nhật ký, có giờ xong của hook thì giữ', h['h1'] and luc(41) <= x[A.bam('h1')]['den'][:19] <= luc(39) and luc(41) <= x[A.bam('h6')]['den'][:19] <= luc(39), h)
    kt('agent được gọi chạy tiếp thì vẫn là đang chạy dù nhật ký còn dấu xong của lần trước, xong lần sau mới là xong', (h['h2'], h['h3'], bool(h['h4']), h['h5']) == ('', '', True, ''), h)

    with open(GHI, 'w', encoding='utf-8') as f:  # các phép sau đếm theo những lượt ghi ở đầu bài
        f.write(truoc_)

    # Chỉ đọc nhật ký của kho này, không có cách nào trỏ sang chỗ khác
    khac = os.path.join(cc, 'projects', '-home-x-du-an-khac', 'phien', 'subagents')
    shutil.copytree(nk, khac)
    for duoi in ('.jsonl', '.meta.json'):
        os.rename(os.path.join(khac, 'agent-n2' + duoi), os.path.join(khac, 'agent-k2' + duoi))
    co, that_argv, that_ra = [], sys.argv, sys.stdout
    for them_ in (['--nhat-ky'], ['--nhat-ky', os.path.join(cc, 'projects')], ['--nhat-ky', os.path.dirname(os.path.dirname(khac))]):
        sys.argv = ['claude_nhip.py', '--agent', '--thu', *them_]
        with open(os.path.join(_t.name, 'ra.json'), 'w+', encoding='utf-8') as sys.stdout:
            C.main()
            sys.stdout.seek(0)
            co.append({r['id'] for r in json.load(sys.stdout)['chay']} & {A.bam('n2'), A.bam('k2')})
    sys.argv, sys.stdout = that_argv, that_ra
    os.environ.pop('CLAUDE_CONFIG_DIR')
    kt('--nhat-ky chỉ đọc nhật ký của kho này, có ghi thêm đường dẫn cũng không đọc dự án khác', co == [{A.bam('n2')}] * 3, co)
    kt('nhánh làm ở thư mục việc riêng vẫn tính vào kho chính', A.thu_muc_kho(cc)[0].endswith(re.sub('[^A-Za-z0-9]', '-', A.KHO)) and all(os.path.dirname(x) == os.path.join(cc, 'projects') for x in cua_kho))
    lenh_doi = open(os.path.join(GOC, '.claude', 'commands', 'doi-ky-thuat.md'), encoding='utf-8').read() + C.__doc__
    kt('lời dặn không bảo đọc cả thư mục nhật ký của máy', '--nhat-ky' in lenh_doi and not re.search(r'--nhat-ky\s+~', lenh_doi))

    cach = open(os.path.join(GOC, 'CACH-LAM-VIEC.md'), encoding='utf-8').read()
    kt('tài liệu cấm mở nhánh của người lạ và bắt soát tệp tự chạy', all(x in cach for x in ('từ fork', '`.claude/settings.json`, `ban-cat/agent_chay.py`, `ban-cat/claude_nhip.py`', 'agent `bao-mat` soát')))

    # ---------- CRM nhận ----------
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q, a = m.nguoi('quyetthang'), m.nguoi('a')
    khoa = q.post('/tt/api/phong-claude/khoa', {'viec': 'tao', 'mat_khau': m.mk})[1]['khoa']

    def bao(b, k=khoa):
        h = http.client.HTTPConnection('127.0.0.1', m.cong, timeout=15)
        h.request('POST', N, json.dumps(b).encode(), {'X-CRM': '1', 'X-Nhip-Key': k})
        r = h.getresponse()
        r.read()
        h.close()
        return r.status
    vai = lambda r: {v['ma']: v for v in r['vai']}  # noqa: E731
    r0 = q.get(D)[1]
    so_co = {m_ for d_ in SO.doc() if d_['kieu'] != 'tu_hoc' and d_['tt'] in ('xong', 'cho_len') for m_ in H.nguoi(d_)}
    kt('máy chưa ghi gì thì đúng những agent có tên trong Sổ mới có ghi nhận, còn lại để trống', r0['bang_chung']['luot'] == 0 and {ma for ma, v in vai(r0).items() if v['that']} == so_co and all(v['that']['nguon'] == 'so' for v in r0['vai'] if v['that']), so_co)
    kt('tổng việc xong bằng việc có ghi agent cộng việc không ghi', r0['bang_chung']['viec'] == r0['bang_chung']['co'] + r0['bang_chung']['khong'], r0['bang_chung'])
    b = C.than_agent()
    kt('gửi lượt chạy đúng dạng, sai khóa thì không nhận', bao(b, 'hpn_' + 'a' * 43) == 401 and bao(b) == 200 and bao(b) == 200 and c.execute('SELECT COUNT(*) FROM pc_chay').fetchone()[0] == len(b['chay']))
    r = q.get(D)[1]
    v = vai(r)
    kt('agent máy ghi đang chạy hiện là đang làm dù không ai gắn thẻ', v['lap-trinh-may']['nay']['dang'] == 1 and v['lap-trinh-may']['nay']['ds'][0]['may'] and not v['lap-trinh-may']['nay']['ds'][0]['suy'] and v['kiem-thu']['nay']['dang'] == 0, v['lap-trinh-may']['nay'])
    kt('số lượt 7 ngày, lần gần nhất và nguồn đúng bằng chứng', (v['kiem-thu']['that']['luot'], v['kiem-thu']['that']['nguon'], v['lap-trinh-may']['that']['luot']) == (1, 'may', 1) and r['bang_chung']['khong_ro'] == 1 and r['bang_chung']['luot'] == len(b['chay']), (v['kiem-thu']['that'], r['bang_chung']))
    mau = {'id': 'f' * 16, 'ma': 'kiem-thu', 'tu': luc(10), 'den': luc(5)}
    kt('lượt chạy sai kiểu bị từ chối, mã lạ thì ghi là chưa rõ vai', [bao({'chay': [mau | t]}) for t in ({'id': 'x'}, {'id': 5}, {'tu': ''}, {'den': luc(20)}, {'ma': 5}, {'tu': luc(-60)})] == [400] * 6 and bao({'chay': [mau] * 61}) == 400 and bao({'chay': [mau | {'ma': 'la-hoac'}]}) == 200 and c.execute('SELECT ma FROM pc_chay WHERE id=?', ('f' * 16,)).fetchone()[0] == '')
    c.execute("INSERT INTO pc_chay VALUES('e','thiet-ke',?,'',?),('d','dua-len',?,?,?),('c','dieu-phoi',?,?,?)", (luc(BC.CON_CHAY + 5), luc(), luc(60 * 24 * 20), luc(60 * 24 * 20), luc(), luc(60 * 24 * 100), luc(60 * 24 * 100), luc()))
    v = vai(q.get(D)[1])
    kt('bắt đầu quá lâu không thấy báo xong thì không còn là đang chạy, vẫn là đã có làm', v['thiet-ke']['nay']['dang'] == 0 and v['thiet-ke']['that']['luot'] == 1)
    kt('việc cũ hơn 7 ngày chỉ còn ở lần gần nhất', v['dua-len']['that']['luot'] == 0 and v['dua-len']['that']['cuoi'][:10] >= luc(60 * 24 * 20)[:10], v['dua-len']['that'])
    ke = lambda sql: ' '.join(x[3] for x in c.execute('EXPLAIN QUERY PLAN ' + sql, {'tuan': luc()[:10], 'moc': luc(), 'ma': '["kiem-thu"]'}))  # noqa: E731
    kt('đọc bảng lượt chạy theo chỉ mục, không quét cả bảng', all('SCAN pc_chay' not in ke(x) and 'SEARCH pc_chay' in ke(x) for x in (BC.SQL_TUAN, BC.SQL_CU, BC.SQL_DANG)), [ke(x) for x in (BC.SQL_TUAN, BC.SQL_CU, BC.SQL_DANG)])
    bao({'chay': []})
    kt('lượt quá 90 ngày thì xóa', not c.execute("SELECT 1 FROM pc_chay WHERE id='c'").fetchone())

    c.execute("WITH RECURSIVE s(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM s WHERE i<5100) INSERT INTO pc_chay SELECT printf('t%015d',i),'kiem-thu',?,?,? FROM s", (luc(60 * 24 * 30), luc(60 * 24 * 30), luc()))
    bao({'chay': [mau]})
    kt('giữ tối đa 5000 lượt mới nhất, lượt vừa báo không mất', c.execute('SELECT COUNT(*),SUM(id=?) FROM pc_chay', ('f' * 16,)).fetchone() == (5000, 1))
    c.execute('DELETE FROM pc_chay')
    ca = lambda: c.execute('SELECT den FROM pc_chay WHERE id=?', ('f' * 16,)).fetchone()[0]  # noqa: E731
    dau = (bao({'chay': [mau]}), ca(), bao({'chay': [mau | {'den': ''}]}), ca(), bao({'chay': [mau | {'den': luc(7)}]}), ca(), bao({'chay': [mau | {'den': luc(1)}]}), ca())
    kt('tin cũ tới sau tin xong thì không mở lại lượt đã xong, chỉ nhận giờ xong muộn hơn', dau[1] == dau[3] == dau[5] == mau['den'] < dau[7] and vai(q.get(D)[1])['kiem-thu']['nay']['dang'] == 0, dau)

    # ---------- Tin chỉ có lượt chạy không làm mới tin về việc ----------
    c.execute('DELETE FROM pc_chay')
    moc_bao = lambda: json.loads((c.execute("SELECT gia_tri FROM rieng WHERE khoa='phong_claude'").fetchone() or ['{}'])[0]).get('bao_luc', '')  # noqa: E731
    kt('mới chỉ có tin lượt chạy thì đội vẫn là chưa báo việc', moc_bao() == '' and q.get(D)[1]['cu'], moc_bao())
    bao({'phien': [{'ma': 'k', 'ten': 'Phiên k', 'tt': 'chay'}], 'luong': [{'ma': 'k', 'phien': 'k', 'ten': '[bao-mat] Soát', 'buoc': 'soat', 'luc': luc()}], 'kiem': {'dang': 0, 'dat': 5, 'hong': 0}})
    kt('tin có phiên, số kiểm thì là tin mới', moc_bao() >= luc(1) and not q.get(D)[1]['cu'])
    c.execute("UPDATE rieng SET gia_tri=json_set(gia_tri,'$.bao_luc',?) WHERE khoa='phong_claude'", (luc(50),))
    c.execute('UPDATE pc_phien SET nhan=?', (luc(50),))
    cu_ = moc_bao()
    ma_ = [bao(b_) for b_ in ({'chay': [mau]}, {'chay': []}, C.than_agent(), {})]
    x = q.get('/tt/api/phong-claude')[1]
    kt('tin chỉ có lượt chạy, kể cả rỗng, không làm phiên, luồng, số kiểm cũ hiện như mới', ma_ == [200] * 4 and moc_bao() == cu_ and x['cu'] and x['bao_luc'] == cu_ and x['chang']['kiem']['dat'] == 5 and x['tom']['dang_lam'] == 0 and vai(q.get(D)[1])['bao-mat']['nay']['im'] == 1, (ma_, moc_bao(), cu_))
    kt('lượt chạy trong tin đó vẫn được ghi', c.execute('SELECT COUNT(*) FROM pc_chay').fetchone()[0] > 1)

    # ---------- Việc chờ chưa ai nhận ----------
    for bang_ in ('pc_chay', 'pc_phien', 'pc_luong'):
        c.execute('DELETE FROM ' + bang_)
    p = lambda ma, tt='chay': {'ma': ma, 'ten': 'Phiên ' + ma, 'tt': tt}  # noqa: E731
    l = lambda ma, ph, ten, buoc='cho', **k: {'ma': ma, 'phien': ph, 'ten': ten, 'buoc': buoc, 'tu': luc(30), 'luc': luc(20), **k}  # noqa: E731,E741
    bao({'phien': [p('cu')], 'luong': [l(f'c{i}', 'cu', f'Việc cũ {i}', ghi='chờ bản trước') for i in range(12)] + [l('cv', 'cu', '[kiem-thu] Đang kiểm dở', 'kiem')]})
    c.execute("UPDATE pc_phien SET nhan=? WHERE ma='cu'", (luc(45),))
    # máy chủ thử đọc Sổ thật của kho: luồng w báo ngay lúc này để luôn mới hơn dòng Sổ vừa ghi cho cùng agent
    bao({'phien': [p('moi')], 'luong': [l(f'm{i}', 'moi', f'Việc mới {i}') for i in range(4)] + [l('t', 'moi', '[bao-mat] Rà quyền'), l('v', 'moi', 'Sửa nút tải', 'viet'), l('w', 'moi', '[lap-trinh-may] Viết đường gọi', 'viet', luc=luc())]})
    r = q.get(D)[1]
    v, cg = vai(r), r['chua_giao']
    kt('16 việc chờ không ghi ai: nằm ở Chưa giao cho ai, Leader dự án không bị đổ việc', (cg['so'], cg['im'], len(cg['ds'])) == (16, 12, 16) and v['truong']['nay']['cho'] == 0 and v['truong']['that'] is None, (cg['so'], cg['im'], v['truong']['nay']))
    kt('mỗi việc chưa giao nói rõ của phiên nào, từ lúc nào', all(x['ten'] and x['phien'].startswith('Phiên ') and x['luc'] and x['dich'].startswith('#phong-claude?phien=') for x in cg['ds']))
    kt('việc chờ có thẻ thì vẫn là của đúng agent', v['bao-mat']['nay']['cho'] == 1 and v['bao-mat']['nay']['suy'] == 0)
    kt('phiên đã im thì việc dở là mất tin, không tính đang làm dù phiên khác còn báo', (v['kiem-thu']['nay']['dang'], v['kiem-thu']['nay']['im']) == (0, 1), v['kiem-thu']['nay'])
    kt('việc suy ra từ chữ đếm riêng và không phải bằng chứng làm thật', v['lap-trinh-man']['nay']['suy'] == 1 and (v['lap-trinh-man']['that'] or {}).get('nguon') != 'bao' and v['lap-trinh-may']['that']['nguon'] == 'bao')
    bao({'chay': [mau | {'ma': 'lap-trinh-may', 'den': ''}]})
    kt('máy ghi và Claude báo cùng một người thì không đếm hai lần', vai(q.get(D)[1])['lap-trinh-may']['nay']['dang'] == 1)
    # Phiên vừa báo mà đang nghỉ hay chờ thì chưa im: im tính theo giờ tin cuối
    bao({'phien': [p('ngh', 'nghi')], 'luong': [l('g1', 'ngh', 'Việc chờ duyệt'), l('g2', 'ngh', '[thiet-ke] Vẽ mẫu', 'viet'), l('g3', 'ngh', '[dua-len] Chờ bản')]})
    r = q.get(D)[1]
    v, g1 = vai(r), next(x for x in r['chua_giao']['ds'] if x['ten'] == 'Việc chờ duyệt')
    kt('phiên vừa báo là đang nghỉ thì không bị ghi là đã im', g1['im'] is False and v['thiet-ke']['nay']['im'] == v['dua-len']['nay']['im'] == 0, (g1, v['thiet-ke']['nay']))
    kt('phiên đang nghỉ thì việc dở của nó là chờ, không phải đang làm', (v['thiet-ke']['nay']['dang'], v['thiet-ke']['nay']['cho'], v['thiet-ke']['quan']['co']) == (0, 1, 0), v['thiet-ke'])
    c.execute("UPDATE pc_phien SET nhan=? WHERE ma='ngh'", (luc(45),))
    r = q.get(D)[1]
    kt('phiên đang nghỉ mà lâu không báo thì mới là im', next(x for x in r['chua_giao']['ds'] if x['ten'] == 'Việc chờ duyệt')['im'] and vai(r)['thiet-ke']['nay']['im'] == 1)
    v = vai(q.get(D)[1])
    kt('đang làm tách rõ: có thẻ là chắc, không thẻ là đoán, máy ghi là chưa có tin xong', [(v[x]['nay']['dang'], v[x]['nay']['doan'], v[x]['nay']['may']) for x in ('lap-trinh-may', 'lap-trinh-man')] == [(1, 0, 0), (1, 1, 0)], (v['lap-trinh-may']['nay'], v['lap-trinh-man']['nay']))
    bao({'chay': [mau | {'id': 'a' * 16, 'ma': 'kien-truc', 'den': ''}]})
    n = vai(q.get(D)[1])['kien-truc']['nay']
    kt('lượt máy ghi chưa có tin xong: đếm riêng, nói rõ', (n['dang'], n['may']) == (1, 1) and 'chưa có tin xong' in n['ds'][0]['ten'].lower() and 'Đang' not in n['ds'][0]['ten'], n)
    # Mỗi lượt máy ghi là một người: bốn agent cùng vai chạy song song không phải một người ôm bốn việc
    c.execute('DELETE FROM pc_chay')
    bao({'chay': [mau | {'id': f'{i:016x}', 'ma': 'kiem-thu', 'den': ''} for i in range(4)]})
    r = q.get(D)[1]
    n = vai(r)['kiem-thu']
    kt('bốn lượt máy ghi song song: bốn người, không báo một người giữ bốn việc', (n['nay']['may'], n['quan']['co']) == (4, 4) and not any('việc cùng lúc' in x['chu'] for x in r['nghen']), (n['quan'], r['nghen']))
    bao({'phien': [p('moi')], 'luong': [l(f'o{i}', 'moi', f'[bao-mat] Soát {i}', 'soat') for i in range(4)] + [l('w', 'moi', '[kiem-thu 2] Kiểm', 'kiem')]})
    r = q.get(D)[1]
    kt('một agent thật sự giữ bốn việc có thẻ thì vẫn báo, đúng số', [x['chu'] for x in r['nghen'] if 'việc cùng lúc' in x['chu']] == ['Dương Tường Vy (Bảo mật) đang giữ 4 việc cùng lúc'] and vai(r)['bao-mat']['quan']['co'] == 1, r['nghen'])
    kt('có cả thẻ và lượt máy ghi thì không đếm một người hai lần', vai(r)['kiem-thu']['quan']['co'] == 4, vai(r)['kiem-thu'])
    kt('nhân viên vẫn không xem được', a.get(D)[0] == 403)

    # ---------- Cách tính từ Sổ ----------
    nay = dt.date.today().isoformat()
    d = lambda i, tt='xong', *ma, **k: {'id': i, 'kieu': 'yeu_cau', 'tt': tt, 'luc': nay + 'T00:01', 'nhom': 'tinh_nang', 'agent': [{'ma': x} for x in ma], **k}  # noqa: E731
    t, tong = BC.tinh([d('1', 'xong', 'bao-mat', 'bao-mat'), d('2', 'cho_len', 'bao-mat'), d('3', 'dang', 'kiem-thu'), d('4'), d('5', kieu='tu_hoc'), d('6', 'xong', 'thiet-ke', luc='2026-01-01T00:00')], {}, {})
    kt('Sổ: việc dở, tự học không tính; việc không ghi agent thì nói là không ghi', tong == {'viec': 3, 'co': 2, 'khong': 1} and t['bao-mat']['viec'] == 2 and 'kiem-thu' not in t and (t['thiet-ke']['viec'], t['thiet-ke']['cuoi'][:4]) == (0, '2026'), (t, tong))

    _, tong = BC.tinh([d('1', 'xong', 'bao-mat'), d('2', nhom='sua_loi'), d('3', nhom='golive'), d('4', nhom='tu_van'), d('5', kieu='hoi'), d('6', nhom='kiem'), d('7', nhom='cong_cu')], {}, {})
    kt('số việc xong của đội chỉ gồm việc viết mã, không gồm câu hỏi và dòng golive', tong == {'viec': 2, 'co': 1, 'khong': 1}, tong)

    # ---------- Chữ trên màn ----------
    js = ''.join(open(os.path.join(GOC, 'trung_tam', 'web', 'js', x), encoding='utf-8').read() for x in ('pl-doi.js', 'phong-lap-trinh.js'))
    kt('màn không còn chữ như có người trực', not re.search(r'Sẵn sàng<|Đang rảnh|đang rảnh|Pin đầy|>Nghỉ<|nhận việc được ngay', js) and js.count('Chưa có ghi nhận') >= 2 and 'Chưa giao cho ai' in js)
    if shutil.which('node'):
        JS = r'''const fs = require('fs'), noi = v => Array.isArray(v) ? v.map(noi).join('') : v == null || v === false ? '' : String(v);
const html = (s, ...v) => s.reduce((a, x, i) => a + noi(v[i - 1]) + x), fmt = { so: String, gio: x => x.slice(11, 16) }, icon = () => '', plMat = () => '';
const M = new Function('html', 'fmt', 'icon', 'plMat', fs.readFileSync(process.argv[2], 'utf8') + ';return { plhTT, plhNoi, plhGiu, plhBang, plhBaoCao, plhChua, plhMat, plhTienDo };')(html, fmt, icon, plMat);
const ds = (o = {}) => ({ ten: 'VIEC', buoc: 'viet', loai: 'dang', tu: '2026-12-31T08:00:00', luc: '2026-12-31T08:00:00', ghi: '', phut: 5, suy: false, may: false, ...o });
const vai = (nay, o = {}) => ({ ma: 'kiem-thu', so: 1, ten: 'Agent', ngan: 'A', viec: '', nay: { dang: 0, doan: 0, may: 0, cho: 0, hong: 0, xong: 0, im: 0, suy: 0, ds: [], ...nay }, quan: { nguoi: 0 }, that: null, ho_so: null, ...o });
const that = { viec: 0, luot: 0, cuoi: '2026-12-31T08:00:00', nguon: 'bao' }, V = { chac: vai({ dang: 1, ds: [ds()] }, { that }), doan: vai({ dang: 1, doan: 1, suy: 1, ds: [ds({ suy: true })] }), may: vai({ dang: 1, may: 1, ds: [ds({ may: true })] }, { that: { ...that, luot: 1, nguon: 'may' } }),
  het: vai({}, { that }), truong: vai({}, { ma: 'truong', quan: { nguoi: 1 } }), pho: vai({}, { ma: 'pho-xay-dung', quan: { nguoi: 1 } }), sap: vai({}, { ma: 'lap-trinh-may', quan: { nguoi: 2 } }) };
const kq = {}; for (const [k, v] of Object.entries(V)) kq[k] = { tt: M.plhTT(v), noi: M.plhNoi(v), giu: M.plhGiu(v), dong: M.plhBang({ vai: [v] }).split('<tbody>')[1], bc: M.plhBaoCao(v).join(' '), mat: M.plhMat(v), td: v.nay.ds.map(M.plhTienDo).join('') };
const viec = i => ({ ten: 'V' + i, phien: 'P', dich: '#', luc: '2026-12-31T08:00:00', ghi: '', im: false }), bc = { viec: 9, co: 1, khong: 8, luot: 0, khong_ro: 0 };
kq.chua = M.plhChua({ bang_chung: bc, chua_giao: { so: 60, im: 0, ds: Array.from({ length: 40 }, (_, i) => viec(i)) } }, true); kq.it = M.plhChua({ bang_chung: bc, chua_giao: { so: 4, im: 0, ds: [0, 1, 2, 3].map(viec) } }, true, true);
console.log(JSON.stringify(kq));'''
        pr = subprocess.run(['node', '-', os.path.join(GOC, 'trung_tam', 'web', 'js', 'pl-doi.js')], input=JS, capture_output=True, text=True, encoding='utf-8', timeout=60)
        k = json.loads(pr.stdout) if pr.returncode == 0 else {}
        kt('đọc được chữ của màn Đội agent', bool(k), pr.stderr[-500:])
    if shutil.which('node') and k:
        lam_ = re.compile(r'(?<!thể )đang làm|(?<!có thể )Đang làm', re.I)
        kt('việc có thẻ của phiên đang báo: mọi chỗ cùng nói đang làm, không chỗ nào nói không làm', all('đang làm' in k['chac'][x].lower() for x in ('noi', 'giu', 'dong', 'bc')) and k['chac']['tt'] == 'dang' and 'Không làm' not in k['chac']['dong'], k['chac'])
        kt('việc đoán người làm: thẻ, bảng, báo cáo đều nói là đoán, mặt không vẽ như đang gõ', not any(lam_.search(k['doan'][x]) for x in ('noi', 'giu', 'dong', 'bc')) and 'đoán' in k['doan']['noi'] and 'đoán' in k['doan']['bc'] and k['doan']['tt'] != 'dang' and 'plh-go' not in k['doan']['mat'], k['doan'])
        kt('lượt máy ghi chưa có tin xong thì nói đúng như vậy, không nói đang làm', all('chưa có tin xong' in k['may'][x].lower() for x in ('noi', 'giu', 'bc', 'td')) and not any(lam_.search(k['may'][x]) for x in ('noi', 'giu', 'dong', 'bc', 'td')) and k['may']['tt'] != 'dang', k['may'])
        kt('hết việc thì không nói đang làm', not any(lam_.search(k['het'][x]) for x in ('noi', 'giu', 'dong', 'bc')), k['het'])
        kt('Leader, Phó không giữ việc thì không ghi đang cần 1 người; vai khác vẫn ghi', not any('</b> người' in k[x]['dong'] for x in ('truong', 'pho')) and '2</b> người' in k['sap']['dong'], (k['truong']['dong'], k['pho']['dong']))
        kt('số việc xong của đội ghi rõ là việc viết mã', re.search(r'việc viết mã', k['chua']) and 'tính năng' in k['chua'], k['chua'][:300])
        kt('chưa giao cho ai: điện thoại hiện 5 việc rồi Xem thêm, đã bấm thì mở hết, ít việc thì không có nút', k['chua'].count('class="them"') == 35 and 'data-chua-them' in k['chua'] and 'Xem thêm 35 việc' in k['chua'] and 'data-chua-them' not in k['it'] and 'class="plh-chua het"' in k['it'], k['it'])
        kt('việc cũ hơn bấm được sang Phòng Claude', re.search(r'<a [^>]*href="#phong-claude"[^>]*>[^<]*20 việc cũ hơn', k['chua']), k['chua'][-400:])
        css_ = open(os.path.join(GOC, 'trung_tam', 'web', 'css', 'pl-doi.css'), encoding='utf-8').read()
        kt('phần gấp chỉ ở điện thoại, nút Xem thêm có người nghe', '.plh-chua:not(.het) .them { display: none; }' in css_ and '[data-chua-them]' in js)
