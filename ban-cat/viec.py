"""Mỗi phiên một thư mục, một nhánh; xong thì tự gộp, được duyệt thì tự đẩy. Quy tắc: CACH-LAM-VIEC.md
  python -X utf8 -B ban-cat/viec.py moi <ten>          mở thư mục AGENT/crm-viec/<ten>, nhánh viec/<ten>
  python -X utf8 -B ban-cat/viec.py day                (chạy trong thư mục việc) đẩy nhánh việc lên GitHub để cất phần đang làm, chưa gộp
  python -X utf8 -B ban-cat/viec.py gop                (chạy trong thư mục việc) lấy bản chính mới nhất, kiểm, gộp, đẩy GitHub. Việc CRM tự giao mà chủ dự án chưa cho lên bản thì từ chối
  python -X utf8 -B ban-cat/viec.py xem                bản nào đang chạy thật, đẩy bây giờ thì những gì sẽ lên
  python -X utf8 -B ban-cat/viec.py len <ma8> --so 3.13 --tom "..." --ghi ghi-chu.md --duyet "nguyên văn lời người dùng" [--cau-hinh f.py]
Gộp, kiểm hết, đưa lên bằng một lệnh: len.cmd (ban-cat/phat_hanh.py), dùng lại các hàm và chốt an toàn ở đây.
Dừng thì thoát mã 1. Nối ống (| tail, | tee) thì mã thoát là của lệnh sau ống: xem dòng KẾT QUẢ ở cuối, hoặc đặt set -o pipefail.
"""
import argparse, json, msvcrt, os, re, shutil, subprocess, sys, time
import chan_tu_giao, ph_git
GIT = shutil.which('git') or r'C:\Program Files\Git\cmd\git.exe'
MAY, KHOA_SSH = 'root@150.95.105.189', os.path.expanduser(r'~\.ssh\vps-hpg.pem')
MA = ('chay.py', 'loi', 'trung_tam', 'du_an', 'huong-dan')  # phần thật sự lên máy chủ; huong-dan được dựng thành trang /huong-dan/ trong gói


def dung(s): raise SystemExit('DỪNG: ' + s)


def git(*a, o=None, ok=True):
    r = subprocess.run([GIT, '-C', o or CHINH, *a], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if ok and r.returncode: dung(f'git {" ".join(a[:2])}: {(r.stderr or r.stdout).strip()[-700:]}')
    return r.stdout.strip() if ok else r


DAY = os.path.dirname(os.path.abspath(__file__)); CHINH = DAY
CHINH = os.path.dirname(git('rev-parse', '--path-format=absolute', '--git-common-dir')).replace('/', os.sep)  # thư mục giữ nhánh main
BC = os.path.join(CHINH, 'ban-cat')
GH = ph_git.GitHub(git, GIT, CHINH)


class Khoa:
    """Tự chờ, tự nhả kể cả khi chương trình chết giữa chừng."""
    def __init__(s, ten): s.p = os.path.join(CHINH, '.git', 'khoa-' + ten)
    def __enter__(s):
        s.f = open(s.p, 'a+'); bd = time.time(); bao = False
        while True:
            try: s.f.seek(0); msvcrt.locking(s.f.fileno(), msvcrt.LK_NBLCK, 1); return s
            except OSError:
                if not bao: print('Phiên khác đang gộp hoặc đẩy, tự chờ tới lượt...', flush=True); bao = True
                if time.time() - bd > 1200: dung('chờ quá 20 phút, xem phiên kia có treo không')
                time.sleep(1)
    def __exit__(s, *a): s.f.seek(0); msvcrt.locking(s.f.fileno(), msvcrt.LK_UNLCK, 1); s.f.close()


def moi(ten):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{1,40}', ten): dung('tên chỉ gồm chữ thường không dấu, số, gạch nối')
    d = os.path.join(os.path.dirname(CHINH), 'crm-viec', ten)
    if os.path.exists(d): dung(f'{d} đã có')
    git('worktree', 'add', '-b', 'viec/' + ten, d, 'main'); print(f'Làm việc ở: {d}\nNhánh: viec/{ten}')


def dua_vao_main(ma):
    r = git('merge', '--ff-only', ma, ok=False)
    if r.returncode: dung('chưa gộp được vì thư mục chung đang có tệp sửa dở trùng với phần này (không đè):\n' + r.stderr[-700:])
    r = git('push', '-q', 'origin', 'main', ok=False)
    print('GitHub: đã đẩy' if not r.returncode else 'GitHub: CHƯA đẩy được, bản trên máy vẫn đủ. ' + r.stderr.strip()[-300:])
    return not r.returncode


def goi_cua(ma):
    """Gói đã kiểm đạt có mã giống hệt bản ma, hoặc None."""
    for f in sorted((f for f in os.listdir(BC) if re.fullmatch(r'chot-g[0-9a-f]{8}\.tgz', f)), key=lambda f: -os.path.getmtime(os.path.join(BC, f))):
        g = f[6:14]
        if git('cat-file', '-e', g, ok=False).returncode == 0 and git('diff', '--quiet', g, ma, '--', *MA, 'ban-cat/chot.py', 'ban-cat/len.sh', ok=False).returncode == 0: return g
    return None


def kiem(ma, nguon, mt=None, noi=None):
    """Chạy đủ bộ kiểm của chot.py trên đúng bản ma, đạt mới có gói. mt: biến môi trường thêm cho chot.py; có mt thì luôn chạy chot.py. noi: hàm nhận từng dòng in ra."""
    if mt is None and (g := goi_cua(ma)): print(f'Đã có gói g{g} kiểm đạt cho đúng mã này'); return g
    ten = 'g' + ma[:8]; b = os.path.join(BC, 'chot-' + ten)
    if os.path.isdir(b): shutil.rmtree(b)  # bản chép dở của chính lệnh này, lần kiểm trước hỏng
    lenh, moi_truong = [sys.executable, '-X', 'utf8', '-B', os.path.join(nguon, 'ban-cat', 'chot.py'), ten, nguon], {**os.environ, 'CHOT_DOI': git('diff', '--name-only', 'main', ma), **(mt or {}), 'CHOT_BC': BC}
    if noi:
        with subprocess.Popen(lenh, env=moi_truong, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace') as p:
            for d in p.stdout: noi(d.rstrip())
        k = p.returncode
    else: k = subprocess.run(lenh, env=moi_truong).returncode
    if k or not os.path.exists(b + '.tgz'): dung('bài kiểm chưa đạt, chưa gộp gì')
    shutil.rmtree(b); return ma[:8]


def dang_viec():
    d = git('rev-parse', '--show-toplevel', o=os.getcwd()); nh = git('branch', '--show-current', o=d)
    if not nh.startswith('viec/'): dung('chạy trong thư mục việc riêng (nhánh viec/...), không chạy ở bản chính')
    return d, nh


def day():
    d, nh = dang_viec()
    if git('status', '--porcelain', o=d): print('LƯU Ý: còn tệp chưa commit, phần đó KHÔNG lên GitHub')
    x = GH.cat_nhanh(nh, cho=300)
    if x.startswith('LƯU Ý'): dung(x[7:])
    print(x + '. Chưa gộp vào bản chính')


def gop(khong=()):
    d, nh = dang_viec()
    if git('status', '--porcelain', o=d): dung('còn tệp chưa commit trong thư mục việc')
    if ly := chan_tu_giao.ly_do(d, nh, khong=khong): dung(ly)
    try:
        with Khoa('gop'):
            r = git('merge', '--no-edit', 'main', o=d, ok=False)
            if r.returncode:
                x = git('diff', '--name-only', '--diff-filter=U', o=d); git('merge', '--abort', o=d, ok=False)
                dung(f'trùng chỗ sửa với bản chính, chưa đổi gì:\n{x or r.stderr}\nGhép tay: git merge main, sửa các tệp trên, commit, rồi gọi lại gop')
            ma = git('rev-parse', 'HEAD', o=d)
            if ma == git('rev-parse', 'main'): print('Không có gì mới để gộp'); return
            kiem(ma, d); da_day = dua_vao_main(ma)
    except SystemExit: ph_git.phu(GH.cat_nhanh, nh); raise  # chưa gộp được thì phần đã commit vẫn có một bản trên GitHub
    print(f'ĐÃ GỘP {nh} vào bản chính: {ma[:8]}. Chưa lên máy chủ, xem bằng lệnh xem')
    ph_git.phu(GH.don_nhanh if da_day else GH.cat_nhanh, nh)


CHO_SSH = ['-i', KHOA_SSH, '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=20', '-o', 'ServerAliveInterval=10', '-o', 'ServerAliveCountMax=3']  # mạng chết thì biết sau 30 giây, không treo


def ssh(lenh):
    r = subprocess.run(['ssh', *CHO_SSH, MAY, lenh], capture_output=True, text=True, encoding='utf-8', errors='replace')
    return r.returncode, (r.stdout + r.stderr).strip()


def scp(tep, noi):
    r = subprocess.run(['scp', '-q', *CHO_SSH, tep, f'{MAY}:{noi}'], capture_output=True, text=True, encoding='utf-8', errors='replace')
    return r.returncode, (r.stdout + r.stderr).strip()


NGU = time.sleep  # bộ kiểm thay được, khỏi chờ thật
CUOI_DO = 'Phần cuối của kịch bản (sao lưu sau khi lên, mở lại khách thuê) có thể chưa chạy. Trên máy chủ chạy lần lượt: /usr/local/sbin/sao-luu-crm và /usr/local/sbin/khach-crm mo-lai'


def ket_qua_len(k, o, m, s):
    """Sau khi len.sh chạy: [cảnh báo] nếu bản mới đã lên, chưa lên thì dừng. Mã thoát khác 0 chưa nói được gì, vì bước cuối hỏng cũng ra khác 0:
    phải hỏi MA-BAN và /healthz thật trên máy chủ (28/12: bản 3.74 đã chạy mà lệnh này báo chưa lên)."""
    canh = [x.strip() for x in o.splitlines() if x.startswith('CANH BAO')]
    if not k: return canh
    import types
    import ph_may
    print(f'Kịch bản trên máy chủ trả mã {k}, hỏi lại xem máy chủ đang ở bản nào', flush=True)
    may = ph_may.MayChu(types.SimpleNamespace(ssh=ssh, scp=scp), types.SimpleNamespace(noi=print, ghi=lambda x: None), ngu=NGU)
    try: ht = may.cho_ro()
    except (ph_may.MatMang, ph_may.HongMay) as e: dung(f'CHƯA RÕ máy chủ đã đổi bản hay chưa ({e}). Đừng gọi lại len ngay: chạy viec.py xem, thấy "Đang chạy thật" là {m[:8]} thì bản mới đã lên, chỉ còn thiếu phần ghi lịch sử')
    if ht['ban'] == m and ht['khoe']: return canh + [f'Kịch bản trả mã {k}. ' + CUOI_DO]
    if ht['khoe']: dung(f"máy chủ CHƯA lên bản này, đang chạy {ht['ban'][:8]} và khỏe" + (', là bản trước đó' if ht['ban'] == s else ', KHÁC cả bản lúc xem') + ', xem các dòng trên')
    dung(f"CẦN XEM NGAY: máy chủ ở bản {ht['ban'][:8]}, dịch vụ {ht['dv']}, healthz {ht['song']}, xem các dòng trên")


def dang_chay():
    k, t = ssh('cat /opt/crm-hai-phong/MA-BAN 2>/dev/null || echo chua-co')
    if k: dung('không nối được máy chủ: ' + t[-300:])
    return t.split()[-1]


def xem(s=None):
    s = s or dang_chay(); m = git('rev-parse', 'main'); print('Đang chạy thật:', s, '| Bản chính:', m[:8])
    if s == 'chua-co': print('Máy chủ chưa ghi mã bản (lần trước đẩy theo cách cũ). So bằng gói cũ trước, rồi đẩy lần đầu với --lan-dau.'); return s, m
    if git('cat-file', '-e', s, ok=False).returncode or git('merge-base', '--is-ancestor', s, 'main', ok=False).returncode: dung(f'bản đang chạy {s} không nằm trong bản chính: có phần chưa gộp, đẩy lên sẽ mất phần đó')
    print('Sẽ lên:\n' + (git('log', '--no-merges', '--format=  %h %s', f'{s}..main', '--', *MA) or '  (không có gì mới)')); return s, m



LICH_SU = '/var/lib/crm-hai-phong/du-lieu/trung-tam/lich-su-golive.md'


def lich_su_goc(x):
    """x: lịch sử trong kho. Bản do máy chủ tự đưa lên (ban-cat/tu-len) chỉ có trong lịch sử trên máy chủ, gửi tệp của kho đè lên là mất. Máy chủ có đủ hơn thì lấy tệp đó làm gốc."""
    k, o = ssh(f'[ -f {LICH_SU} ] && cat {LICH_SU} && echo HET-LICH-SU'); y, het, _ = o.partition('HET-LICH-SU')  # sau dấu này là lời nhắc của ssh, không phải lịch sử
    may, kho = (set(re.findall(r'(?m)^## (\d+\.\d+), ', v)) for v in (y, x))
    if k or not het or may <= kho: return x
    if not kho <= may: dung('lịch sử trên máy chủ và trong kho mỗi bên có bản mà bên kia thiếu (' + ', '.join(sorted(may ^ kho)[:6]) + '): ghép tay LICH-SU-GOLIVE.md. Bản mới, nếu vừa lên, vẫn đang chạy')
    print('Lịch sử Golive: lấy thêm từ máy chủ các bản ' + ', '.join(sorted(may - kho))); return y


def gui_lich_su(tep, t):
    """Màn Lịch sử Golive đọc tệp này. Hỏng thì chỉ báo, bản mới vẫn đang chạy bình thường."""
    tam = f'/tmp/lich-su-{t}.md'
    if scp(tep, tam)[0] or ssh(f'install -m 640 -o crm -g crm {tam} {LICH_SU}.moi && mv -f {LICH_SU}.moi {LICH_SU}; k=$?; rm -f {tam}; exit $k')[0]:
        print('Lịch sử Golive trên CRM: CHƯA cập nhật được, lần đẩy sau sẽ có đủ')
    else: print('Lịch sử Golive trên CRM: đã cập nhật')


def nhac_tai_lieu(goc):
    """Bài hướng dẫn nào dựa vào phần vừa đổi mà chưa đọc lại. Chỉ nhắc, không chặn việc đưa bản lên."""
    f = os.path.join(goc, 'huong-dan', 'dung.py')
    if not os.path.isfile(f): return
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', f, 'soat'], capture_output=True, text=True, encoding='utf-8', errors='replace'); print((r.stdout + r.stderr).strip())


def ngung_len(luc=None):
    """Người dùng dặn không đưa bản nào lên trong một khoảng giờ: .git/ngung-len.json {tu, den: 'YYYY-MM-DDTHH:MM', vi}. Chung cho mọi phiên, mọi lịch tự chạy."""
    f = os.path.join(CHINH, '.git', 'ngung-len.json')
    if not os.path.isfile(f): return ''
    with open(f, encoding='utf-8') as t: n = json.load(t)
    return f"từ {n['tu']} tới {n['den']} không đưa bản nào lên: {n['vi']}" if n['tu'] <= (luc or time.strftime('%Y-%m-%dT%H:%M')) < n['den'] else ''


def kiem_loi_goi(a, cam=True):
    """Chốt trước khi đụng tới gì: giờ cấm, lời duyệt, số bản, ghi chú đủ bốn phần. Trả chữ của ghi chú."""
    if cam and (vi := ngung_len()): dung(vi)
    if not a.duyet.strip(): dung('thiếu lời duyệt của người dùng')
    if not re.fullmatch(r'\d+\.\d+', a.so): dung('số bản dạng 3.13')
    ghi = open(a.ghi, encoding='utf-8').read().strip()
    if any(x not in ghi for x in ('**Cập nhật**', '**Đã sửa lỗi**', '**Lỗi phát hiện, chưa sửa**', '**Nguy cơ còn lại**')): dung('ghi chú phải đủ bốn phần của LICH-SU-GOLIVE.md')
    return ghi


def kiem_cau_hinh(s, m, cau_hinh):
    if s != 'chua-co' and not cau_hinh and git('diff', '--name-only', s, m, '--', ':(glob)du_an/*/du_an.json', ':(glob)du_an/*/kich_ban.json'): dung('du_an.json hoặc kich_ban.json có đổi mà gói không mang hai tệp này: viết --cau-hinh để sửa trên máy chủ')


def cac_tep(d, g, cau_hinh=None):
    """[(tệp trên máy này, chỗ trên máy chủ)] cần cho len.sh."""
    t = 'g' + g
    return [(os.path.join(BC, f'chot-{t}.tgz'), f'/tmp/ma-{t}.tgz'), (os.path.join(d, 'ban-cat', 'sao-luu', 'sao-luu-crm'), f'/tmp/sao-luu-crm-{t}'), (os.path.join(d, 'ban-cat', 'len.sh'), f'/tmp/len-{t}.sh')] + ([(cau_hinh, f'/tmp/cau-hinh-{t}.py')] if cau_hinh else [])


def ghi_lich_su(d, a, ghi, g, m):
    """Ghi bản vừa lên vào LICH-SU-GOLIVE.md, đưa vào bản chính, gửi lên màn Lịch sử Golive. d: thư mục tạm đang đứng ở m."""
    t = 'g' + g; p = os.path.join(d, 'LICH-SU-GOLIVE.md'); luc = time.strftime('%d/%m/%Y %H:%M'); x = lich_su_goc(open(p, encoding='utf-8', newline='').read())
    x = re.sub(r'\*\*(\d+\.\d+) \(đang chạy\)\*\*', r'\1', x, count=1)
    x, n1 = re.subn(r'(\|---\|---\|---\|---\|\r?\n)', lambda q: q[1] + f'| **{a.so} (đang chạy)** | {luc} | {a.tom} | {t} |\n', x, count=1)
    x, n2 = re.subn(r'(?m)^## (?=\d+\.\d+, )', lambda q: f'## {a.so}, {luc}\n\n{ghi}\n- Bản quay lại: `/root/truoc-{t}.tgz`, `/opt/crm-hai-phong.truoc`, `/root/du_an.truoc`.\n\n## ', x, count=1)
    if n1 + n2 != 2: dung('ĐÃ LÊN nhưng không ghi được lịch sử, ghi tay')
    open(p, 'w', encoding='utf-8', newline='').write(x)
    git('commit', '-qam', f'Lên {a.so}: {a.tom}\n\nNgười dùng duyệt: {a.duyet}\nGói {t}, bản {m[:8]}', o=d); dua_vao_main(git('rev-parse', 'HEAD', o=d)); gui_lich_su(p, t)


def len_that(a):
    ghi = kiem_loi_goi(a)
    with Khoa('gop'):
        s, m = xem()
        if s == 'chua-co' and not a.lan_dau: dung('cần --lan-dau')
        if m[:8] != a.ma: dung(f'bản chính đã đổi sang {m[:8]}, không còn là {a.ma} người dùng đã duyệt; xem lại rồi hỏi lại')
        kiem_cau_hinh(s, m, a.cau_hinh)
        d = os.path.join(CHINH, '.git', 'tam-len')
        git('worktree', 'remove', '--force', d, ok=False); git('worktree', 'add', '--detach', d, m)
        try:
            g = kiem(m, d); t = 'g' + g; nhac_tai_lieu(d)
            r = subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(d, 'ban-cat', 'ra-soat', 'ket_qua.py'), 'goi', os.path.join(BC, f'chot-{t}.tgz')], capture_output=True, text=True, encoding='utf-8', errors='replace'); print((r.stdout + r.stderr).strip()[-400:])  # gói kiểm từ lúc gộp, bộ thử tấn công có thể chạy sau đó
            if r.returncode: dung('không ghi được kết quả thử tấn công vào gói, chưa đổi gì trên máy chủ')
            if vi := ngung_len(): dung(vi)  # kiểm lâu, có thể vừa chạm giờ
            gui = cac_tep(d, g, a.cau_hinh)
            for x, y in gui:
                k, o = scp(x, y)
                if k: dung('chép lên máy chủ hỏng, chưa đổi gì: ' + o[-300:])
            # Chữ in ra đi vào tệp rồi mới đọc lại: đứt mạng giữa chừng thì len.sh vẫn chạy trọn, không chết ngang lúc dịch vụ đang tắt vì hết chỗ in
            k, o = ssh(f'BAN={m} CU={s} bash /tmp/len-{t}.sh {t} >/root/len-{t}.txt 2>&1; k=$?; cat /root/len-{t}.txt; rm -f ' + ' '.join(y for _, y in gui) + '; exit $k'); print(o)
            canh = ket_qua_len(k, o, m, s)
            ghi_lich_su(d, a, ghi, g, m)
        finally: git('worktree', 'remove', '--force', d, ok=False)
    print(f'ĐÃ LÊN CRM THẬT bản {a.so}, gói {t}')
    if canh: print('NHƯNG BƯỚC CUỐI CÓ CẢNH BÁO, xem ngay:\n' + '\n'.join('  - ' + x for x in canh))
    ph_git.phu(GH.gan_nhan, a.so, m, a.tom)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); c = p.add_subparsers(dest='l', required=True)
    c.add_parser('moi').add_argument('ten'); c.add_parser('day'); c.add_parser('gop').add_argument('--khong-tu-giao', dest='khong', nargs='*', default=[]); c.add_parser('xem'); q = c.add_parser('len'); q.add_argument('ma')
    for x in ('so', 'tom', 'ghi', 'duyet'): q.add_argument('--' + x, required=True)
    q.add_argument('--cau-hinh', dest='cau_hinh'); q.add_argument('--lan-dau', dest='lan_dau', action='store_true'); a = p.parse_args()
    try: {'moi': lambda: moi(a.ten), 'day': day, 'gop': lambda: gop(a.khong), 'xem': lambda: (xem(), nhac_tai_lieu(CHINH)), 'len': lambda: len_that(a)}[a.l]()
    except BaseException as e:
        print(f'KẾT QUẢ: DỪNG, chưa xong ({a.l})', flush=True); raise  # nối ống thì mã thoát bị nuốt, dòng cuối này thì không
