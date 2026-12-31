"""Thử viec.py bằng kho giả, bài kiểm giả, máy chủ giả. Không đụng mạng, kho thật hay máy chủ thật."""
import importlib.util, io, os, shutil, stat, subprocess, sys, tempfile, contextlib, types
H = os.path.dirname(os.path.abspath(__file__)); GIT = shutil.which('git') or r'C:\Program Files\Git\cmd\git.exe'
T = tempfile.mkdtemp(prefix='thu-viec-'); C = os.path.join(T, 'chinh'); BC = os.path.join(C, 'ban-cat'); os.makedirs(BC)
kq = [0, 0]
def kt(t, d, x=''): kq[not d] += 1; print(('  đạt  ' if d else '  HỎNG ') + t, '' if d else str(x)[-600:])
def g(*a, o=C): return subprocess.run([GIT, '-C', o, *a], capture_output=True, text=True, encoding='utf-8').stdout.strip()
def w(p, s): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf-8', newline='\n').write(s)
def v(*a, o): r = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(BC, 'viec.py'), *a], cwd=o, capture_output=True, text=True, encoding='utf-8'); return r.returncode, r.stdout + r.stderr
for f in ('loi/a.py', 'loi/b.py', 'trung_tam/t.py', 'du_an/msmile/m.py'): w(os.path.join(C, f), '\n'.join(f'x{i} = {i}' for i in range(30)) + '\n')
w(os.path.join(C, 'chay.py'), ''); w(os.path.join(C, 'du_an/msmile/du_an.json'), '{}'); w(os.path.join(BC, 'len.sh'), 'gia'); w(os.path.join(BC, 'sao-luu/sao-luu-crm'), 'gia'); w(os.path.join(BC, 'ra-soat/ket_qua.py'), '')
w(os.path.join(C, '.gitignore'), 'ban-cat/*.tgz\nban-cat/chot-*/\n')
w(os.path.join(C, 'LICH-SU-GOLIVE.md'), '| Phiên bản | Lên lúc | Nội dung chính | Tên gói |\n|---|---|---|---|\n| **3.12 (đang chạy)** | a | b | tz20 |\n\n---\n\n## 3.12, 26/12\n\ncũ\n')
w(os.path.join(BC, 'chot.py'), "import sys,os,time\nn,s=sys.argv[1:3]; b=os.path.join(os.environ['CHOT_BC'],'chot-'+n); os.makedirs(b); time.sleep(1.5)\nif 'HONG' in open(os.path.join(s,'loi','a.py'),encoding='utf-8').read(): sys.exit(1)\nopen(b+'.tgz','w').write('goi')\n")
[shutil.copy(os.path.join(H, f), BC) for f in ('chan_tu_giao.py', 'doc_yeu_cau.py', 'viec.py', 'ph_may.py', 'ph_git.py')]; g('init', '-b', 'main')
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
# GitHub giả: nhánh việc được cất, gộp xong thì xóa, không bao giờ mất phần chưa vào main
XA = os.path.join(T, 'xa.git'); xa = lambda r: g('rev-parse', '-q', '--verify', r, o=XA)
def cam(ten, chu): w(os.path.join(XA, 'hooks', ten), '#!/bin/sh\n' + chu + '\n'); os.chmod(os.path.join(XA, 'hooks', ten), 0o755)
def mo(ten): os.remove(os.path.join(XA, 'hooks', ten))
kt('gộp xong mà nhánh chưa từng lên GitHub: không có gì để xóa, không kêu', not any('LƯU Ý' in x for x in ra), ra)
v('moi', 'cat', o=C); sua('cat', 'loi/b.py', 'x20 = 20\n', 'x20 = 21\n'); w(os.path.join(V('cat'), 'moi.txt'), 'x'); r = v('day', o=V('cat'))
kt('day: cất nhánh lên GitHub, nhắc tệp chưa commit, chưa gộp', r[0] == 0 and xa('viec/cat') == g('rev-parse', 'viec/cat') and 'chưa commit' in r[1] and xa('main') == g('rev-parse', 'main') != xa('viec/cat'), r); os.remove(os.path.join(V('cat'), 'moi.txt'))
kt('day ở bản chính bị chặn', v('day', o=C)[0] != 0); r = v('gop', o=V('cat')); kt('gộp xong: nhánh trên GitHub được xóa vì đã nằm trong main ở đó', r[0] == 0 and not xa('viec/cat') and xa('main') == g('rev-parse', 'main') and 'đã xóa nhánh viec/cat' in r[1], r)
v('moi', 'la', o=C); sua('la', 'loi/b.py', 'x21 = 21\n', 'x21 = 22\n'); v('day', o=V('la')); L = os.path.join(T, 'may-khac'); subprocess.run([GIT, 'clone', '-q', '-b', 'viec/la', XA, L]); [g('config', *k, o=L) for k in (('user.name', 'k'), ('user.email', 'k@k'))]
w(os.path.join(L, 'loi/cloud.py'), 'x = 1\n'); g('add', '-A', o=L); g('commit', '-qm', 'phần làm trên cloud', o=L); g('push', '-q', 'origin', 'viec/la', o=L); cl = g('rev-parse', 'HEAD', o=L); sua('la', 'loi/b.py', 'x22 = 22\n', 'x22 = 23\n')
r = v('day', o=V('la')); kt('day: GitHub có phần mới hơn thì không ép, chỉ cách lấy về', r[0] != 0 and xa('viec/la') == cl and 'git merge origin/viec/la' in r[1], r)
r = v('gop', o=V('la')); kt('gộp: nhánh trên GitHub còn phần chưa có trong main thì giữ lại', r[0] == 0 and xa('viec/la') == cl and 'giữ nhánh viec/la' in r[1], r)
v('moi', 'chua', o=C); sua('chua', 'loi/b.py', 'x23 = 23\n', 'x23 = 24\n'); v('day', o=V('chua')); cam('update', 'case $1 in refs/heads/main) exit 1;; esac'); m = xa('main'); r = v('gop', o=V('chua')); mo('update')
kt('main chưa đẩy được: vẫn là đã gộp, nhánh việc trên GitHub giữ nguyên làm bản cất', r[0] == 0 and 'CHƯA đẩy được' in r[1] and 'ĐÃ GỘP' in r[1] and xa('main') == m and xa('viec/chua') == g('rev-parse', 'viec/chua'), r); g('push', '-q', 'origin', 'main')
v('moi', 'cloud', o=C); sua('cloud', 'loi/b.py', 'x24 = 24\n', 'x24 = 25\n'); v('day', o=V('cloud')); r = v('gop', o=V('cloud')); kt('viec/cloud: gộp rồi vẫn giữ trên GitHub, phiên cloud cắt nhánh từ đó', r[0] == 0 and xa('viec/cloud') == g('rev-parse', 'viec/cloud'), r)
v('moi', 'khoa', o=C); sua('khoa', 'loi/b.py', 'x26 = 26\n', 'x26 = 27\n'); v('day', o=V('khoa')); cam('update', 'case $1 in refs/heads/viec/*) exit 1;; esac'); r = v('gop', o=V('khoa')); mo('update'); kt('GitHub không cho xóa nhánh: chỉ nhắc, vẫn là đã gộp, mã thoát 0', r[0] == 0 and 'LƯU Ý: chưa xóa được' in r[1] and 'KẾT QUẢ: DỪNG' not in r[1], r)
sua('ba', 'loi/a.py', 'x2 = 2\n', 'x2 = 999\n'); m = g('rev-parse', 'main'); r = v('gop', o=V('ba'))
kt('trùng đúng dòng thì dừng, chỉ rõ tệp, không đè', r[0] != 0 and 'loi/a.py' in r[1] and g('rev-parse', 'main') == m and not g('status', '--porcelain', o=V('ba')), r)
sua('hu', 'loi/a.py', 'x9 = 9\n', 'x9 = "HONG"\n'); r = v('gop', o=V('hu')); kt('kiểm hỏng thì không gộp', r[0] != 0 and g('rev-parse', 'main') == m, r); kt('chưa gộp được thì phần đã commit tự lên GitHub', xa('viec/hu') == g('rev-parse', 'viec/hu') != '' and xa('viec/ba') == g('rev-parse', 'viec/ba') != '' and xa('main') == m, r)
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
    if 'HET-LICH-SU' in l: return 0, may['su'] + '\nHET-LICH-SU\n** WARNING: lời nhắc của ssh' if may.get('su') else ''
    if 'lich-su' in l: return may.get('ls', 0), ''
    if may['ma'] == 0 or may.get('len'): may['ban'] = l.split('BAN=')[1].split()[0]
    return may['ma'], may.get('chu', 'gia')
that = subprocess.run
V2.ssh = ssh; V2.NGU = lambda s: None; V2.subprocess = types.SimpleNamespace(Popen=subprocess.Popen, run=lambda a, **k: types.SimpleNamespace(returncode=0, stdout='', stderr='') if a[0] == 'scp' else that(a, **k))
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
kt('gửi lịch sử lên máy sau khi lên', 'lich-su-golive.md' in may['lenh'][-1] and 'đã cập nhật' in r[1], may['lenh'][-1:]); kt('nhãn v3.13 có lời, ở đúng mã đã lên, có trên GitHub', xa('v3.13^{commit}')[:8] == m and g('cat-file', '-t', 'v3.13', o=XA) == 'tag' and h() != m, xa('v3.13^{commit}')); kt('đẩy lại: báo không có gì mới', 'không có gì mới' in day('00000000')[1])
r = v('moi', 'json', o=C); w(os.path.join(V('json'), 'du_an/msmile/du_an.json'), '{"a":1}'); g('commit', '-qam', 'json', o=V('json')); v('gop', o=V('json')); r = day(h(), so='3.14'); kt('đổi du_an.json mà thiếu --cau-hinh: chặn', r[0] and 'cau-hinh' in r[1], r)
may['ma'] = 7; m = h(); r = day(m, so='3.14', cau_hinh=ghi); kt('máy chủ từ chối: không ghi lịch sử, nói rõ là chưa lên, máy đang ở bản nào', r[0] and h() == m and 'CHƯA lên bản này' in r[1] and may['ban'][:8] in r[1] and may['hoi'] == 1, r)
# 28/12: len.sh trả mã khác 0 ở bước cuối dù bản mới đã chạy. Phải tin MA-BAN và /healthz thật, không tin mã thoát
may['ma'] = 1; may['song'] = 503; may['len'] = 1; r = day(h(), so='3.14', cau_hinh=ghi); kt('đã thay mã nhưng chưa khỏe: báo cần xem ngay, không ghi lịch sử', r[0] and 'CẦN XEM NGAY' in r[1] and '503' in r[1] and h() == m, r)
may['song'] = 200; may['dut'] = 255; r = day(h(), so='3.14', cau_hinh=ghi); kt('mất mạng, không hỏi được: nói là chưa rõ, không nói chưa lên', r[0] and 'CHƯA RÕ' in r[1] and 'CHƯA lên' not in r[1] and h() == m, r)
may['dut'] = 0; r = day(h(), so='3.14', cau_hinh=ghi); l = g('show', 'main:LICH-SU-GOLIVE.md'); kt('mã 1 nhưng máy chủ đã ở bản mới và khỏe: đã lên, có cảnh báo, ghi lịch sử', r[0] == 0 and 'ĐÃ LÊN CRM THẬT bản 3.14' in r[1] and 'CÓ CẢNH BÁO' in r[1] and 'khach-crm mo-lai' in r[1] and '**3.14 (đang chạy)**' in l, r)
may['ma'] = 0; may['chu'] = 'DA LEN\nCANH BAO: SAO LUU SAU KHI LEN HONG (ma 2)'; r = day(h(), so='3.15', cau_hinh=ghi); kt('mã 0 nhưng máy chủ có dòng cảnh báo: nhắc lại ở cuối', r[0] == 0 and 'SAO LUU SAU KHI LEN HONG' in r[1].split('ĐÃ LÊN CRM THẬT')[-1], r); may['chu'] = 'gia'; may['len'] = 0
nhan = lambda: g('for-each-ref', '--format=%(refname) %(objectname)', 'refs/tags', o=XA); kt('mỗi lần lên có một nhãn, lần không lên thì không có', [x.split()[0] for x in nhan().splitlines()] == ['refs/tags/v3.13', 'refs/tags/v3.14', 'refs/tags/v3.15'], nhan())
def them(ten, x): r = v('moi', ten, o=C); sua(ten, 'loi/b.py', f'{x} = {x[1:]}\n', f'{x} = 1{x[1:]}\n'); v('gop', o=V(ten)); return h()
may['ma'] = 0; m = them('nhan1', 'x3'); g('tag', 'v3.16', 'main~3'); cu_ = g('rev-parse', 'v3.16'); r = day(m, so='3.16', cau_hinh=ghi); kt('đã có nhãn cùng tên ở mã khác: không đè, vẫn là đã lên', r[0] == 0 and 'ĐÃ LÊN CRM THẬT' in r[1] and 'Giữ nguyên nhãn cũ' in r[1] and g('rev-parse', 'v3.16') == cu_ and not xa('refs/tags/v3.16'), r)
m = them('nhan2', 'x4'); g('tag', 'v3.17', goc, o=XA); r = day(m, so='3.17', cau_hinh=ghi); kt('GitHub đã có nhãn cùng tên ở mã khác: không đè, không gắn ở máy này', r[0] == 0 and 'ĐÃ LÊN CRM THẬT' in r[1] and 'trên GitHub ở mã ' + goc[:8] in r[1] and xa('v3.17') == goc and not g('tag', '-l', 'v3.17'), r)
m = them('nhan3', 'x5'); cam('update', 'case $1 in refs/tags/*) exit 1;; esac'); n = len(may['lenh']); r = day(m, so='3.18', cau_hinh=ghi); mo('update'); kt('GitHub từ chối nhãn: chỉ nhắc cách đẩy tay, vẫn là đã lên, không quay lại, lịch sử đã ghi', r[0] == 0 and may['ban'][:8] == m and 'git push origin refs/tags/v3.18' in r[1] and 'ĐÃ LÊN CRM THẬT' in r[1] and '**3.18 (đang chạy)**' in g('show', 'main:LICH-SU-GOLIVE.md') and len([x for x in may['lenh'][n:] if 'BAN=' in x]) == 1, r)
m = them('nhan4', 'x6'); g('remote', 'set-url', 'origin', os.path.join(T, 'khong-co')); r = day(m, so='3.19', cau_hinh=ghi); g('remote', 'set-url', 'origin', XA); kt('mất GitHub: đã lên vẫn báo đã lên, nhãn nằm ở máy này', r[0] == 0 and 'ĐÃ LÊN CRM THẬT' in r[1] and 'LƯU Ý: nhãn v3.19' in r[1] and g('rev-parse', 'v3.19^{commit}')[:8] == m, r); g('push', '-q', 'origin', 'main')
ls_ = lambda: g('show', 'main:LICH-SU-GOLIVE.md')
co = ls_().replace('**3.19 (đang chạy)**', '3.19').replace('|---|---|---|---|\n', '|---|---|---|---|\n| **3.20 (đang chạy)** | 29/12/2026 02:00 | Tự lên | gabc |\n', 1).replace('## 3.19, ', '## 3.20, 29/12/2026 02:00\n\nmáy chủ tự đưa lên\n\n## 3.19, ', 1)
may['su'] = co; m = them('su1', 'x7'); r = day(m, so='3.21', cau_hinh=ghi); l = ls_(); kt('máy chủ đã tự đưa một bản lên: lịch sử giữ bản đó, không lẫn lời nhắc của ssh', r[0] == 0 and 'máy chủ tự đưa lên' in l and '**3.21 (đang chạy)**' in l and l.count('(đang chạy)') == 1 and '| 3.20 |' in l and 'WARNING' not in l and 'HET-LICH-SU' not in l and l.index('## 3.21') < l.index('## 3.20') < l.index('## 3.19'), (r, l[:900]))
may['su'] = co.replace('## 3.14, ', '## 9.14, '); m = them('su2', 'x8'); n = len(may['lenh']); r = day(m, so='3.22', cau_hinh=ghi); kt('lịch sử hai bên lệch nhau: dừng, nói rõ, không đè lên máy chủ', r[0] and 'ghép tay' in r[1] and not [x for x in may['lenh'][n:] if 'mv -f' in x and 'lich-su' in x], r)
may['su'] = ''
may['ma'] = 0; may['ban'] = g('rev-parse', 'viec/ba'); r = day(h(), so='3.23', cau_hinh=ghi); kt('bản đang chạy có phần chưa gộp: chặn', r[0] and 'mất phần' in r[1], r)
kt('không sót thư mục tạm', 'tam-len' not in g('worktree', 'list')); print(f'{kq[0]}/{sum(kq)} đạt')
def go(f, p, e): os.chmod(p, stat.S_IWRITE); f(p)
shutil.rmtree(T, onexc=go); sys.exit(bool(kq[1]))
