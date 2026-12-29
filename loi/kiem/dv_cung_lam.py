"""Nhiều người làm chung một hạng mục: một người chính, tối đa 10 người cùng làm. Người cùng làm có quyền như người chính, và cũng không được tự duyệt."""
import json
import os
import subprocess
import sys

from kiem.dich_vu import ng, sua_khai

LINK = 'https://vi.du/ban-1'


def kiem(t):
    ok, ql, a, b, A, B = t.ok, t.ql, t.s1, t.s2, t.id1, t.id2

    def ko(ten, kq, ma=(400, 403, 404, 409)):
        ok(ten, kq[0] in ma and kq[1].get('loi'), kq)

    buoc = lambda m, i, viec, **k: m.post('dv/hm/buoc', id=i, viec=viec, **k)  # noqa: E731
    mot = lambda m, i: m.get('dv/hm/mot', id=i)[1]  # noqa: E731
    luu = lambda **k: ql.post('dv/hm', **{**dict(ten='Bài làm chung', lam_id=A, han=ng(3), khach_duyet=False), **k})  # noqa: E731
    Q = ql.get('me')[1]
    Q = Q.get('id') or Q['user']['id']

    # Ghi, đọc
    h = luu()[1]['id']
    ok('chưa có ai cùng làm thì cung trống', mot(ql, h)['cung'] == [])
    ko('chưa cùng làm thì không thấy', b.get('dv/hm/mot', id=h), (404,))
    luu(id=h, cung=[A, B], ho_tro=[B])
    d = mot(ql, h)
    ok('thêm người cùng làm; người chính không lặp lại, người cùng làm thôi là hỗ trợ', d['cung'] == [B] and d['lam_id'] == A and d['ho_tro'] == [], d)
    ok('lịch sử ghi đổi người cùng làm', any(s['viec'] == 'Sửa' and 'người cùng làm' in s['nd'] for s in d['lich_su']), d['lich_su'])
    luu(id=h, ten='Đổi tên')
    ok('không gửi cung thì giữ nguyên', mot(ql, h)['cung'] == [B])
    ko('người lạ không ghi vào được', luu(cung=[987654]))
    ko('cung phải là danh sách', luu(cung='1,2'))
    ko('mã người phải là số', luu(cung=["1' OR 1=1"]))
    ko('quá 10 người thì chặn', luu(cung=list(range(1, 14))))
    ko('không có người chính thì không thêm người cùng làm', luu(lam_id='', cung=[B]))
    ko('người duyệt không cùng làm được', luu(duyet_id=Q, cung=[Q]))
    ko('người duyệt cấp 2 cũng vậy', luu(duyet2_id=Q, cung=[Q]))
    ko('đang cùng làm thì không thành người duyệt', ql.post('dv/hm/loat', ids=[h], dat={'duyet_id': B}))
    ko('nhân viên thường không tự thêm người cùng làm', a.post('dv/hm', id=h, ten='x', lam_id=A, han=ng(3), cung=[]), (403,))

    # Lọc, đếm
    co = lambda m, **q: h in [r['id'] for r in m.get('dv/hm', **q)[1]['ds']]  # noqa: E731
    ok('lọc người làm tính cả người cùng làm', co(ql, lam=B) and co(ql, lam=A) and co(b, lam='toi') and not co(ql, lam=Q))
    r = next(r for r in ql.get('dv/hm', lam=B)[1]['ds'] if r['id'] == h)
    ok('danh sách có cung, không lộ cột nội bộ', r['cung'] == [B] and 'cl' not in r, r)
    nhom = [g['id'] for g in ql.get('dv/hm', gom='nguoi', q='Đổi tên')[1]['gom']]
    ok('gom theo người: chỉ một nhóm, của người chính', nhom == [f'u{A}'], nhom)
    ok('bảng việc, lịch, dòng thời gian có cung', all(any(x['id'] == h and x['cung'] == [B] for x in ds) for ds in (ql.get('dv/bang')[1]['lam']['ds'], ql.get('dv/lich-viec', thang=ng(3)[:7])[1]['ds'], ql.get('dv/thoi-gian')[1]['ds'])))
    doi = {n['id']: n for n in ql.get('dv/doi-ngu')[1]['ds']}
    luu(id=h, ten='Đổi tên', gio=9)
    doi2 = {n['id']: n for n in ql.get('dv/doi-ngu')[1]['ds']}
    ok('đội ngũ đếm người cùng làm, giờ chia đều', doi[A]['lam'] == doi[B]['lam'] == 1 and doi2[A]['gio'] == doi2[B]['gio'] == 4.5, (doi2[A], doi2[B]))

    # Làm như người chính
    ok('người cùng làm có nút như người chính', set(mot(b, h)['nut']) == set(mot(a, h)['nut']) >= {'gui', 'vuong', 'muc'}, mot(b, h)['nut'])
    ok('thêm việc cần làm', b.post('dv/hm/muc', id=h, them=['Chụp ảnh'])[0] == 200)
    ok('báo vướng', b.post('dv/hm/vuong', id=h, nd='Chờ ảnh nhà máy')[0] == 200)
    ok('ghi khó khăn', b.post('dv/hm/nhan-xet', id=h, kho_khan='Thiếu ảnh', giai_phap='Xin khách')[0] == 200)
    tin = _tin(t)
    ok('chuông báo người cùng làm, không báo người chính', [x['ai'] for x in tin if x['loai'] == 'dv_cung'] == [[B]], tin)
    ok('gửi duyệt', buoc(b, h, 'gui', link=LINK)[0] == 200)
    ko('nhân viên không duyệt', buoc(b, h, 'duyet'), (403,))

    # Không tự duyệt, kể cả khi có quyền duyệt
    t.sql("UPDATE users SET role='truong_nhom' WHERE id=?", B)
    ko('có quyền duyệt mà cùng làm thì vẫn không duyệt', buoc(b, h, 'duyet'), (403,))
    ok('không có nút duyệt, không có số chờ duyệt, không có chuông', 'duyet' not in mot(b, h)['nut'] and not any(x['loai'] == 'dv_duyet' and B in x['ai'] and str(h) in x['ids'] for x in _tin(t)))
    ok('người khác duyệt', buoc(ql, h, 'duyet')[1].get('tt') == 3)
    k = luu(cung=[B], duyet2_id=Q)[1]['id']
    buoc(b, k, 'gui', link=LINK)
    ko('duyệt nhiều cấp, người cùng làm không duyệt cấp nào', buoc(b, k, 'duyet'), (403,))

    # Đổi người, lặp, nghỉ
    m = luu(ten='Chuyển', cung=[B])[1]['id']
    ql.post('dv/hm/loat', ids=[m], dat={'lam_id': B})
    d = mot(ql, m)
    ok('giao nhanh cho người đang cùng làm: thành người chính, không lặp', d['lam_id'] == B and d['cung'] == [], d)
    luu(id=m, ten='Chuyển', cung=[B])
    ql.post('dv/hm/lap', id=m, cach='tuan', so=1)
    ds = ql.get('dv/hm', q='Chuyển, kỳ')[1]['ds']
    ok('lặp kỳ sau giữ người cùng làm', len(ds) == 1 and ds[0]['cung'] == [B], ds)
    ok('bỏ người chính thì bỏ luôn danh sách', luu(id=m, ten='Chuyển', lam_id='', cung=[])[0] == 200 and mot(ql, m)['cung'] == [])
    luu(id=m, ten='Chuyển', cung=[B])
    _chay(t, f'db.execute("BEGIN IMMEDIATE"); dv.nghi(db, {A}); db.commit()')
    d = mot(ql, m)
    ok('người chính nghỉ, không ai nhận: người cùng làm lên thay', d['lam_id'] == B and d['cung'] == [], d)
    luu(id=m, ten='Chuyển', lam_id=Q, cung=[B])
    _chay(t, f'db.execute("BEGIN IMMEDIATE"); dv.nghi(db, {B}, {A}); db.commit()')
    ok('người cùng làm nghỉ: người nhận vào thay', mot(ql, m)['cung'] == [A], mot(ql, m))
    ko('chưa đăng nhập thì bị chặn', t.la.post('dv/hm', ten='x', cung=[A]), (401, 403))


def _chay(t, ma):
    env = {**os.environ, 'PYTHONUTF8': '1', 'CRM_DU_AN': t.du_an}
    r = subprocess.run([sys.executable, '-B', '-c', f'import json, sys\nfrom crm import core, dich_vu as dv, dv_noi_bo\ndb = core._noi(sys.argv[1])\n{ma}', t.db_path], env=env, cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), capture_output=True, text=True, encoding='utf-8')
    if r.returncode:
        raise RuntimeError(r.stderr[-600:])
    return r.stdout


def _tin(t):
    return json.loads(_chay(t, 'print(json.dumps(dv_noi_bo.tin(db)["tin"]))'))


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
