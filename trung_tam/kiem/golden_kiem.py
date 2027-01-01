"""Ca golden gọi vào mã đang chạy, phần của Trung tâm: TC-01, 02, 03, 08, 12 và phần gửi lên Drive của 19. Các ca còn lại ở loi/kiem/golden.py.
Nghĩa từng ca: trung_tam/ho-so-san-pham/bo-sung-2027-01-02.md. Dữ liệu bịa, không ra mạng. Chạy: python -X utf8 -B trung_tam/kiem/golden_kiem.py"""
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May, Nguoi  # noqa: E402

sys.path.insert(0, GOC)
TAM = tempfile.mkdtemp(prefix='golden-')
NOI_BO = re.compile(r'An Cung|Msmile|MSmile|Thezela|TheZela|\bEIA\b|Vinalift|VINALIFT|an-cung|msmile|thezela|vinalift')
doc = lambda *d: open(os.path.join(GOC, *d), encoding='utf-8').read()  # noqa: E731
chu_ = lambda v: v.decode('utf-8', 'replace') if isinstance(v, bytes) else json.dumps(v, ensure_ascii=False)  # noqa: E731


def ngan_du_an(m, chu, tn):
    """TC-01: người của dự án này không đọc được dự án kia, dù tự đổi tên dự án trên đường gọi."""
    i_tn = tn.get('/tt/api/toi')[1]['user']['id']
    for ma, ai in (('ben-a', i_tn), ('ben-b', 1)):
        r = chu.post('/tt/api/du-an/tao', {'ma': ma, 'ten': 'Dự án ' + ma, 'nguoi': [], 'quan_ly': ai, 'kem_toi': True, 'don_vi': 'hộp', 'san_pham': [], 'combo': [], 'truong': [], 'moc_follow': [{'n': 1, 'ten': 'Gọi lại'}], 'moc_cskh': [{'n': 3, 'ten': 'Hỏi thăm'}], 'nguon': ['Facebook'], 'ly_do': ['Giá cao']})
        m.kt('TC-01: tạo dự án thử ' + ma, r[0] == 200, r)
    r = chu.post('/ben-b/api/khach/luu', {'name': 'KHACHCUAB', 'phone': '0900000881'})
    m.kt('TC-01: dự án B có khách thử', r[0] == 200 and 'KHACHCUAB' in chu_(chu.get('/ben-b/api/khach')[1]), r)
    m.kt('TC-01: người của A vào được A', tn.get('/ben-a/api/khach')[0] == 200)
    kq = [tn.get(d) for d in ('/ben-b/api/khach', '/ben-b/api/don', f"/ben-b/api/khach/xem?id={r[1].get('id')}", '/ben-b/api/khach?da=ben-a', '/ben-b/', '/ben-a/../ben-b/api/khach', '/ben-a/%2e%2e/ben-b/api/khach')]
    m.kt('TC-01: người của A hỏi sang B thì bị chặn mọi đường', all(s in (400, 403, 404) for s, _ in kq) and 'KHACHCUAB' not in ''.join(chu_(v) for _, v in kq), [s for s, _ in kq])
    a = [tn.get('/ben-a/api/khach' + d) for d in ('', '?du_an=ben-b', '?da=ben-b', '?tenant_id=ben-b')]
    m.kt('TC-01: tự ghi tên dự án B vào đường gọi của A không có tác dụng', all(s == 200 and 'KHACHCUAB' not in chu_(v) for s, v in a), a)
    m.kt('TC-01: sửa, xóa sang B cũng bị chặn', [tn.post('/ben-b/api/khach/' + v, {'id': r[1].get('id'), 'name': 'X'})[0] in (403, 404) for v in ('luu', 'xoa')] == [True] * 2 and 'KHACHCUAB' in chu_(chu.get('/ben-b/api/khach')[1]))
    m.kt('TC-01: chưa đăng nhập thì không đọc được dự án nào', all(Nguoi(m.cong).get(f'/{d}/api/khach')[0] in (401, 403, 404) for d in ('ben-a', 'ben-b')))


def viec_khong_han(m, chu):
    """TC-08: hạng mục thật chưa có hạn, vẽ bằng đúng mã của màn."""
    r = chu.post('/tt/api/du-an/tao', {'loai': 'dich_vu', 'ma': 'viec-vang', 'ten': 'Việc Vàng', 'khach': 'Khách A', 'doi_lam': '', 'nhom': ['Video'], 'quan_ly': 1, 'kem_toi': True, 'giai_doan': [{'ten': 'Một', 'bd': '2026-12-01', 'kt': '2027-03-01'}],
                                       'hang_muc': [{'ten': 'Việc mẫu', 'gd': 0}], 'cau_cam': [], 'nguoi': []})
    i = chu.post('/viec-vang/api/dv/hm', {'ten': 'Việc chưa đặt hạn', 'khach_duyet': False})
    h = chu.get(f"/viec-vang/api/dv/hm/mot?id={i[1].get('id')}")[1]
    m.kt('TC-08: máy chủ không tính trễ cho việc chưa có hạn', r[0] == 200 and i[0] == 200 and not h.get('han') and not h.get('tre') and not h.get('tre_ngay'), (r, i, h))
    if not shutil.which('node'):
        return print('BỎ QUA phần vẽ của TC-08: máy này không có node')
    dong = lambda t, ten: re.search(rf'^\s*const {ten} = .*$', t, re.M)[0]  # noqa: E731
    core, dv, tt = doc('loi', 'web', 'js', 'core.js'), doc('loi', 'web', 'js', 'dv-chung.js'), doc('loi', 'web', 'js', 'tien-trinh.js')
    the = re.search(r"\$\{(k\.next_due \? html`.*?'' : html`<p class=\"tien-trinh-thieu\">.*?</p>`)\}", tt, re.S)[1]
    ma = f"""const html = (s, ...v) => String.raw({{ raw: s }}, ...v), icon = () => '', fmt = {{ ngay: String, ngayNgan: String }}, khac = '';
{chr(10).join(dong(core, t) for t in ('_iso', 'homNay', 'soNgay', 'hanChu'))}
{dong(dv, 'han')}
{dong(tt, 'hanNgan')}
{dong(tt, 'tre')}
const dung = false, h = JSON.parse(process.argv[1]);
console.log(JSON.stringify([h, {{ ...h, han: null }}, {{ ...h, han: undefined }}].map(x => han(x)).concat([null, '', undefined].map(d => {{ const k = {{ next_due: d }}; return {the}; }}), [hanChu(homNay())])));"""
    r = subprocess.run(['node', '-e', ma, json.dumps(h)], capture_output=True, text=True, encoding='utf-8', timeout=30)
    ra = json.loads(r.stdout) if not r.returncode else []
    m.kt('TC-08: việc chưa có hạn hiện chữ dễ hiểu, không NaN, undefined, null', len(ra) == 7 and all('Chưa có hạn' in x for x in ra[:3]) and all('Chưa có lịch' in x for x in ra[3:6]) and ra[6] == 'Hôm nay' and not re.search('NaN|undefined|null', r.stdout), r.stdout + r.stderr[-400:])


def dieu_hanh(m, chu, kq):
    """TC-03: Bàn điều hành chỉ lấy số đếm, dù tệp trạng thái của khách thuê lỡ mang theo dữ liệu riêng."""
    with open(os.path.join(kq, 'khachthu.json'), 'w', encoding='utf-8') as f:
        json.dump({'trang_thai': 'chay', 'nguoi': 3, 'byte': 10, 'luc': '2026-12-22T08:00:00', 'ds_khach': [{'ten': 'NGUOIMUA', 'sdt': '0900000991', 'dia_chi': 'PHORIENG'}], 'email': 'RIENG@vi.du'}, f)
    with sqlite3.connect(next(p for g, _, fs in os.walk(os.path.join(m.tam, 'trung-tam')) for t in fs if t.endswith('.db') for p in [os.path.join(g, t)] if sqlite3.connect(p).execute("SELECT 1 FROM sqlite_master WHERE name='khach_thue'").fetchone())) as c:
        cot = {r[1]: (0 if 'INT' in r[2] else '') for r in c.execute('PRAGMA table_info(khach_thue)') if r[3] and r[4] is None and not r[5]} | {'ma': 'khachthu', 'ten': 'Công ty Thử', 'mien': 'thu.vi.du', 'goi': 'toan_dien', 'het_han': '2027-06-01', 'rieng': '{}'}
        c.execute(f"INSERT INTO khach_thue({','.join(cot)}) VALUES({','.join('?' * len(cot))})", tuple(cot.values()))
    s, d = chu.get('/tt/api/khach-thue')
    k = next((x for x in d.get('ds', []) if x['ma'] == 'khachthu'), {})
    m.kt('TC-03: thấy tình trạng và số đếm của khách thuê', s == 200 and (k.get('tt'), k.get('nguoi')) == ('chay', 3), (s, d))
    m.kt('TC-03: không thấy tên, số, địa chỉ, email khách của họ', not re.search('NGUOIMUA|0900000991|PHORIENG|RIENG@', chu_(d)), d)


def dua_len():
    """TC-12: bản có điều phải hỏi thì chờ bấm duyệt. Theo ủy quyền 29/12/2026, chỉ ghi chú nói rõ 'Cần hỏi: không' và không đụng phần cấm mới được tự lên."""
    sys.path.insert(0, os.path.join(GOC, 'ban-cat', 'tu-len'))
    import tl_chung as TL
    kho = os.path.join(TAM, 'kho')
    mt = {**os.environ, 'GIT_CONFIG_GLOBAL': '/dev/null', **{f'GIT_{a}_{b}': 'x@x' for a in ('AUTHOR', 'COMMITTER') for b in ('NAME', 'EMAIL')}}
    g = lambda *a: subprocess.run(['git', '-C', kho, *a], check=True, capture_output=True, text=True, env=mt).stdout.strip()  # noqa: E731
    os.makedirs(kho)
    g('init', '-q', '-b', 'main')

    def ban(tep, ghi_chu):
        for t, c in ((tep, ghi_chu), ('BAN-TIEP.md', ghi_chu)):
            os.makedirs(os.path.dirname(os.path.join(kho, t)), exist_ok=True)
            with open(os.path.join(kho, t), 'w', encoding='utf-8') as f:
                f.write(c)
        g('add', '.')
        g('commit', '-qm', 'x')
        return g('rev-parse', 'HEAD')
    TL.KHO, TL.TU, TL.LICH_SU = kho, os.path.join(TAM, 'khong-co'), os.path.join(TAM, 'khong-co')
    a = ban('loi/a.py', '# 90.1: A\nCần hỏi: không\n')
    b = ban('loi/a.py', '# 90.2: B\nCần hỏi: không\n')
    c = ban('loi/a.py', '# 90.3: C\nCần hỏi: có đổi giá bán\n')
    d = ban('loi/a.py', '# 90.4: D\n')
    e = ban('du_an/x/fb_lenh.py', '# 90.5: E\nCần hỏi: không\n')
    return [TL.can_hoi(b, a), TL.can_hoi(c, b), TL.can_hoi(d, c), TL.can_hoi(e, d)]


def gui_drive():
    """TC-19: gói gửi lên Drive lấy bằng lệnh sao lưu của SQLite, nên có cả dòng còn nằm ở tệp ghi nối."""
    dl, da, t = (os.path.join(TAM, 'kho-sao', x) for x in ('dl', 'da', 't'))
    for x in (dl + '/ban', dl + '/trung-tam', da, t):
        os.makedirs(x)
    from trung_tam import kho_sao as S, nen
    c = sqlite3.connect(dl + '/ban/crm.db')
    c.executescript('PRAGMA journal_mode=WAL; PRAGMA wal_autocheckpoint=0; CREATE TABLE a(x); INSERT INTO a VALUES(1);')
    c.execute('PRAGMA wal_checkpoint(TRUNCATE)')
    c.execute('INSERT INTO a VALUES(2)')
    c.commit()
    cu = nen.DU_LIEU, nen.DU_AN, S._TT
    nen.DU_LIEU, nen.DU_AN, S._TT = dl, da, dl + '/trung-tam'
    try:
        with tarfile.open(S.goi_du_lieu(t)) as g:
            g.extract('./ban.db', t, filter='data')
    finally:
        nen.DU_LIEU, nen.DU_AN, S._TT = cu
        c.close()
    with sqlite3.connect(t + '/ban.db') as k:
        return [r[0] for r in k.execute('SELECT x FROM a ORDER BY x')]


def ban_khach():
    """TC-02: mở bản của công ty thuê, đọc mọi thứ nó gửi xuống trình duyệt."""
    goi = os.path.join(TAM, 'goi.json')
    with open(goi, 'w', encoding='utf-8') as f:
        json.dump({'ma': 'congtythu', 'ten': 'Công ty Thử', 'goi': 'toan_dien', 'so_nguoi': 20, 'so_du_an': 3, 'het_han': '2099-01-01'}, f)
    os.environ |= {'HP_KHACH': 'congtythu', 'HP_GOI': goi}
    try:
        with May(8790) as m:
            chu, lo, xem = m.nguoi('chu'), [], set()
            cho_ = [f'/tt/js/{t}' for d in ('trung_tam', 'loi') for t in sorted(os.listdir(os.path.join(GOC, d, 'web', 'js'))) if t.endswith('.js')] + ['/', '/admin', '/tt/api/toi', '/tt/api/du-an', '/tt/api/tong-quan', '/huong-dan/']
            while cho_ and len(xem) < 600:
                d = cho_.pop()
                if d in xem:
                    continue
                xem.add(d)
                s, v = chu.get(d)
                v = chu_(v)
                if s == 200 and (n := sorted(set(NOI_BO.findall(v)))):
                    lo.append((d, n, NOI_BO.search(v) and v[max(0, NOI_BO.search(v).start() - 60):NOI_BO.search(v).end() + 40]))
                if s == 200 and not d.startswith('/tt/api'):
                    cho_ += [x.split('#')[0] for x in re.findall(r'(?:src|href)="(/[^"]+?)"', v) if not re.search(r'[\s$`{]|\.(png|svg|jpg|webp|woff2?|ico)', x) and x.startswith(('/tt/', '/huong-dan', '/goi/'))]
            m.kt('TC-02: đọc được trang và mã giao diện của bản khách', len(xem) > 300, len(xem))
            m.kt('TC-02: không chỗ nào có tên dự án nội bộ', not lo, lo[:5])
            m.kt('TC-02: đường chỉ dành cho nội bộ thì bản khách không có', all(chu.get(d)[0] == 404 for d in ('/tt/api/khach-thue', '/tt/api/so-yeu-cau', '/tt/api/phong-lap-trinh', '/tt/api/phong-marketing')))
    finally:
        del os.environ['HP_KHACH'], os.environ['HP_GOI']


if __name__ == '__main__':
    if sys.argv[1:] == ['khach']:
        ban_khach()
    con = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.abspath(__file__), 'khach'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8')  # May tự thoát khi đóng nên mỗi bản một tiến trình
    KQ = os.path.join(TAM, 'ket-qua')
    os.makedirs(KQ)
    os.environ['HP_KHACH_KQ'] = KQ
    with May(8789) as m:
        chu = m.nguoi('chu')
        ngan_du_an(m, chu, m.nguoi('tn'))
        viec_khong_han(m, chu)
        dieu_hanh(m, chu, KQ)
        h = dua_len()
        m.kt('TC-12: ghi chú nói rõ không cần hỏi thì được tự lên', h[0] == '', h)
        m.kt('TC-12: ghi chú nói cần hỏi, hoặc quên ghi, thì chờ duyệt', 'đổi giá' in h[1] and h[2] != '', h)
        m.kt('TC-12: đụng tiền quảng cáo thì chờ duyệt dù ghi chú nói không cần', 'tiền quảng cáo' in h[3], h)
        m.kt('TC-19: gói gửi lên Drive có cả dòng vừa ghi', (r := gui_drive()) == [1, 2], r)
        ra = con.communicate(timeout=120)[0]
        m.kt('TC-02: bản khách thuê không lộ tên nội bộ, không mở đường nội bộ', con.returncode == 0, '\n' + ra[-2500:])
