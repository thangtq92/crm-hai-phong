"""Dự án Dịch vụ: hai người cùng nhập số một tuần không mất số của nhau, trả lời và ghi chú trong hạng mục có chuông, câu báo thiếu quyền gọi đúng tên trên bảng phân quyền."""
import json
import os
import time

from kiem.dich_vu import ng, sua_khai
from kiem.dv_han_goc import _chay


def kiem(t):
    _nhap_so(t)
    _trao_doi(t)
    _ten_quyen(t)
    _dau_ban(t)


def _nhap_so(t):
    ok, ql, a = t.ok, t.ql, t.s1
    i, j = (ql.post('dv/kpi', ten=f'Chỉ số {n}', don_vi='lượt', cach='cong', muc='100', nhap_id=t.id1)[1]['id'] for n in 'AB')
    so = lambda: {k['id']: k['so'].get('1') for k in ql.get('dv/kpi')[1]['ds'] if k['id'] in (i, j)}  # noqa: E731
    gui = lambda m, so, cu: m.post('dv/kpi/so', tuan=1, so={str(k): v for k, v in so.items()}, cu={str(k): v for k, v in cu.items()})  # noqa: E731
    ok('D-11 A nhập ô 1, B nhập ô 2 cùng tuần: còn cả hai', gui(a, {i: '10'}, {i: None})[0] == 200 and gui(ql, {j: '20'}, {j: None})[0] == 200 and so() == {i: 10, j: 20}, so())
    r = gui(ql, {j: '21', i: ''}, {j: 20, i: None})
    ok('D-11 màn cũ xóa số người khác vừa nhập: 409, nêu tên chỉ số, không lưu nửa chừng', r[0] == 409 and 'Chỉ số A' in r[1]['loi'] and so() == {i: 10, j: 20}, (r, so()))
    r = gui(ql, {i: '12'}, {i: 9})
    ok('D-11 sửa đè số đã đổi: 409', r[0] == 409 and so()[i] == 10, (r, so()))
    ok('D-11 thấy đúng số đang có thì sửa được, xóa được', gui(ql, {i: '12'}, {i: 10})[0] == 200 and so()[i] == 12 and gui(ql, {i: ''}, {i: 12})[0] == 200 and so()[i] is None, so())
    ok('D-11 bấm lưu lại cùng số (mạng chập chờn) thì không báo lỗi', gui(ql, {j: '20'}, {j: None})[0] == 200 and so()[j] == 20)
    ok('D-11 cu sai kiểu thì chặn', ql.post('dv/kpi/so', tuan=1, so={str(j): '5'}, cu=[1])[0] == 400 and so()[j] == 20, so())
    boi = lambda: t.sql('SELECT boi FROM dv_kpi_so WHERE kpi_id=?', i)[0][0]  # noqa: E731
    gui(a, {i: '7'}, {i: None})
    gui(ql, {i: '7'}, {i: 7})
    ok('D-11 số không đổi thì giữ tên người đã nhập', boi() == t.id1, boi())


def _trao_doi(t):
    ok, ql, a, b, A, B = t.ok, t.ql, t.s1, t.s2, t.id1, t.id2
    Q = ql.get('me')[1]['user']['id']
    h = ql.post('dv/hm', ten='Việc trao đổi', lam_id=A, cung=[B], han=ng(3), khach_duyet=False)[1]['id']

    def tin(moc):
        return _chay(t, f'from crm import noi_bo\nprint(json.dumps(noi_bo.tin(db, {{}}, dict(moc={json.dumps(moc)!r}))))')  # đúng đường Trung tâm hỏi

    def moi(moc):
        """({người: [số dòng, đường mở]}, mốc sau)."""
        d = tin(moc)
        kq = {}
        for s in d['su_kien']:
            for u in s['ai']:
                kq.setdefault(u, []).append([s['n'], s['duong']])
        return kq, d
    duong = f'#ke-hoach?hm={h}'
    ql.post('dv/hm/loi', id=h, nd='Trước khi có mốc')
    kq, d = moi({})
    ok('D-10 lần hỏi đầu chỉ lấy mốc, không dội chuyện cũ', not kq and isinstance(d['moc'].get('td'), int), d['moc'])
    m = d['moc']
    ql.post('dv/hm/loi', id=h, nd='Nhớ dùng bản mới')
    kq, d = moi(m)
    ok('D-10 ghi chú mới: báo người làm chính và người cùng làm, mở đúng hạng mục', kq == {A: [[1, duong]], B: [[1, duong]]}, kq)
    s = (d['su_kien'] or [{}])[0]
    ok('D-10 loại tin Trung tâm đã biết, người nhận có trong danh sách nhận, không kèm lời nhắn', s.get('loai') == 'dv_cung' and {A, B} <= set(d['nhan']['dv_cung']) and 'bản mới' not in json.dumps(d['su_kien'], ensure_ascii=False), d['su_kien'])
    ok('D-10 hỏi lại thì không báo lần nữa', not moi(d['moc'])[0])
    m = d['moc']
    a.post('dv/hm/loi', id=h, nd='Đã nhận')
    kq, d = moi(m)
    ok('D-10 người làm tự ghi: không báo chính mình, người cùng làm vẫn biết', kq == {B: [[1, duong]]}, kq)
    m, g = d['moc'], t.sql("SELECT id FROM dv_buoc WHERE hm_id=? AND nd='Nhớ dùng bản mới'", h)[0][0]
    a.post('dv/hm/loi', id=h, nd='Bản nào ạ', tra_id=g)
    b.post('dv/hm/loi', id=h, nd='Em cũng hỏi', tra_id=g)
    kq, d = moi(m)
    ok('D-10 trả lời: chỉ người viết dòng gốc có chuông, hai câu gộp một tin', kq == {Q: [[2, duong]]}, kq)
    m = d['moc']
    ql.post('dv/hm/loi', id=h, nd='Tự bổ sung', tra_id=g)
    kq, d = moi(m)
    ok('D-10 tự trả lời dòng của mình thì không báo ai', not kq, kq)

    # Hai việc tên giống nhau ở đầu: mỗi việc một chuông
    dai = 'Viết bài giới thiệu thiết bị nâng hạ cho nhà máy tại khu công nghiệp số '
    hai = [ql.post('dv/hm', ten=dai + n, lam_id=A, han=ng(3), khach_duyet=False)[1]['id'] for n in '12']
    for i in hai:
        ql.post('dv/hm/loi', id=i, nd='Xem lại')
    s = tin(m)['su_kien']
    gop = [str(x.get('gop') or x['nhieu'])[:60] for x in s]
    ok('L2 hai hạng mục tên giống nhau ở đầu: khóa gộp khác nhau, có mã hạng mục', len(set(gop)) == 2 and all(any(str(i) in g for g in gop) for i in hai), gop)
    d = tin(d['moc'])

    # Người đã khóa, người không còn xem được hạng mục
    m, c = d['moc'], t.sql("SELECT id FROM dv_buoc WHERE hm_id=? AND nd='Đã nhận'", h)[0][0]
    ql.post('dv/hm', id=h, ten='Việc trao đổi', lam_id=B, cung=[], han=ng(3), khach_duyet=False)
    ql.post('dv/hm/loi', id=h, nd='Trả lời người cũ', tra_id=c)
    kq, d = moi(m)
    ok('D-10 người viết dòng gốc không còn xem được hạng mục: không báo', a.get('dv/hm/mot', id=h)[0] == 404 and not kq, kq)
    m = d['moc']
    ql.post('dv/hm/loi', id=h, nd='Ghi chú cho người làm')
    t.sql('UPDATE users SET active=0 WHERE id=?', B)
    try:
        ok('D-10 người đã khóa: không báo', not moi(m)[0], moi(m)[0])
    finally:
        t.sql('UPDATE users SET active=1 WHERE id=?', B)
    ok('D-10 mở lại thì cùng mốc đó báo đúng', moi(m)[0] == {B: [[1, duong]]}, moi(m)[0])
    ok('D-10 kho vừa khôi phục bản cũ, mốc lạ: chỉ lấy mốc mới', not moi({'td': 10**9})[0] and not moi({'td': 'x'})[0] and not moi({'td': True})[0])
    ql.post('dv/hm/bo', id=h)
    ok('D-10 hạng mục đã bỏ: không báo', not moi(m)[0])


def _dau_ban(t):
    ok, ql, i2 = t.ok, t.ql, t.id2
    o = dict(loai='so', ten='Số khách', nguon='Hợp đồng số 1', tt='dung')
    i = ql.post('dv/tri', **o, nd='1')[1]['id']
    hien = lambda: next(r for r in ql.get('dv/tri', loai='so')[1]['ds'] if r['id'] == i)  # noqa: E731
    luu = lambda nd, u: ql.post('dv/tri', id=i, **o, nd=nd, updated=u)[0]  # noqa: E731
    time.sleep(1.02 - time.time() % 1)  # đứng ở đầu một giây để hai lần lưu rơi vào cùng giây đó
    mot = luu('2', hien()['updated'])
    thay = hien()['updated']
    hai, ba = luu('3', thay), luu('4', thay)
    ok('L3 hai lần lưu trong cùng một giây: bản cũ vẫn bị nhận ra', (mot, hai, ba) == (200, 200, 409) and hien()['nd'] == '3', (mot, hai, ba, hien()))
    u = hien()['updated']
    t.sql('UPDATE dv_tri SET boi=? WHERE id=?', i2, i)
    ok('L5 lưu lại đúng nội dung đang có từ bản cũ: thành công, không đổi người sửa', luu('3', thay) == 200 and hien()['updated'] == u and hien()['boi'] == i2, hien())
    q = {k: 'Đủ dài để lưu' for k in ('xay_ra', 'anh_huong', 'de_lot', 'doi_gi')}
    j = ql.post('dv/tri/bh', **q)[1]['id']
    bh = lambda nd, u: ql.post('dv/tri/bh', id=j, **q | {'xay_ra': nd}, updated=u)[0]  # noqa: E731
    gio = lambda: t.sql('SELECT updated FROM dv_bh WHERE id=?', j)[0][0]  # noqa: E731
    time.sleep(1.02 - time.time() % 1)
    bh('Bản thứ hai', gio())
    thay = gio()
    ok('L3 bài học cũng vậy', (bh('Bản thứ ba', thay), bh('Bản thứ tư', thay)) == (200, 409), gio())
    kt = dict(ten='Tài liệu máy', nhom='Nhóm', link='https://example.com/a')
    k = ql.post('dv/tl-kt', **kt)[1]['id']
    tl = lambda nd, u: ql.post('dv/tl-kt', id=k, **kt, ghi_chu=nd, updated=u)[0]  # noqa: E731
    gio = lambda: t.sql('SELECT updated FROM dv_tl_kt WHERE id=?', k)[0][0]  # noqa: E731
    time.sleep(1.02 - time.time() % 1)
    tl('hai', gio())
    thay = gio()
    ok('L3 tài liệu kỹ thuật cũng vậy', (tl('ba', thay), tl('bốn', thay)) == (200, 409), gio())
    d = ql.get('dv/bct/thang')[1]
    thu = lambda to, cc, dau: ql.post('dv/bct/thu', to=to, cc=cc, dau=dau)[0]  # noqa: E731
    ok('L5 danh sách nhận: gửi lại đúng bản đang có thì thành công, khác thì vẫn chặn', [thu('Lan: a@example.com', 'b@example.com', d['thu_dau']), thu('Lan: a@example.com', 'b@example.com', d['thu_dau']), thu('c@example.com', '', d['thu_dau'])] == [200, 200, 409] and len(t.sql('SELECT 1 FROM dv_bc_thu')) == 2)


def _ten_quyen(t):
    d = _chay(t, """from types import SimpleNamespace as N
from crm import quyen
try:
    quyen.can_tien(N(user={'id': 0, 'role': 'nv', 'quyen': []}))
except core.Loi as e:
    print(json.dumps([str(e), quyen.TEN['cd_tien']]))""")
    t.ok('D-12 câu báo thiếu quyền gọi đúng tên trên bảng phân quyền của dự án', d[1] == 'Đặt trần tiền AI' and f'"{d[1]}"' in d[0], d)
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'crm', 'quyen.py'), encoding='utf-8') as f:
        ma = f.read()
    t.ok('D-12 dự án bán lẻ vẫn gọi tên của mình', "'cd_tien', 'Bật kết nối, đặt trần tiền'" in ma and '{TEN[CHU_GIU]}' in ma)


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
