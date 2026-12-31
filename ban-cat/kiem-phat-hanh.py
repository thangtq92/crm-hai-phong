"""Thử công cụ phát hành bằng kho git tạm và máy chủ giả. Không đụng mạng, kho thật hay máy chủ thật.
Máy chủ giả chạy ĐÚNG len.sh, quay-lai.sh, len-mot-lan.sh của kho này trong Git Bash, đường dẫn trỏ vào thư mục tạm; systemctl, curl... là bản giả.
Chạy: python -X utf8 -B ban-cat/kiem-phat-hanh.py"""
import contextlib, io, json, os, re, shutil, stat, subprocess, sys, tempfile, time
H = os.path.dirname(os.path.abspath(__file__)); GIT = shutil.which('git') or r'C:\Program Files\Git\cmd\git.exe'; BASH = r'C:\Program Files\Git\bin\bash.exe'
T = tempfile.mkdtemp(prefix='thu-ph-'); C = os.path.join(T, 'chinh'); BC = os.path.join(C, 'ban-cat'); os.makedirs(BC)
kq = [0, 0]
def kt(t, d, x=''): kq[not d] += 1; print(('  đạt  ' if d else '  HỎNG ') + t, '' if d else '\n' + str(x)[-1800:], flush=True)
def g(*a, o=C): return subprocess.run([GIT, '-C', o, *a], capture_output=True, text=True, encoding='utf-8').stdout.strip()
def w(p, s): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf-8', newline='\n').write(s)
def doc(p): return open(p, encoding='utf-8').read() if os.path.isfile(p) else ''
def msys(p): return '/' + p[0].lower() + p[2:].replace('\\', '/')

# ---------- Máy chủ giả ----------
M = os.path.join(T, 'may'); P = msys(M)
def doi(s): return re.sub(r'(?<![\w.$}/])/(tmp|opt|root|run|var/lib|var/backups|usr/local/sbin)(?=[/\s"\';)}]|$)', lambda m: P + '/' + m[1], s)
GIA = {'systemctl': 'case $1 in is-active) cat M/dv;; start) echo active >M/dv;; stop) echo inactive >M/dv; echo dung >>M/so-lan-dung;; esac',
       'curl': 'S=000; if [ "$(cat M/dv)" = active ]; then if grep -rq CHETNGAY M/opt/crm-hai-phong/loi; then S=503; else S=200; fi; fi\ncase "$*" in *http_code*) ;; *healthz*) [ ! -f M/du-an-cham ] || exit 22;; esac\ncase "$*" in *http_code*) printf %s $S;; *) [ $S = 200 ];; esac',
       'pgrep': 'case "$*" in *-c*) echo 4;; *) echo $PPID;; esac', 'flock': 'case "$*" in *true*) [ ! -f M/khoa-ban ];; *) echo "len $BAN" >>M/so-lan-chay;; esac', 'journalctl': 'echo nhat-ky-gia', 'chown': ':', 'sleep': '/usr/bin/sleep 0.05',
       'tar': '/usr/bin/tar "$@"; K=$?; case "$1$2" in -czf*.tam) if [ -s M/tar-ma ]; then K=$(head -1 M/tar-ma); /usr/bin/sed -i 1d M/tar-ma; echo "tar: du_an/msmile/__pycache__: file changed as we read it" >&2; fi;; esac; exit $K',
       'install': 'for x; do a=$b; b=$x; done; cp "$a" "$b"', 'python3': 'cat >/dev/null; case "$*" in *compileall*) cat M/dv >>M/luc-dich; exit 1;; esac; [ ! -f M/dem-hong ] && echo "an-cung 10 20 3000 4 5 ok"'}
for d in ('tmp', 'opt/crm-hai-phong/loi', 'opt/crm-hai-phong/trung_tam', 'root', 'run', 'var/lib/crm-hai-phong/du_an/msmile', 'var/lib/crm-hai-phong/du-lieu/trung-tam', 'var/backups/crm-hai-phong', 'usr/local/sbin', 'bin'): os.makedirs(os.path.join(M, d))
for k, v in GIA.items(): w(os.path.join(M, 'bin', k), '#!/bin/bash\n' + v.replace('M/', P + '/') + '\n')
w(os.path.join(M, 'dv'), 'active\n'); w(os.path.join(M, 'usr/local/sbin/khach-crm'), f'#!/bin/bash\necho $1 >>{P}/khach-mo\n'); w(os.path.join(M, 'opt/crm-hai-phong/chay.py'), ''); w(os.path.join(M, 'var/lib/crm-hai-phong/du_an/msmile/du_an.json'), '{"quan-tri-sua": 1}'); w(os.path.join(M, 'var/lib/crm-hai-phong/du_an/msmile/m.py'), 'cu')
mang = {'rot': [], 'goi': []}  # rot: [(mẫu lệnh, trước hay sau khi máy chủ làm, số lần)]
def _rot(chu, luc):
    for r in mang['rot']:
        if r[1] == luc and r[2] and re.search(r[0], chu): r[2] -= 1; return True
def ssh(lenh):
    mang['goi'].append(lenh)
    if _rot(lenh, 'truoc'): return 255, 'ssh: connect to host gia port 22: Connection timed out'
    r = subprocess.run([BASH, '-c', f'export PATH="{P}/bin:/usr/bin:/bin" LEN_GOC="{P}/var/lib/crm-len"; {doi(lenh)}'], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if _rot(lenh, 'sau'): return 255, 'client_loop: send disconnect: Connection reset by peer'
    return r.returncode, (r.stdout + r.stderr).strip()
def scp(tep, noi):
    mang['goi'].append(f'scp {noi}')
    if _rot('scp ' + noi, 'truoc'): return 255, 'lost connection'
    if _rot('scp ' + noi, 'day'): return 1, 'scp: write: No space left on device'
    shutil.copy(tep, os.path.join(M, noi.lstrip('/'))); return 0, ''
def ban(): return doc(os.path.join(M, 'opt/crm-hai-phong/MA-BAN')).strip()
def dem(f): return len(doc(os.path.join(M, f)).splitlines())

# ---------- Kho giả ----------
for f in ('loi/a.py', 'loi/b.py', 'trung_tam/t.py', 'du_an/msmile/m.py'): w(os.path.join(C, f), '\n'.join(f'x{i} = {i}' for i in range(30)) + '\n')
w(os.path.join(C, 'chay.py'), ''); w(os.path.join(C, 'du_an/msmile/du_an.json'), '{}')
w(os.path.join(BC, 'sao-luu/sao-luu-crm'), f'#!/bin/bash\n# tệp sao-hong: chỉ hỏng khi dịch vụ đang chạy, tức là lần sao lưu sau khi bản mới đã sống\nif [ -f {P}/sao-hong ] && [ "$(cat {P}/dv)" = active ]; then echo "tar: file changed as we read it"; exit 1; fi\necho du-lieu > {P}/var/backups/crm-hai-phong/crm-$(date +%F).tgz; echo da sao luu\n')
for f in ('chan_tu_giao.py', 'doc_yeu_cau.py', 'viec.py', 'phat_hanh.py', 'ph_so.py', 'ph_may.py', 'ph_len.py', 'ph_quay.py', 'ph_git.py', 'chay_kiem.py'): shutil.copy(os.path.join(H, f), BC)
for f in ('len.sh', 'quay-lai.sh', 'len-mot-lan.sh'): w(os.path.join(BC, f), doi(doc(os.path.join(H, f))))
w(os.path.join(C, '.gitignore'), 'ban-cat/*.tgz\nban-cat/chot-*/\nban-cat/nhat-ky/\n__pycache__/\n')
GHI = '**Cập nhật**\n- a\n\n**Đã sửa lỗi**\n- b\n\n**Lỗi phát hiện, chưa sửa**\n- c\n\n**Nguy cơ còn lại**\n- d'
w(os.path.join(C, 'LICH-SU-GOLIVE.md'), f'| Phiên bản | Lên lúc | Nội dung chính | Tên gói |\n|---|---|---|---|\n| **3.12 (đang chạy)** | a | b | tz20 |\n\n---\n\n## 3.12, 26/12\n\n{GHI}\n')
DEM = os.path.join(T, 'dem.txt')
def bai(phep): return f"import sys\nopen({DEM!r},'a',encoding='utf-8').write(sys.argv[0].split(chr(92))[-1].split('/')[-1]+'\\n')\na=open(sys.argv[1]+'/loi/a.py',encoding='utf-8').read()\nif 'HONG' in a and '{phep}'=='21': print('HỎNG  B7 lộ dữ liệu'); sys.exit(1)\nprint('{phep} đạt, 0 hỏng, 1 giây')\n"
w(os.path.join(BC, 'ra-soat/bao_mat.py'), bai(58)); w(os.path.join(BC, 'ra-soat/tan_cong.py'), bai(21)); w(os.path.join(BC, 'kiem_gia.py'), bai(5))
w(os.path.join(BC, 'xem-man.py'), f"import sys\nopen({DEM!r},'a').write('xem-man '+sys.argv[4]+'\\n')\nassert 8810<=int(sys.argv[3])<8900\nfor i in range({{'ban-le':16,'dich-vu':4,'trung-tam':6}}[sys.argv[4]]): print('đạt',i,'9 màn')\nprint('XEM MÀN: ĐẠT HẾT')\n")
# chot.py giả: ít bộ hơn, nhưng dùng đúng phần chạy, ghi sổ, đóng gói của bản thật
w(os.path.join(BC, 'chot.py'), '''import sys,os,json,shutil,subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chay_kiem as CK, ph_so
ten, s = sys.argv[1:3]; B = os.path.join(os.environ['CHOT_BC'], 'chot-' + ten)
for d in ('loi', 'trung_tam', 'du_an'): shutil.copytree(os.path.join(s, d), os.path.join(B, d))
shutil.copy(os.path.join(s, 'chay.py'), B)
if os.environ.get('LAM_BAN_GOI'): open(os.path.join(B, 'loi', 'b.py'), 'a').write('# bai kiem lo ghi vao\\n')
P = sys.executable; k = os.path.join(s, 'ban-cat', 'kiem_gia.py')
them = [{k_: [y.replace('{B}', B).replace('{PY}', P) for y in v] if k_ == 'lenh' else v.replace('{B}', B) if isinstance(v, str) else v for k_, v in x.items()} for x in json.load(open(os.environ['CHOT_THEM'], encoding='utf-8'))]
ds = [CK.Bo('lõi giả', [P, k, B], B, chay_lai="& py 'kiem_tra.py' a b")] + [CK.Bo(**x) for x in them]
so = ph_so.So(os.environ['CHOT_SO']); r = CK.chay_va_bao(ds, so, dung_som=True)
if r[1] or r[2]: sys.exit('CHƯA đóng gói')
subprocess.run(['tar', '-czf', B + '.tgz', '--exclude=du_an.json', '-C', B, 'chay.py', 'loi', 'trung_tam', 'du_an'], check=True); so.xong([b.ten for b in ds], B + '.tgz')
''')
g('init', '-b', 'main')
for k, x in (('user.name', 't'), ('user.email', 't@t'), ('core.autocrlf', 'false')): g('config', k, x)
g('add', '-A'); g('commit', '-qm', 'dau'); subprocess.run([GIT, 'init', '-q', '--bare', os.path.join(T, 'xa.git')]); g('remote', 'add', 'origin', os.path.join(T, 'xa.git')); g('push', '-qu', 'origin', 'main')
goc = g('rev-parse', 'main'); g('commit', '-q', '--allow-empty', '-m', f'Lên 3.12: b\n\nGói g{goc[:8]}, bản {goc[:8]}'); w(os.path.join(M, 'opt/crm-hai-phong/MA-BAN'), goc)
sys.path.insert(0, BC); os.environ['PYTHONDONTWRITEBYTECODE'] = '1'; sys.dont_write_bytecode = True
import phat_hanh as PH, ph_may, ph_so, ph_len, chay_kiem  # noqa: E402  bản nằm trong kho giả
V = PH.V; assert os.path.normcase(V.CHINH) == os.path.normcase(C), V.CHINH
V.ssh, V.scp = ssh, scp; GHI_F = os.path.join(T, 'ghi.md'); w(GHI_F, GHI); nghi = []
def len_(*a):
    """Gọi như gõ len.cmd. Trả (mã thoát, chữ in ra)."""
    ra = io.StringIO(); mang['goi'].clear(); nghi.clear(); open(DEM, 'w').close()
    m = PH.main(list(a), may=ph_may.MayChu(V, None, ngu=nghi.append), ra=ra); return m, ra.getvalue()
def du(so, *them, tom='Thử', duyet='Đẩy lên', ghi=GHI_F): return ['--so', so, '--tom', tom, '--ghi', ghi, '--duyet', duyet, *them]
NOI = lambda t: os.path.join(T, 'crm-viec', t)
def viec(t, f, a, b):
    if not os.path.isdir(NOI(t)): g('worktree', 'add', '-q', '-b', 'viec/' + t, NOI(t), 'main')
    p = os.path.join(NOI(t), f); s = doc(p); assert a in s; w(p, s.replace(a, b)); g('commit', '-qam', f'{t} sửa {f}', o=NOI(t))
def lich_su(): return g('show', 'main:LICH-SU-GOLIVE.md')
exec(compile(doc(os.path.join(H, 'kiem-phat-hanh-bai.py')), 'kiem-phat-hanh-bai.py', 'exec'))
print(f'{kq[0]}/{sum(kq)} đạt')
def go(f, p, e): os.chmod(p, stat.S_IWRITE); f(p)
shutil.rmtree(T, onexc=go); sys.exit(bool(kq[1]))
