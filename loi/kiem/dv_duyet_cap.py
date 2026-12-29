"""Duyệt nội bộ tối đa 3 cấp, kết quả nộp kèm lần gửi duyệt, khó khăn và giải pháp. Hạng mục một cấp phải chạy y như cũ."""
import base64
import json
import os
import subprocess
import sys

from kiem.dich_vu import ng, sua_khai

LINK = 'https://vi.du/ban-1'
ANH = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')


def kiem(t):
    ok, ql, a, b = t.ok, t.ql, t.s1, t.s2

    def ko(ten, kq, ma=(400, 403, 404, 409)):
        ok(ten, kq[0] in ma and kq[1].get('loi'), kq)

    buoc = lambda m, i, viec, **k: m.post('dv/hm/buoc', id=i, viec=viec, **k)  # noqa: E731
    mot = lambda m, i: m.get('dv/hm/mot', id=i)[1]  # noqa: E731
    luu = lambda **k: ql.post('dv/hm', **{**dict(ten='Bài nhiều cấp', lam_id=t.id1, han=ng(3), khach_duyet=False), **k})  # noqa: E731
    Q = ql.get('me')[1]
    Q = Q.get('id') or Q['user']['id']
    t.sql("UPDATE users SET role='truong_nhom' WHERE id=?", t.id2)
    _cap(ok, ko, t, ql, a, b, buoc, mot, luu, Q)
    _dang_cho(ok, ko, t, ql, a, b, buoc, mot, luu, Q)
    _ket_qua(ok, ko, t, ql, a, b, buoc, mot, luu, Q)
    _nhan_xet(ok, ko, t, ql, a, b, mot, luu)


def _cap(ok, ko, t, ql, a, b, buoc, mot, luu, Q):
    ko('hai cấp trùng một người', luu(duyet_id=t.id2, duyet2_id=t.id2))
    ko('người làm không giữ cấp duyệt', luu(duyet_id=Q, duyet2_id=t.id1))
    ko('người chưa có quyền duyệt không giữ cấp 2', luu(lam_id=t.id2, duyet_id=Q, duyet2_id=t.id1))
    ko('mã người sai kiểu', luu(duyet_id=Q, duyet2_id='abc'))
    mot_cap = luu(ten='Một cấp')[1]['id']
    h = mot(ql, mot_cap)
    ok('một cấp: chỉ thêm so_cap, không có phần cấp', h['so_cap'] == 1 and 'ds_duyet' not in h and 'cap_ai' not in h, h)
    buoc(a, mot_cap, 'gui', link=LINK)
    ok('một cấp để trống: ai có quyền cũng duyệt, xong luôn', buoc(b, mot_cap, 'duyet')[1].get('tt') == 3)

    i = luu(duyet_id=t.id2, duyet2_id=Q)[1]['id']
    buoc(a, i, 'gui', link=LINK)
    h = mot(ql, i)
    ok('chi tiết hiện hai cấp, đang chờ cấp 1', (h['so_cap'], h['cap_nay'], h['cho_id'], [c['id'] for c in h['ds_duyet']]) == (2, 1, t.id2, [t.id2, Q]), h)
    ok('cấp 2 chưa tới lượt thì không có nút, bấm bị chặn', 'duyet' not in h['nut'] and buoc(ql, i, 'duyet')[0] in (403, 409) and buoc(ql, i, 'tra', nd='sửa đi')[0] in (403, 409))
    ok('người làm không tự duyệt', buoc(a, i, 'duyet')[0] in (403, 409))
    ok('số chờ duyệt đúng người', b.get('dv/tong')[0] == 200 and _dem(b) == 1 and _dem(ql) == 0, (_dem(b), _dem(ql)))
    ok('cấp 1 duyệt: vẫn chờ nội bộ', buoc(b, i, 'duyet')[1].get('tt') == 1)
    h = mot(ql, i)
    ok('chuyển sang cấp 2, giữ người và lúc duyệt cấp 1', h['cap_nay'] == 2 and h['cho_id'] == Q and h['ds_duyet'][0]['id'] == t.id2 and h['ds_duyet'][0]['luc'] and not h['ds_duyet'][1]['luc'], h)
    ok('lịch sử ghi cấp nào', any('cấp 1/2' in x['viec'] and x['user_id'] == t.id2 for x in h['lich_su']), h['lich_su'])
    ok('số chờ duyệt chuyển người', _dem(b) == 0 and _dem(ql) == 1, (_dem(b), _dem(ql)))
    tin = _chuong(t)
    ok('chuông chỉ tới người cấp 2', i in tin.get(Q, []) and i not in tin.get(t.id2, []), tin)
    ok('cấp 1 không bấm hộ cấp 2', buoc(b, i, 'duyet')[0] in (403, 409))
    ok('trả sửa ở cấp 2 về đang làm', buoc(ql, i, 'tra', nd='Sửa đoạn mở')[1].get('tt') == 0)
    buoc(a, i, 'gui', nd='đã sửa')
    ok('gửi lại thì duyệt từ cấp 1', mot(ql, i)['cap_nay'] == 1 and not mot(ql, i)['ds_duyet'][0]['luc'] and buoc(ql, i, 'duyet')[0] in (403, 409))
    buoc(b, i, 'duyet')
    ok('cấp cuối duyệt thì xong', buoc(ql, i, 'duyet')[1].get('tt') == 3 and all(c['luc'] for c in mot(ql, i)['ds_duyet']))


def _chuong(t):
    """{người: [hạng mục chờ người đó duyệt]} theo đúng phần dự án báo cho Trung tâm."""
    ra = subprocess.run([sys.executable, '-X', 'utf8', '-c', 'import json,sys; from crm import core, dv_noi_bo; print(json.dumps(dv_noi_bo.tin(core._noi(sys.argv[1]))["tin"]))', t.db_path],
                        cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env={**os.environ, 'CRM_DU_AN': t.du_an}, capture_output=True, text=True, encoding='utf-8')
    ds = json.loads(ra.stdout or '[]')
    return {u: [int(i) for i in x['ids']] for x in ds if x['loai'] == 'dv_duyet' for u in x['ai']}


def _dem(m):
    return m.get('viec/dem')[1].get('cho_duyet', -1)


def _dang_cho(ok, ko, t, ql, a, b, buoc, mot, luu, Q):
    st, r = ql.post('nhan_vien/luu', name='Duyệt Ba', username='duyetba', password='Thu-' + 'abc12345', role='truong_nhom')
    C = r['id']
    i = luu(ten='Ba cấp', duyet_id=t.id2, duyet2_id=Q, duyet3_id=C, khach_duyet=True)[1]['id']
    buoc(a, i, 'gui', link=LINK)
    buoc(b, i, 'duyet')
    luu_cu = lambda **k: ql.post('dv/hm', id=i, ten='Ba cấp', lam_id=t.id1, han=ng(3), khach_duyet=True, **{**dict(duyet_id=t.id2, duyet2_id=Q, duyet3_id=C), **k})  # noqa: E731
    ko('đang chờ cấp 2 thì không đổi cấp 1 đã duyệt', luu_cu(duyet_id=''), (409,))
    ok('bỏ cấp chưa tới lượt được', luu_cu(duyet3_id='')[0] == 200 and mot(ql, i)['so_cap'] == 2)
    ok('thêm lại cấp 3 được', luu_cu()[0] == 200 and mot(ql, i)['so_cap'] == 3)
    ok('cấp giữa duyệt, không cần hạn khách', buoc(ql, i, 'duyet')[1].get('tt') == 1)
    t.sql('UPDATE users SET active=0 WHERE id=?', C)
    h = mot(ql, i)
    ok('người cấp 3 nghỉ, hai người đã duyệt là những người duyệt cuối cùng thì vẫn bấm thay được', 'duyet' in h['nut'], h['nut'])
    ok('cấp cuối duyệt thì sang khách', buoc(ql, i, 'duyet', khach_han=ng(2))[1].get('tt') == 2, mot(ql, i))
    ok('khách duyệt thì xong', buoc(ql, i, 'khach_duyet', khach_ten='Anh Mẫu', khach_ngay=ng(0), nd='đồng ý')[1].get('tt') == 3)


def _ket_qua(ok, ko, t, ql, a, b, buoc, mot, luu, Q):
    i = luu(ten='Có kết quả', duyet_id=t.id2)[1]['id']
    st, r = a.goi('POST', '/api/anh', raw=ANH)
    ma = r.get('ma') if isinstance(r, dict) else ''
    ok('gửi ảnh vào kho', st == 200 and ma, (st, r))
    for ten, k in (('loại lạ', [{'loai': 'x', 'nd': 'a'}]), ('link không phải http', [{'loai': 'link', 'nd': 'javascript:alert(1)'}]), ('mã ảnh bậy', [{'loai': 'anh', 'nd': '../../khoa'}]), ('mã ảnh không có', [{'loai': 'anh', 'nd': 'a' * 24}]),
                   ('không phải danh sách', 'abc'), ('quá nhiều', [{'loai': 'chu', 'nd': 'x'}] * 21), ('quá nhiều ảnh', [{'loai': 'anh', 'nd': ma}] * 11), ('phần tử lạ', [1])):
        ko('kết quả sai bị chặn: ' + ten, buoc(a, i, 'gui', ket_qua=k), (400,))
    ko('chỉ toàn ô trống thì chưa gửi được', buoc(a, i, 'gui', ket_qua=[{'loai': 'chu', 'nd': '  '}]), (400,))
    ok('gửi nhiều kết quả', buoc(a, i, 'gui', ket_qua=[{'loai': 'link', 'nd': LINK, 'ten': 'Bản dịch'}, {'loai': 'chu', 'nd': '<b>Đoạn mở</b>'}, {'loai': 'anh', 'nd': ma, 'ten': 'Ảnh bìa'}])[1].get('tt') == 1)
    k = mot(ql, i)['ket_qua']
    ok('chi tiết có đủ ba kết quả của lần 1, chưa duyệt', [(x['lan'], x['loai'], x['duyet'], x['boi']) for x in k] == [(1, y, '', t.id1) for y in ('link', 'chu', 'anh')], k)
    buoc(b, i, 'tra', nd='Sửa lại')
    buoc(a, i, 'gui', link='https://vi.du/ban-2')
    k = mot(ql, i)['ket_qua']
    ok('lần gửi 2 đứng trước, link chính cũng thành kết quả', k[0]['lan'] == 2 and k[0]['nd'] == 'https://vi.du/ban-2' and len(k) == 4, k)
    buoc(b, i, 'duyet')
    k = mot(ql, i)['ket_qua']
    ok('duyệt xong thì chỉ lần gửi cuối mang dấu đã duyệt', [bool(x['duyet']) for x in k] == [True, False, False, False], k)
    ko('đã duyệt thì khóa, không nộp thêm', buoc(a, i, 'gui', ket_qua=[{'loai': 'chu', 'nd': 'x'}]))


def _nhan_xet(ok, ko, t, ql, a, b, mot, luu):
    i = luu(ten='Có khó khăn')[1]['id']
    gui = lambda m, **k: m.post('dv/hm/nhan-xet', id=i, **k)  # noqa: E731
    ok('người làm ghi được, ô không gửi giữ nguyên', mot(a, i)['ghi_nx'] and gui(a, kho_khan='Thiếu ảnh')[0] == 200 and gui(a, giai_phap='Xin chụp bổ sung')[0] == 200 and (mot(a, i)['kho_khan'], mot(a, i)['giai_phap']) == ('Thiếu ảnh', 'Xin chụp bổ sung'))
    ok('có lịch sử', sum('khó khăn' in x['viec'] for x in mot(ql, i)['lich_su']) == 2)
    ko('bản cũ thì báo tải lại', gui(ql, kho_khan='x', updated='2020-01-01 00:00:00'), (409,))
    ok('điều phối ghi được', gui(ql, giai_phap='Đã xin')[0] == 200)
    ok('báo vướng kèm giải pháp thì nối vào hai ô', a.post('dv/hm/vuong', id=i, nd='Chờ duyệt giá', giai_phap='Hỏi trưởng nhóm')[0] == 200 and mot(a, i)['kho_khan'] == 'Thiếu ảnh\nChờ duyệt giá' and mot(a, i)['giai_phap'].endswith('Hỏi trưởng nhóm'), mot(a, i))
    t.sql("UPDATE users SET role='nv' WHERE id=?", t.id2)
    ko('người ngoài không ghi, không xem được', gui(b, kho_khan='x'), (403, 404))
    ko('chưa đăng nhập thì bị chặn', gui(t.la, kho_khan='x'), (401, 403))


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
