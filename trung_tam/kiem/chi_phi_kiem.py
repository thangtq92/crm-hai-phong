"""Kiểm thẻ Chi phí AI và GitHub (chi_phi.py, chi_phi_dem.py): chỉ người giao việc xem và nhập, nhập sửa xem lại đúng, chia khớp số tính tay, thiếu số thì không chia, đếm lượt kiểm không trùng không sót.
Chạy: python3 -X utf8 -B trung_tam/kiem/chi_phi_kiem.py. Không gọi ra ngoài: sổ việc và lượt kiểm đều bịa, ghi ở kho tạm."""
import datetime as dt
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May, Nguoi  # noqa: E402

A = '/tt/api/phong-lap-trinh/chi-phi'


def viec(ma, luc, xong='', kieu='yeu_cau', tt='xong', buoc=None):
    return {'id': ma, 'luc': luc, 'phien': 'phiên thử', 'kieu': kieu, 'nguon': 'claude', 'nguon_ten': 'thử', 'nhom': 'kiem', 'tt': tt, 'hoi': 'a', 'ket_qua': 'b', 'van_de': 'c', 'giai_phap': 'd', 'xong_luc': xong, 'tk': 'lc', 'phat_sinh': 'không', 'bai_hoc': 'không',
            'tham_chieu': [{'ten': 'x'}], 'tien_trinh': buoc or [{'ten': 'Làm', 'luc': xong}]}


def o_tien(cac):
    """Chạy đúng hàm cphTien của màn: số đồng, None khi trống, 'LỖI' khi báo sai."""
    with open(os.path.join(GOC, 'trung_tam', 'web', 'js', 'pl-chi-phi.js'), encoding='utf-8') as f:
        ham = re.search(r'^const cphTien = .*?^};', f.read(), re.S | re.M)[0]
    r = subprocess.run(['node', '-'], input=ham + f"\nconsole.log(JSON.stringify({json.dumps(cac)}.map(x => {{ try {{ return cphTien(x, 'Tiền AI'); }} catch {{ return 'LỖI'; }} }})));", capture_output=True, text=True, encoding='utf-8', timeout=60)
    return json.loads(r.stdout or 'null')



def con_tro():
    """Mở hộp nhập hóa đơn bằng đúng mã của màn, khung (core.js) rút gọn: nạp xong thì con trỏ đang ở đâu."""
    with open(os.path.join(GOC, 'trung_tam', 'web', 'js', 'pl-chi-phi.js'), encoding='utf-8') as f:
        ma = f.read()
    r = subprocess.run(['node', '-'], input=ma + r"""
const html = () => '', ve = () => { }, icon = html, plThe = html, phanTrang = html, o = html, fmt = { so: String, tien: String, ngay: String, gio: String };
let cham = false, hong = false, bam, hop; const camUng = () => cham, document = { activeElement: null }, $ = (s, f) => f[s] || null, on = (_e, _v, s, h) => { if (s === '[data-cph-nhap]') bam = h; };
const api = { get: async (_u, q) => { if (!q.thang) return { dau: { thang: '2026-12' }, ds: [], nguon: {} }; await 0; if (hong) throw new Error('mất mạng'); return { thang: { thang: q.thang, ai: 5, github: null, ghi_chu: '', phien: 1 } }; } };
const App = { modal: x => { hop = x; } };
(async () => {
  await veChiPhi({}, {}); const kq = [];
  for (const [dung, c, h] of [['[data-dong]', false, false], ['[name=ghi_chu]', false, false], ['[data-dong]', true, false], ['[data-dong]', false, true]]) {
    cham = c; hong = h; bam({ dataset: { cphNhap: '2026-12' } });
    const f = {}; for (const k of ['[name=ai]', '[name=github]', '[name=ghi_chu]', '[data-cph-nap]', '[data-dong]']) f[k] = { ten: k, disabled: false, matches: s => s.split(', ').includes(k), focus() { if (!this.disabled) document.activeElement = this; } };
    document.activeElement = f[dung]; hop.mo(f); await new Promise(r => setTimeout(r, 5)); kq.push(document.activeElement.ten);
  }
  console.log(JSON.stringify(kq));
})().catch(e => { console.error(e); process.exit(1); });
""", capture_output=True, text=True, encoding='utf-8', timeout=60)
    return json.loads(r.stdout) if not r.returncode else r.stderr[-400:]


with May(0) as m:
    os.environ['HP_DU_LIEU'] = m.tam
    sys.path.insert(0, GOC)
    from trung_tam import chi_phi as C, chi_phi_dem as K, nen, pl_github as G, so_loi, so_yeu_cau as S
    kt, c = m.kt, sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    DUNG = {'thang': '2026-12', 'ai': 2_600_000, 'github': 500_000, 'ghi_chu': 'hóa đơn thử', 'phien': 0}

    # ---- Quyền ----
    chu = m.nguoi('chu')
    kt('Chủ hệ thống không phải người giao việc, Giám đốc, nhân sự, nhân viên: không xem, không nhập được', [f for t in ('chu', 'gd', 'hr', 'tn', 'a') for f in (m.nguoi(t).get(A)[0], m.nguoi(t).post(A, DUNG)[0])] == [403] * 10)
    kt('chưa đăng nhập thì không xem được', Nguoi(m.cong).get(A)[0] == 401)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    thang = lambda r, t: next((x for x in r['ds'] if x['thang'] == t), None)  # noqa: E731
    ma, r = q.get(A)
    kt('chưa nhập gì: mọi số tiền là chưa có số, không có số 0 giả', ma == 200 and r['ds'] and all(x[k] is None for x in r['ds'] for k in ('ai', 'github', 'tong', 'moi_viec', 'ai_viec', 'gh_viec', 'moi_luot')), r)
    kt('chưa đọc GitHub lần nào thì lượt kiểm là chưa có số', all(x['luot'] is None for x in r['ds']) and not r['nguon']['kiem_co'])

    # ---- Nhập, sửa, xem lại ----
    kt('nhập được', q.post(A, DUNG) == (200, {'phien': 1}))
    kt('bấm gửi hai lần: vẫn một dòng, không báo lỗi', q.post(A, DUNG) == (200, {'phien': 1}) and c.execute('SELECT COUNT(*) FROM cp_thang').fetchone()[0] == 1)
    x = thang(q.get(A)[1], '2026-12')
    kt('xem lại đúng số đã nhập', (x['ai'], x['github'], x['tong'], x['ghi_chu'], x['phien']) == (2_600_000, 500_000, 3_100_000, 'hóa đơn thử', 1), x)
    kt('sửa với số cũ đang xem thì bị chặn, số đã lưu còn nguyên', q.post(A, DUNG | {'ai': 1})[0] == 409 and thang(q.get(A)[1], '2026-12')['ai'] == 2_600_000)
    kt('sửa đúng phiên thì được, xóa trống một ô về chưa có số', q.post(A, DUNG | {'ai': None, 'phien': 1}) == (200, {'phien': 2}) and (lambda x: x['ai'] is None and x['tong'] is None and x['moi_viec'] is None and x['github'] == 500_000)(thang(q.get(A)[1], '2026-12')))
    kt('0 đồng là số thật, khác với để trống', q.post(A, DUNG | {'ai': 0, 'phien': 2})[0] == 200 and thang(q.get(A)[1], '2026-12')['tong'] == 500_000)
    q.post(A, DUNG | {'phien': 3})
    SAI = [{'ai': -1}, {'ai': 1.5}, {'ai': '5'}, {'ai': True}, {'github': 10**11}, {'github': [1]}, {'thang': '2026-13'}, {'thang': '2099-01'}, {'thang': '2020-01'}, {'thang': None}, {'thang': "2026-12' --"}, {'phien': '4'}, {'phien': -1}, {'ghi_chu': 'a' * 301}, {'ghi_chu': {}}]
    kt('số âm, số lẻ, chữ, quá lớn, tháng lạ, tháng chưa tới: từ chối, không đổi gì', [q.post(A, DUNG | {'phien': 4} | s)[0] for s in SAI] == [400] * len(SAI) and thang(q.get(A)[1], '2026-12')['phien'] == 4)
    kt('tháng mới mà để trống cả hai ô thì nhắc', q.post(A, {'thang': '2026-11', 'ai': None, 'github': None, 'ghi_chu': '', 'phien': 0})[0] == 400)
    kt('không gửi kèm bản đang xem thì không cho ghi đè, số cũ còn nguyên', [q.post(A, {k: v for k, v in (DUNG | {'ai': 7} | s).items() if k != 'bo'})[0] for s in ({'phien': None}, {'phien': 0})] == [409, 409] and q.post(A, {k: v for k, v in DUNG.items() if k != 'phien'})[0] == 409 and thang(q.get(A)[1], '2026-12')['ai'] == 2_600_000)
    kt('nạp được số đang có của đúng một tháng dù tháng đó ở trang khác; tháng chưa nhập thì trống, phiên 0', q.get(A + '?thang=2026-12&trang=9')[1] == {'thang': {k: v for k, v in DUNG.items()} | {'phien': 4}} and q.get(A + '?thang=2026-10')[1]['thang']['phien'] == 0 and [q.get(A + '?thang=' + t)[0] for t in ('2026-13', '2099-01')] == [400] * 2)
    kt('người khác không nạp được số của một tháng', [m.nguoi(t).get(A + '?thang=2026-12')[0] for t in ('gd', 'hr', 'a')] == [403] * 3)
    nk = ' '.join(f'{a} {b}' for a, b in c.execute("SELECT viec,chi_tiet FROM nhat_ky WHERE viec LIKE '%chi phí%'"))
    kt('nhật ký có ghi ai sửa tháng nào nhưng không lộ số tiền', 'Tháng 12/2026' in nk and '2600000' not in nk and '2.600.000' not in nk, nk)
    kt('chia trang đúng, xin quá 60 tháng thì từ chối', len(q.get(A + '?moi=1')[1]['ds']) == 1 and q.get(A + '?moi=1&trang=2')[1]['ds'][0]['thang'] < r['nay'] and [q.get(A + s)[0] for s in ('?moi=61', '?trang=0', '?moi=x')] == [400] * 3)

    q.post(A, {'thang': '2025-03', 'ai': 1, 'github': 1, 'ghi_chu': '', 'phien': 0})
    r1, r2 = q.get(A + '?moi=3')[1], q.get(A + '?moi=3&trang=6')[1]
    kt('ba ô đầu màn giữ tháng mới nhất có đủ hóa đơn, lật trang không đổi', r1['dau'] == r2['dau'] and r1['dau']['thang'] == '2026-12' and r2['ds'][0]['thang'] < '2026-01', (r1['dau'], r2['dau']))
    c.execute("DELETE FROM cp_thang WHERE thang='2025-03'")

    with open(os.path.join(GOC, 'trung_tam', 'web', 'js', 'pl-chi-phi.js'), encoding='utf-8') as f:
        js = f.read()
    kt('ô tiền ở màn này không qua bộ lọc chung tự bỏ chữ, không cắt bớt chữ dán vào', 'o-tien' not in js and not re.search(r'name="\$\{k\}"[^>]*maxlength', js))
    if shutil.which('node'):
        SAI_TIEN = ['-5000', '5.000.000,50', '1,5 triệu', 'abc', '5.00', '5,000,000', '1e6', '5 000', '5.000.00', '9' * 12]
        kt('gõ sai tiền thì báo, không tự đổi thành số khác', o_tien(SAI_TIEN) == ['LỖI'] * len(SAI_TIEN), o_tien(SAI_TIEN))
        kt('gõ đúng thì ra đúng số, trống là chưa có hóa đơn', o_tien(['5000000', '5.000.000', ' 500 ', '0', '', '  ']) == [5_000_000, 5_000_000, 500, 0, None, None])
        kt('nạp xong số của tháng thì con trỏ vào ô Tiền AI; đang đứng ô khác, máy cảm ứng, nạp hỏng thì để yên', (o := con_tro()) == ['[name=ai]', '[name=ghi_chu]', '[data-dong]', '[data-dong]'], o)
    else:
        print('  CHƯA KIỂM ô tiền: máy này không có node')

    # ---- Chia khớp số tính tay, trên sổ bịa ----
    S.NOI = os.path.join(m.tam, 'so')
    os.makedirs(S.NOI)
    SO = [viec(f'th-{i}', '2026-11-05T08:00', f'2026-11-{10 + i}T09:00') for i in range(3)] + [viec(f'th-m{i}', '2026-11-20T08:00', f'2026-12-{10 + i}T09:00') for i in range(7)]
    SO += [viec('th-hoi', '2026-12-01T08:00', '2026-12-01T09:00', 'hoi'), viec('th-hoc', '2026-12-01T08:00', '2026-12-01T09:00', 'tu_hoc'),
           viec('th-cho', '2026-12-02T08:00', tt='cho_len', buoc=[{'ten': 'Làm', 'luc': '2026-12-03T08:00'}, {'ten': 'Lên Golive', 'luc': ''}]), viec('th-dang', '2026-12-02T08:00', tt='dang', buoc=[{'ten': 'Làm', 'luc': ''}])]
    with open(os.path.join(S.NOI, '2026-11-05-thu.json'), 'w', encoding='utf-8') as f:
        json.dump(SO, f)
    S.doc.cache_clear()
    assert len(S.doc()) == len(SO), [S.loi_dong(d) for d in SO if S.loi_dong(d)]
    K.nhan([(f'd{i}', f'2026-12-{i + 1:02d}T08:00:00', 'dat' if i % 4 else 'hong') for i in range(12)], '2026-11-30T23:00:00', '2026-12-12T08:00:00', False)
    nhin = lambda nay='2027-01-15': {x['thang']: x for x in C.bang(nay)[0]}  # noqa: E731
    t = nhin()
    kt('đếm việc theo tháng xong, bỏ câu hỏi, điều tự học, việc chưa lên', (t['2026-11']['viec'], t['2026-12']['viec'], t['2027-01']['viec']) == (3, 7, 0), t)
    kt('mỗi việc = 3.100.000 / 7 = 442.857; AI 371.429; GitHub 71.429', (t['2026-12']['moi_viec'], t['2026-12']['ai_viec'], t['2026-12']['gh_viec']) == (442_857, 371_429, 71_429), t['2026-12'])
    kt('mỗi lượt kiểm = 500.000 / 12 = 41.667, 9 đạt 3 hỏng', (t['2026-12']['moi_luot'], t['2026-12']['kiem']) == (41_667, {'dat': 9, 'hong': 3}), t['2026-12'])
    C.luu(1, '2027-01', 900_000, 100_000, '', 0)
    C.luu(1, '2026-11', 900_000, 300_000, '', 0)
    C.luu(1, '2026-10', 900_000, 300_000, '', 0)
    t = nhin()
    kt('tháng có hóa đơn mà chưa có việc xong, chưa có lượt kiểm: không chia', (t['2027-01']['tong'], t['2027-01']['viec'], t['2027-01']['moi_viec'], t['2027-01']['moi_luot']) == (1_000_000, 0, None, None), t['2027-01'])
    kt('tháng chưa đếm đủ lượt kiểm từ đầu tháng thì là chưa có số, nói rõ vì sao', (t['2026-11']['luot'], t['2026-11']['moi_luot']) == (None, None) and 'chưa đủ từ đầu tháng' in t['2026-11']['vi_luot'], t['2026-11'])
    kt('tháng Sổ chỉ ghi một phần: nói đếm từ ngày nào, không chia', (t['2026-11']['viec'], t['2026-11']['viec_tu'], t['2026-11']['moi_viec'], t['2026-11']['ai_viec'], t['2026-11']['gh_viec']) == (3, '2026-11-05', None, None, None) and '05/11/2026' in t['2026-11']['vi_viec'], t['2026-11'])
    kt('tháng trước khi có Sổ: số việc là chưa có số, không phải 0, lý do là chưa có Sổ', (t['2026-10']['viec'], t['2026-10']['moi_viec']) == (None, None) and 'chỉ ghi từ 05/11/2026' in t['2026-10']['vi_viec'], t['2026-10'])
    kt('tháng chia được thì không kèm lý do, tháng không chia được thì luôn có lý do', all(bool(x['vi_viec']) == (x['moi_viec'] is None) and bool(x['vi_luot']) == (x['moi_luot'] is None) for x in t.values()), t)
    K.nhan([], '2026-12-12T08:00:00', '2026-12-12T08:00:00', False, doc='2026-12-20T09:00:00')
    x = nhin()['2026-12']
    kt('lần đọc GitHub cuối chưa qua hết tháng: mỗi lượt kiểm là chưa có số, vẫn nói đếm được mấy lượt tới lúc nào', (x['luot'], x['moi_luot'], x['luot_toi']) == (12, None, '2026-12-20T09:00:00') and '09:00 20/12/2026' in x['vi_luot'], x)
    K.nhan([], '2026-12-12T08:00:00', '2026-12-12T08:00:00', False, doc='2027-01-01T00:00:00')
    kt('đọc qua hết tháng thì chia được, dù cuối tháng không có lượt nào', nhin()['2026-12']['moi_luot'] == 41_667)
    so_loi.BAN = 'abc1234'
    kt('bản đã lên thì việc chờ lên bản được tính là xong, theo bước cuối có giờ', nhin()['2026-12']['viec'] == 8)
    so_loi.BAN = ''
    S.NOI = os.path.join(m.tam, 'khong-co')
    S.doc.cache_clear()
    kt('mất Sổ yêu cầu: số việc là chưa có số, không phải 0', all(x['viec'] is None and x['moi_viec'] is None for x in nhin().values()))

    # ---- Đếm lượt kiểm: không trùng, không sót khi đứt quãng ----
    c.execute('DELETE FROM cp_kiem')
    c.execute("DELETE FROM rieng WHERE khoa='chi_phi_dem'")
    K.nhan([('1', '2026-12-10T00:00:00', 'dat')], '2026-12-10T00:00:00', '2026-12-11T00:00:00', False)
    K.nhan([('1', '2026-12-10T00:00:00', 'hong'), ('2', '2026-12-12T00:00:00', 'dat')], '2026-12-10T00:00:00', '2026-12-12T00:00:00', False)
    kt('đọc lại cùng lượt không đếm hai lần, kết quả đổi thì theo kết quả mới', K.theo_thang() == {'2026-12': {'dat': 1, 'hong': 1}})
    K.nhan([('9', '2026-12-20T00:00:00', 'dat')], '2026-12-20T00:00:00', '2026-12-21T00:00:00', False)
    kt('đứt quãng thì biết là chưa đủ, cần đọc lùi từ chỗ đứt', K.can_lui('2026-12-01T00:00:00') == '2026-12-20T00:00:00' and K.moc()['cu'] == ['2026-12-10T00:00:00', '2026-12-12T00:00:00'])
    K.nhan([('5', '2026-12-15T00:00:00', 'dat')], '2026-12-11T12:00:00', '2026-12-20T00:00:00', False, lui=True)
    kt('đọc lùi chạm đoạn cũ thì nối liền', {k: v for k, v in K.moc().items() if k != 'doc'} == {'tu': '2026-12-10T00:00:00', 'cuoi': '2026-12-21T00:00:00', 'cu': None}, K.moc())
    K.nhan([], K.DAU, K.DAU, True, lui=True)
    kt('đọc tới lượt đầu tiên của kho thì mọi tháng đều đủ', K.can_lui('2026-01-01T00:00:00') == '' and K.theo_thang() == {'2026-12': {'dat': 3, 'hong': 1}})

    # ---- Nối với phần đọc GitHub: kho bịa 250 lượt ----
    c.execute('DELETE FROM cp_kiem')
    c.execute("DELETE FROM rieng WHERE khoa IN('chi_phi_dem','pl_github')")
    nay, hoi, hong = dt.datetime.now(dt.timezone.utc).replace(microsecond=0), [], []
    LUOT = [{'id': i, 'event': 'schedule' if i % 50 == 7 else 'push', 'head_branch': 'main' if i % 10 == 3 else 'viec/lc-thu', 'head_sha': 'a' * 40, 'status': 'completed', 'conclusion': 'cancelled' if i % 25 == 4 else 'failure' if i % 5 == 0 else 'success', 'display_title': 'x',
             'created_at': (nay - dt.timedelta(minutes=20 * i)).strftime('%Y-%m-%dT%H:%M:%SZ'), 'updated_at': (nay - dt.timedelta(minutes=20 * i)).strftime('%Y-%m-%dT%H:%M:%SZ')} for i in range(250)]
    DEM = [x for x in LUOT if x['event'] == 'push' and x['head_branch'] != 'main' and x['conclusion'] != 'cancelled']

    def tai(u):
        hoi.append(u)
        if '/info/refs' in u:
            return f"003f{'b' * 40} refs/heads/main\n".encode()
        if 'created=' in u:
            if hong:
                raise ValueError('hỏng')
            moc = u.split('created=%3C%3D')[1]
            return json.dumps({'workflow_runs': [x for x in LUOT if x['created_at'] <= moc][:100]}).encode()
        return json.dumps({'workflow_runs': LUOT[:30]}).encode()
    G.TAI = tai
    S.NOI = os.path.join(m.tam, 'so')
    S.doc.cache_clear()
    hong.append(1)
    G._hoi_kiem[0] = -1e9
    kt('đọc lùi hỏng thì màn Luồng GitHub vẫn đúng, không báo hỏng', G.mot_lan() and G.da_biet()['loi'] == '')
    hong.clear()
    for _ in range(4):
        G._hoi_kiem[0] = -1e9
        G.mot_lan()
    tong = {k: sum(x['conclusion'] == v for x in DEM) for k, v in (('dat', 'success'), ('hong', 'failure'))}
    co = K.theo_thang()
    kt('đọc lùi hết 250 lượt: đếm đúng lượt của nhánh việc, bỏ bản chính, lượt đêm, lượt hủy', {k: sum(x[k] for x in co.values()) for k in tong} == tong and K.moc()['tu'] == K.DAU, (co, tong, K.moc()))
    n = sum('created=' in u for u in hoi)
    G._hoi_kiem[0] = -1e9
    G.mot_lan()
    kt('đủ rồi thì thôi không đọc lùi nữa', sum('created=' in u for u in hoi) == n, n)
    nen.nha()
