"""Chế độ xem mẫu (kho_mau.py): kho mẫu tách hẳn kho thật, quyền vẫn theo kho thật, đường nội bộ và cổng đối tác không nhận dấu xem mẫu."""
import inspect
import json
import os
import re

from crm import core
from kiem.dich_vu import ng, sua_khai

M = {'X-Mau': '1'}
DOC = ('meta', 'dv/tong', 'dv/hm', 'dv/chon', 'dv/bai', 'dv/bc-nguoi', 'dv/cd', 'dv/diem-mu', 'dv/hd', 'dv/hd/chon', 'dv/ke-ky', 'dv/danh-muc', 'dv/kpi', 'dv/ky', 'dv/nl', 'dv/phoi/cho', 'dv/phoi/nguoi', 'dv/doi-ngu', 'dv/tuan', 'dv/rr', 'dv/hop', 'dv/sk', 'dv/sx', 'dv/yc', 'dv/tri', 'dv/tri?loai=cam', 'dv/tri/bh')
THAT = 'Hạng mục thật để dò lẫn'


def kiem(t):
    ok, ql, a = t.ok, t.ql, t.s1
    mget = lambda m, p: m.goi('GET', '/api/' + p, dau=M)  # noqa: E731
    mpost = lambda m, p, **b: m.goi('POST', '/api/' + p, b, dau=M)  # noqa: E731
    chu = lambda kq: json.dumps(kq, ensure_ascii=False, default=str)  # noqa: E731

    # Bản chụp kho thật: số dòng và dấu sửa lớn nhất của mọi bảng. Bỏ phiên đăng nhập (tự gia hạn)
    bang = [r[0] for r in t.sql("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'") if r[0] not in ('sessions',)]
    cot_v = {b for b in bang if any(r[1] == 'v' for r in t.sql(f'PRAGMA table_info("{b}")'))}
    chup = lambda: {b: tuple(t.sql(f'SELECT COUNT(*),{"MAX(v)" if b in cot_v else 0} FROM "{b}"')[0]) for b in bang}  # noqa: E731

    that = ql.post('dv/hm', ten=THAT, lam_id=t.id1, han=ng(3), khach_duyet=False)[1]['id']
    ql.post('dv/tri', loai='cam', ten='Câu cấm thật để dò lẫn')
    goc, tep = chup(), sorted(os.listdir(t.tmp.name))
    ok('chụp được kho thật', len(goc) > 20 and goc['dv_hm'][0] > 0 and len(cot_v) > 0, (len(goc), len(cot_v)))

    # Chưa đăng nhập
    for m, p in (('GET', 'dv/hm'), ('GET', 'meta'), ('POST', 'dv/hm'), ('POST', 'dv/mau')):
        ok(f'chưa đăng nhập, {m} {p} bị chặn', t.la.goi(m, '/api/' + p, {}, dau=M)[0] == 401)

    # Tạo
    ok('chưa bấm thì chưa có kho', ql.get('dv/mau') == (200, {'co': False}), ql.get('dv/mau'))
    ok('tạo kho mẫu', ql.post('dv/mau') == (200, {'moi': True}))
    ok('bấm lần nữa thì dùng tiếp', ql.post('dv/mau') == (200, {'moi': False}) and ql.get('dv/mau')[1]['co'])
    ok('mỗi người một kho', a.get('dv/mau')[1] == {'co': False} and a.post('dv/mau')[0] == 200)

    # Đọc: có mẫu, không lẫn thật; không kèm dấu thì vẫn là thật
    ds = mget(ql, 'dv/hm')
    ok('kho mẫu có hạng mục, tên nào cũng ghi (mẫu)', ds[0] == 200 and ds[1]['tong'] >= 50 and '(mẫu)' in chu(ds[1]), ds[1].get('tong'))
    ten = [h['ten'] for h in ds[1]['ds']]
    ok('mọi hạng mục đọc được đều là mẫu', ten and all('(mẫu)' in x for x in ten), [x for x in ten if '(mẫu)' not in x][:3])
    kq = {p: mget(ql, p) for p in DOC}
    ok('đọc được mọi danh sách Dịch vụ', all(v[0] == 200 for v in kq.values()), {p: v for p, v in kq.items() if v[0] != 200})
    lech = [p for p, v in kq.items() if 'để dò lẫn' in chu(v[1])]
    ok('dữ liệu thật không lọt sang mẫu', not lech and 'để dò lẫn' in chu(ql.goi('GET', '/api/dv/tri?loai=cam')[1]), lech)
    ok('không có dấu thì vẫn đọc kho thật', THAT in chu(ql.get('dv/hm')[1]) and '(mẫu)' not in chu(ql.get('dv/hm')[1]))
    ok('mở hạng mục thật bằng mã khi đang xem mẫu không ra bản thật', THAT not in chu(mget(ql, f'dv/hm/mot?id={that}')[1]))
    nguoi = {u['id'] for u in mget(ql, 'meta')[1]['users']}
    ok('danh sách người có cả người thật và người mẫu', {t.id1, t.id2} <= nguoi and len(nguoi) > 6, nguoi)

    # Ghi
    r = mpost(ql, 'dv/hm', ten='Thử ghi trong mẫu', lam_id=t.id1, han=ng(3), khach_duyet=False)
    ok('thêm hạng mục trong mẫu được', r[0] == 200 and 'Thử ghi trong mẫu' in chu(mget(ql, f'dv/hm/mot?id={r[1].get("id")}')[1]), r)
    ok('người khác không thấy bản thử của mình', 'Thử ghi trong mẫu' not in chu(mget(a, 'dv/hm?q=Thử ghi'.replace(' ', '%20').replace('ử', '%E1%BB%AD'))[1]))
    sai = mpost(ql, 'dv/hm', ten='', lam_id=t.id1)
    ok('lỗi dữ liệu vào vẫn báo như thường', sai[0] == 400 and sai[1].get('loi'), sai)

    # Quyền giữ theo kho thật
    for p in ('dv/hd', 'meta', 'dv/hm', 'dv/tong', 'dv/nl', 'dv/doi-ngu', 'nhan_vien', 'nhat_ky'):
        ok(f'{p}: xem mẫu không mở thêm quyền', (mget(a, p)[0] == 403) == (a.get(p)[0] == 403), (a.get(p)[0], mget(a, p)[0]))
    ok('nhân viên không lập được hợp đồng trong mẫu', mpost(a, 'dv/hd', ten='x')[0] == a.post('dv/hd', ten='x')[0] == 403)

    # Lệnh ghi ngoài phần Dịch vụ
    for p in ('nhan_vien/luu', 'vai_tro/luu', 'vai_tro/xoa', 'mau/tao', 'mau/xoa', 'tuy_chon', 'cai_dat', 'xuat/bang', 'media/bai'):
        r = mpost(ql, p, name='Người lạ', username='la1', password='x' * 12, role='nv')
        ok(f'{p} bị chặn khi xem mẫu', r[0] in (403, 404) and r[1].get('loi') and (r[0] == 404 or 'dữ liệu mẫu' in r[1]['loi']), r)
    r = ql.goi('POST', '/api/anh', raw=b'\x89PNG', dau={**M, 'Content-Type': 'application/octet-stream'})
    ok('gửi ảnh bị chặn khi xem mẫu', r[0] == 403 and 'dữ liệu mẫu' in r[1]['loi'], r)

    ok('làm lại từ đầu thì mất bản thử', ql.post('dv/mau', lam_lai=True) == (200, {'moi': True}) and 'Thử ghi trong mẫu' not in chu(mget(ql, 'dv/hm')[1]))
    sau = chup()
    ok('kho thật không đổi một dòng nào', sau == goc, {b: (goc[b], sau[b]) for b in bang if goc[b] != sau[b]})
    ok('không sinh tệp nào trong thư mục dữ liệu', not [f for f in set(os.listdir(t.tmp.name)) - set(tep) if not f.endswith(('-wal', '-shm', '-journal'))], os.listdir(t.tmp.name))

    # Đường nội bộ, cổng đối tác
    ok('đường nội bộ không nhận dấu xem mẫu', ql.goi('GET', '/noi-bo/dv/cong?viec=tong&dt=1', dau=M)[0] in (403, 404))
    sv = open(os.path.join(core.ROOT, 'server.py'), encoding='utf-8').read()
    khuc = sv[sv.index('    def noi_bo(self'):]
    khuc = khuc[:re.search(r'\n    def |\n\S', khuc[10:]).start() + 10]
    dung = [f for f in os.listdir(os.path.join(core.ROOT, 'crm')) if f.endswith('.py') and f != 'kho_mau.py' and 'kho_mau' in open(os.path.join(core.ROOT, 'crm', f), encoding='utf-8').read() and re.search(r'import .*kho_mau|kho_mau import', open(os.path.join(core.ROOT, 'crm', f), encoding='utf-8').read())]
    ok('chỉ máy chủ và nút xem mẫu dùng kho mẫu, phần nội bộ thì không', 'mau' not in khuc.lower() and dung == ['api_dv_mau.py'], dung)

    # Không chép bí mật; hết lượt tạo thì báo rõ; mở lại máy chủ thì tự dựng
    from crm import kho_mau
    ma = inspect.getsource(kho_mau._chep)
    ok('chép người không kèm mật khẩu, tên đăng nhập, phiên', not re.search(r'\bpw\b|username|sessions|tuy_chon|SELECT \*', ma))
    lan = [ql.post('dv/mau', lam_lai=True)[0] for _ in range(kho_mau.LAN)]
    ok('tạo mẫu có giới hạn số lần', lan[0] == 200 and lan[-1] == 429, lan)


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
