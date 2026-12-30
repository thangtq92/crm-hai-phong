"""Kiểm thẻ Luồng GitHub: đúng tình trạng từng nhánh, đúng thứ tự việc, hỏng thì giữ số cũ và nói rõ, không hỏi quá lượt, chỉ Chủ hệ thống xem được.
Chạy: python -X utf8 -B trung_tam/kiem/pl_github_kiem.py. Không gọi ra ngoài: thay hàm tải bằng kho bịa."""
import datetime as dt
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

A = '/tt/api/phong-lap-trinh/github'


def gio(phut):
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=phut)).strftime('%Y-%m-%dT%H:%M:%SZ')


# tên: (phút từ lần đẩy, trạng thái, kết quả, hơn main, kém main)
NHANH = {'viec/qt-dang-kiem': (3, 'in_progress', None, 2, 0), 'viec/lc-kiem-dat': (30, 'completed', 'success', 1, 4), 'viec/th-kiem-hong': (40, 'completed', 'failure', 3, 0),
         'viec/th-da-gop': (90, 'completed', 'success', 0, 5), 'viec/th-gop-lau': (60 * 40, 'completed', 'success', 0, 5), 'viec/qt-qua-cu': (60 * 24 * 9, 'completed', 'success', 2, 9), 'viec/lc-chua-kiem': (0, None, None, 1, 0)}
SHA = {t: f'{i:040x}' for i, t in enumerate(['main', *NHANH, 'viec/xyz-ten-la', 'khac'], 1)}
hoi, hong, chinh = [], [], [10]


def tai(u):
    if hong:
        raise hong[0]
    hoi.append(u)
    if '/info/refs' in u:
        return (''.join(f'003f{s} refs/heads/{t}\n' for t, s in SHA.items()) + f"003f{'9' * 40} refs/kiem/{SHA['viec/lc-kiem-dat']}\n003f{'9' * 40} refs/kiem/{'8' * 40}\n").encode()
    if '/actions/runs' in u:
        ds = [{'id': i, 'event': 'push', 'head_branch': t, 'head_sha': SHA[t], 'status': tt, 'conclusion': kq, 'display_title': f'Sửa {t} <img src=x onerror=1>', 'created_at': gio(p), 'updated_at': gio(max(0, p - 4))} for i, (t, (p, tt, kq, _h, _k)) in enumerate(NHANH.items()) if tt]
        ds.append({'id': 99, 'event': 'push', 'head_branch': 'main', 'head_sha': SHA['main'], 'status': 'completed', 'conclusion': 'success', 'display_title': 'Bản mới', 'created_at': gio(chinh[0]), 'updated_at': gio(chinh[0])})
        ds.append({'id': 100, 'event': 'schedule', 'head_branch': 'main', 'head_sha': SHA['main'], 'status': 'completed', 'conclusion': 'failure', 'display_title': 'Đêm', 'created_at': gio(1), 'updated_at': gio(1)})
        return json.dumps({'workflow_runs': ds}).encode()
    t = u.split('main...')[1].split('?')[0]
    return json.dumps({'ahead_by': NHANH[t][3], 'behind_by': NHANH[t][4]}).encode()


with May(0) as m:
    os.environ['HP_DU_LIEU'] = m.tam
    sys.path.insert(0, GOC)
    from trung_tam import nen, pl_github as G, tai_ngoai
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    kt, G.TAI, q, sale = m.kt, tai, m.nguoi('quyetthang'), m.nguoi('a')
    kt('máy thử không tự gọi ra ngoài', G.khoi_tao() is None and not hoi)
    kt('người khác không xem được', [n.get(A + d)[0] for n in (sale, m.nguoi('gd')) for d in ('', '/nhip')] == [403] * 4)
    ma, r = q.get(A)
    kt('chưa đọc lần nào thì trống, không báo lỗi', ma == 200 and r['doc'] == '' and r['nhanh'] == [] and all(x['loai'] == 'len' for x in r['vua']) and [t['ma'] for t in r['tk']] == ['qt', 'lc', 'th'], r)
    kt('đọc được', G.mot_lan())
    a = q.get(A + '/nhip')[1]['dau']
    for _ in range(2):
        G.mot_lan()
    r = q.get(A)[1]
    n = {x['ma']: x for x in r['nhanh']}
    kt('đúng tình trạng từng nhánh', {k: v['tt'] for k, v in n.items()} == {'qt-dang-kiem': 'dang', 'lc-kiem-dat': 'dat', 'th-kiem-hong': 'hong', 'th-da-gop': 'gop'}, n)
    kt('nhánh cũ, nhánh gộp lâu, tên lạ không hiện', not {'qt-qua-cu', 'th-gop-lau', 'xyz-ten-la', 'khac'} & set(n))
    kt('đủ dấu kiểm và số lần sửa hơn kém', n['lc-kiem-dat']['du'] and not n['th-kiem-hong']['du'] and (n['lc-kiem-dat']['hon'], n['lc-kiem-dat']['kem']) == (1, 4), n)
    kt('đang kiểm đếm đúng', r['kiem'] == 1, r['kiem'])
    v = r['vua']
    kt('việc xếp mới trước, có đủ loại', [x['luc'] for x in v] == sorted((x['luc'] for x in v), reverse=True) and {'day', 'dat', 'hong', 'ghep'} <= {x['loai'] for x in v}, v)
    kt('lượt kiểm hằng đêm không tính là gộp', sum(x['loai'] == 'ghep' for x in v) == 1)
    kt('mỗi việc có hai đầu đường đi đúng', all(x['tu'] and x['den'] for x in v) and next((x['tu'], x['den']) for x in v if x['loai'] == 'day' and x['nhanh'] == 'th-kiem-hong') == ('tk:th', 'n:th-kiem-hong'))
    SHA['viec/lc-chua-kiem'] = 'a' * 40
    G.mot_lan()
    r = q.get(A)[1]
    kt('vừa đẩy, chưa có lượt kiểm thì hiện ngay và nói là chưa kiểm', next((x['tt'] for x in r['nhanh'] if x['ma'] == 'lc-chua-kiem'), '') == 'moi' and r['vua'][0]['nhanh'] == 'lc-chua-kiem', r['vua'][:2])
    kt('có việc mới thì dấu đổi', q.get(A + '/nhip')[1]['dau'] != a)
    truoc = len([u for u in hoi if 'api.github.com' in u])
    for _ in range(40):
        G.mot_lan()
    dem = len([u for u in hoi if 'api.github.com' in u])
    kt('yên thì chỉ đọc danh sách nhánh, không tốn lượt', dem - truoc <= 2, (truoc, dem))
    for i in range(60):
        SHA['viec/lc-chua-kiem'] = f'{i + 500:040x}'
        G._hoi_kiem[0] = -1e9
        G.mot_lan()
    dem = len([u for u in hoi if 'api.github.com' in u])
    kt('đẩy dồn dập vẫn không quá phần lượt mỗi giờ', dem <= G.TRAN_LUOT, dem)
    doc = q.get(A)[1]['doc']
    hong.append(tai_ngoai.MatNoi('Không nối được tới trang'))
    kt('GitHub hỏng thì báo hỏng', not G.mot_lan())
    r = q.get(A)[1]
    kt('hỏng thì giữ số cũ, giữ giờ đọc cũ, nói rõ', len(r['nhanh']) >= 4 and r['doc'] == doc and 'Chưa đọc được GitHub' in r['loi'], (r['loi'], r['doc'], doc))
    hong[:] = [ValueError('lạ')]
    kt('dữ liệu lạ không làm sập', not G.mot_lan() and q.get(A)[1]['loi'] == 'GitHub trả về dữ liệu lạ')
    hong.clear()
    G._luot.clear()
    kt('hết hỏng thì hết báo', G.mot_lan() and q.get(A)[1]['loi'] == '')
    that, G._nghi[0] = G.TAI, -1e9
    def het_luot(u):
        if 'api.github.com' in u:
            raise tai_ngoai.Hong('Trang không cho lấy ở địa chỉ này (mã 403)')
        return that(u)
    G.TAI, G._hoi_kiem[0], SHA['viec/lc-chua-kiem'] = het_luot, -1e9, 'b' * 40
    kt('GitHub hết lượt thì danh sách nhánh vẫn mới, không báo hỏng', G.mot_lan() and q.get(A)[1]['loi'] == '' and any(x['ma'] == 'lc-chua-kiem' for x in q.get(A)[1]['nhanh']) and G._nghi[0] > 0)
    G.TAI = that
    SHA['main'] = SHA['viec/th-kiem-hong']
    G.mot_lan()
    r = q.get(A)[1]
    kt('nhánh trùng bản chính là đã gộp', next(x['tt'] for x in r['nhanh'] if x['ma'] == 'th-kiem-hong') == 'gop' and r['chinh']['sha'] == SHA['main'][:8])
    for t in ('js/cau-truc-5d-san.js', 'js/pl-github.js', 'js/pl-github-canh.js'):
        kt(f'phần tải khi mở tới: {t}', q.get('/tt/' + t)[0] == 200)
    nen.nha()
