"""Lệnh giao cho agent phải là phiếu chuẩn đã điền đủ: ban-cat/chan_giao.py chặn đúng, không chặn nhầm."""
import json
import os
import subprocess
import sys
import tempfile
import time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEP = os.path.join(GOC, 'ban-cat', 'chan_giao.py')
if not os.path.exists(TEP):
    print('chan_giao_kiem.py: gói phát hành không mang ban-cat, bỏ qua')
    sys.exit(0)
sys.path[:0] = [GOC, os.path.join(GOC, 'ban-cat')]
import chan_giao as C  # noqa: E402

from trung_tam import phieu_lenh as P  # noqa: E402

DU = {'muc_tieu': 'Lọc đơn theo ngày', 'pham_vi': 'màn Đơn hàng', 'vi_du': 'User: lọc 01/12. Assistant: chỉ ra đơn ngày đó.',
      'phai': ['FILTER ở máy chủ'], 'khong': ['CHANGE cách tính doanh số'], 'xong': ['Đúng đơn trong khoảng ngày']}
KQ = []


def ok(ten, dat):
    KQ.append(dat)
    print('  Đạt  ' if dat else '  SAI  ', ten)


def chay(vao):
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', TEP], input=vao, capture_output=True, text=True, encoding='utf-8', cwd=GOC, env={**os.environ, 'CLAUDE_PROJECT_DIR': GOC})
    return r.returncode, r.stderr


goi = lambda chu, loai='lap-trinh-may': json.dumps({'tool_name': 'Agent', 'tool_input': {'prompt': chu, 'subagent_type': loai}})  # noqa: E731
phieu = lambda p, chot=True: P.ca([P.mot('THU', 'Thêm nút lọc ngày', p, chot=chot)])  # noqa: E731
ok('phiếu đủ mục thì được giao', chay(goi(phieu(DU))) == (0, ''))
ok('lệnh viết tay không theo khuôn thì bị chặn, nói rõ cách làm', (r := chay(goi('Mã luồng: api. Việc: làm cổng API.')))[0] == 2 and 'phieu_lenh.py' in r[1])
ok('phiếu máy mới xếp nháp, còn [MISSING], thì bị chặn', chay(goi(phieu(DU, False)))[0] == 2)
ok('bỏ trống từng mục thì chặn đúng mục đó', all(t in chay(goi(phieu({**DU, k: v})))[1] for k, v, t in (
    ('muc_tieu', '', '## GOAL'), ('phai', [], '## You MUST'), ('khong', [], '## You MUST NOT'), ('xong', [], '## ACCEPTANCE CRITERIA'), ('vi_du', '', '<examples>'))))
with tempfile.TemporaryDirectory() as d:
    for ten, p in (('du.md', phieu(DU)), ('thieu.md', phieu({**DU, 'xong': []}))):
        with open(os.path.join(d, ten), 'w', encoding='utf-8') as f:
            f.write(p)
    ok('dẫn tới tệp phiếu đủ thì được giao, tệp thiếu thì bị chặn', chay(goi(f'Đọc và làm theo {d}/du.md'))[0] == 0 and chay(goi(f'Đọc và làm theo {d}/thieu.md'))[0] == 2)
ok('dẫn tới tệp không có thật thì bị chặn', chay(goi('Đọc và làm theo /khong/co/that.md'))[0] == 2)
ok('dòng trống sau đề mục, xuống dòng kiểu Windows, mục con thì vẫn được giao', all(chay(goi(x))[0] == 0 for x in (
    phieu(DU).replace('## You MUST\n', '## You MUST\n\n'), phieu(DU).replace('\n', '\r\n'), phieu(DU).replace('## You MUST\n', '## You MUST\n### Máy chủ\n'))))
nhieu = [f'Sửa trung_tam/t{i}.py' for i in range(9)]
ok('phiếu ôm quá 8 tệp mã thì bị chặn, bảo chia nhỏ', (r := chay(goi(phieu({**DU, 'phai': nhieu}))))[0] == 2 and 'Chia thành nhiều phiếu' in r[1])
ok('đúng 8 tệp, hoặc tệp chỉ nằm ở mục cấm đụng, thì được giao', chay(goi(phieu({**DU, 'phai': nhieu[:8]})))[0] == 0 and chay(goi(phieu({**DU, 'khong': nhieu})))[0] == 0)
luc = time.time()
ok('lệnh dài một chuỗi liền không làm chốt chạy quá hạn 10 giây', chay(goi('a' * 200_000))[0] == 2 and time.time() - luc < 3)
ok('agent chỉ tra cứu thì không cần phiếu', chay(goi('Tìm chỗ tính hoa hồng', 'Explore'))[0] == 0)
ok('lời gọi không đọc được thì không chặn nhầm', chay('không phải json')[0] == 0)
with open(os.path.join(GOC, '.claude', 'settings.json'), encoding='utf-8') as f:
    moc = json.load(f)['hooks'].get('PreToolUse', [])
ok('Claude Code được khai gọi chốt này trước mỗi lần giao', any('Agent' in m['matcher'] and 'chan_giao.py' in h['command'] for m in moc for h in m['hooks']))
print(f'chan_giao_kiem.py: {sum(KQ)}/{len(KQ)} đạt')
sys.exit(not all(KQ))
