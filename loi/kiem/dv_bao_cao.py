"""Báo cáo công việc theo người, báo cáo tháng gửi khách, thư soạn sẵn, tài liệu kỹ thuật: ai thấy gì, tuần trích từ tháng, không lộ chuyện nội bộ, địa chỉ nhận chỉ người lập kế hoạch thấy."""
import datetime as dt

from kiem.dich_vu import ng, sua_khai

MAT = 'BIMATNOIBO'


def kiem(t):
    ok, ql, a, b = t.ok, t.ql, t.s1, t.s2
    A, B = t.id1, t.id2
    from crm import core, dv_bc_nguoi as N, dv_bct as R, dv_bct_thang as T
    luc, nay = core.bay_gio(), core.hom_nay()
    vai = lambda u, r: t.sql('UPDATE users SET role=? WHERE id=?', r, u)  # noqa: E731

    def chen(bang, **k):
        k = dict(created=luc, updated=luc) | k
        t.sql(f"INSERT INTO {bang}({','.join(k)}) VALUES({','.join('?' * len(k))})", *k.values())
        return t.sql(f'SELECT MAX(id) FROM {bang}')[0][0]
    for bang in ('dv_hm', 'dv_sx', 'dv_bai'):
        t.sql(f'DELETE FROM {bang}')

    # ---------- Theo người ----------
    hm = lambda ten, **k: chen('dv_hm', **(dict(ten=ten, lam_id=A, khach_duyet=1) | k))  # noqa: E731
    hm('Xong hôm nay', tt=3, xong_luc=luc, han=ng(0))
    hm('Xong lâu rồi', tt=3, xong_luc=ng(-40) + 'T09:00:00')
    hm('Gửi hôm nay', tt=1, gui_luc=luc, han=ng(-1))
    hm('Đang trễ', han=ng(-2))
    hm('Vướng mà trễ', han=ng(-2), vuong='Chờ ảnh')
    hm('Mai phải xong', han=ng(1))
    hm('Còn xa', han=ng(60))
    hm('Đã bỏ', han=ng(1), bo=1)
    hm('Việc của B', lam_id=B, han=ng(60))
    chen('dv_sx', loai='video', ten='Video hai người', lam_id=A, lam2_id=B, tt=1, han=ng(60))
    chen('dv_bai', ten='Bài đã đăng', kenh='fb', tt=5, viet_id=B, ngay=nay, dang_ngay=nay)
    xem = lambda m=ql, **q: m.get('dv/bc-nguoi', **q)[1]  # noqa: E731
    ten = lambda d, u, p: {v['ten'] for v in next(n for n in d['nguoi'] if n['id'] == u)['phan'][p]['ds']}  # noqa: E731
    d = xem(a)
    ok('nhân viên chỉ thấy phần của mình, không cần quyền xem cả dự án', [n['id'] for n in d['nguoi']] == [A] and not d['het'] and d['ghi'] and 'Việc của B' not in str(d) and 'Bài đã đăng' not in str(d), d)
    ok('xếp đúng xong, gửi duyệt, trễ, vướng', ten(d, A, 'xong') == {'Xong hôm nay'} and ten(d, A, 'gui') == {'Gửi hôm nay'} and ten(d, A, 'tre') == {'Đang trễ', 'Vướng mà trễ'} and ten(d, A, 'vuong') == {'Vướng mà trễ'}, d)
    ok('việc kỳ sau tách khỏi việc đang làm', ten(d, A, 'toi') == {'Mai phải xong'} and ten(d, A, 'lam') == {'Còn xa', 'Video hai người'}, d)
    d = xem()
    ok('người xem cả dự án thấy cả đội, chia theo người', d['het'] and {A, B} <= {n['id'] for n in d['nguoi']} and ten(d, B, 'lam') == {'Việc của B'} and ten(d, B, 'xong') == {'Bài đã đăng'})
    t.sql("UPDATE dv_sx SET tt=3 WHERE ten='Video hai người'")
    ok('video qua bước duyệt kịch bản thì sang người dựng', 'Video hai người' in ten(xem(), B, 'lam') and 'Video hai người' not in ten(xem(), A, 'lam'), xem())
    ok('kỳ sau của thứ Sáu là tới thứ Hai, của tuần là tuần kế', N.khoang('ngay', '2026-12-25')[3] == '2026-12-28' and N.khoang('ngay', '2026-12-23')[3] == '2026-12-24' and N.khoang('tuan', '2026-12-23')[1:] == ('2026-12-21', '2026-12-27', '2027-01-03'))
    r = a.post('dv/bc-nguoi', ky='ngay', ngay=nay, nd='Đã gặp khách', user_id=B, id=B)
    ok('ghi nhận xét chỉ vào phần của mình', r[0] == 200 and [n['ghi'] for n in xem(a)['nguoi']] == ['Đã gặp khách'] and next(n for n in xem()['nguoi'] if n['id'] == B)['ghi'] == '' and 'Đã gặp khách' not in str(xem(b)) and t.sql('SELECT COUNT(*) FROM dv_bc_ghi')[0][0] == 1)
    ok('nhận xét ngày và tuần tách nhau', xem(a, ky='tuan')['nguoi'][0]['ghi'] == '')
    ok('kỳ chưa tới, quá cũ, quá dài, kỳ lạ thì báo', [a.post('dv/bc-nguoi', **(dict(ky='ngay', ngay=nay, nd='x') | k))[0] for k in (dict(ngay=ng(1)), dict(ngay=ng(-60)), dict(nd='x' * 2001), dict(ky='la'), dict(ngay='2026-13-01'))] == [400] * 5)
    a.post('dv/bc-nguoi', ky='ngay', ngay=nay, nd='')
    ok('xóa trắng nhận xét thì bỏ dòng', t.sql('SELECT COUNT(*) FROM dv_bc_ghi')[0][0] == 0)
    vai(A, 'ke_toan')
    ok('kế toán xem được cả đội, không ghi', xem(a)['het'] and not xem(a)['ghi'] and a.post('dv/bc-nguoi', ky='ngay', nd='x')[0] == 403)
    vai(A, 'nv')
    ok('chưa đăng nhập thì không xem được', t.la.get('dv/bc-nguoi')[0] == 401)

    # ---------- Báo cáo tháng ----------
    ok('tuần nằm trong đúng một tháng, theo ngày thứ Năm', T.cac_tuan('2026-12') == ['2026-11-30', '2026-12-07', '2026-12-14', '2026-12-21', '2026-12-28'] and T.cac_tuan('2027-01')[0] == '2027-01-04' and sum(len(T.cac_tuan(f'2026-{i:02d}')) for i in range(1, 13)) == 53)
    from crm import dv_suc as S
    ok('chỉ số của tuần lấy đúng tháng báo cáo có tuần đó, tháng chưa tới thì lấy tháng này', [S.thang_so(*v) for v in (('2026-04-27', '2026-12-31'), ('2026-06-29', '2026-07-09'), ('2026-06-29', '2026-06-30'), ('2026-12-28', '2027-01-01'))] == ['2026-04', '2026-07', '2026-06', '2026-12'] and R.thang_cua is S.thang_cua)
    t2 = (dt.date.fromisoformat(nay) - dt.timedelta(days=dt.date.fromisoformat(nay).weekday())).isoformat()
    thang = (dt.date.fromisoformat(R.thang_cua(t2) + '-15') - dt.timedelta(days=31)).isoformat()[:7]  # tháng trước: mọi tuần đã hết
    tuan = T.cac_tuan(thang)
    t.sql('UPDATE users SET name=? WHERE id=?', 'Trần Thị Nhân Viên', A)
    hm('Trang chủ mới', tt=3, xong_luc=tuan[1] + 'T09:00:00', link='https://example.com/trang')
    hm('Bộ ảnh do Trần Thị Nhân Viên chụp', tt=3, xong_luc=tuan[2] + 'T09:00:00', vuong=MAT, tra=MAT, mo_ta=MAT)
    hm(f'{MAT} nội bộ', tt=3, xong_luc=tuan[1] + 'T09:00:00', khach_duyet=0, chia=0)
    chen('dv_bai', ten='Bài tuần hai', kenh='in', tt=5, viet_id=B, ngay=tuan[1], dang_ngay=tuan[1])
    th = lambda m=ql: m.get('dv/bct/thang', thang=thang)[1]  # noqa: E731
    ok('nhân viên không xem, không soạn, không sửa danh sách nhận', a.get('dv/bct/thang')[0] == 403 and [a.post('dv/bct/' + u, thang=thang)[0] for u in ('thang/soan', 'thu', 'da-gui')] == [403] * 3)
    ok('tháng chưa tới, tháng sai thì báo', ql.get('dv/bct/thang', thang=ng(40)[:7])[0] == 400 and ql.post('dv/bct/thang/soan', thang='2026-13')[0] == 400)
    r = ql.post('dv/bct/thang/soan', thang=thang)
    d = th()
    nd = d['bc']['nd']
    ok('bản tháng chia theo tuần, việc nằm đúng tuần', r[0] == 200 and 'Trang chủ mới' in nd[f'xong_{tuan[1]}'] and 'Trang chủ mới' not in nd[f'xong_{tuan[2]}'] and 'Bài tuần hai' in nd[f'bai_{tuan[1]}'] and nd[f'xong_{tuan[0]}'] == R.TRONG['xong'], nd)
    ok('bản tháng không lộ chuyện nội bộ, tên nhân viên được thay', MAT not in str(d) and 'Nhân Viên' not in d['bc']['chu'] and 'Bộ ảnh do' in d['bc']['chu'], d['bc']['chu'])
    ok('bản chữ có đủ tuần, tiêu đề tháng', d['bc']['chu'].startswith(f'Báo cáo tháng {int(thang[5:])}/{thang[:4]}') and all(T._ten_tuan(w) + ': việc đã xong' in d['bc']['chu'] for w in tuan))
    buoc = lambda m, viec, **k: m.post('dv/bct/buoc', **(dict(id=th()['bc']['id'], so=th()['bc']['so'], viec=viec) | k))  # noqa: E731
    sua = {f'xong_{tuan[1]}': 'Trang chủ mới, đã chạy thử'}
    r = ql.post('dv/bct/luu', id=d['bc']['id'], so=d['bc']['so'], nd=nd | sua)
    ok('sửa bản tháng được, thiếu mục thì báo', r[0] == 200 and ql.post('dv/bct/luu', id=d['bc']['id'], so=th()['bc']['so'], nd={'mo': 'x'})[0] == 400, r)
    t.sql('UPDATE dv_bct SET tt=2 WHERE id=?', d['bc']['id'])  # chỉ bản tháng đã duyệt mới được trích
    ql.post('dv/bct/soan', ngay=tuan[1])
    w = ql.get('dv/bct', ngay=tuan[1])[1]
    ok('báo cáo tuần trích đúng phần của tuần trong báo cáo tháng, kể cả chỗ đã sửa', w['trich'] == thang and w['bc']['nd']['xong'] == sua[f'xong_{tuan[1]}'] and w['bc']['nd']['bai'] == nd[f'bai_{tuan[1]}'] and 'trích từ báo cáo tháng' in str(w['lich_su']), w)
    t.sql('UPDATE dv_bct SET lay_ngay=? WHERE id=?', tuan[1], d['bc']['id'])
    ok('bản tháng lấy số khi tuần chưa hết thì tuần tự lấy số mới', ql.get('dv/bct', ngay=tuan[1])[1]['trich'] == '')
    t.sql('UPDATE dv_bct SET lay_ngay=?,tt=0 WHERE id=?', nay, d['bc']['id'])
    ok('chưa duyệt thì chưa có bản để ghi đã gửi', ql.post('dv/bct/da-gui', id=d['bc']['id'], lan=1)[0] == 404)
    vai(A, 'pho_ql')
    buoc(ql, 'gui')
    r = buoc(a, 'duyet', da_xem=True)
    ok('gửi duyệt rồi người khác duyệt, giữ nguyên văn', r[0] == 200 and th()['duyet']['chu'] == th()['bc']['chu'] and th()['duyet']['lan'] == 1, r)

    # ---------- Danh sách nhận, đã gửi ----------
    r = ql.post('dv/bct/thu', to='Chị Mẫu: MAU@example.com\nmau2@example.com', cc='Anh Hai <hai@example.com>\nmau@example.com')
    d = th()
    ok('lưu Tới, Đồng gửi, bỏ địa chỉ trùng', r[0] == 200 and d['thu'] == {'to': [dict(ten='Chị Mẫu', email='mau@example.com'), dict(ten='', email='mau2@example.com')], 'cc': [dict(ten='Anh Hai', email='hai@example.com')]}, d.get('thu'))
    sai = ['khongphaiemail', 'a@b', 'a@example.com?bcc=x@example.com', 'a@example.com, b@example.com', 'a@example.com&cc=b', 'a"b@example.com', '@example.com', 'a@-example.com', '\n'.join(f'm{i}@example.com' for i in range(31))]
    ok('địa chỉ sai, chèn thêm tham số, quá nhiều thì không lưu gì', [ql.post('dv/bct/thu', to=s, cc='')[0] for s in sai] == [400] * len(sai) and th()['thu'] == d['thu'], [ql.post('dv/bct/thu', to=s, cc='') for s in sai])
    vai(B, 'ke_toan')
    ok('người chỉ xem không thấy địa chỉ nhận', b.get('dv/bct/thang', thang=thang)[0] == 200 and 'example.com' not in str(th(b).get('thu', '')) and 'thu' not in th(b))
    vai(B, 'nv')
    ok('danh sách nhận không lộ ở dữ liệu chung, nhật ký', 'mau2@example.com' not in str(a.get('meta')) and not t.sql("SELECT 1 FROM nhat_ky WHERE chi_tiet LIKE '%mau2@%'"))
    i = d['bc']['id']
    ok('ngày gửi ở tương lai, trước ngày duyệt thì báo', [ql.post('dv/bct/da-gui', id=i, lan=1, ngay=n)[0] for n in (ng(1), ng(-1), 'x')] == [400] * 3)
    r = ql.post('dv/bct/da-gui', id=i, lan=1, ngay=nay)
    ok('ghi đã gửi giữ ngày và người, chỉ ghi một lần', r[0] == 200 and th()['da_gui'] == [dict(lan=1, ngay=nay, boi=1)] and ql.post('dv/bct/da-gui', id=i, lan=1)[0] == 409, th()['da_gui'])
    ok('báo cáo tuần không ghi đã gửi ở đây', ql.post('dv/bct/da-gui', id=w['bc']['id'], lan=1)[0] == 400)

    # ---------- Tài liệu kỹ thuật ----------
    vai(A, 'nv')
    L = 'https://example.com/tl'
    luu = lambda m=ql, **k: m.post('dv/tl-kt', **(dict(ten='Bản vẽ cẩu trục', nhom='Cẩu trục', link=L, phien_ban='v2', ngay='2026-11-02') | k))  # noqa: E731
    r = luu()
    ds = lambda m=ql, **q: m.get('dv/tl-kt', **q)[1]  # noqa: E731
    ok('thêm tài liệu, mặc định chờ xác nhận', r[0] == 200 and ds()['ds'][0]['tt'] == 'cho' and ds()['ds'][0]['phien_ban'] == 'v2', r)
    luu(ten='Chứng chỉ thép', nhom='Cổng trục', tt='noi_bo', link='')
    luu(ten='Thông số cổng trục', nhom='Cổng trục', tt='cong_khai')
    ok('tìm không dấu, lọc nhóm, lọc phạm vi, phân trang', [r['ten'] for r in ds(q='ban ve')['ds']] == ['Bản vẽ cẩu trục'] and ds(nhom='Cổng trục')['tong'] == 2 and ds(tt='cong_khai')['tong'] == 1 and ds()['so'] == dict(cong_khai=1, noi_bo=1, cho=1) and len(ds(moi_trang=2, trang=2)['ds']) == 1 and ds()['nhom'] == ['Cẩu trục', 'Cổng trục'], ds())
    ok('sai thì báo', [luu(**k)[0] for k in (dict(ten=''), dict(link='javascript:alert(1)'), dict(tt='la'), dict(tt='cong_khai', link=''), dict(ngay='2026-02-30'))] == [400] * 5)
    m = ds()['ds'][0]
    ok('nhân viên xem được, không thêm, không bỏ', ds(a)['tong'] == 3 and not ds(a)['sua'] and luu(a)[0] == 403 and a.post('dv/tl-kt/bo', id=m['id'])[0] == 403)
    r = luu(id=m['id'], updated='2020-01-01T00:00:00')
    ok('người khác vừa sửa thì không ghi đè', r[0] == 409, r)
    ok('bỏ tài liệu, số đếm ở Kho tri thức theo', ql.post('dv/tl-kt/bo', id=m['id'])[0] == 200 and ql.post('dv/tl-kt/bo', id=m['id'])[0] == 404 and ql.get('dv/tri')[1]['so']['kt'] == 2)

    # ---------- Nhập bảng tài liệu ----------
    tep = 'Tên tài liệu,Thiết bị,Link,Phiên bản,Ngày,Trạng thái,Người giữ\nHướng dẫn vận hành,Tời,https://example.com/hd,v1,02/11/2026,Công khai,Anh Hai\nCatalogue cũ,Tời,,,,Công khai,\nThông số cổng trục,Cổng trục,,,,,\n'.encode()
    x = ql.goi('POST', '/api/dv/nhap/xem?bang=kt', raw=tep)[1]
    r = ql.post('dv/nhap', bang='kt', ds=[dict(v=k['v'], lan=k['lan']) for k in x['dong']], nguoi={})
    h = {k['ten']: k for k in ds(moi_trang=50)['ds']}
    ok('nhập bảng tài liệu: đã có thì bỏ qua, công khai mà chưa có link thì chờ xác nhận', r[0] == 200 and r[1]['moi'] == 2 and r[1]['trung'] == 1 and h['Hướng dẫn vận hành']['tt'] == 'cong_khai' and h['Hướng dẫn vận hành']['ngay'] == '2026-11-02' and h['Catalogue cũ']['tt'] == 'cho' and 'Người giữ: Anh Hai' in h['Hướng dẫn vận hành']['ghi_chu'], (r, h))


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
