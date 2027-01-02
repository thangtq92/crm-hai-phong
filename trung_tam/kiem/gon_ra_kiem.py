"""Mỗi lệnh tốn ít token nhất: ban-cat/gon_ra.py rút gọn đúng, không giấu dòng hỏng, không làm hỏng lệnh; agent nào cũng có trần lượt và ngưỡng tự tóm tắt."""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unicodedata

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEP = os.path.join(GOC, 'ban-cat', 'gon_ra.py')
if not os.path.exists(TEP):
    print('gon_ra_kiem.py: gói phát hành không mang ban-cat, bỏ qua')
    sys.exit(0)
KQ = []


def ok(ten, dat):
    KQ.append(dat)
    print('  Đạt  ' if dat else '  SAI  ', ten)


with tempfile.TemporaryDirectory() as tam:
    noi = os.path.join(tam, 'kq')

    def chay(vao, n=None):
        r = subprocess.run([sys.executable, '-I', '-X', 'utf8', '-B', TEP], input=vao if isinstance(vao, str) else json.dumps(vao), capture_output=True, text=True, encoding='utf-8', env={**os.environ, 'HP_GON_RA': n or noi})
        return r.returncode, json.loads(r.stdout)['hookSpecificOutput'] if r.stdout.strip() else {}

    goi = lambda chu, **k: {'session_id': 's', 'tool_name': 'Bash', 'tool_response': {'stdout': chu, 'stderr': 'cảnh báo nhỏ', 'interrupted': False, 'isImage': False}, **k}  # noqa: E731
    ok('kết quả ngắn thì giữ nguyên, không thêm chữ nào', chay(goi('a' * 8000)) == (0, {}))
    dai = '\n'.join(f'dòng {i} bình thường' for i in range(1000)) + '\n  SAI   lãi lệch 5 đồng\n' + '\n'.join(f'dòng sau {i}' for i in range(1000)) + '\nkiem.py: 9/10 đạt'
    ma, r = chay(goi(dai))
    moi = r.get('updatedToolOutput', {})
    chu = moi.get('stdout', '')
    tep = (re.search(r' ở (\S+\.txt)', chu) or ['', ''])[1]
    ok('kết quả dài thì rút dưới 8.000 ký tự, giữ đầu và cuối', ma == 0 and len(dai) > 20000 and len(chu) < 8000 and chu.startswith('dòng 0 ') and chu.endswith('9/10 đạt'))
    ok('dòng báo hỏng nằm ở giữa vẫn hiện', 'SAI   lãi lệch 5 đồng' in chu)
    ok('các phần khác của kết quả giữ nguyên', {k: v for k, v in moi.items() if k != 'stdout'} == {'stderr': 'cảnh báo nhỏ', 'interrupted': False, 'isImage': False})
    with open(tep, encoding='utf-8') as f:
        ok('bản đủ nằm ở tệp đã nêu, chỉ mình đọc được', f.read() == dai and (os.name == 'nt' or os.stat(tep).st_mode & 0o77 == 0))
    ok('toàn dòng báo hỏng thì vẫn dưới trần và nói là còn nữa', len(s := chay(goi('\n'.join(f'SAI dòng hỏng {i}' for i in range(5000))))[1]['updatedToolOutput']['stdout']) < 9000 and 'dòng chắc hỏng' in s)
    giua = lambda d: chay(goi('đầu\n' * 1500 + d + '\n' + 'cuối\n' * 1500))[1]['updatedToolOutput']['stdout']  # noqa: E731
    mau = ('kiem_a.py: 9/10 đạt', '✗ lãi khác', 'LỆCH 5 đồng', 'ValueError: x', 'Exception: y', 'Killed', unicodedata.normalize('NFD', 'Đạt 3, hỏng 2'), 'TRẢ LẠI bản này')
    ok('mọi kiểu dòng báo hỏng ở giữa đều hiện, kể cả chữ dấu rời', not (sot := [m for m in mau if unicodedata.normalize('NFC', m) not in giua(m)]) or sot)
    ok('dòng đạt đủ thì không bị coi là hỏng', 'báo hỏng' not in giua('kiem_a.py: 10/10 đạt\n  Đạt   nhập sai khóa thì bị từ chối\nĐạt 21, hỏng 0'))
    ok('trăm dòng Đạt có chữ sai không đẩy mất lỗi thật', 'SAI   LỖI THẬT' in giua('  Đạt   nhập sai khóa\n' * 100 + 'cảnh báo nhỏ\n' * 200 + '  SAI   LỖI THẬT'))
    ok('chữ SAI giữa một dòng rất dài vẫn hiện', 'SAI ở giữa' in giua('x' * 15000 + ' SAI ở giữa ' + 'y' * 15000) and 'SAI ở giữa' in chay(goi('x' * 15000 + ' SAI ở giữa ' + 'y' * 15000))[1]['updatedToolOutput']['stdout'])
    ok('dòng hỏng nằm đúng mép cắt thì còn nguyên', all('  SAI   ngay mép' in chay(goi('a' * (k - 1) + '\n  SAI   ngay mép\n' + 'b' * 20 + '\n' + 'c\n' * 6000))[1]['updatedToolOutput']['stdout'].replace('\nSAI', '\n  SAI') for k in range(2485, 2505)))
    cu = os.path.join(noi, 'cu.txt')
    open(cu, 'w').close()
    os.utime(cu, (time.time() - 3 * 86400,) * 2)
    chay(goi('b' * 9000))
    ok('tệp kết quả quá hai ngày thì tự dọn, tệp mới còn', not os.path.exists(cu) and os.path.exists(tep))
    ok('ảnh, kết quả đã lưu sẵn, công cụ khác: không đụng', all(chay(x)[1] == {} for x in (
        goi('', tool_response={'stdout': 'x' * 9000, 'isImage': True}), goi('', tool_response={'stdout': 'x' * 9000, 'persistedOutputPath': '/a'}), goi('x' * 9000, tool_name='Read'))))
    ok('dữ liệu hỏng, không ghi được tệp: thoát êm, giữ kết quả gốc', chay('không phải json') == (0, {}) and chay(goi('x' * 9000), TEP) == (0, {}))
    nh = [chay(goi('ngắn', agent_id='a1', session_id='m'))[1].get('additionalContext', '') for _ in range(61)]
    ok('agent tới 60 lệnh thì được nhắc bàn giao đúng một lần, không bảo bỏ bài kiểm', [i for i, x in enumerate(nh, 1) if x] == [60] and 'Không bỏ bài kiểm' in nh[59])
    ok('agent khác đếm riêng', chay(goi('ngắn', agent_id='a2', session_id='m'))[1] == {})
with open(os.path.join(GOC, '.claude', 'settings.json'), encoding='utf-8') as f:
    moc = json.load(f)['hooks'].get('PostToolUse', [])
ok('Claude Code được khai gọi sau mỗi lệnh Bash', any(m['matcher'] == 'Bash' and 'gon_ra.py' in h['command'] for m in moc for h in m['hooks']))
thieu = []
for p in glob.glob(os.path.join(GOC, '.claude', 'agents', '*.md')):
    with open(p, encoding='utf-8') as f:
        dau = f.read().split('---')[1]
    luot, cua = re.search(r'(?m)^maxTurns: (\d+)$', dau), re.search(r'(?m)^autoCompactWindow: (\d+)$', dau)
    if not luot or not 20 <= int(luot[1]) <= 100 or not cua or not 100_000 <= int(cua[1]) <= 150_000:
        thieu.append(os.path.basename(p))
ok(f'agent nào cũng có trần lượt và tự tóm tắt sớm {thieu or ""}', not thieu)
print(f'gon_ra_kiem.py: {sum(KQ)}/{len(KQ)} đạt')
sys.exit(not all(KQ))
