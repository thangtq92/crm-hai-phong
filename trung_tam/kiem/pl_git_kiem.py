"""Kiểm luồng việc đọc từ kho mã: đúng bước, đúng tài khoản, không đoán là đang làm, không hiện hai lần, GitHub hỏng thì giữ phần cũ, không quá lượt hỏi.
Chạy: python -X utf8 -B trung_tam/kiem/pl_git_kiem.py. Không gọi ra ngoài: thay hàm tải bằng kho bịa."""
import datetime as dt
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402


def gio(phut):
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=phut)).strftime('%Y-%m-%dT%H:%M:%SZ')


def so(tt, hoi, kq='', vd=''):
    return [{'id': 'x', 'tt': tt, 'hoi': hoi, 'ket_qua': kq, 'van_de': vd}]


# tên nhánh: (số commit hơn main, phút từ lần đẩy cuối, dòng sổ, lượt kiểm)
NHANH = {
    'viec/lc-moi-giao': (1, 5, so('dang', 'Làm trang giới thiệu', 'GIAO VIỆC: làm bốn trang'), None),
    'viec/th-dang-lam': (3, 10, so('dang', 'Thêm nút tải ở bảng đơn'), None),
    'viec/th-dang-kiem': (2, 10, so('cho_len', 'Sửa kho hàng'), ('in_progress', None)),
    'viec/qt-kiem-hong': (2, 30, so('cho_len', 'Sửa chuông'), ('completed', 'failure')),
    'viec/qt-cho-gop': (2, 30, so('cho_len', 'Sửa lịch'), ('completed', 'success')),
    'viec/qt-bo-do': (2, 600, None, None),
    'viec/lc-vuong': (2, 5, so('vuong', 'Nối Zalo', '', 'Chưa có khóa'), None),
    'viec/lc-da-gop': (0, 60, None, None),
    'viec/lc-qua-cu': (2, 60 * 24 * 9, None, None),
    'viec/khac-ten': (2, 5, None, None),
}
SHA, hoi, hong, so_hong = {t: f'{i:040x}' for i, t in enumerate(['main', *NHANH], 1)}, [], [], []


def tai(u):
    if hong:
        raise hong[0]
    hoi.append(u)
    if '/info/refs' in u:
        return ''.join(f'003f{s} refs/heads/{t}\n' for t, s in SHA.items()).encode()
    if '/actions/runs' in u:
        ds = [{'head_branch': t, 'head_sha': SHA[t], 'status': k[0], 'conclusion': k[1], 'updated_at': gio(p)} for t, (_, p, _s, k) in NHANH.items() if k]
        return json.dumps({'workflow_runs': ds}).encode()
    if '/compare/' in u:
        t = u.split('...')[1]
        n, p, s, _ = NHANH[t]
        cm = {'commit': {'committer': {'date': gio(p)}}}
        return json.dumps({'ahead_by': n, 'commits': [cm] * n, 'merge_base_commit': cm, 'files': [{'filename': f'trung_tam/nhat_ky_yeu_cau/2026-12-30-{t[5:]}.json'}] if s is not None or t in so_hong else []}).encode()
    if any(u.endswith(f'-{t[5:]}.json') for t in so_hong):
        raise tai_ngoai.Hong('404')
    return json.dumps(next(v[2] for t, v in NHANH.items() if u.endswith(f'-{t[5:]}.json'))).encode()


with May(0) as m:
    os.environ['HP_DU_LIEU'] = m.tam
    sys.path.insert(0, GOC)
    from trung_tam import pl_git as G, tai_ngoai
    kt, G.TAI = m.kt, tai
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    man = lambda: q.get('/tt/api/phong-lap-trinh')[1]  # noqa: E731
    luong = lambda: {r['ma']: r for r in q.get('/tt/api/phong-claude')[1]['luong']}  # noqa: E731
    vai = lambda ma: {x['ten'] for v in man()['vai'] if v['ma'] == ma for x in v['nay']['ds']}  # noqa: E731

    kt('máy thử không tự gọi ra ngoài', G.khoi_tao() is None and not hoi)
    so_api = []
    for _ in range(4):
        n = len(hoi)
        kt('đọc được một lần', G.mot_lan(), G.da_biet()['loi'])
        so_api.append(sum('api.github' in u for u in hoi[n:]))
    kt('mỗi lần không quá lượt GitHub cho phép (60 một giờ)', max(so_api) <= 1 + G.SO_NHANH and max(so_api) * 3600 / G.NHIP <= 60, so_api)
    kt('không có gì đổi thì chỉ hỏi lượt kiểm', so_api[-1] == 1, so_api)
    r = luong()
    kt('đúng bước từng việc', {k: v['buoc'] for k, v in r.items()} == {'lc-moi-giao': 'cho', 'th-dang-lam': 'viet', 'th-dang-kiem': 'kiem', 'qt-kiem-hong': 'loi', 'qt-cho-gop': 'cho', 'qt-bo-do': 'cho', 'lc-vuong': 'cho', 'lc-da-gop': 'ghep'}, r)
    kt('nói rõ vì sao chờ', ['chưa thấy phần làm' in r['lc-moi-giao']['ghi'], 'chờ gộp' in r['qt-cho-gop']['ghi'], 'Chưa có phần mới từ' in r['qt-bo-do']['ghi'], r['lc-vuong']['ghi']] == [True] * 3 + ['Chưa có khóa'], r)
    kt('tên việc lấy từ Sổ yêu cầu, chưa ghi sổ thì lấy tên nhánh', (r['th-dang-lam']['ten'], r['qt-bo-do']['ten']) == ('Thêm nút tải ở bảng đơn', 'bo do'), r)
    x = man()
    kt('Phòng phát triển hệ thống có tin mới, việc về đúng agent, việc chờ không ghi ai thì là chưa giao chứ không dồn cho Leader dự án', not x['cu'] and 'Thêm nút tải ở bảng đơn' in vai('lap-trinh-man') and 'Sửa kho hàng' in vai('kiem-thu') and 'Làm trang giới thiệu' in {r['ten'] for r in x['chua_giao']['ds']} and not vai('truong'), (x['vai'], x['chua_giao']))
    kt('chỗ kẹt nêu việc kiểm hỏng', any('Sửa chuông' in n['chu'] for n in x['nghen']), x['nghen'])

    # Phiên tự báo thì để phiên đó nói; phiên đã im thì kho mã nói thay
    nay = dt.datetime.now().isoformat(timespec='seconds')
    c.execute("INSERT INTO pc_phien VALUES('p1','Tự báo','chay',1,0,1,?,?)", (nay, nay))
    c.execute("INSERT INTO pc_luong VALUES('p1','th-dang-lam','Tự báo','soat',?,?,'')", (nay, nay))
    G.mot_lan()
    kt('phiên đang tự báo: việc hiện một lần, theo lời phiên', [v[0] for v in c.execute("SELECT phien FROM pc_luong WHERE ma='th-dang-lam'")] == ['p1'])
    c.execute("UPDATE pc_phien SET nhan='2026-12-29T00:00:00' WHERE ma='p1'")
    G.mot_lan()
    kt('phiên đã im: việc hiện một lần, theo kho mã', [v[0] for v in c.execute("SELECT phien FROM pc_luong WHERE ma='th-dang-lam'")] == ['git-th'])

    # Đẩy thêm, xóa nhánh
    SHA['viec/lc-moi-giao'] = 'f' * 40
    NHANH['viec/lc-moi-giao'] = (2, 1, so('dang', 'Làm trang giới thiệu'), None)
    for t in ('viec/qt-kiem-hong', 'viec/qt-cho-gop', 'viec/qt-bo-do'):
        del SHA[t], NHANH[t]
    G.mot_lan()
    r = luong()
    kt('bên kia bắt đầu làm thì đổi sang đang làm', r['lc-moi-giao']['buoc'] == 'viet', r)
    kt('nhánh đã xóa thì việc biến mất, kể cả khi tài khoản đó hết việc', not any(k.startswith('qt-') for k in r), r)

    # Mã việc mà nhánh báo đã sửa xong
    dong = lambda tt, *ma, **k: {'id': 'x', 'tt': tt, 'hoi': 'Sửa lỗi', 'duyet': list(ma)} | k  # noqa: E731
    NHANH['viec/th-bao-xong'], SHA['viec/th-bao-xong'] = (2, 2, [dong('dang', 'YC-31'), dong('cho_ban', 'YC-32'), dong('cho_len', 'YC-33', 5, 'YC-x', 'YC-0'), dong('xong', 'YC-34'), dong('cho_len', duyet='YC-35')], None), 'e' * 40
    G.mot_lan()
    kt('chỉ dòng Chờ lên bản, Xong mới là đã sửa xong; mã sai kiểu thì bỏ', G.bao_xong() == {33, 34}, G.bao_xong())
    luu = G.da_biet()['nhanh']
    del luu['viec/th-bao-xong']['xong']  # như dữ liệu ghi từ bản trước
    G._luu(luu, '')
    kt('nhánh đọc từ bản trước chưa có phần này thì chưa tính, nhịp sau đọc lại', G.bao_xong() == set() and G.mot_lan() and G.bao_xong() == {33, 34})
    kt('đọc đủ thì nói là đã đọc', not G.chua_doc(), G.da_biet())
    SHA['viec/th-bao-xong'], so_hong[:] = 'c' * 40, ['viec/th-bao-xong']
    G.mot_lan()
    kt('Sổ của nhánh chưa tải được: nói là chưa đọc được, không coi là chưa báo xong', G.bao_xong() == set() and G.chua_doc())
    so_hong.clear()
    G.mot_lan()
    kt('tải lại được thì có ngay ở nhịp sau, dù nhánh không đổi', G.bao_xong() == {33, 34} and not G.chua_doc())
    SHA['claude/phien-a'] = '1' * 40
    G.mot_lan()
    dau = G.da_biet()['phien']['claude/phien-a']
    SHA['claude/phien-a'] = '2' * 40
    G.mot_lan()
    sau = G.da_biet()['phien']['claude/phien-a']
    G.mot_lan()
    kt('nhánh của phiên Claude: mới gặp thì chưa biết lúc nào, đổi phần mã thì có giờ, không đổi thì giữ giờ cũ', dau['luc'] == '' and sau['luc'] >= dt.datetime.now().strftime('%Y-%m-%d') and G.da_biet()['phien']['claude/phien-a'] == sau, (dau, sau))
    kt('đã từng đọc kho mã thì nhánh mới của phiên Claude là vừa có', G.phien_moi({'claude/a': '1', 'claude/b': '2'}, {'claude/a': {'sha': '1', 'luc': ''}}, {})['claude/b']['luc'] >= dt.datetime.now().strftime('%Y-%m-%d') and G.phien_moi({'claude/b': '2'}, {}, {})['claude/b']['luc'] == '')
    kt('nhánh của phiên Claude không tự thành một việc ở Phòng Claude', 'claude/phien-a' not in G.da_biet()['nhanh'])
    hong[:] = [tai_ngoai.MatNoi('mất nối')]
    G.mot_lan()
    kt('GitHub hỏng thì giữ phần đã biết và nói chưa đọc được', G.bao_xong() == {33, 34} and G.chua_doc())
    hong.clear()
    G.mot_lan()
    NHANH['viec/th-bao-xong'] = (0, 2, None, None)
    SHA['viec/th-bao-xong'] = 'd' * 40
    G.mot_lan()
    kt('nhánh đã gộp thì không tính', G.bao_xong() == set())
    del NHANH['viec/th-bao-xong'], SHA['viec/th-bao-xong']

    # Sổ của một nhánh hỏng thì chỉ nhánh đó thiếu tên, các nhánh khác vẫn có tin
    for i, xau in enumerate((None, 5, {'a': 1}, [5, {'hoi': '\ud800', 'tt': 'dang'}])):
        NHANH['viec/th-so-hong'], SHA['viec/th-so-hong'] = (1, 3, xau, None), f'{900 + i:040x}'
        so_hong[:] = ['viec/th-so-hong'] if xau is None else []
        kt(f'sổ hỏng kiểu {i + 1}: lượt đọc vẫn xong, nhánh khác không mất', G.mot_lan() and not G.da_biet()['loi'] and 'th-dang-lam' in luong(), G.da_biet()['loi'])
    del NHANH['viec/th-so-hong'], SHA['viec/th-so-hong']
    G.mot_lan()

    # GitHub hỏng
    truoc, bao = set(luong()), man()['bao_luc']
    for e in (tai_ngoai.MatNoi('Không nối được tới trang'), ValueError('x'), KeyError('x')):
        hong[:] = [e]
        kt(f'{type(e).__name__}: giữ phần đã biết, không ghi là tin mới', G.mot_lan() is False and set(luong()) == truoc and man()['bao_luc'] == bao and G.da_biet()['loi'], G.da_biet())
    hong.clear()
    kt('có mạng lại thì tự hết báo lỗi', G.mot_lan() and not G.da_biet()['loi'])
