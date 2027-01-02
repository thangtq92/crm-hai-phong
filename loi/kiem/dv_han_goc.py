"""Dự án Dịch vụ: đúng hạn tính theo hạn gốc ở mọi nơi, hoãn hết ngày thì tự làm tiếp, chuông dẫn tới đúng danh sách, hai người cùng sửa không đè nhau, báo cáo chờ duyệt có chuông, lịch sử duyệt chỉ dựng bảng một lần."""
import json
import os
import subprocess
import sys

from kiem.dich_vu import ng, sua_khai

LOI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _chay(t, ma):
    """Tiến trình riêng, kho tạm của bài kiểm: luật Dịch vụ chỉ nạp khi khai đúng loại dự án."""
    env = {**os.environ, 'PYTHONUTF8': '1', 'CRM_DU_AN': t.du_an, 'CRM_DB': t.db_path}
    r = subprocess.run([sys.executable, '-B', '-c', f'import json, sys\nfrom crm import core, dich_vu as dv, dv_noi_bo, dv_vai\ndb = core.mo_db(sys.argv[1])\n{ma}', t.db_path], env=env, cwd=LOI, capture_output=True, text=True, encoding='utf-8')
    if r.returncode:
        raise RuntimeError(r.stderr[-900:])
    return json.loads(r.stdout)


def _tin(t, khoa):
    """{người: tin} của một dòng chuông."""
    return {u: x for x in _chay(t, 'print(json.dumps(dv_noi_bo.tin(db)["tin"]))') if x['khoa'] == khoa for u in x['ai']}


def _thuoc(duong):
    return dict(p.split('=') for p in duong.split('?')[1].split('&'))


def _dung_han(t, moi):
    ok, ql, A, B = t.ok, t.ql, t.id1, t.id2
    nguoi = lambda u=A, **k: next(n for n in ql.get('dv/doi-ngu', **k)[1]['ds'] if n['id'] == u)  # noqa: E731
    ky = lambda a, b: _chay(t, f'print(json.dumps(dv_noi_bo.trong_ky(db, ({ng(a)!r}, {ng(b)!r}))))')  # noqa: E731
    san = ql.get('dv/phoi/cho')[1]['cham']['minh']  # việc mẫu có sẵn trong kho thử
    k = dict(ten='Lùi một lần', lam_id=A, khach_duyet=False)
    i = moi('dv/hm', **k, han=ng(-10))
    ok('lùi hạn một lần', ql.post('dv/hm', id=i, **k, han=ng(0), ly_do_han='Chờ số liệu')[0] == 200)
    t.s1.post('dv/hm/buoc', id=i, viec='gui', link='https://example.com/x')
    ql.post('dv/hm/buoc', id=i, viec='duyet')
    h, n, s = ql.get('dv/hm/mot', id=i)[1], nguoi(), ky(-12, 0)
    ok('chi tiết: xong, trễ 10 ngày, lùi 1 lần', (h['tt'], h['tre_ngay'], h['lui']) == (3, 10, 1), (h['tt'], h['tre_ngay'], h['lui']))
    ok('D-01 Đội ngũ: việc lùi hạn rồi mới nộp là không đúng hạn', (n['dung'], n['co_han']) == (0, 1), n)
    ok('D-01 Đội ngũ: có số lần lùi hạn', n.get('lui') == 1, n)
    ok('D-01 Mục tiêu: cùng số với Đội ngũ, kèm số lần lùi', (s['dung_han'], s['den_han'], s.get('lui')) == (0, 1, 1), s)
    ok('D-01 kỳ có hạn gốc thì đếm, kỳ chỉ có hạn đã lùi thì không', [ky(-12, -5)['den_han'], ky(-1, 0)['den_han']] == [1, 0], (ky(-12, -5), ky(-1, 0)))
    n = nguoi(tg=f'{ng(-12)}..{ng(-5)}')
    ok('D-01 Đội ngũ lọc theo kỳ: việc thuộc kỳ của hạn gốc', (n['dung'], n['co_han']) == (0, 1), n)

    # Việc cũ không lưu hạn gốc: dùng hạn hiện tại, không bị coi là trễ oan
    t.sql("UPDATE dv_hm SET han_goc='',lui=0 WHERE id=?", i)
    n, s = nguoi(), ky(-12, 0)
    ok('việc cũ không có hạn gốc: tính theo hạn hiện tại', (n['dung'], n['co_han'], s['dung_han'], s['den_han']) == (1, 1, 1, 1), (n, s))
    # Việc nhập từ bảng cũ không có giờ gửi duyệt: lấy ngày xong, không mặc nhiên là đúng hạn
    t.sql("UPDATE dv_hm SET han=?,gui_luc='',duyet_luc='',xong_luc=? WHERE id=?", ng(-5), ng(-1) + 'T17:00:00', i)
    n, s = nguoi(), ky(-12, 0)
    ok('D-01 không có giờ gửi duyệt: Đội ngũ và Mục tiêu cùng lấy ngày xong', (n['dung'], s['dung_han']) == (0, 0), (n, s))
    # Bỏ trống hạn không xóa được hạn gốc: trang chi tiết, Phối hợp, Đội ngũ cùng nói là trễ
    t.sql("UPDATE dv_hm SET han='',han_goc=?,lui=1 WHERE id=?", ng(-5), i)
    n, s, c = nguoi(), ky(-12, 0), ql.get('dv/phoi/cho')[1]['cham']
    ok('D-01 bỏ trống hạn: mọi màn vẫn theo hạn gốc', (ql.get('dv/hm/mot', id=i)[1]['tre_ngay'], c['minh'] - san, n['co_han'], n['dung'], s['den_han'], s['dung_han']) == (4, 4, 1, 0, 1, 0), (san, c, n, s))
    ok('người khác không bị tính lây', nguoi(B)['co_han'] == 0)
    ql.post('dv/hm/bo', id=i)


def _hoan(t, moi):
    ok, ql, A = t.ok, t.ql, t.id1
    hoan = lambda i: t.sql('SELECT hoan FROM dv_hm WHERE id=?', i)[0][0]  # noqa: E731
    i, j, c, o = (moi('dv/hm', ten=f'Việc hoãn {n}', lam_id=A, khach_duyet=False) for n in range(4))
    for v in (i, j):
        ok('hoãn được', ql.post('dv/hm/hoan', id=v, nd='Chờ khách gửi ảnh', han=ng(5))[0] == 200)
    t.sql('UPDATE dv_hm SET han=? WHERE id=?', ng(0), i)  # hôm nay là ngày làm lại
    t.sql("UPDATE dv_hm SET hoan='Bảng cũ ghi hoãn hoặc dừng',han=? WHERE id=?", ng(-5), c)  # hoãn ở bảng cũ không có ngày làm lại
    t.sql("UPDATE dv_hm SET hoan='Chưa hẹn ngày',han='' WHERE id=?", o)
    _chay(t, 'core.moi_nhip(); print(1)')
    ok('D-02 tới ngày làm lại thì tự hết hoãn', hoan(i) == '', hoan(i))
    ok('D-02 lịch sử có dòng tự làm tiếp', 'làm tiếp' in ql.get('dv/hm/mot', id=i)[1]['lich_su'][0]['viec'].lower())
    ok('chưa tới ngày, hoãn từ bảng cũ, hoãn không hẹn ngày thì vẫn hoãn', all(hoan(v) for v in (j, c, o)), [hoan(v) for v in (j, c, o)])
    ok('D-02 ô lọc Đang hoãn chỉ còn việc hoãn thật', {h['id'] for h in ql.get('dv/hm', tt='hoan')[1]['ds']} == {j, c, o})
    k = len(ql.get('dv/hm/mot', id=i)[1]['lich_su'])
    _chay(t, 'core.moi_nhip(); print(1)')
    ok('chạy lại không ghi thêm dòng', len(ql.get('dv/hm/mot', id=i)[1]['lich_su']) == k)
    # Đội AI: nhịp mở lại việc đã hết hoãn. Không gọi AI, hàm mở lượt được thay bằng hàm ghi lại
    for v in (i, j):
        t.sql("UPDATE dv_hm SET hoan='Chờ khách gửi ảnh',ai='mkt-bien-tap',lam_id=NULL,lam_ngoai='AI' WHERE id=?", v)
        t.sql("INSERT INTO dv_ai(hm_id,ai,tt,created) VALUES(?,'mkt-bien-tap','hang',?)", v, ng(-1))
    mo = _chay(t, """from crm import dv_ai as A, dv_ai_nhip as N
ra = []
N.R.don_treo = lambda db: None
A.chan = lambda db: ''
def _mo(db, v, *a):
    ra.append(v['hm_id'])
    db.execute("UPDATE dv_ai SET tt='dang',sau='9999' WHERE id=?", (v['id'],))
    return True
A._mo = _mo
N.nhip(db)
db.rollback()
print(json.dumps(ra))""")
    ok('D-02 nhịp của đội AI nhận lại việc hết hoãn, không đụng việc còn hoãn', mo == [i], mo)
    t.sql('DELETE FROM dv_ai')
    for v in (i, j, c, o):
        ql.post('dv/hm/bo', id=v)


def _rui_ro(t, moi):
    ok, ql, a, A = t.ok, t.ql, t.s1, t.id1
    moi('dv/rr', loai='rr', ten='Tới hạn hôm nay', kha=3, anh=3, xl_id=A, han=ng(0))
    for dot in ('hôm nay', 'hôm nay và quá hạn'):
        x = _tin(t, 'dv_rr')[A]
        d = a.get('dv/rr', **_thuoc(x['duong']))[1]
        ok(f'D-03 chuông rủi ro {dot}: màn mở ra đúng các dòng đã đếm', {str(r['id']) for r in d['ds']} == set(x['ids']), (x, d['tong']))
        moi('dv/rr', loai='vd', ten='Đã quá hạn', kha=3, anh=3, xl_id=A, han=ng(-2))
    moi('dv/rr', loai='rr', ten='Còn xa', kha=3, anh=3, xl_id=A, han=ng(5))
    s = ql.get('dv/rr')[1]['so']
    ok('D-03 ô Quá hạn không gồm hôm nay, ô Tới hạn thì có', (s['tre'], s.get('den')) == (2, 3) and ql.get('dv/rr', tt='tre')[1]['tong'] == 2, s)


def _de_nhau(t, moi):
    ok, ql, a, b, A, B = t.ok, t.ql, t.s1, t.s2, t.id1, t.id2
    o = dict(loai='so', ten='Số khách', nguon='Hợp đồng số 1', tt='dung')
    i = moi('dv/tri', **o, nd='100')
    t.sql('UPDATE dv_tri SET updated=? WHERE id=?', ng(-1) + 'T08:00:00', i)
    mo = ql.get('dv/tri', loai='so')[1]['ds'][0]['updated']
    gia = lambda: t.sql('SELECT nd FROM dv_tri WHERE id=?', i)[0][0]  # noqa: E731
    ok('người một sửa', ql.post('dv/tri', id=i, **o, nd='200', updated=mo)[0] == 200 and gia() == '200')
    r = ql.post('dv/tri', id=i, **o, nd='100', updated=mo)
    ok('D-04 người hai lưu từ bản cũ: bị chặn, giá trị mới còn nguyên', r[0] == 409 and 'người khác sửa' in r[1].get('loi', '') and gia() == '200', (r, gia()))
    ok('mở lại thì lưu được', ql.post('dv/tri', id=i, **o, nd='300', updated=ql.get('dv/tri', loai='so')[1]['ds'][0]['updated'])[0] == 200 and gia() == '300')
    ok('nhân viên không sửa được kho', a.post('dv/tri', id=i, **o, nd='1')[0] == 403 and gia() == '300')

    thu = lambda: ql.get('dv/bct/thang')[1]  # noqa: E731
    luu = lambda to, **k: ql.post('dv/bct/thu', to=to, cc='', **k)  # noqa: E731
    dau = thu().get('thu_dau')
    ok('D-08 danh sách nhận có dấu bản, kể cả khi trống', bool(dau), dau)
    ok('người một thêm địa chỉ', luu('moi@example.com', dau=dau)[0] == 200)
    r = luu('cu@example.com', dau=dau)
    ok('D-08 người hai lưu từ danh sách cũ: bị chặn, địa chỉ người một còn', r[0] == 409 and [e['email'] for e in thu()['thu']['to']] == ['moi@example.com'], (r, thu()['thu']))
    ok('tải lại thì lưu được, dấu đổi theo', luu('moi@example.com\ncu@example.com', dau=thu().get('thu_dau'))[0] == 200 and thu().get('thu_dau') != dau)
    ok('dấu sai kiểu cũng bị chặn, không lỗi hệ thống', luu('x@example.com', dau=['x'])[0] == 409)
    t.sql("UPDATE users SET role='ke_toan' WHERE id=?", B)
    ok('người chỉ xem không nhận địa chỉ, không nhận dấu', b.get('dv/bct/thang')[0] == 200 and not {'thu', 'thu_dau'} & set(b.get('dv/bct/thang')[1]))
    t.sql("UPDATE users SET role='nv' WHERE id=?", B)


def _bao_cao(t):
    ok, ql, a, A, B = t.ok, t.ql, t.s1, t.id1, t.id2
    Q = ql.get('me')[1]['user']['id']
    t.sql("UPDATE users SET role='pho_ql' WHERE id=?", A)
    i = ql.post('dv/bct/soan')[1]['id']
    bc = lambda: ql.get('dv/bct')[1]['bc']  # noqa: E731
    buoc = lambda m, viec, **k: m.post('dv/bct/buoc', id=i, so=bc()['so'], viec=viec, da_xem=True, **k)  # noqa: E731
    ok('đang soạn thì chưa báo ai', not _tin(t, 'dv_bct_cho') and not _tin(t, 'dv_bct_tra'))
    ok('gửi duyệt', buoc(ql, 'gui')[0] == 200)
    x = _tin(t, 'dv_bct_cho')
    ok('D-05 gửi duyệt: báo đúng người duyệt được, không báo người vừa soạn, không báo nhân viên', set(x) == {A}, x)
    ok('D-05 chuông mở đúng báo cáo, loại tin Trung tâm đã biết', bool(x) and _thuoc(x[A]['duong']) == {'ban': 'tuan', 'ky': ql.get('dv/bct')[1]['tu']} and x[A]['loai'] == 'dv_duyet', x)
    nhan = _chay(t, 'print(json.dumps(dv_noi_bo.tin(db)["nhan"]))')['dv_duyet']
    ok('D-05 người nhận tin nằm trong danh sách nhận của loại tin', {A, Q} <= set(nhan) and B not in nhan, nhan)
    ok('trả sửa', buoc(a, 'tra', nd='Thiếu số tuần này')[0] == 200)
    y = _tin(t, 'dv_bct_tra')
    ok('D-05 trả sửa: báo người soạn, hết báo người duyệt, không kèm lời trả', set(y) == {Q} and not _tin(t, 'dv_bct_cho') and 'Thiếu số' not in json.dumps(y, ensure_ascii=False), y)
    ok('gửi lại', buoc(ql, 'gui')[0] == 200)
    z = _tin(t, 'dv_bct_cho')
    ok('D-05 gửi lại thì mã tin khác để chuông reo lại', set(z) == {A} and z[A]['ids'] != x[A]['ids'] and not _tin(t, 'dv_bct_tra'), z)
    t.sql("UPDATE dv_bct SET tuan='HD-1' WHERE id=?", i)
    hop = {u for u in (A, Q) if u in _chay(t, 'from crm import bao_tin\nprint(json.dumps(bao_tin.Nguoi(db).co("hop-dong", "hm_duyet")))')}
    ok('D-05 báo cáo cả hợp đồng chỉ báo người xem được Hợp đồng', set(_tin(t, 'dv_bct_cho')) == hop - {Q}, hop)
    t.sql('UPDATE dv_bct SET tuan=? WHERE id=?', ql.get('dv/bct')[1]['tu'], i)
    ok('duyệt xong thì hết chuông', buoc(a, 'duyet')[0] == 200 and not _tin(t, 'dv_bct_cho') and not _tin(t, 'dv_bct_tra'))
    t.sql("UPDATE users SET role='nv' WHERE id=?", A)


def _danh_muc(t, moi):
    ok, ql = t.ok, t.ql
    dm, yc = moi('dv/danh-muc', ten='Danh mục thử'), moi('dv/yc', ten='Khách nhờ sửa ảnh')
    t.sql("UPDATE dv_yc SET nhom='Danh mục thử' WHERE id=?", yc)
    nhom = lambda: t.sql('SELECT nhom FROM dv_yc WHERE id=?', yc)[0][0]  # noqa: E731
    d = next(x for x in ql.get('dv/danh-muc')[1]['ds'] if x['id'] == dm)
    ok('D-07 danh mục cho biết còn yêu cầu đang dùng', (d['so'], d.get('yc')) == (0, 1), d)
    r = ql.post('dv/danh-muc/bo', id=dm)
    ok('D-07 còn yêu cầu dùng thì hỏi nơi nhận, yêu cầu giữ nguyên', r[0] == 409 and '1 yêu cầu' in r[1].get('loi', '') and nhom() == 'Danh mục thử', (r, nhom()))
    ok('chọn để chưa xếp loại thì bỏ được', ql.post('dv/danh-muc/bo', id=dm, sang=0)[0] == 200 and nhom() == '')
    dm = moi('dv/danh-muc', ten='Danh mục thử hai')
    t.sql("UPDATE dv_yc SET nhom='Danh mục thử hai',bo=1 WHERE id=?", yc)
    ok('yêu cầu đã bỏ thì không chặn', ql.post('dv/danh-muc/bo', id=dm)[0] == 200)


def _xep(ds):
    """Mới trước; cùng giây thì theo loại rồi mã giảm."""
    return sorted(sorted(ds, key=lambda x: (x['loai'], -x['id'])), key=lambda x: x['luc'], reverse=True)


def _lich_su(t, moi):
    ok, ql = t.ok, t.ql
    for n in range(5):
        i = moi('dv/hm', ten=f'Việc duyệt {n}', lam_id=t.id1, khach_duyet=False)
        t.s1.post('dv/hm/buoc', id=i, viec='gui', link='https://example.com/x')
        ql.post('dv/hm/buoc', id=i, viec='tra' if n % 2 else 'duyet', nd='Sửa lại tiêu đề')
    for q in ({}, {'kq': 'tra'}, {'moi_trang': 2, 'trang': 2}):
        r = _chay(t, f"""from types import SimpleNamespace as N
from crm import dv_ls_duyet as L
dem = []
db.set_trace_callback(lambda s: dem.append(s.count('FROM dv_buoc b JOIN dv_hm h')))
d = L.ds(N(db=db, q={ {k: str(v) for k, v in q.items()} !r}, user=dict(id=1), co=lambda *k: True))
print(json.dumps([sum(dem), [r['id'] for r in d['ds']], d['tong'], d['tk']['tong'], d['nguoi_duyet']]))""")
        ok(f'D-09 một lần mở chỉ dựng lịch sử một lần {q}', r[0] == 1, r)
        d = ql.get('dv/ls-duyet', **q)[1]
        ok(f'D-09 kết quả giữ nguyên thứ tự, số đếm {q}', [x['id'] for x in d['ds']] == r[1] and _xep(d['ds']) == d['ds'] and d['tong'] == r[2], (d['tong'], r))


def kiem(t):
    def moi(duong, **k):
        st, r = t.ql.post(duong, **k)
        t.ok(f'thêm được {duong}', st == 200 and r.get('id'), (st, r, k))
        return (r or {}).get('id')
    _dung_han(t, moi)
    _hoan(t, moi)
    _rui_ro(t, moi)
    _de_nhau(t, moi)
    _bao_cao(t)
    _danh_muc(t, moi)
    _lich_su(t, moi)


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
