"""Kiểm phần máy chủ tự lấy bản mới (ban-cat/tu-len): bản nào được lên, bản nào bị chặn, yêu cầu giả, hỏng thì báo đúng, quay lại.
Kho git giả, len.sh giả, trong thư mục tạm; không ra mạng. Chạy: python -X utf8 -B trung_tam/kiem/tu_len_kiem.py"""
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MA_NGUON = os.path.join(GOC, 'ban-cat', 'tu-len')
if os.name == 'nt':  # phần này chỉ chạy trên máy chủ Linux
    print('BỎ QUA trên Windows, GitHub chạy bài này trên Linux')
    print('1/1 đạt')
    sys.exit()
kq = []


def kt(ten, dung, ct=''):
    kq.append(bool(dung))
    print(('ĐẠT  ' if dung else 'HỎNG ') + ten + ('' if dung else f'  {str(ct)[:600]}'))


T = tempfile.mkdtemp(prefix='tu-len-')
QUYEN = dict(user='nobody', group='nogroup') if not os.geteuid() else {}  # root thì chương trình làm trên máy thật: bài kiểm luôn chạy quyền thường
SONG = {'ma': 200}


class Web(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(SONG['ma'])
        self.end_headers()

    def log_message(self, *a):
        pass


web = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Web)
threading.Thread(target=web.serve_forever, daemon=True).start()
MT = {**os.environ, 'TU_LEN_GOC': T, 'TU_LEN_CONG': f'http://127.0.0.1:{web.server_port}', 'HOME': T, 'GIT_CONFIG_GLOBAL': '/dev/null', 'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'safe.directory', 'GIT_CONFIG_VALUE_0': '*',
      'GIT_AUTHOR_NAME': 'x', 'GIT_AUTHOR_EMAIL': 'x@x', 'GIT_COMMITTER_NAME': 'x', 'GIT_COMMITTER_EMAIL': 'x@x', 'PYTHONDONTWRITEBYTECODE': '1'}
NHA, YC, CHAY = T + '/var/lib/crm-tu-len', T + '/var/lib/crm-hai-phong/len-ban', T + '/opt/crm-hai-phong'
CAI, LS = T + '/usr/local/lib/crm-tu-len', T + '/var/lib/crm-hai-phong/du-lieu/trung-tam/lich-su-golive.md'
NGUON, GH = T + '/nguon', T + '/github.git'


def sh(*a, vao=None, cwd=None):
    r = subprocess.run(a, capture_output=True, input=vao, cwd=cwd, env=MT, **QUYEN)
    assert not r.returncode, (a, r.stderr.decode()[-600:])
    return r.stdout.decode().strip()


def git(*a, **k):
    return sh('git', '-C', NGUON, *a, **k)


def ghi(p, chu):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(chu)


def doc(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


PHAN = '**Cập nhật**\n- Thêm x\n\n**Đã sửa lỗi**\n- Không có\n\n**Lỗi phát hiện, chưa sửa**\n- Không có\n\n**Nguy cơ còn lại**\n- Không có\n'


def ban(so, hoi='không', **tep):
    """Thêm một lần sửa vào main trên kho giả. Trả mã."""
    ghi(NGUON + '/BAN-TIEP.md', f'# {so}: Thử bản {so}\n\n' + (f'Cần hỏi: {hoi}\n\n' if hoi else '') + PHAN)
    for k, v in {'loi/a.py': f'x = "{so}"\n', **tep}.items():
        ghi(f'{NGUON}/{k}', v)
    quyen()
    git('add', '-A')
    git('commit', '-q', '--allow-empty', '-m', f'Sửa {so}')
    git('push', '-q', GH, 'HEAD:refs/heads/main')
    return git('rev-parse', 'HEAD')


def dat(_ma, **k):
    """GitHub ghi kết quả kiểm vào refs/kiem/<mã>."""
    b = json.dumps({'ma': _ma, 'dat': True, 'bo': 60, 'phep': 9000, 'luc': '2026-12-28T20:00', 'tan_cong': {'dat': 90, 'hong': 0}, **k}).encode()
    o = git('hash-object', '-w', '--stdin', vao=b)
    cay = git('mktree', vao=f'100644 blob {o}\tket-qua.json\n'.encode())
    git('push', '-qf', GH, git('commit-tree', cay, '-m', 'kiem') + f':refs/kiem/{_ma}')


def quyen():
    if QUYEN:
        subprocess.run(['chown', '-R', 'nobody:nogroup', T], check=True)


def chay(viec):
    quyen()
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', CAI + '/tu_len.py', viec], capture_output=True, text=True, encoding='utf-8', env=MT, **QUYEN)
    with open(NHA + '/ra/tinh-trang.json', encoding='utf-8') as f:
        return json.load(f) | {'_ra': r.stdout + r.stderr}


def yeu_cau(**k):
    ghi(f"{YC}/{k.get('yc', 'abcdef01')}.json", json.dumps({'yc': 'abcdef01', 'viec': 'len', **k}))
    return chay('lam')


def dang():
    return doc(CHAY + '/MA-BAN').strip()


# len.sh giả: đúng việc chính của len.sh thật, thêm công tắc để thử lúc hỏng
LEN = r'''set -e
[ "$(cat "$G/opt/crm-hai-phong/MA-BAN")" = "$CU" ] || exit 7
[ -f "$GOI_O/sao-luu-crm-$1" ] || exit 9
[ -f "$G/hong" ] && exit 1
O=$G/opt/crm-hai-phong; rm -rf $O.truoc; mv $O $O.truoc; mkdir $O; tar -xzf "$GOI_O/ma-$1.tgz" -C $O; echo $BAN > $O/MA-BAN
[ -f "$G/canh" ] && { echo "CANH BAO: SAO LUU HONG"; exit 3; }
exit 0'''
QUAY = 'set -e\nO=$G/opt/crm-hai-phong; [ "$(cat $O.truoc/MA-BAN)" = "$VE" ]; mv $O $O.t; mv $O.truoc $O; mv $O.t $O.truoc'
try:
    os.chmod(T, 0o755)
    MT['G'] = T
    for d in (NHA + '/ra', NHA + '/tam', YC, CHAY, CAI, NGUON):
        os.makedirs(d)
    for f in ('tu_len.py', 'tl_chung.py'):
        shutil.copy2(os.path.join(MA_NGUON, f), CAI)
    shutil.copy2(os.path.join(MA_NGUON, 'ghi_so.py'), T)
    ghi(CAI + '/len.sh', LEN)
    ghi(CAI + '/quay-lai.sh', QUAY)
    ghi(CAI + '/sao-luu-crm', 'x')
    ghi(NGUON + '/huong-dan/dung.py', "import os, sys\nos.makedirs(sys.argv[2])\nopen(sys.argv[2] + '/index.html', 'w').write('trang')\nos.symlink('/etc/passwd', sys.argv[2] + '/la.html')\n")
    ghi(NGUON + '/chay.py', 'pass\n')
    ghi(NGUON + '/trung_tam/thu-tan-cong.json', '{"dat": 1}')
    ghi(NGUON + '/du_an/x/du_an.json', '{}')
    ghi(NGUON + '/du_an/x/lich-su/cu.txt', 'x')
    ghi(NGUON + '/ban-cat/len.sh', 'touch $G/CHIEM\n')
    ghi(LS, f'# Lịch sử\n\n| Phiên bản | Lên lúc | Nội dung | Gói |\n|---|---|---|---|\n| **1.0 (đang chạy)** | 01/01/2026 10:00 | Đầu | gXXXXXXXX |\n\n## 1.0, 01/01/2026 10:00\n\n{PHAN}\n')
    quyen()
    sh('git', 'init', '-q', '--bare', GH)
    sh('git', 'init', '-q', '-b', 'main', NGUON)
    sh('git', 'init', '-q', '--bare', NHA + '/kho.git')
    sh('git', '-C', NHA + '/kho.git', 'config', 'remote.origin.url', GH)
    a = ban('1.0')
    ghi(CHAY + '/MA-BAN', a + '\n')
    ghi(LS, doc(LS).replace('XXXXXXXX', a[:8]))

    # ---------- Soi bản ----------
    r = chay('xem')
    kt('đang chạy bản mới nhất: không có gì để lên', r['moi'] is None and r['dang'] == a and not r['loi'], r)
    b = ban('1.1')
    r = chay('xem')
    kt('bản chưa kiểm đạt: không mời duyệt, báo đang kiểm', r['moi'] is None and r['dang_kiem'] == 1, r)
    dat(b, dat=False)
    kt('kết quả kiểm ghi hỏng: không mời duyệt', chay('xem')['moi'] is None)
    dat(b, ma=a)
    kt('kết quả kiểm của mã khác đem dán sang: không nhận', chay('xem')['moi'] is None)
    r = yeu_cau(ma=b, cu=a)
    kt('duyệt bản chưa kiểm đạt: bị chặn, bản cũ giữ nguyên', r['chay'] == 'hong' and 'chưa kiểm đạt' in r['ket'] and dang() == a, r)
    for t in (None, {'dat': 90, 'hong': 1}, {'dat': 3, 'hong': 0}):
        dat(b, tan_cong=t)
        r = chay('xem')
        kt(f'thử tấn công {t}: chưa mời duyệt', r['moi'] is None and 'tấn công' in r['vuong'], r)
    dat(b)
    r = chay('xem')
    kt('kiểm đạt: mời duyệt, đủ số bản, nội dung, số phép kiểm', r['moi'] and (r['moi']['ma'], r['moi']['so'], r['moi']['phep'], r['moi']['sua']) == (b, '1.1', 9000, ['Sửa 1.1']), r)

    # ghi_so.py của GitHub và chương trình máy chủ phải hiểu nhau
    git('remote', 'add', 'origin', GH)
    tep = T + '/tan-cong.json'
    ghi(tep, '{"dat": 90, "hong": 0}')
    quyen()
    MT['TAN_CONG'] = tep
    sh(sys.executable, '-X', 'utf8', '-B', T + '/ghi_so.py', b, '5', '100', '6', '200', '7', '300', cwd=NGUON)
    r = chay('xem')
    kt('sổ do GitHub ghi: máy chủ đọc được, cộng đúng số', r['moi'] and (r['moi']['bo'], r['moi']['phep']) == (18, 600), r)
    kt('thiếu số của một phần: không ghi sổ', subprocess.run([sys.executable, '-X', 'utf8', '-B', T + '/ghi_so.py', b, '5', '100', '6', '200'], capture_output=True, cwd=NGUON, env=MT, **QUYEN).returncode)
    kt('GitHub chia 6 máy mà chỉ có số của 3 máy: không ghi sổ', subprocess.run([sys.executable, '-X', 'utf8', '-B', T + '/ghi_so.py', b, '5', '100', '6', '200', '7', '300'], capture_output=True, cwd=NGUON, env=MT | {'SO_PHAN': '6'}, **QUYEN).returncode)

    # ---------- Yêu cầu giả, cũ ----------
    git('checkout', '-q', '-b', 'la', a)
    ghi(NGUON + '/loi/a.py', 'x = "la"\n')
    quyen()
    git('commit', '-qam', 'lạ')
    la = git('rev-parse', 'HEAD')
    dat(la)
    git('checkout', '-q', 'main')
    r = yeu_cau(ma=la, cu=a)
    kt('mã không nằm trong main thì không lên, dù có kết quả kiểm', r['chay'] == 'hong' and 'bản chính' in r['ket'] and dang() == a, r)
    r = yeu_cau(ma=b, cu=b)
    kt('bản đang chạy đã khác lúc duyệt thì dừng', r['chay'] == 'hong' and 'duyệt lại' in r['ket'] and dang() == a, r)
    for i, x in enumerate((dict(ma='main; touch /tmp/x', cu=a), dict(ma=b, cu=a, viec='xoa'), dict(ma=b, cu=a, yc='../../x'), dict(ma=b[:8], cu=a))):
        ghi(f'{YC}/y{i}.json', json.dumps({'yc': 'abcdef02', 'viec': 'len', **x}))
    ghi(YC + '/z.json', 'khong phai json')
    os.symlink('/etc/passwd', YC + '/l.json')
    r = chay('lam')
    kt('yêu cầu sai dạng, liên kết trỏ đi nơi khác: bỏ hết, không làm gì, không để lại tệp', 'không có yêu cầu' in r['_ra'] and 'root' not in r['_ra'] and dang() == a and not os.listdir(YC), r)

    # Nút Kiểm tra bản mới trong CRM ghi xem.json (len_ban.nho_kiem): chương trình đã cài phải coi là soi lại ngay, không đổi bản
    truoc = doc(NHA + '/ra/tinh-trang.json')
    ghi(NHA + '/ra/tinh-trang.json', json.dumps(json.loads(truoc) | {'xem_luc': '2020-01-01T00:00:00', 'moi': None}))
    ghi(YC + '/xem.json', json.dumps({'yc': 'abcdef04', 'viec': 'xem'}))
    r = chay('lam')
    kt('nhờ kiểm bản mới: hỏi GitHub ngay, thấy bản mới, không đổi bản, dọn yêu cầu', r['xem_luc'] > '2026' and (r['moi'] or {}).get('ma') == b and dang() == a and not os.listdir(YC), r)

    # ---------- Lên thật ----------
    ghi(T + '/hong', '')
    r = yeu_cau(ma=b, cu=a)
    kt('len.sh hỏng: báo hỏng, nói rõ máy vẫn chạy bản cũ', r['chay'] == 'hong' and 'bản cũ' in r['ket'] and dang() == a and '1.1' not in doc(LS), r)
    os.remove(T + '/hong')
    r = yeu_cau(ma=b, cu=a)
    kt('duyệt đúng: lên bản mới, báo xong, hết lời mời', r['chay'] == 'xong' and '1.1' in r['ket'] and dang() == b and r['moi'] is None and r['truoc'] == a, r)
    kt('mã chạy đúng bản đã duyệt', doc(CHAY + '/loi/a.py') == 'x = "1.1"\n')
    kt('gói không mang khai báo dự án, lịch sử, công cụ phát hành', not [x for x in ('du_an/x/du_an.json', 'du_an/x/lich-su/cu.txt', 'ban-cat', 'BAN-TIEP.md') if os.path.exists(f'{CHAY}/{x}')])
    kt('có trang hướng dẫn; liên kết lạ bị bỏ; kết quả thử tấn công là số mới', doc(CHAY + '/trung_tam/web/huong-dan/index.html') == 'trang' and not os.path.lexists(CHAY + '/trung_tam/web/huong-dan/la.html') and json.loads(doc(CHAY + '/trung_tam/thu-tan-cong.json')) == {'dat': 90, 'hong': 0})
    kt('len.sh trong kho mã không bao giờ được chạy', not os.path.exists(T + '/CHIEM'))
    kt('Lịch sử Golive có bản mới, bản cũ hết chữ đang chạy', '**1.1 (đang chạy)**' in doc(LS) and doc(LS).count('(đang chạy)') == 1 and '## 1.1, ' in doc(LS), doc(LS))
    kt('dọn sạch thư mục tạm', not os.listdir(NHA + '/tam'))

    # ---------- Các chốt khác ----------
    c = ban('1.1')
    dat(c)
    kt('trùng số bản đã dùng: chưa mời duyệt, nói lý do', (r := chay('xem'))['moi'] is None and 'Số bản 1.1' in r['vuong'], r)
    c = ban('1.2', **{'du_an/x/du_an.json': '{"a": 1}'})
    dat(c)
    kt('đổi khai báo dự án: chặn, nói lý do', (r := chay('xem'))['moi'] is None and 'khai báo dự án' in r['vuong'], r)
    c = ban('1.3', **{'du_an/x/du_an.json': '{}'})
    os.symlink('/etc/passwd', NGUON + '/loi/ket')
    git('add', '-A')
    git('commit', '-qm', 'liên kết')
    git('push', '-q', GH, 'HEAD:refs/heads/main')
    dat(c := git('rev-parse', 'HEAD'))
    kt('mã có liên kết tệp: chặn', (r := chay('xem'))['moi'] is None and 'liên kết' in r['vuong'], r)
    os.remove(NGUON + '/loi/ket')
    d = ban('1.4')
    dat(d)
    ghi(T + '/canh', '')
    r = yeu_cau(ma=d, cu=b)
    kt('đã lên mà bước cuối cảnh báo: báo xong kèm cảnh báo, không báo hỏng', r['chay'] == 'xong' and dang() == d and any('SAO LUU' in x for x in r['canh']), r)
    os.remove(T + '/canh')

    # ---------- Quay lại ----------
    r = yeu_cau(viec='quay', ma=a, cu=d)
    kt('quay về bản không phải bản cất: chặn', r['chay'] == 'hong' and dang() == d, r)
    r = yeu_cau(viec='quay', ma=b, cu=d)
    kt('quay lại bản trước: đổi được, lịch sử ghi đúng', r['chay'] == 'xong' and dang() == b and '**1.1 (đang chạy)**' in doc(LS) and '1.4 (đã quay lại)' in doc(LS) and doc(LS).count('(đang chạy)') == 1, (r, doc(LS)))
    # ---------- Tự đưa lên ----------
    bat = lambda b, **k: (ghi(YC + '/tu.json', json.dumps({'yc': 'abcdef03', 'viec': 'tu', 'bat': b, **k})), chay('lam'))[1]  # noqa: E731
    r = chay('xem')
    kt('bản vừa bị bỏ không được mời lại', r['moi'] is None and r['hong_ma'] == d and not r['tu'] and dang() == b, r)
    dat(e0 := ban('1.41'))
    kt('chưa bật thì bản đủ điều kiện vẫn chờ duyệt', (r := chay('xem'))['moi'] and r['moi']['ma'] == e0 and r['moi']['hoi'] == '' and dang() == b, r)
    r = bat(True)
    kt('vừa bật thì bản đang chờ lên luôn', r['tu'] and dang() == e0 and r['chay'] == 'xong', r)
    e = ban('1.5')
    kt('bản chưa kiểm đạt: không tự lên', chay('xem') and dang() == e0)
    dat(e)
    r = chay('xem')
    kt('bản kiểm đạt, không cần hỏi: tự lên, lịch sử ghi đúng, không lộ dòng Cần hỏi', dang() == e and r['chay'] == 'xong' and r['moi'] is None and '**1.5 (đang chạy)**' in doc(LS) and 'Cần hỏi' not in doc(LS), r)
    f1 = ban('1.6', hoi='đổi giá bán')
    dat(f1)
    r = chay('xem')
    kt('ghi chú nói cần hỏi: không tự lên, nói lý do', dang() == e and r['moi']['hoi'] == 'đổi giá bán', r)
    f2 = ban('1.7')
    dat(f2)
    r = chay('xem')
    kt('bản sau không cần hỏi nhưng mang theo bản trước phải hỏi: vẫn chờ', dang() == e and r['moi']['ma'] == f2 and 'đổi giá bán' in r['moi']['hoi'], r)
    r = yeu_cau(ma=f2, cu=e)
    kt('bấm duyệt thì lên', dang() == f2 and r['chay'] == 'xong', r)
    for so, hoi, tep, chu_ly in (('1.8', '', {}, 'chưa nói rõ'), ('1.9', 'không', {'trung_tam/ns_luong.py': 'x = 1\n'}, 'lương'), ('1.10', 'không', {'loi/crm/api_quyen.py': 'x = 1\n'}, 'quyền')):
        dat(g := ban(so, hoi=hoi, **tep))
        r = chay('xem')
        kt(f'bản {so} phải hỏi vì {chu_ly}: không tự lên', dang() == f2 and chu_ly in r['moi']['hoi'], r)
    yeu_cau(ma=g, cu=f2)
    ghi(T + '/hong', '')
    dat(h := ban('1.11'))
    r = chay('xem')
    lan = len([x for x in os.listdir(NHA) if x.startswith('nhat-ky-')])
    kt('tự lên mà hỏng: máy ở bản cũ, báo hỏng', dang() == g and r['chay'] == 'hong' and r['hong_ma'] == h, r)
    os.remove(T + '/hong')
    kt('bản đã hỏng một lần không tự thử lại', chay('xem') and dang() == g and len([x for x in os.listdir(NHA) if x.startswith('nhat-ky-')]) == lan)
    dat(h2 := ban('1.12'))
    chay('xem')
    kt('bản sửa sau đó thì tự lên', dang() == h2)
    r = yeu_cau(viec='quay', ma=g, cu=h2)
    kt('quay lại bản trước thì tự tắt, báo rõ', dang() == g and not r['tu'] and any('tắt tự đưa lên' in x for x in r['canh']), r)
    bat(True)
    kt('tắt được', not bat(False)['tu'] and dang() == g)
    ghi(YC + '/tu.json', json.dumps({'yc': 'abcdef03', 'viec': 'tu', 'bat': 'co'}))
    kt('yêu cầu bật sai kiểu: bỏ qua', not chay('lam')['tu'])
    dat(k1 := ban('1.13', **{'trung_tam/ns_luong.py': 'x = 2\n'}))
    r = bat(True, het='co')
    kt('mức tất cả sai kiểu: chỉ bật mức thường, bản đụng lương vẫn chờ', dang() == g and r['tu'] and not r['tu_het'] and 'lương' in r['moi']['hoi'], r)
    r = bat(True, het=True)
    kt('mức tất cả: bản đụng lương tự lên', dang() == k1 and r['tu_het'] is True and r['chay'] == 'xong', r)
    dat(k2 := ban('1.14', hoi='đổi giá bán'))
    r = chay('xem')
    kt('mức tất cả: ghi chú nói phải hỏi thì vẫn chờ', dang() == k1 and r['moi']['ma'] == k2 and r['moi']['hoi'] == 'đổi giá bán', r)
    r = bat(True)
    kt('về mức thường được', r['tu'] and r['tu_het'] is False and dang() == k1, r)
    bat(False)
    b = k1
    os.rename(GH, GH + '.x')
    r = chay('xem')
    kt('GitHub không tới được: báo rõ, không mất tình trạng cũ', r['loi'] and r['dang'] == b, r)
    kt('không lộ đường dẫn, lệnh trong chữ báo cho người dùng', not any(x in r['loi'] + r['ket'] for x in ('/var', 'fatal', 'Traceback')), r)
finally:
    shutil.rmtree(T, ignore_errors=True)
print(f'{sum(kq)}/{len(kq)} đạt')
sys.exit(sum(kq) != len(kq))
