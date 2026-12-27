"""Dự án Dịch vụ: luồng duyệt hai bên, ai làm được gì, không lẫn API bán lẻ, kho tri thức, người nghỉ. Chạy trên bản chép của dự án đang kiểm, đổi loại sang Dịch vụ."""
import datetime as dt
import json
import os

KHAI = {'khach': 'Khách Mẫu', 'doi_lam': 'Đội khách', 'nhom': ['Video', 'Website'], 'giai_doan': [{'ten': 'Nền tảng', 'tu': '2026-01-01', 'den': '2026-03-31'}, {'ten': 'Mở rộng'}],
        'hang_muc': [{'ten': 'Hồ sơ năng lực', 'gd': 0, 'nhom': 'Video', 'han': '2026-02-01'}, {'ten': 'Trang chủ', 'gd': 1, 'khach_duyet': False}], 'cau_cam': ['vượt trội']}


def sua_khai(thu_muc):
    f = os.path.join(thu_muc, 'du_an.json')
    with open(f, encoding='utf-8-sig') as h:
        d = json.load(h)
    with open(f, 'w', encoding='utf-8') as h:
        json.dump({'ma': d['ma'], 'ten': d['ten'], 'loai': 'dich_vu', 'dich_vu': KHAI}, h, ensure_ascii=False)
    for t in ('luat.py', 'du_lieu.py'):
        if os.path.exists(os.path.join(thu_muc, t)):
            os.remove(os.path.join(thu_muc, t))


def ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


def kiem(t):
    ok, ql, a, b, la = t.ok, t.ql, t.s1, t.s2, t.la

    def buoc(m, i, viec, **k):
        return m.post('dv/hm/buoc', id=i, viec=viec, **k)

    # Khai báo
    from crm import du_an
    goc = {'ma': 'thu', 'ten': 'Thử', 'loai': 'dich_vu', 'dich_vu': KHAI}
    ok('khai đúng thì không lỗi', not du_an.kiem(goc), du_an.kiem(goc))
    for ten, dv in (('thiếu khách', {**KHAI, 'khach': ''}), ('giai đoạn không có', {**KHAI, 'hang_muc': [{'ten': 'x', 'gd': 5}]}), ('hạn sai', {**KHAI, 'hang_muc': [{'ten': 'x', 'han': '2026-02-31'}]}),
                    ('sai dạng', {**KHAI, 'giai_doan': 'x'}), ('ngày ngược', {**KHAI, 'giai_doan': [{'ten': 'x', 'tu': '2026-02-02', 'den': '2026-01-01'}]})):
        ok('khai sai bị chặn: ' + ten, bool(du_an.kiem({**goc, 'dich_vu': dv})))
    ok('loại lạ bị chặn', bool(du_an.kiem({**goc, 'loai': 'khac'})))

    # Khung trang và API
    m = ql.get('meta')[1]
    ok('giao diện biết loại dự án, không gửi kế hoạch qua meta', m['du_an']['loai'] == 'dich_vu' and set(m['du_an']['dich_vu']) == {'khach', 'doi_lam', 'nhom'}, m['du_an'].get('dich_vu'))
    ok('đúng bốn vai có sẵn', [v['id'] for v in m['vai_tro']] == ['quanly', 'pho_ql', 'nv', 'ke_toan'], m['vai_tro'])
    for p in ('khach', 'don', 'bao_cao/tong_quan', 'san_pham', 'dashboard', 'xuat/khach', 'kiem_so'):
        ok('không có API bán lẻ ' + p, ql.get(p)[0] == 404, ql.get(p))
    st, trang = ql.goi('GET', '/')
    trang = trang.decode() if isinstance(trang, bytes) else str(trang)
    ok('trang có màn dịch vụ, không có màn bán lẻ', 'dv-ke-hoach.js' in trang and 'don.js' not in trang and 'data-loai="dich_vu"' in trang)
    for p in ('nhan_vien', 'vai_tro', 'nhat_ky', 'sao_luu', 'mau/co', 'nhip', 'viec/dem'):
        ok('phần chung vẫn chạy: ' + p, ql.get(p)[0] == 200, ql.get(p))

    # Nạp một lần
    d = ql.get('dv/hm')[1]
    ok('nạp kế hoạch khai sẵn', d['tong'] == 2 and len(d['gd']) == 2 and {h['ten'] for h in d['ds']} == {'Hồ sơ năng lực', 'Trang chủ'}, d)
    hs, tc = (next(h for h in d['ds'] if h['ten'] == x) for x in ('Hồ sơ năng lực', 'Trang chủ'))
    ok('hạng mục khai sẵn do đội ngoài làm', hs['lam_ngoai'] == 'Đội khách' and hs['tre'] and not hs['lam_id'])
    ok('nhân viên không thấy hạng mục của người khác', a.get('dv/hm')[1]['tong'] == 0 and a.get('dv/hm/mot', id=hs['id'])[0] == 404 and a.get('dv/tong')[1]['tong'] == 0)
    ok('nhân viên không làm bước ở hạng mục không thấy', buoc(a, hs['id'], 'gui', nd='xong rồi')[0] == 404 and a.post('dv/hm/loi', id=hs['id'], nd='x')[0] == 404)

    # Thêm, giao
    luu = lambda m=ql, **k: m.post('dv/hm', **{**dict(ten='Video 30 giây', gd_id=hs['gd_id'], lam_id=t.id1, han=ng(3), khach_duyet=True), **k})  # noqa: E731
    ok('giao người thì phải có hạn', luu(han='')[0] == 400)
    ok('người duyệt phải khác người làm và có quyền duyệt', luu(duyet_id=t.id1)[0] == 400 and luu(duyet_id=t.id2)[0] == 400)
    ok('link lạ bị chặn', luu(link='javascript:alert(1)')[0] == 400)
    ok('ngày ngược, tên trống, giai đoạn lạ', luu(tu=ng(5))[0] == 400 and luu(ten=' ')[0] == 400 and luu(gd_id=999)[0] == 400)
    ok('nhân viên không thêm, sửa, bỏ được', luu(a)[0] == 403 and a.post('dv/hm/bo', id=hs['id'])[0] == 403 and a.post('dv/gd', ten='x')[0] == 403)
    i = luu()[1]['id']
    h = a.get('dv/hm/mot', id=i)[1]
    ok('người làm thấy phần của mình và chỉ gửi duyệt được', h.get('nut') == ['gui'], h)
    ok('menu đếm việc của người làm', a.get('viec/dem')[1]['ke_hoach'] == 1 and b.get('viec/dem')[1]['ke_hoach'] == 0)

    # Luồng duyệt
    ok('gửi duyệt phải có gì để xem', buoc(a, i, 'gui')[0] == 400)
    ok('không nhảy bước', buoc(ql, i, 'duyet')[0] == 409 and buoc(ql, i, 'khach_duyet')[0] == 409)
    ok('gửi duyệt', buoc(a, i, 'gui', link='https://vi.du/video')[1].get('tt') == 1)
    ok('người làm không tự duyệt', buoc(a, i, 'duyet')[0] == 403)
    ok('quản lý thấy một việc chờ duyệt', ql.get('viec/dem')[1]['cho_duyet'] == 1)
    ok('trả sửa phải có lý do', buoc(ql, i, 'tra')[0] == 400 and buoc(ql, i, 'tra', nd='Thiếu phụ đề ở đoạn đầu')[1].get('tt') == 0)
    ok('người làm thấy lý do', a.get('dv/hm/mot', id=i)[1]['tra'] == 'Thiếu phụ đề ở đoạn đầu')
    buoc(a, i, 'gui', nd='Đã thêm phụ đề')
    ok('duyệt xong sang chờ khách', buoc(ql, i, 'duyet')[1].get('tt') == 2)
    ok('khách duyệt phải có tên, bằng chứng, ngày không ở tương lai', buoc(ql, i, 'khach_duyet', khach_ngay=ng(0), nd='email')[0] == 400
       and buoc(ql, i, 'khach_duyet', khach_ten='Chị A', khach_ngay=ng(0))[0] == 400 and buoc(ql, i, 'khach_duyet', khach_ten='Chị A', khach_ngay=ng(1), nd='email')[0] == 400)
    ok('nhân viên không ghi thay khách', buoc(a, i, 'khach_duyet', khach_ten='X', khach_ngay=ng(0), nd='email')[0] == 403)
    ok('khách yêu cầu sửa thì về người làm', buoc(ql, i, 'khach_tra', nd='Đổi nhạc nền')[1].get('tt') == 0)
    buoc(a, i, 'gui', nd='Đã đổi nhạc')
    buoc(ql, i, 'duyet')
    ok('khách duyệt là xong', buoc(ql, i, 'khach_duyet', khach_ten='Chị A', khach_ngay=ng(0), nd='Email sáng nay')[1].get('tt') == 3)
    h = ql.get('dv/hm/mot', id=i)[1]
    ok('lịch sử ghi đủ từng bước, từng người', len(h['lich_su']) == 9 and h['lan'] == 3 and h['khach_ten'] == 'Chị A' and h['lich_su'][-1]['viec'] == 'Tạo hạng mục', h['lich_su'])
    ok('mở lại phải có lý do', buoc(ql, i, 'mo_lai')[0] == 400 and buoc(ql, i, 'mo_lai', nd='Khách đổi thông điệp')[1].get('tt') == 0)
    buoc(ql, tc['id'], 'gui', nd='Đội khách gửi bản cuối')
    ok('không cần khách duyệt thì Hải Phong duyệt là xong', buoc(ql, tc['id'], 'duyet')[1].get('tt') == 3)

    # Người làm là người duyệt duy nhất, rồi có người duyệt khác
    q = ql.get('me')[1]['user']['id']
    j = luu(ten='Phần của quản lý', lam_id=q)[1]['id']
    buoc(ql, j, 'gui', nd='xong')
    ok('không ai khác duyệt được thì tự duyệt, lịch sử ghi rõ', 'duyet' in ql.get('dv/hm/mot', id=j)[1]['nut'])
    ql.post('nhan_vien/luu', id=t.id2, role='pho_ql')
    ok('có người duyệt khác thì hết tự duyệt', buoc(ql, j, 'duyet')[0] == 403 and buoc(b, j, 'duyet')[1].get('tt') == 2)
    ok('người duyệt lập kế hoạch được nhưng không vào phân quyền', luu(b, ten='Của người duyệt')[0] == 200 and b.get('vai_tro')[0] == 403)

    # Hai người cùng sửa; không sửa trạng thái qua đường lưu
    h = ql.get('dv/hm/mot', id=i)[1]
    ok('lưu không đổi được trạng thái', luu(id=i, ten='Đổi tên', tt=3)[0] == 200 and ql.get('dv/hm/mot', id=i)[1]['tt'] == 0)
    t.sql("UPDATE dv_hm SET updated='2020-01-01T00:00:00' WHERE id=?", i)
    ok('sửa đè bản người khác vừa sửa bị chặn', luu(id=i, updated=h['updated'], ten='Đè lên')[0] == 409)

    # Lọc
    for k in ('', 'mo', 'tre', 'cho', '0', '3'):
        ok(f'lọc trạng thái {k or "tất cả"}', ql.get('dv/hm', tt=k)[0] == 200)
    d = ql.get('dv/hm', q='ho so nang luc')[1]
    ok('tìm không dấu', d['tong'] == 1 and d['ds'][0]['id'] == hs['id'], d['tong'])
    ok('lọc sai bị chặn', ql.get('dv/hm', tt='x')[0] == 400 and ql.get('dv/hm', xep='x')[0] == 400 and ql.get('dv/hm', moi_trang=1000)[0] == 400)
    s = ql.get('dv/tong')[1]
    ok('tổng bằng cộng các trạng thái', s['tong'] == s['lam'] + s['cho_hp'] + s['cho_khach'] + s['xong'] == ql.get('dv/hm')[1]['tong'], s)

    # Giai đoạn
    ok('giai đoạn còn hạng mục thì không bỏ được', ql.post('dv/gd/bo', id=hs['gd_id'])[0] == 400)
    g = ql.post('dv/gd', ten='Tạm')[1]['id']
    ok('thêm, sửa, bỏ giai đoạn', ql.post('dv/gd', id=g, ten='Tạm 2', tu=ng(0), den=ng(9))[0] == 200 and ql.post('dv/gd/bo', id=g)[0] == 200 and ql.post('dv/gd/bo', id=g)[0] == 404)

    # Kho tri thức
    ok('số được dùng phải có nguồn', ql.post('dv/tri', loai='so', ten='Số cẩu', nd='120', tt='dung')[0] == 400 and ql.post('dv/tri', loai='so', ten='Số cẩu', nd='120', tt='dung', nguon='Hồ sơ 2026')[0] == 200)
    ok('tài liệu phải có link thật', ql.post('dv/tri', loai='tl', ten='Sổ tay', nguon='javascript:1')[0] == 400 and ql.post('dv/tri', loai='tl', ten='Sổ tay', nguon='https://vi.du/a')[0] == 200)
    ok('câu cấm không trùng', ql.post('dv/tri', loai='cam', ten='Vượt Trội')[0] == 400)
    ok('soi ra câu cấm, không báo nhầm', a.post('dv/tri/soi', nd='Giải pháp Vượt trội cho nhà máy')[1]['thay'] == ['vượt trội'] and a.post('dv/tri/soi', nd='Giải pháp cho nhà máy')[1]['thay'] == [])
    ok('nhân viên xem được kho, không sửa được', a.get('dv/tri', loai='cam')[1]['tong'] == 1 and a.post('dv/tri', loai='cam', ten='x')[0] == 403)

    # Người nghỉ
    n = luu(ten='Việc của người sắp nghỉ')[1]['id']
    ok('khóa người có người nhận: hạng mục chuyển theo', ql.post('nhan_vien/luu', id=t.id1, active=False, giao_cho=t.id2)[0] == 200 and ql.get('dv/hm/mot', id=n)[1]['lam_id'] == t.id2)
    ql.post('nhan_vien/luu', id=t.id2, active=False)
    ok('khóa không người nhận: về chưa giao', ql.get('dv/hm/mot', id=n)[1]['lam_id'] is None)
    ok('bỏ hạng mục', ql.post('dv/hm/bo', id=n)[0] == 200 and ql.get('dv/hm/mot', id=n)[0] == 404)
    ok('chưa đăng nhập thì không đọc được', la.get('dv/hm')[0] == 401 and la.get('dv/tri')[0] == 401)

    # Mỗi vai × mỗi API
    sai, may = [], {'quanly': ql}
    from crm import dv_quyen
    for r in ('pho_ql', 'nv', 'ke_toan'):
        ql.post('nhan_vien/luu', name=r, username='v_' + r.replace('_', ''), role=r, active=True, password=t.mk)
        may[r] = type(ql)(t.port)
        may[r].post('login', username='v_' + r.replace('_', ''), password=t.mk)
    for p, can in (('dv/hm', 'hm_giao'), ('dv/hm/bo', 'hm_giao'), ('dv/gd', 'hm_giao'), ('dv/gd/bo', 'hm_giao'), ('dv/tri', 'tri_sua'), ('dv/tri/bo', 'tri_sua'), ('nhan_vien/luu', 'cd_nhan_vien'), ('sao_luu/ngay', 'cd_du_lieu')):
        for r, x in may.items():
            if r != 'quanly' and (x.post(p)[0] == 403) == (can in dv_quyen.CO_SAN[r][2]):
                sai.append((p, r))
    ok('mỗi vai chỉ gọi được đúng phần của mình', not sai, sai)
    ok('kế toán chỉ xem', may['ke_toan'].get('dv/hm')[0] == 200 and all(not h['nut'] for h in may['ke_toan'].get('dv/hm')[1]['ds']) and may['ke_toan'].post('dv/hm/loi', id=i, nd='x')[0] == 403)


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
