"""Kiểm bảng Việc của từng agent chỉ nói điều có bằng chứng: hook ghi lượt chạy thật, claude_nhip gửi đi, CRM nhận, việc chờ chưa ai nhận không đổ cho Trưởng dự án, phiên im thì là mất tin.
Chạy: python3 -X utf8 -B trung_tam/kiem/pl_bang_chung_kiem.py"""
import datetime as dt
import http.client
import json
import os
import re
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
from trung_tam import pl_bang_chung as BC, so_yeu_cau as SO  # noqa: E402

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
    nk = os.path.join(_t.name, 'du-an', 'phien', 'subagents')
    os.makedirs(nk)
    gio = lambda p: (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=p)).isoformat().replace('+00:00', 'Z')  # noqa: E731
    for ten, meta, dong in (('n1', {'agentType': 'general-purpose', 'description': '[thiet-ke] VIEC-RIENG', 'finished': True}, [90, 60]), ('n2', {'agentType': 'bao-mat'}, [5, 1]), ('n3', {'agentType': 'bao-mat'}, [300, 200]), ('a1', {'agentType': 'kiem-thu'}, [5, 1])):
        with open(os.path.join(nk, f'agent-{ten}.jsonl'), 'w', encoding='utf-8') as f:
            f.write('\n'.join(json.dumps({'timestamp': gio(p), 'type': k, 'message': 'RIENG'}) for p, k in [(900, 'user')] + [(p, 'assistant') for p in dong]) + '\n{"do dang')
        with open(os.path.join(nk, f'agent-{ten}.meta.json'), 'w', encoding='utf-8') as f:
            json.dump(meta, f)
    x = {r['id']: r for r in A.doc(_t.name)}
    kt('phiên không nạp hook thì đọc giờ từ nhật ký phiên con, trùng lượt hook đã ghi thì không đếm hai lần', (x[A.bam('n1')]['ma'], bool(x[A.bam('n1')]['den']), x[A.bam('n2')]['den'], bool(x[A.bam('n3')]['den'])) == ('thiet-ke', True, '', True) and luc(92) < x[A.bam('n1')]['tu'][:19] < luc(88) and len(x) == len(A.doc()) + 3 and 'RIENG' not in json.dumps(x), x)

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
    so_co = {a_['ma'] for d_ in SO.doc() if d_['kieu'] != 'tu_hoc' and d_['tt'] in ('xong', 'cho_len') for a_ in d_.get('agent') or []}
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
    bao({'chay': []})
    kt('lượt quá 90 ngày thì xóa', not c.execute("SELECT 1 FROM pc_chay WHERE id='c'").fetchone())

    # ---------- Việc chờ chưa ai nhận ----------
    c.execute('DELETE FROM pc_chay')
    p = lambda ma, tt='chay': {'ma': ma, 'ten': 'Phiên ' + ma, 'tt': tt}  # noqa: E731
    l = lambda ma, ph, ten, buoc='cho', **k: {'ma': ma, 'phien': ph, 'ten': ten, 'buoc': buoc, 'tu': luc(30), 'luc': luc(20), **k}  # noqa: E731,E741
    bao({'phien': [p('cu')], 'luong': [l(f'c{i}', 'cu', f'Việc cũ {i}', ghi='chờ bản trước') for i in range(12)] + [l('cv', 'cu', '[kiem-thu] Đang kiểm dở', 'kiem')]})
    c.execute("UPDATE pc_phien SET nhan=? WHERE ma='cu'", (luc(45),))
    # máy chủ thử đọc Sổ thật của kho: luồng w báo ngay lúc này để luôn mới hơn dòng Sổ vừa ghi cho cùng agent
    bao({'phien': [p('moi')], 'luong': [l(f'm{i}', 'moi', f'Việc mới {i}') for i in range(4)] + [l('t', 'moi', '[bao-mat] Rà quyền'), l('v', 'moi', 'Sửa nút tải', 'viet'), l('w', 'moi', '[lap-trinh-may] Viết đường gọi', 'viet', luc=luc())]})
    r = q.get(D)[1]
    v, cg = vai(r), r['chua_giao']
    kt('16 việc chờ không ghi ai: nằm ở Chưa giao cho ai, Trưởng dự án không bị đổ việc', (cg['so'], cg['im'], len(cg['ds'])) == (16, 12, 16) and v['truong']['nay']['cho'] == 0 and v['truong']['that'] is None, (cg['so'], cg['im'], v['truong']['nay']))
    kt('mỗi việc chưa giao nói rõ của phiên nào, từ lúc nào', all(x['ten'] and x['phien'].startswith('Phiên ') and x['luc'] and x['dich'].startswith('#phong-claude?phien=') for x in cg['ds']))
    kt('việc chờ có thẻ thì vẫn là của đúng agent', v['bao-mat']['nay']['cho'] == 1 and v['bao-mat']['nay']['suy'] == 0)
    kt('phiên đã im thì việc dở là mất tin, không tính đang làm dù phiên khác còn báo', (v['kiem-thu']['nay']['dang'], v['kiem-thu']['nay']['im']) == (0, 1), v['kiem-thu']['nay'])
    kt('việc suy ra từ chữ đếm riêng và không phải bằng chứng làm thật', v['lap-trinh-man']['nay']['suy'] == 1 and (v['lap-trinh-man']['that'] or {}).get('nguon') != 'bao' and v['lap-trinh-may']['that']['nguon'] == 'bao')
    bao({'chay': [mau | {'ma': 'lap-trinh-may', 'den': ''}]})
    kt('máy ghi và Claude báo cùng một người thì không đếm hai lần', vai(q.get(D)[1])['lap-trinh-may']['nay']['dang'] == 1)
    kt('nhân viên vẫn không xem được', a.get(D)[0] == 403)

    # ---------- Cách tính từ Sổ ----------
    nay = dt.date.today().isoformat()
    d = lambda i, tt='xong', *ma, **k: {'id': i, 'kieu': 'yeu_cau', 'tt': tt, 'luc': nay + 'T00:01', 'agent': [{'ma': x} for x in ma], **k}  # noqa: E731
    t, tong = BC.tinh([d('1', 'xong', 'bao-mat', 'bao-mat'), d('2', 'cho_len', 'bao-mat'), d('3', 'dang', 'kiem-thu'), d('4'), d('5', kieu='tu_hoc'), d('6', 'xong', 'thiet-ke', luc='2026-01-01T00:00')], {}, {})
    kt('Sổ: việc dở, tự học không tính; việc không ghi agent thì nói là không ghi', tong == {'viec': 3, 'co': 2, 'khong': 1} and t['bao-mat']['viec'] == 2 and 'kiem-thu' not in t and (t['thiet-ke']['viec'], t['thiet-ke']['cuoi'][:4]) == (0, '2026'), (t, tong))

    # ---------- Chữ trên màn ----------
    js = ''.join(open(os.path.join(GOC, 'trung_tam', 'web', 'js', x), encoding='utf-8').read() for x in ('pl-doi.js', 'phong-lap-trinh.js'))
    kt('màn không còn chữ như có người trực', not re.search(r'Sẵn sàng<|Đang rảnh|đang rảnh|Pin đầy|>Nghỉ<|nhận việc được ngay', js) and js.count('Chưa có ghi nhận') >= 2 and 'Chưa giao cho ai' in js)
