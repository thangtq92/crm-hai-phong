"""Thử viec.py bằng kho giả, bài kiểm giả, máy chủ giả. Không đụng mạng, kho thật hay máy chủ thật."""
import importlib.util, io, os, shutil, stat, subprocess, sys, tempfile, contextlib, types
H = os.path.dirname(os.path.abspath(__file__)); GIT = r'C:\Program Files\Git\cmd\git.exe'
T = tempfile.mkdtemp(prefix='thu-viec-'); C = os.path.join(T, 'chinh'); BC = os.path.join(C, 'ban-cat'); os.makedirs(BC)
kq = [0, 0]
def kt(t, d, x=''): kq[not d] += 1; print(('  đạt  ' if d else '  HỎNG ') + t, '' if d else str(x)[-600:])
def g(*a, o=C): return subprocess.run([GIT, '-C', o, *a], capture_output=True, text=True, encoding='utf-8').stdout.strip()
def w(p, s): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf-8', newline='\n').write(s)
def v(*a, o): r = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(BC, 'viec.py'), *a], cwd=o, capture_output=True, text=True, encoding='utf-8'); return r.returncode, r.stdout + r.stderr
for f in ('loi/a.py', 'loi/b.py', 'trung_tam/t.py', 'du_an/msmile/m.py'): w(os.path.join(C, f), '\n'.join(f'x{i} = {i}' for i in range(30)) + '\n')
w(os.path.join(C, 'chay.py'), ''); w(os.path.join(C, 'du_an/msmile/du_an.json'), '{}'); w(os.path.join(BC, 'len.sh'), 'gia'); w(os.path.join(BC, 'sao-luu/sao-luu-crm'), 'gia')
w(os.path.join(C, '.gitignore'), 'ban-cat/*.tgz\nban-cat/chot-*/\n')
w(os.path.join(C, 'LICH-SU-GOLIVE.md'), '| Phiên bản | Lên lúc | Nội dung chính | Tên gói |\n|---|---|---|---|\n| **3.12 (đang chạy)** | a | b | tz20 |\n\n---\n\n## 3.12, 26/12\n\ncũ\n')
w(os.path.join(BC, 'chot.py'), "import sys,os,time\nn,s=sys.argv[1:3]; b=os.path.join(os.environ['CHOT_BC'],'chot-'+n); os.makedirs(b); time.sleep(1.5)\nif 'HONG' in open(os.path.join(s,'loi','a.py'),encoding='utf-8').read(): sys.exit(1)\nopen(b+'.tgz','w').write('goi')\n")
shutil.copy(os.path.join(H, 'viec.py'), BC); shutil.copy(os.path.join(H, 'ph_may.py'), BC); g('init', '-b', 'main')
for k, x in (('user.name', 't'), ('user.email', 't@t'), ('core.autocrlf', 'false')): g('config', k, x)
g('add', '-A'); g('commit', '-qm', 'dau'); subprocess.run([GIT, 'init', '-q', '--bare', os.path.join(T, 'xa.git')]); g('remote', 'add', 'origin', os.path.join(T, 'xa.git')); g('push', '-qu', 'origin', 'main'); goc = g('rev-parse', 'main')
V = lambda t: os.path.join(T, 'crm-viec', t)
def sua(t, f, a, b): p = os.path.join(V(t), f); s = open(p, encoding='utf-8').read(); assert a in s; w(p, s.replace(a, b)); g('commit', '-qam', t + ' sua ' + f, o=V(t))
for t in ('mot', 'hai', 'ba', 'hu', 'do'): r = v('moi', t, o=C); kt('mở việc ' + t, r[0] == 0 and os.path.isdir(V(t)), r)
kt('tên lạ bị chặn', v('moi', '../x', o=C)[0] != 0); kt('gộp ở bản chính bị chặn', v('gop', o=C)[0] != 0)
sua('mot', 'loi/a.py', 'x2 = 2\n', 'x2 = 200\n'); sua('hai', 'loi/a.py', 'x25 = 25\n', 'x25 = 2500\n')
ps = [subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(BC, 'viec.py'), 'gop'], cwd=V(t), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8') for t in ('mot', 'hai')]
ra = [p.communicate()[0] for p in ps]; s = open(os.path.join(C, 'loi/a.py'), encoding='utf-8').read()
kt('hai phiên gộp cùng lúc, cùng tệp: giữ đủ cả hai', all(p.returncode == 0 for p in ps) and 'x2 = 200\n' in s and 'x25 = 2500' in s, ra)
kt('phiên sau tự chờ', any('tự chờ' in x for x in ra), ra); kt('GitHub giả khớp bản chính', g('ls-remote', 'origin', 'main').split()[0] == g('rev-parse', 'main'))
sua('ba', 'loi/a.py', 'x2 = 2\n', 'x2 = 999\n'); m = g('rev-parse', 'main'); r = v('gop', o=V('ba'))
kt('trùng đúng dòng thì dừng, chỉ rõ tệp, không đè', r[0] != 0 and 'loi/a.py' in r[1] and g('rev-parse', 'main') == m and not g('status', '--porcelain', o=V('ba')), r)
sua('hu', 'loi/a.py', 'x9 = 9\n', 'x9 = "HONG"\n'); r = v('gop', o=V('hu')); kt('kiểm hỏng thì không gộp', r[0] != 0 and g('rev-parse', 'main') == m, r)
sua('do', 'loi/b.py', 'x1 = 1\n', 'x1 = 11\n'); p = os.path.join(C, 'loi/b.py'); cu = open(p, encoding='utf-8').read(); w(p, cu + '# dang sua do\n'); r = v('gop', o=V('do'))
kt('thư mục chung có tệp sửa dở trùng: dừng, giữ nguyên tệp dở', r[0] != 0 and 'dang sua do' in open(p, encoding='utf-8').read() and g('rev-parse', 'main') == m, r)
w(p, cu); w(os.path.join(C, 'trung_tam/t.py'), 'phien khac dang sua\n'); r = v('gop', o=V('do')); kt('tệp dở không trùng: vẫn gộp, tệp dở còn nguyên', r[0] == 0 and open(os.path.join(C, 'trung_tam/t.py')).read() == 'phien khac dang sua\n', r)
# Đẩy: thay ssh, scp bằng máy chủ giả
sp = importlib.util.spec_from_file_location('viec', os.path.join(BC, 'viec.py')); V2 = importlib.util.module_from_spec(sp); sp.loader.exec_module(V2)
may = {'ban': 'chua-co', 'ma': 0, 'lenh': []}
def ssh(l):
    if l.startswith('cat'): return 0, may['ban']
    if l.startswith('echo "ban'): may['hoi'] = may.get('hoi', 0) + 1; return may.get('dut', 0), f"ban {may['ban']}\ntruoc x\ndv active\nsong {may.get('song', 200)}\nkhoa ranh\nhet"
    may['lenh'].append(l)
    if 'lich-su' in l: return may.get('ls', 0), ''
    if may['ma'] == 0 or may.get('len'): may['ban'] = l.split('BAN=')[1].split()[0]
    return may['ma'], may.get('chu', 'gia')
that = subprocess.run
V2.ssh = ssh; V2.NGU = lambda s: None; V2.subprocess = types.SimpleNamespace(run=lambda a, **k: types.SimpleNamespace(returncode=0, stdout='', stderr='') if a[0] == 'scp' else that(a, **k))
ghi = os.path.join(T, 'ghi.md'); w(ghi, '**Cập nhật**\n- a\n\n**Đã sửa lỗi**\n- b\n\n**Lỗi phát hiện, chưa sửa**\n- c\n\n**Nguy cơ còn lại**\n- d')
def day(ma, **k):
    a = types.SimpleNamespace(**{**dict(ma=ma, so='3.13', tom='Thử', ghi=ghi, duyet='Đẩy lên', cau_hinh=None, lan_dau=False), **k}); o = io.StringIO()
    try:
        with contextlib.redirect_stdout(o): V2.len_that(a)
        return 0, o.getvalue()
    except SystemExit as e: return 1, o.getvalue() + str(e)
h = lambda: g('rev-parse', 'main')[:8]
kt('thiếu lời duyệt: chặn', day(h(), duyet=' ')[0]); kt('máy chủ chưa ghi mã bản: chặn', day(h())[0]); kt('mã khác bản đã duyệt: chặn', day('00000000', lan_dau=True)[0]); kt('các lần chặn chưa gửi lệnh nào lên máy', not may['lenh'])
m = h(); r = day(m, lan_dau=True); l = open(os.path.join(C, 'LICH-SU-GOLIVE.md'), encoding='utf-8').read()
kt('đẩy được, ghi lịch sử', r[0] == 0 and may['ban'][:8] == m and '**3.13 (đang chạy)**' in l and '| 3.12 |' in l and l.count('đang chạy') == 1 and l.index('## 3.13') < l.index('## 3.12'), (r, l))
kt('gửi lịch sử lên máy sau khi lên', 'lich-su-golive.md' in may['lenh'][-1] and 'đã cập nhật' in r[1], may['lenh'][-1:]); kt('đẩy lại: báo không có gì mới', 'không có gì mới' in day('00000000')[1])
r = v('moi', 'json', o=C); w(os.path.join(V('json'), 'du_an/msmile/du_an.json'), '{"a":1}'); g('commit', '-qam', 'json', o=V('json')); v('gop', o=V('json')); r = day(h(), so='3.14'); kt('đổi du_an.json mà thiếu --cau-hinh: chặn', r[0] and 'cau-hinh' in r[1], r)
may['ma'] = 7; m = h(); r = day(m, so='3.14', cau_hinh=ghi); kt('máy chủ từ chối: không ghi lịch sử, nói rõ là chưa lên, máy đang ở bản nào', r[0] and h() == m and 'CHƯA lên bản này' in r[1] and may['ban'][:8] in r[1] and may['hoi'] == 1, r)
# 28/12: len.sh trả mã khác 0 ở bước cuối dù bản mới đã chạy. Phải tin MA-BAN và /healthz thật, không tin mã thoát
may['ma'] = 1; may['song'] = 503; may['len'] = 1; r = day(h(), so='3.14', cau_hinh=ghi); kt('đã thay mã nhưng chưa khỏe: báo cần xem ngay, không ghi lịch sử', r[0] and 'CẦN XEM NGAY' in r[1] and '503' in r[1] and h() == m, r)
may['song'] = 200; may['dut'] = 255; r = day(h(), so='3.14', cau_hinh=ghi); kt('mất mạng, không hỏi được: nói là chưa rõ, không nói chưa lên', r[0] and 'CHƯA RÕ' in r[1] and 'CHƯA lên' not in r[1] and h() == m, r)
may['dut'] = 0; r = day(h(), so='3.14', cau_hinh=ghi); l = g('show', 'main:LICH-SU-GOLIVE.md'); kt('mã 1 nhưng máy chủ đã ở bản mới và khỏe: đã lên, có cảnh báo, ghi lịch sử', r[0] == 0 and 'ĐÃ LÊN CRM THẬT bản 3.14' in r[1] and 'CÓ CẢNH BÁO' in r[1] and 'khach-crm mo-lai' in r[1] and '**3.14 (đang chạy)**' in l, r)
may['ma'] = 0; may['chu'] = 'DA LEN\nCANH BAO: SAO LUU SAU KHI LEN HONG (ma 2)'; r = day(h(), so='3.15', cau_hinh=ghi); kt('mã 0 nhưng máy chủ có dòng cảnh báo: nhắc lại ở cuối', r[0] == 0 and 'SAO LUU SAU KHI LEN HONG' in r[1].split('ĐÃ LÊN CRM THẬT')[-1], r); may['chu'] = 'gia'; may['len'] = 0
may['ma'] = 0; may['ban'] = g('rev-parse', 'viec/ba'); r = day(h(), so='3.16', cau_hinh=ghi); kt('bản đang chạy có phần chưa gộp: chặn', r[0] and 'mất phần' in r[1], r)
kt('không sót thư mục tạm', 'tam-len' not in g('worktree', 'list')); print(f'{kq[0]}/{sum(kq)} đạt')
def go(f, p, e): os.chmod(p, stat.S_IWRITE); f(p)
shutil.rmtree(T, onexc=go); sys.exit(bool(kq[1]))
