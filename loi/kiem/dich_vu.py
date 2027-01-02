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
    ok('đúng bảy vai có sẵn', [v['id'] for v in m['vai_tro']] == ['quanly', 'pho_ql', 'cmo', 'truong_nhom', 'dieu_phoi', 'nv', 'ke_toan'], m['vai_tro'])
    for p in ('khach', 'don', 'bao_cao/tong_quan', 'san_pham', 'dashboard', 'xuat/khach', 'kiem_so'):
        ok('không có API bán lẻ ' + p, ql.get(p)[0] == 404, ql.get(p))
    st, trang = ql.goi('GET', '/')
    trang = trang.decode() if isinstance(trang, bytes) else str(trang)
    from crm import giao_dien
    ok('trang Dịch vụ có tệp bậc màu, thiếu thì nhãn và nền mất màu', 'bac-mau' in giao_dien.CHUNG)
    ok('trang có màn dịch vụ, không có màn bán lẻ', ql.co_man('ke-hoach') and not ql.co_man('don') and 'data-loai="dich_vu"' in trang)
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
    kh = luu(ten='Chưa biết hạn', han='')
    ok('giao người khi chưa có hạn: người làm thấy, không tính trễ', kh[0] == 200 and (x := a.get('dv/hm/mot', id=kh[1]['id'])[1]).get('lam_id') == t.id1 and not x['han'] and a.get('dv/hm', tt='tre')[1]['tong'] == 0, kh)
    ok('đặt hạn sau được, đã giao thì không xóa hạn', luu(id=kh[1]['id'], ten='Chưa biết hạn', han=ng(4))[0] == 200 and luu(id=kh[1]['id'], ten='Chưa biết hạn', han='')[0] == 400)
    ql.post('dv/hm/bo', id=kh[1]['id'])
    ok('người duyệt phải khác người làm và có quyền duyệt', luu(duyet_id=t.id1)[0] == 400 and luu(duyet_id=t.id2)[0] == 400)
    ok('link lạ bị chặn', luu(link='javascript:alert(1)')[0] == 400)
    ok('ngày ngược, tên trống, giai đoạn lạ', luu(tu=ng(5))[0] == 400 and luu(ten=' ')[0] == 400 and luu(gd_id=999)[0] == 400)
    ok('nhân viên không thêm, sửa, bỏ được', luu(a)[0] == 403 and a.post('dv/hm/bo', id=hs['id'])[0] == 403 and a.post('dv/gd', ten='x')[0] == 403)
    i = luu()[1]['id']
    h = a.get('dv/hm/mot', id=i)[1]
    ok('người làm thấy phần của mình, gửi duyệt, báo vướng, tích việc được', h.get('nut') == ['gui', 'vuong', 'muc'], h)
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
    # Người vừa làm vừa có quyền duyệt không rút tên mình ra để tự duyệt
    k = luu(ten='Người duyệt tự làm', lam_id=t.id2)[1]['id']
    buoc(b, k, 'gui', nd='xong')
    doi = lambda m, i_: m.post('dv/hm', id=k, ten='Người duyệt tự làm', gd_id=hs['gd_id'], lam_id=i_, han=ng(3), khach_duyet=True)  # noqa: E731
    ok('đang chờ duyệt: người làm không tự rút tên mình rồi duyệt', doi(b, t.id1)[0] == 400 and b.post('dv/hm/loat', ids=[k], dat={'lam_id': t.id1})[0] == 400 and buoc(b, k, 'duyet')[0] == 403)
    ok('người khác vẫn đổi được người làm', doi(ql, t.id1)[0] == 200)
    ok('người duyệt lập kế hoạch được nhưng không vào phân quyền', luu(b, ten='Của người duyệt')[0] == 200 and b.get('vai_tro')[0] == 403)

    # Hai người cùng sửa; không sửa trạng thái qua đường lưu
    h = ql.get('dv/hm/mot', id=i)[1]
    ok('lưu không đổi được trạng thái', luu(id=i, ten='Đổi tên', tt=3)[0] == 200 and ql.get('dv/hm/mot', id=i)[1]['tt'] == 0)
    t.sql("UPDATE dv_hm SET updated='2020-01-01T00:00:00' WHERE id=?", i)
    ok('sửa đè bản người khác vừa sửa bị chặn', luu(id=i, updated=h['updated'], ten='Đè lên')[0] == 409)
    mot = lambda j: ql.get('dv/hm/mot', id=j)[1]  # noqa: E731
    h = mot(i)
    ok('sửa kèm đúng số lần đổi thì lưu được', luu(id=i, updated=h['updated'], v=h['v'], ten=h['ten'] + ' a')[0] == 200)
    t.sql('UPDATE dv_hm SET updated=? WHERE id=?', h['updated'], i)  # hai người lưu trong cùng một giây
    r = luu(id=i, updated=h['updated'], v=h['v'], ten='Đè cùng giây')
    ok('hai lần lưu cùng một giây: lần sau bị chặn, không đè', r[0] == 409 and mot(i)['ten'] == h['ten'] + ' a', r)
    ok('số lần đổi sai kiểu thì 400, không lưu', [luu(id=i, updated=h['updated'], v=v, ten='x')[0] for v in ('a', [1], {'a': 1})] == [400] * 3 and mot(i)['ten'] == h['ten'] + ' a')
    luu(id=i, updated=h['updated'], v=mot(i)['v'], ten=h['ten'])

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

    # Mức gấp, giờ, việc chờ nhau
    p1, p2 = (luu(ten=f'Chuỗi {k}', uu=2, gio='2,5', han=ng(4))[1]['id'] for k in (1, 2))
    ok('đặt việc phải xong trước', luu(id=p2, ten='Chuỗi 2', truoc_id=p1)[0] == 200 and ql.get('dv/hm/mot', id=p2)[1]['cho_viec'] and ql.get('dv/hm/mot', id=p2)[1]['truoc_ten'] == 'Chuỗi 1')
    ok('hai việc không chờ lẫn nhau, không tự chờ mình', luu(id=p1, ten='Chuỗi 1', truoc_id=p2)[0] == 400 and luu(id=p1, ten='Chuỗi 1', truoc_id=p1)[0] == 400 and luu(truoc_id=9999)[0] == 400)
    h = ql.get('dv/hm/mot', id=p1)[1]
    ok('không gửi mức gấp, giờ thì giữ nguyên', (h['uu'], h['gio']) == (2, 2.5), h)
    ok('mức gấp, giờ sai bị chặn', luu(uu=5)[0] == 400 and luu(gio='x')[0] == 400 and luu(gio=-1)[0] == 400)
    ok('lọc theo mức gấp', {h['id'] for h in ql.get('dv/hm', uu=2)[1]['ds']} == {p1, p2})

    # Việc cần làm, báo vướng
    muc = lambda m, i, **k: m.post('dv/hm/muc', id=i, **k)  # noqa: E731
    ok('người làm thêm và tích việc cần làm', muc(a, p1, them=['Gom số liệu', 'Viết nháp'])[0] == 200 and muc(a, p1, muc=a.get('dv/hm/mot', id=p1)[1]['ds_muc'][0]['id'], xong=True)[0] == 200)
    h = ql.get('dv/hm/mot', id=p1)[1]
    ok('đếm đúng việc đã tích', len(h['ds_muc']) == 2 and h['ds_muc'][0]['xong_boi'] == t.id1 and ql.get('dv/hm', q='Chuỗi 1')[1]['ds'][0]['muc_xong'] == 1, h['ds_muc'])
    ok('không tích việc của hạng mục khác, việc trống bị chặn', muc(ql, p2, muc=h['ds_muc'][0]['id'], xong=True)[0] == 404 and muc(a, p1, them=[' '])[0] == 400 and muc(a, p1, them='x')[0] == 400)
    ok('báo vướng, thấy ở bộ lọc', a.post('dv/hm/vuong', id=p1, nd='Chờ khách gửi ảnh')[0] == 200 and [h['id'] for h in ql.get('dv/hm', tt='vuong')[1]['ds']] == [p1] and ql.get('dv/tong')[1]['vuong'] == 1)
    ok('gỡ vướng', a.post('dv/hm/vuong', id=p1, nd='')[0] == 200 and ql.get('dv/tong')[1]['vuong'] == 0)
    ok('người không thấy hạng mục thì không đụng được', muc(a, hs['id'], them=['x'])[0] == 404 and a.post('dv/hm/vuong', id=hs['id'], nd='vướng thật')[0] == 404)

    # Giao hàng loạt, dời hạn, lặp
    loat = lambda m, ids, dat=None, **k: m.post('dv/hm/loat', ids=ids, dat=dat or {}, **k)  # noqa: E731
    k1 = luu(ten='Chưa hạn 1', lam_id='', han='')[1]['id']
    ok('giao loạt dòng chưa có hạn', loat(ql, [k1], {'lam_id': t.id1})[1].get('so') == 1 and (x := ql.get('dv/hm/mot', id=k1)[1])['lam_id'] == t.id1 and not x['han'])
    ok('giao loạt kèm hạn', loat(ql, [p1, k1], {'lam_id': t.id1, 'han': ng(6), 'uu': 1})[1].get('so') == 2 and ql.get('dv/hm/mot', id=k1)[1]['lam_id'] == t.id1)
    ok('dời hạn cả loạt', loat(ql, [p1, k1], lui=3)[0] == 200 and ql.get('dv/hm/mot', id=k1)[1]['han'] == ng(9))
    ok('giao loạt sai bị chặn', loat(ql, [])[0] == 400 and loat(ql, [p1])[0] == 400 and loat(ql, [p1], {'tt': 3})[0] == 400 and loat(ql, [99999], {'uu': 1})[0] == 404 and loat(a, [p1], {'uu': 1})[0] == 403)
    n0 = ql.get('dv/hm')[1]['tong']
    ok('lặp theo tháng, chép cả việc cần làm', ql.post('dv/hm/lap', id=p1, cach='thang', so=2)[0] == 200 and ql.get('dv/hm')[1]['tong'] == n0 + 2 and all(h['muc'] == 2 and h['muc_xong'] == 0 for h in ql.get('dv/hm', q='Chuỗi 1, kỳ')[1]['ds']))
    ok('lặp sai bị chặn', ql.post('dv/hm/lap', id=p1, cach='nam', so=2)[0] == 400 and ql.post('dv/hm/lap', id=p1, cach='tuan', so=99)[0] == 400 and a.post('dv/hm/lap', id=p1, cach='tuan', so=1)[0] == 403)

    ok('bấm lặp lần nữa chỉ thêm kỳ còn thiếu, tên không nối dài', ql.post('dv/hm/lap', id=p1, cach='thang', so=2)[0] == 400 and ql.post('dv/hm/lap', id=p1, cach='thang', so=3)[1].get('so') == 1)
    ky = sorted((h for h in ql.get('dv/hm', q='Chuỗi 1, kỳ')[1]['ds']), key=lambda h: h['han'])
    ok('lặp từ một kỳ đã lặp: cùng chuỗi, không trùng', ql.post('dv/hm/lap', id=ky[0]['id'], cach='thang', so=2)[0] == 400 and ql.post('dv/hm/lap', id=ky[-1]['id'], cach='thang', so=1)[0] == 200 and all(h['ten'].count('kỳ') == 1 for h in ql.get('dv/hm', q='Chuỗi 1, kỳ')[1]['ds']))
    k31 = luu(ten='Cuối tháng', han='2027-01-31', tu='2027-01-29')[1]['id']
    ql.post('dv/hm/lap', id=k31, cach='thang', so=1)
    t2 = ql.get('dv/hm', q='Cuối tháng, kỳ')[1]['ds'][0]
    ql.post('dv/hm/lap', id=t2['id'], cach='thang', so=1)
    ok('hẹn ngày 31 qua tháng 2 vẫn về 31', sorted((h['tu'], h['han']) for h in ql.get('dv/hm', q='Cuối tháng, kỳ')[1]['ds']) == [('2027-02-26', '2027-02-28'), ('2027-03-29', '2027-03-31')], t2)

    # Hai bên: hạn gốc, vòng sửa, lời nhắn khách cùng thấy, lọc và gom
    dt1 = ql.post('dv/phoi/dt', ten='Đầu mối thử', vai='dau_moi')[1]['id']
    hb = luu(ten='Hai bên', chia=True, dt_duyet=dt1, han=ng(-6))[1]['id']
    xem = lambda i, m=ql: m.get('dv/hm/mot', id=i)[1]  # noqa: E731
    k = dict(id=hb, ten='Hai bên', chia=True, dt_duyet=dt1)
    ok('lùi hạn phải có lý do', luu(**k, han=ng(-2))[0] == 400 and luu(**k, han=ng(-2), ly_do_han='x')[0] == 400 and xem(hb)['lui'] == 0)
    ok('lùi hạn giữ hạn gốc, đếm số lần', luu(**k, han=ng(-2), ly_do_han='Chờ thêm số liệu')[0] == 200 and luu(**k, han=ng(4), ly_do_han='Đổi hướng nội dung')[0] == 200 and (xem(hb)['han_goc'], xem(hb)['lui']) == (ng(-6), 2) and 'Đổi hướng nội dung' in xem(hb)['lich_su'][0]['nd'])
    ok('ngày trễ tính theo hạn gốc, không theo hạn đã lùi', xem(hb)['tre'] is False and xem(hb)['tre_ngay'] == 6, xem(hb)['tre_ngay'])
    ok('kéo hạn sớm lại nhưng còn sau hạn gốc thì vẫn giữ hạn gốc', luu(**k, han=ng(1))[0] == 200 and (xem(hb)['han_goc'], xem(hb)['lui']) == (ng(-6), 2))
    ok('kéo về trước hạn gốc thì tính lại từ hạn mới', luu(**k, han=ng(-7))[0] == 200 and (xem(hb)['han_goc'], xem(hb)['lui'], xem(hb)['tre_ngay']) == ('', 0, 7))
    ok('bỏ hạn không xóa được hạn gốc', luu(**k, lam_id='', lam_ngoai='Đội khách', han='', ly_do_han='Chưa chốt ngày')[0] == 200 and xem(hb)['han_goc'] == ng(-7))
    luu(**k, han=ng(3))
    ok('dời hạn loạt cũng giữ hạn gốc', loat(ql, [k1], lui=2)[0] == 200 and xem(k1)['han_goc'] and xem(k1)['lui'] >= 1, xem(k1)['lui'])
    ok('không tự gửi hạn gốc, số lần lùi lên được', luu(**k, han=ng(3), han_goc='', lui=0)[0] == 200 and xem(hb)['han_goc'] == ng(-7))
    ok('nhắn khách cùng thấy: đủ quyền mới được, mặc định là nội bộ', ql.post('dv/hm/loi', id=hb, nd='Nội bộ thôi')[0] == 200 and ql.post('dv/hm/loi', id=hb, nd='Gửi anh chị', chung=True)[0] == 200 and a.post('dv/hm/loi', id=hb, nd='Lách qua', chung=True)[0] == 403 and [b['chung'] for b in xem(hb)['lich_su'][:2]] == [1, 0])
    ok('hạng mục chưa chia thì không nhắn khách được', ql.post('dv/hm/loi', id=p1, nd='Gửi anh chị', chung=True)[0] == 400 and not xem(p1)['nhan_khach'] and xem(hb)['nhan_khach'] and not xem(hb, a)['nhan_khach'])
    buoc(a, hb, 'gui', nd='xong')
    ok('duyệt sang khách: hạn trả lời từ hôm nay trở đi, đúng ngày đã chọn', buoc(ql, hb, 'duyet', khach_han=ng(-1))[0] == 400 and buoc(ql, hb, 'duyet', khach_han=ng(5))[0] == 200 and xem(hb)['khach_han'] == ng(5))
    t.sql('UPDATE dv_hm SET khach_han=? WHERE id=?', ng(-3), hb)
    ok('khách quá hạn trả lời: có cờ, lọc ra được', xem(hb)['khach_tre'] and [h['id'] for h in ql.get('dv/hm', tt='khach_tre')[1]['ds']] == [hb] and ql.get('dv/hm')[1]['so']['khach_tre'] == 1)
    r = buoc(ql, hb, 'khach_tra', nd='Đổi màu chủ đạo')
    ok('khách yêu cầu sửa: thêm một vòng, trừ ngày khách trễ khỏi phần mình', r[0] == 200 and (xem(hb)['khach_lan'], xem(hb)['tre_khach'], xem(hb)['tre_ngay']) == (1, 3, 4) and xem(hb)['so_vong'] == 2, xem(hb)['tre_ngay'])
    kl = ql.post('dv/hm', ten='Khách gửi ảnh', ben='khach', chia=True, dt_lam=dt1, han=ng(2))[1]['id']
    r = loat(ql, [p1, kl], {'lam_id': t.id2})
    ok('giao loạt có việc phía khách làm: báo rõ, không dòng nào đổi', r[0] == 400 and 'phía khách làm' in r[1]['loi'] and xem(p1)['lam_id'] == t.id1 and xem(kl)['lam_id'] is None, r)
    ok('việc phía khách làm vẫn đổi loạt mức gấp được', loat(ql, [p1, kl], {'uu': 1})[1].get('so') == 2 and xem(kl)['uu'] == 1)
    loc = lambda **q: {h['id'] for h in ql.get('dv/hm', moi_trang=100, **q)[1]['ds']}  # noqa: E731
    ok('lọc theo bên, theo người phía khách', loc(ben='khach') == {kl} and loc(lam=f'k{dt1}') == {kl, hb} and kl not in loc(ben='hp') and loc(dk=0) == loc())
    giu = t.sql('SELECT tt,han FROM dv_hm WHERE id=?', hb)[0]  # Tổng quan chỉ gọi là trễ khi phần đó đang ở phía mình, đúng như ô lọc Trễ hạn
    t.sql('UPDATE dv_hm SET tt=2,han=? WHERE id=?', ng(-1), hb)
    t.sql('UPDATE dv_hm SET han=? WHERE id=?', ng(-1), kl)
    tq, tre = ql.get('dv/tong')[1], loc(tt='tre')
    ok('Tổng quan: việc khách làm và việc chờ khách duyệt không nằm trong danh sách trễ của mình', not {kl, hb} & tre and {h['id'] for h in tq['tre_ds']} <= tre, [h['ten'] for h in tq['tre_ds']])
    ok('Tổng quan: số trễ của từng người cộng lại bằng số trễ chung', sum(n['tre'] for n in tq['nguoi']) == tq['tre'] == len(tre), ([n['tre'] for n in tq['nguoi']], tq['tre'], len(tre)))
    t.sql('UPDATE dv_hm SET tt=?,han=? WHERE id=?', *giu, hb)
    cg = [luu(ten=f'Hết người làm {k}', lam_id='', han='')[1]['id'] for k in (0, 1)]  # người làm nghỉ khi việc đang chờ duyệt: vẫn là chưa giao
    t.sql('UPDATE dv_hm SET tt=1 WHERE id=?', cg[1])
    tq = ql.get('dv/tong')[1]
    duong = [v['href'] for v in tq['dk']['viec'] if 'chưa có người làm' in v['ten']] + [p['href'] for p in tq['dk']['phan'] if p['khoa'] == 'nguoi']
    mo_ra = [loc(**dict(p.split('=') for p in d.split('?')[1].split('&'))) for d in duong]
    ok('Tổng quan: số chưa giao bằng danh sách mở ra, gồm việc đang chờ duyệt', len(duong) == 2 and all(len(m) == tq['chua_giao'] and set(cg) <= m for m in mo_ra), (tq['chua_giao'], duong, mo_ra))
    cl = luu(ten='Hai người cùng làm', lam_id=t.id2, cung=[t.id1], han=ng(0))[1]['id']
    tq = ql.get('dv/tong')[1]
    ok('Ai đang giữ việc: số từng người bằng danh sách làm chính mở ra', all(n['so'] == len(loc(tt='mo', lam=f"c{n['id']}")) for n in tq['nguoi'] if n['id']) and cl in loc(lam=t.id1) and cl not in loc(lam=f'c{t.id1}') and cl in loc(lam=f'c{t.id2}'), tq['nguoi'])
    ok('lọc làm chính: mã sai bị chặn, nhân viên không xem được phần người khác', all(ql.get('dv/hm', lam=v)[0] == 400 for v in ('c', 'cx', 'c-1')) and all(t.id1 in (h['lam_id'], *h['cung']) for h in a.get('dv/hm', lam=f'c{t.id2}')[1]['ds']))
    ok('kiểu Theo người: lọc làm chính chỉ ra hàng người đó', {n['id'] for n in ql.get('dv/theo-nguoi', lam=f'c{t.id2}')[1]['nguoi']} == {f'u{t.id2}'})
    ng2 = [luu(ten=f'Việc của {d}', lam_id='', lam_ngoai=d, han='')[1]['id'] for d in ('Đội quay A & B', 'Đội in')]
    nn = [n for n in ql.get('dv/tong')[1]['nguoi'] if n['ngoai']]
    ok('Ai đang giữ việc: hai đội ngoài, bấm đội nào ra đúng việc đội đó', len(nn) >= 2 and all(n['so'] == len(loc(tt='mo', lam='n' + n['ngoai'])) for n in nn) and ng2[0] not in loc(lam='nĐội in') and not loc(lam='n' + 'x' * 300), nn)
    for i in (*cg, cl, *ng2):
        ql.post('dv/hm/bo', id=i)
    t.sql('UPDATE dv_hm SET han=? WHERE id=?', ng(2), kl)
    for g in ('1', 'nguoi', 'ben', 'nhom', 'dk'):
        d = ql.get('dv/hm', gom=g, moi_trang=100)[1]
        khoa = [n['id'] for n in d['gom']]
        ok(f'gom theo {g}: đủ dòng, đúng nhóm, đúng thứ tự', sum(n['tong'] for n in d['gom']) == d['tong'] and [i for i in khoa if any(h['gk'] == i for h in d['ds'])] == list(dict.fromkeys(h['gk'] for h in d['ds'])), khoa)
        gon = ql.get('dv/hm', gom=g, gap=khoa[0], moi_trang=100)[1]
        ok(f'thu gọn một nhóm khi gom theo {g}', gon['tong'] == d['tong'] - d['gom'][0]['tong'] and [n['id'] for n in gon['gom']] == khoa, gon['tong'])
    ok('lọc, gom sai bị chặn', all(ql.get('dv/hm', **q)[0] == 400 for q in (dict(ben='x'), dict(dk='x'), dict(lam='kx'), dict(gom='x'), dict(gom='1', gap='x'))) and a.get('dv/hm', gom='dk')[0] == 400)
    c = ql.get('dv/chon')[1]
    ok('hộp sửa có người phía khách, ai làm được việc gì', [(p['id'], p['lam'], p['duyet']) for p in c['dt']] == [(dt1, True, True)] and c['dk'] == [], c['dt'])
    ok('nhân viên không nhận danh sách người phía khách ở bộ lọc', a.get('dv/hm')[1]['dt'] == [])

    # Việc trước đã bỏ, người duyệt không còn quyền: sửa việc khác vẫn được
    c1, c2 = (luu(ten=f'Chờ {k}', han=ng(5))[1]['id'] for k in (1, 2))
    luu(id=c2, ten='Chờ 2', truoc_id=c1)
    ok('bỏ việc trước thì việc sau thôi chờ, vẫn dời hạn loạt được', ql.post('dv/hm/bo', id=c1)[0] == 200 and ql.get('dv/hm/mot', id=c2)[1]['truoc_id'] is None and loat(ql, [c2, p1], lui=1)[0] == 200)
    da_xong = next(h for h in ql.get('dv/hm', tt=3)[1]['ds'])
    r = loat(ql, [da_xong['id'], c2], {'lam_id': t.id2, 'han': ng(8)})
    sau = ql.get('dv/hm/mot', id=da_xong['id'])[1]
    ok('giao loạt giữ nguyên hạng mục đã xong', r[1] == {'so': 1, 'bo_qua': 1} and (sau['lam_id'], sau['han']) == (da_xong['lam_id'], da_xong['han']) and loat(ql, [da_xong['id']], lui=7)[0] == 400, r)
    ok('đổi mức gấp thì hạng mục đã xong cũng đổi', loat(ql, [da_xong['id'], c2], {'uu': 1, 'han': ng(8)})[1] == {'so': 2, 'bo_qua': 0} and ql.get('dv/hm/mot', id=da_xong['id'])[1]['han'] == da_xong['han'])

    # Bảng việc, dòng thời gian, đội ngũ, tuần
    bg, s = ql.get('dv/bang')[1], ql.get('dv/hm')[1]['so']
    ok('bảng việc cộng lại bằng danh sách', sum(c['so'] for c in bg.values()) == s['tong'] and bg['xong']['so'] == s['xong'], {k: c['so'] for k, c in bg.items()})
    ok('nhân viên chỉ thấy phần mình ở bảng việc và dòng thời gian', all(h['lam_id'] == t.id1 for c in a.get('dv/bang')[1].values() for h in c['ds']) and all(h['lam_id'] == t.id1 for h in a.get('dv/thoi-gian')[1]['ds']))
    tg = ql.get('dv/thoi-gian')[1]
    ok('dòng thời gian chỉ gồm việc có hạn', tg['tong'] == len(tg['ds']) and all(h['han'] for h in tg['ds']))
    dn = ql.get('dv/doi-ngu')[1]
    ok('đội ngũ khớp danh sách', next(n for n in dn['ds'] if n['id'] == t.id1)['mo'] == ql.get('dv/hm', lam=t.id1, tt='mo')[1]['tong'], dn['ds'])
    tu = ql.get('dv/tuan')[1]
    ok('báo cáo tuần có việc vừa xong', tu['xong']['so'] >= 1 and dt.date.fromisoformat(tu['tu']).weekday() == 0 and ql.get('dv/tuan', ngay='x')[0] == 400, tu['xong'])
    kh = [luu(ten=f'Khách xem {k}', han=ng(0))[1]['id'] for k in range(3)] + [luu(ten='Nội bộ thôi', han=ng(0), khach_duyet=False)[1]['id']]
    tk = ql.get('dv/tuan', khach=1)[1]['nay_ds']
    ok('bản gửi khách: máy chủ bỏ hạng mục nội bộ trước khi đếm', tk['so'] == len(tk['ds']) and all(h['khach_duyet'] for h in tk['ds']) and set(kh[:3]) <= {h['id'] for h in tk['ds']} and ql.get('dv/tuan')[1]['nay_ds']['so'] > tk['so'], tk['so'])
    ok('nhân viên không xem được đội ngũ, báo cáo tuần', a.get('dv/doi-ngu')[0] == 403 and a.get('dv/tuan')[0] == 403)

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
    for p, can in (('dv/hm', 'hm_giao'), ('dv/hm/bo', 'hm_giao'), ('dv/hm/loat', 'hm_giao'), ('dv/hm/lap', 'hm_giao'), ('dv/gd', 'hm_giao'), ('dv/gd/bo', 'hm_giao'), ('dv/tri', 'tri_sua'), ('dv/tri/bo', 'tri_sua'), ('nhan_vien/luu', 'cd_nhan_vien'), ('sao_luu/ngay', 'cd_du_lieu')):
        for r, x in may.items():
            if r != 'quanly' and (x.post(p)[0] == 403) == (can in dv_quyen.CO_SAN[r][2]):
                sai.append((p, r))
    ok('mỗi vai chỉ gọi được đúng phần của mình', not sai, sai)
    ok('kế toán chỉ xem', may['ke_toan'].get('dv/hm')[0] == 200 and all(not h['nut'] for h in may['ke_toan'].get('dv/hm')[1]['ds']) and may['ke_toan'].post('dv/hm/loi', id=i, nd='x')[0] == 403)


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
