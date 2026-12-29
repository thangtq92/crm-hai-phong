"""Quản lý dự án thay bảng Lark: bảng sản xuất nội dung, người hỗ trợ và giám sát, việc cha con, hoãn, lịch tháng, nhập bảng cũ."""
from kiem.dich_vu import ng, sua_khai

LINK = 'https://drive.example.com/x'


def kiem(t):
    ok, ql, a, b, la = t.ok, t.ql, t.s1, t.s2, t.la
    A, B = t.id1, t.id2

    def moi(m, duong, **k):
        st, r = m.post(duong, **k)
        ok(f'thêm được {duong}', st == 200 and r.get('id'), (st, r, k))
        return (r or {}).get('id')

    def ko(ten, kq, ma=(400, 403, 404, 409)):
        ok(ten, kq[0] in ma and kq[1].get('loi'), kq)

    _san_xuat(ok, moi, ko, ql, a, b, la, A, B)
    _vai(ok, moi, ko, ql, a, b, A, B)
    _nhap(ok, ko, t, ql, a, la, A)
    _theo_nganh(ok, moi, ko, ql, a, b, la, A)
    _nhap_cot(ok, t, ql)
    _danh_muc_dau(ok)


def _san_xuat(ok, moi, ko, ql, a, b, la, A, B):
    sx = lambda m, i, viec, **k: m.post('dv/sx/buoc', id=i, viec=viec, **k)  # noqa: E731
    mot = lambda m, i: m.get('dv/sx/mot', id=i)[1]  # noqa: E731
    ds = ql.get('dv/sx/loai')[1]['ds']
    ok('đủ 6 loại, loại nào cũng có một bước xong ở cuối và có lần duyệt', len(ds) == 6 and all([x['kieu'] for x in l['buoc']].count('xong') == 1 and l['buoc'][-1]['kieu'] == 'xong' and any(x['kieu'] == 'duyet' for x in l['buoc']) for l in ds), ds)
    ok('link phải nộp luôn là một ô của loại đó', all(not x['can'] or any(c['khoa'] == x['can'] and c['kieu'] == 'link' for c in l['cot']) for l in ds for x in l['buoc']))
    ko('chưa đăng nhập thì không xem được', la.get('dv/sx', loai='web'), (401,))
    i = moi(ql, 'dv/sx', loai='web', ten='Bài thử', lam_id=A, han=ng(3), nd={'tu_khoa': 'cầu trục'}, ma_gui='sx-1')
    ok('bấm hai lần chỉ ra một', ql.post('dv/sx', loai='web', ten='Bài thử', ma_gui='sx-1')[1]['id'] == i and ql.get('dv/sx', loai='web')[1]['tong'] == 1)
    for ten, k in (('loại lạ', dict(loai='x')), ('thiếu tên', dict(ten='')), ('ô lạ', dict(nd={'x': '1'})), ('link không phải http', dict(nd={'ban_viet': 'javascript:alert(1)'})), ('ngày ngược', dict(tu=ng(5), han=ng(1))), ('người lạ', dict(lam_id=99999)), ('người duyệt trùng người làm', dict(lam_id=A, duyet_id=A))):
        ko('mục sai bị chặn: ' + ten, ql.post('dv/sx', **{**dict(loai='web', ten='Sai'), **k}), (400,))
    ok('người làm thấy, người khác không', mot(a, i).get('ten') == 'Bài thử' and b.get('dv/sx/mot', id=i)[0] == 404 and b.get('dv/sx', loai='web')[1]['tong'] == 0)
    for ten, kq in (('sửa', b.post('dv/sx', id=i, ten='X')), ('chuyển bước', sx(b, i, 'toi')), ('ghi chú', b.post('dv/sx/loi', id=i, nd='x')), ('bỏ', b.post('dv/sx/bo', id=i))):
        ko(f'người ngoài không {ten} được', kq, (403, 404))
    ok('sang bước viết', sx(a, i, 'toi')[1] == {'tt': 1})
    ko('chưa có link bài thì không gửi duyệt được', sx(a, i, 'toi'), (400,))
    ok('có link thì gửi duyệt được', sx(a, i, 'toi', link=LINK)[1] == {'tt': 2} and mot(a, i)['nd']['ban_viet'] == LINK)
    ko('người làm không tự duyệt', sx(a, i, 'duyet'), (403, 409))
    m = mot(a, i)
    ko('link đã nộp thì khóa', a.post('dv/sx', id=i, ten='Bài thử', updated=m['updated'], nd={'ban_viet': LINK + '2'}), (409,))
    ok('nhân viên sửa không đổi được người làm', a.post('dv/sx', id=i, ten='Bài thử', updated=m['updated'], lam_id=B)[0] == 200 and mot(ql, i)['lam_id'] == A)
    ko('hai người cùng sửa thì bản cũ bị chặn', ql.post('dv/sx', id=i, ten='Đè', updated='2020-01-01T00:00:00'), (409,))
    ko('trả sửa phải ghi lý do', sx(ql, i, 'tra', nd=''), (400,))
    ok('trả sửa về bước viết, người làm thấy lý do', sx(ql, i, 'tra', nd='Thiếu số liệu nguồn')[1] == {'tt': 1} and mot(a, i)['tra'] == 'Thiếu số liệu nguồn')
    sx(a, i, 'toi')
    ko('ghi khách duyệt phải có bằng chứng', sx(ql, i, 'duyet', khach_ten='Chị M'), (400,))
    ko('ngày khách duyệt không ở tương lai', sx(ql, i, 'duyet', khach_ten='Chị M', khach_ngay=ng(2), link=LINK), (400,))
    ok('duyệt kèm khách đồng ý', sx(ql, i, 'duyet', khach_ten='Chị M', link=LINK, han=ng(1))[1] == {'tt': 3} and mot(ql, i)['khach_ten'] == 'Chị M' and mot(ql, i)['han'] == ng(1))
    ko('ngày hoàn thành không ở tương lai', sx(a, i, 'toi', link=LINK, xong_ngay=ng(1)), (400,))
    ok('đăng xong', sx(a, i, 'toi', link=LINK)[1] == {'tt': 4} and mot(a, i)['xong'] == 1 and mot(a, i)['xong_ngay'] == ng(0))
    ok('mở lại thì về bước viết, không còn xong, không còn khách duyệt', sx(ql, i, 'mo_lai', nd='Đổi số liệu')[1] == {'tt': 1} and mot(ql, i)['xong'] == 0 and mot(ql, i)['khach_ten'] == '')
    j = moi(ql, 'dv/sx', loai='web', ten='Trễ', han=ng(-2))
    d = ql.get('dv/sx', loai='web')[1]
    ok('ô đếm khớp', d['so']['tong'] == 2 and d['so']['tre'] == 1 and d['so']['chua'] == 1 and ql.get('dv/sx', loai='web', tt='tre')[1]['ds'][0]['id'] == j, d['so'])
    ko('chưa có người làm thì không chuyển bước', sx(ql, j, 'toi'), (400,))
    bang = ql.get('dv/sx/bang', loai='web')[1]['cot']
    ok('bảng theo bước khớp danh sách', sum(c['so'] for c in (bang.values() if isinstance(bang, dict) else bang)) == 2, bang)
    ok('tìm không dấu', ql.get('dv/sx', loai='web', q='bai thu')[1]['tong'] == 1 and ql.get('dv/sx', loai='case')[1]['tong'] == 0)
    v = moi(ql, 'dv/sx', loai='video', ten='Video', lam_id=A, lam2_id=B)
    for m, viec, k in ((a, 'toi', {}), (a, 'toi', dict(link=LINK)), (ql, 'duyet', {}), (b, 'toi', dict(link=LINK)), (ql, 'duyet', {}), (b, 'toi', dict(link=LINK))):
        st = sx(m, v, viec, **k)
        ok('video đi đủ chuỗi, duyệt hai lần', st[0] == 200, st)
    ok('video đã đăng', mot(ql, v)['xong'] == 1)
    ok('nhân viên tự thêm thì tự là người làm', mot(a, moi(a, 'dv/sx', loai='tin', ten='Tin', lam_id=B))['lam_id'] == A)
    ok('quản lý bỏ được, bỏ rồi không còn hiện', ql.post('dv/sx/bo', id=j)[0] == 200 and ql.get('dv/sx', loai='web')[1]['tong'] == 1)


def _vai(ok, moi, ko, ql, a, b, A, B):
    h = moi(ql, 'dv/hm', ten='Việc lớn', lam_id=A, han=ng(5), khach_duyet=False)
    ok('chưa là người hỗ trợ thì không thấy', b.get('dv/hm/mot', id=h)[0] == 404)
    c = moi(ql, 'dv/hm', ten='Việc con', lam_id=A, han=ng(4), khach_duyet=False, cha_id=h, ho_tro=[B, A], gs=B)
    d = ql.get('dv/hm/mot', id=c)[1]
    ok('ghi đủ hỗ trợ, giám sát, việc cha; người làm không lặp ở hỗ trợ', d['ho_tro'] == [B] and d['gs'] == B and d['cha'] == {'id': h, 'ten': 'Việc lớn'}, d)
    ok('việc cha thấy việc con', [x['id'] for x in ql.get('dv/hm/mot', id=h)[1]['con']] == [c])
    k = b.get('dv/hm/mot', id=c)
    ok('người hỗ trợ thấy và ghi chú được, không gửi duyệt thay, không thấy việc cha ngoài phần mình', k[0] == 200 and 'gui' not in k[1]['nut'] and k[1]['cha'] is None and b.post('dv/hm/buoc', id=c, viec='gui', nd='đã làm xong')[0] in (403, 404, 409), k)
    ok('việc con có việc con của nó', ql.post('dv/hm', ten='Cháu', cha_id=c, khach_duyet=False)[0] == 200)
    ko('không tự làm cha của mình', ql.post('dv/hm', id=h, ten='Việc lớn', lam_id=A, han=ng(5), khach_duyet=False, cha_id=h), (400,))
    ql.post('dv/hm', id=c, ten='Việc con', lam_id=A, han=ng(4), khach_duyet=False)
    ok('sửa mà không gửi các ô mới thì giữ nguyên', ql.get('dv/hm/mot', id=c)[1]['ho_tro'] == [B])
    g = ql.get('dv/hm', gom='cha')[1]
    ok('gom theo việc cha đủ số', sum(x['tong'] for x in g['gom']) == g['so']['tong'] and any(str(x['id']) == str(h) and x['ten'] == 'Việc lớn' for x in g['gom']), g['gom'])
    # hoãn
    ko('nhân viên không hoãn được', a.post('dv/hm/hoan', id=c, nd='Khách bận họp', han=ng(9)), (403,))
    ko('hoãn phải có lý do', ql.post('dv/hm/hoan', id=c, nd='', han=ng(9)), (400,))
    ko('ngày làm lại phải sau hôm nay', ql.post('dv/hm/hoan', id=c, nd='Khách bận họp', han=ng(0)), (400,))
    ok('hoãn được', ql.post('dv/hm/hoan', id=c, nd='Khách bận họp', han=ng(9))[0] == 200)
    d = ql.get('dv/hm/mot', id=c)[1]
    ok('hoãn: hạn mới là ngày làm lại, lọc ra được', d['hoan'] == 'Khách bận họp' and d['han'] == ng(9) and [x['id'] for x in ql.get('dv/hm', tt='hoan')[1]['ds']] == [c] and ql.get('dv/hm')[1]['so']['hoan'] == 1, d)
    ok('làm tiếp', ql.post('dv/hm/hoan', id=c, tiep=True)[0] == 200 and not ql.get('dv/hm/mot', id=c)[1]['hoan'])
    ql.post('dv/hm/hoan', id=c, nd='Khách bận họp', han=ng(9))
    ok('gửi duyệt thì hết hoãn', a.post('dv/hm/buoc', id=c, viec='gui', nd='đã làm xong')[0] == 200 and not ql.get('dv/hm/mot', id=c)[1]['hoan'])
    # lịch
    thang = ng(9)[:7]
    l = ql.get('dv/lich-viec', thang=thang)[1]
    ok('lịch tháng có việc đúng ngày hạn', any(x['id'] == c and x['han'] == ng(9) for x in l['ds']) and l['tu'] <= thang + '-01' <= l['den'] and all(l['tu'] <= x['han'] <= l['den'] for x in l['ds']), (l['tu'], l['den']))
    ok('lịch của nhân viên chỉ có phần mình', {x['id'] for x in b.get('dv/lich-viec', thang=thang)[1]['ds']} == {c})
    ko('tháng sai', ql.get('dv/lich-viec', thang='2026-13'), (400,))
    ql.post('dv/hm/bo', id=h)
    ok('bỏ việc cha thì việc con đứng riêng', ql.get('dv/hm/mot', id=c)[1]['cha'] is None and ql.get('dv/hm/mot', id=c)[0] == 200)


def _nhap(ok, ko, t, ql, a, la, A):
    xem = lambda m, bang, s: m.goi('POST', '/api/dv/nhap/xem?bang=' + bang, raw=s if isinstance(s, bytes) else s.encode('utf-8-sig'))  # noqa: E731
    ten_a = t.sql('SELECT name FROM users WHERE id=?', A)[0][0]
    csv = ('Nội dung công việc,Hạng mục,Người phụ trách,Bắt đầu,Kết thúc,Tiến độ,Các mục mẹ,Link & file đính kèm,Cột riêng\n'
           f'Con nhập,Website,{ten_a},01/12/2026,{ng(6)},Đang làm,Cha nhập,{LINK} ban-ve.pdf,giữ lại\n'
           f'Cha nhập,Website,Người Lạ,01/12/2026,20/12/2026,Hoàn thành,,,\n'
           f'"Dấu phẩy, ""nháy""",Video,{ten_a},,,Tạm hoãn,,,\n,,,,,,,,\n')
    ko('nhân viên không nhập được', xem(a, 'hm', csv), (403,))
    ko('chưa đăng nhập không nhập được', xem(la, 'hm', csv), (401,))
    truoc = ql.get('dv/hm')[1]['tong']
    st, d = xem(ql, 'hm', csv)
    ok('xem trước đọc đủ, không ghi gì', st == 200 and d['moi'] == 3 and d['trung'] == 0 and ql.get('dv/hm')[1]['tong'] == truoc, d)
    ok('tên khớp tự chọn, tên lạ để trống', {n['ten']: n['id'] for n in d['nguoi']} == {ten_a: A, 'Người Lạ': None}, d['nguoi'])
    gui = lambda bang, d, **k: ql.post('dv/nhap', bang=bang, ds=[{'v': r['v'], 'lan': r['lan']} for r in d['dong'] if not r['trung']], nguoi={n['ten']: n['id'] or '' for n in d['nguoi']}, **k)  # noqa: E731
    kq = gui('hm', d)
    ok('ghi được', kq[0] == 200 and kq[1]['moi'] == 3 and kq[1]['chua_giao'] == 0, kq)
    mot = lambda ten: ql.get('dv/hm/mot', id=ql.get('dv/hm', q=ten)[1]['ds'][0]['id'])[1]  # noqa: E731
    con, cha, nhay = mot('Con nhập'), mot('Cha nhập'), mot('Dấu phẩy')
    ok('việc con gắn đúng việc cha, có người, có link', con['cha'] and con['cha']['ten'] == 'Cha nhập' and con['lam_id'] == A and con['link'] == LINK, con)
    ok('cột không hiểu và tên tệp giữ ở mô tả', 'Cột riêng: giữ lại' in con['mo_ta'] and 'ban-ve.pdf' in con['mo_ta'], con['mo_ta'])
    ok('việc đã xong giữ trạng thái, tên lạ ghi lại', cha['tt'] == 3 and 'Người Lạ' in cha['mo_ta'] and (cha.get('xong_luc') or '').startswith('2026-12-20'), cha)
    ok('chưa có hạn vẫn giao đúng người, hoãn được nhận ra', nhay['lam_id'] == A and not nhay['han'] and nhay['hoan'] and nhay['ten'] == 'Dấu phẩy, "nháy"', nhay)
    d2 = xem(ql, 'hm', csv)[1]
    ok('nhập lại không sinh trùng', d2['moi'] == 0 and d2['trung'] == 3 and ql.post('dv/nhap', bang='hm', ds=[{'v': r['v'], 'lan': r['lan']} for r in d2['dong']], nguoi={})[1] == {'moi': 0, 'trung': 3, 'chua_giao': 0, 'cap_nhat': 0}, d2)
    web = f'Bài viết;Từ khóa main;Người viết bài;Ngày nộp;Trạng thái duyệt;Link bài viết\nBài nhập;cẩu trục;{ten_a};{ng(4)};Chờ duyệt;{LINK}\n'
    st, d = xem(ql, 'web', web)
    ok('bảng website, ngăn bằng chấm phẩy', st == 200 and d['moi'] == 1, d)
    ok('ghi vào bảng sản xuất', gui('web', d)[0] == 200)
    w = ql.get('dv/sx', loai='web', q='Bài nhập')[1]['ds'][0]
    ok('đúng bước chờ duyệt', w['cho'] and w['lam_id'] == A and w['nd'].get('tu_khoa') == 'cẩu trục', w)
    st, d = xem(ql, 'bai', f'Tên bài,Kênh,Ngày đăng,Trạng thái\nBài mạng,LinkedIn,{ng(-3)},Đã đăng\n')
    ok('nhập bài mạng xã hội', st == 200 and gui('bai', d)[0] == 200 and ql.get('dv/bai', q='Bài mạng')[1]['ds'][0]['kenh'] == 'in', d)
    from crm.api_nhap import bang_xlsx
    st, d = xem(ql, 'tu_lieu', bang_xlsx([['Dự án', 'Ngành', 'Trạng thái'], ['Dự án mẫu', 'Cảng', '']]))
    ok('đọc được tệp Excel', st == 200 and d['moi'] == 1 and gui('tu_lieu', d)[0] == 200 and ql.get('dv/sx', loai='tu_lieu')[1]['tong'] == 1, d)
    for ten, s in (('rỗng', b''), ('không có cột tên', 'a,b\n1,2\n'), ('nhị phân', b'\x00\x01\x02\xff'), ('zip hỏng', b'PK\x03\x04hong')):
        ko('tệp sai bị chặn: ' + ten, xem(ql, 'hm', s), (400,))
    ko('bảng lạ', xem(ql, 'x', csv), (400,))
    ko('một dòng sai thì cả loạt không ghi', ql.post('dv/nhap', bang='hm', ds=[{'v': {'ten': 'Nửa chừng'}}, {'v': {'ten': ''}}], nguoi={}), (400,))
    ok('không còn sót dòng nào', ql.get('dv/hm', q='Nửa chừng')[1]['tong'] == 0)
    ko('quá số dòng một lần', ql.post('dv/nhap', bang='hm', ds=[{'v': {'ten': 'x'}}] * 51, nguoi={}), (400,))


def _theo_nganh(ok, moi, ko, ql, a, b, la, A):
    lay = lambda m=ql, **k: m.get('dv/sx/nganh', **{'loai': 'case', **k})  # noqa: E731
    for i, (n, k) in enumerate((('Xi măng', dict(han=ng(-2), lam_id=A)), ('Xi măng', {}), ('xi mang', {}), ('Thép', {}), ('', {}))):
        moi(ql, 'dv/sx', loai='case', ten=f'Case {i}', nd={'nganh': n}, **k)
    d = lay()[1]
    ok('gom theo ngành: khác hoa thường, dấu vẫn một ngành, chưa ghi nằm cuối', [(g['ten'], g['tong'], g['xong'], g['tre'], len(g['ds'])) for g in d['gom']] == [('Thép', 1, 0, 0, 1), ('Xi măng', 3, 0, 1, 3), ('', 1, 0, 0, 1)], d['gom'])
    ok('cộng các ngành bằng tổng', sum(g['tong'] for g in d['gom']) == d['so']['tong'] == 5 and d['con'] == 0)
    ok('ô lọc có đủ ngành kèm số', [(n['ten'], n['so']) for n in d['nganh']] == [('Thép', 1), ('Xi măng', 3), ('', 1)], d['nganh'])
    ok('lọc ngành ở cả ba cách xem', ql.get('dv/sx', loai='case', nganh='XI MĂNG')[1]['tong'] == 3 and sum(c['so'] for c in ql.get('dv/sx/bang', loai='case', nganh='xi mang')[1]['cot'].values()) == 3 and len(lay(nganh='xi mang')[1]['gom']) == 1)
    ok('lọc mục chưa ghi ngành', ql.get('dv/sx', loai='case', nganh='-')[1]['tong'] == 1 and ql.get('dv/sx', loai='case', nganh='không có')[1]['tong'] == 0)
    ok('lấy tiếp một ngành', [len(g['ds']) for g in lay(nganh='xi mang', tu=2)[1]['gom']] == [1] and lay(nganh='xi mang', tu=2)[1]['gom'][0]['tong'] == 3)
    ok('nhân viên chỉ thấy ngành ở phần của mình', [(g['ten'], g['tong']) for g in lay(a)[1]['gom']] == [('Xi măng', 1)] and lay(b)[1]['gom'] == [] and lay(b)[1]['nganh'] == [])
    ok('gợi ý ngành theo phần được thấy', 'Thép' in ql.get('dv/sx/loai')[1]['nganh'] and 'Thép' not in b.get('dv/sx/loai')[1]['nganh'])
    ko('loại không có ô ngành thì không gom được', lay(loai='web'), (400,))
    ko('chưa đăng nhập', lay(la), (401,))
    i = moi(ql, 'dv/sx', loai='tu_lieu', ten='Dự án có ô chọn', nd={'ky_thuat_tt': 'đã có', 'hien_truong_tt': 'Không thể thu thập', 'ky_thuat': LINK})
    nd = ql.get('dv/sx/mot', id=i)[1]['nd']
    ok('ô chọn lưu đúng chữ khai', nd['ky_thuat_tt'] == 'Đã có' and nd['hien_truong_tt'] == 'Không thể thu thập', nd)
    ko('ô chọn ngoài danh sách bị chặn', ql.post('dv/sx', loai='tu_lieu', ten='Sai', nd={'ky_thuat_tt': 'Có lẽ'}), (400,))
    ql.post('dv/sx/bo', id=i)


def _nhap_cot(ok, t, ql):
    from crm.api_nhap import bang_xlsx

    def nhap(bang, *dong):
        st, d = ql.goi('POST', '/api/dv/nhap/xem?bang=' + bang, raw=bang_xlsx([list(r) for r in dong]))
        kq = ql.post('dv/nhap', bang=bang, ds=[{'v': r['v'], 'lan': r['lan']} for r in d['dong']], nguoi={})
        ok(f'nhập được bảng {bang}', st == 200 and kq[0] == 200 and kq[1]['moi'] == len(dong) - 1, (d, kq))
    nhap('tu_lieu', ('Nhóm dự án', 'Tên dự án', 'Dữ liệu kỹ thuật', 'Trạng thái (Tài liệu kỹ thuật)', 'Tư Liệu Hiện Trường (Source)', 'Trạng thái (Source)', 'Tư Liệu Marketing'),
         ('Xi măng', 'Dự án một', LINK + '1', 'Đã có', LINK + '2', 'Đã thu thập', LINK + '3'), ('Cảng', 'Dự án hai', '', 'Không có', '', 'Chưa thu thập', ''), ('Cảng', 'Dự án ba', '', 'Hỏi lại', '', '', ''))
    m = {s['ten']: s for s in ql.get('dv/sx', loai='tu_lieu', q='Dự án')[1]['ds']}
    s1, s2, s3 = (ql.get('dv/sx/mot', id=m[f'Dự án {k}']['id'])[1] for k in ('một', 'hai', 'ba'))
    ok('tư liệu: đủ ngành, hai trạng thái, ba link', s1['nd'] == {'nganh': 'Xi măng', 'ky_thuat': LINK + '1', 'ky_thuat_tt': 'Đã có', 'hien_truong': LINK + '2', 'hien_truong_tt': 'Đã thu thập', 'marketing': LINK + '3'}, s1['nd'])
    ok('đã thu thập thì chờ kiểm, không tự thành dùng được', s1['tt'] == 2 and not s1['xong'] and s2['tt'] == 0, (s1['tt'], s2['tt']))
    ok('trạng thái lạ giữ ở ghi chú', 'ky_thuat_tt' not in s3['nd'] and 'Trạng thái (Tài liệu kỹ thuật): Hỏi lại' in s3['ghi_chu'], s3)
    nhap('hm', ('Nhóm dự án', 'Hạng mục', 'Nội dung công việc', 'Đánh giá'), ('Xây dựng Website', 'Trang thiết bị', 'Kế hoạch một', 'Phê duyệt'), ('Xây dựng Website', 'Trang thiết bị', 'Kế hoạch hai', 'Không phê duyệt'))
    h1, h2 = (ql.get('dv/hm/mot', id=ql.get('dv/hm', q=q)[1]['ds'][0]['id'])[1] for q in ('Kế hoạch một', 'Kế hoạch hai'))
    ok('kế hoạch: danh mục lấy từ Hạng mục, Nhóm dự án giữ ở mô tả', h1['nhom'] == 'Trang thiết bị' and 'Nhóm dự án: Xây dựng Website' in h1['mo_ta'], h1)
    ok('Đánh giá: Phê duyệt là xong, Không phê duyệt là cần sửa', h1['tt'] == 3 and h2['tt'] != 3 and h2['tra'], (h1['tt'], h2['tt']))


def _danh_muc_dau(ok):
    """Mở bản mới trên kho đã có hạng mục: danh mục khai báo đứng trước, loại đang dùng theo sau, chỉ nạp một lần."""
    import sqlite3

    from crm import dich_vu, dv_danh_muc
    from crm.core import bo_dau
    db = sqlite3.connect(':memory:')
    db.row_factory = sqlite3.Row
    db.create_function('bo_dau', 1, bo_dau)
    db.executescript("CREATE TABLE settings(key TEXT PRIMARY KEY, value TEXT); CREATE TABLE dv_dm(id INTEGER PRIMARY KEY, ten TEXT, cha_id INTEGER, thu_tu INTEGER DEFAULT 0, bo INTEGER DEFAULT 0); CREATE TABLE dv_hm(nhom TEXT, bo INTEGER DEFAULT 0);"
                     "INSERT INTO dv_hm(nhom) VALUES('Loại cũ'),('Loại cũ'),('Khác'),('nhóm b')")
    cu, dich_vu.C = dich_vu.C, {**dich_vu.C, 'nhom': ['Nhóm B', 'Nhóm A']}
    try:
        dv_danh_muc.tao_san(db)
        dich_vu.C['nhom'].append('Thêm sau')
        dv_danh_muc.tao_san(db)
    finally:
        dich_vu.C = cu
    ok('danh mục lần đầu đúng thứ tự khai, giữ loại cũ, không trùng, không nạp lại', [d['ten'] for d in dv_danh_muc.doc(db)] == ['Nhóm B', 'Nhóm A', 'Loại cũ', 'Khác'], dv_danh_muc.doc(db))


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
