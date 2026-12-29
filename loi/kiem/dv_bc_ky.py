"""Báo cáo quý, năm, cả hợp đồng gửi khách; báo cáo từng người theo tháng, quý, năm; kế hoạch cả hợp đồng; việc nhiều tầng trong kỳ. Soi kỹ: chỉ đưa điều khoản đã chia, không có tiền, không lộ chuyện nội bộ, đúng quyền."""
from kiem.dich_vu import ng, sua_khai

MAT, TIEN = 'BIMATNOIBO', '123456789'


def kiem(t):
    ok, ql, a, b, la, A, B = t.ok, t.ql, t.s1, t.s2, t.la, t.id1, t.id2
    from crm import core, dv_bc_nguoi as N, dv_bct as R, dv_bct_ky as Q, dv_ht as H, dv_ky_hd as HD
    luc, nay = core.bay_gio(), core.hom_nay()
    vai = lambda u, r: t.sql('UPDATE users SET role=? WHERE id=?', r, u)  # noqa: E731

    def chen(bang, **k):
        k = dict(created=luc, updated=luc) | k
        t.sql(f"INSERT INTO {bang}({','.join(k)}) VALUES({','.join('?' * len(k))})", *k.values())
        return t.sql(f'SELECT MAX(id) FROM {bang}')[0][0]
    for bang in ('dv_hm', 'dv_bai', 'dv_sx', 'dv_hd', 'dv_dk'):
        t.sql(f'DELETE FROM {bang}')
    hm = lambda ten, **k: chen('dv_hm', **(dict(ten=ten, lam_id=A, khach_duyet=1) | k))  # noqa: E731
    ky = lambda m=ql, **k: m.get('dv/bct/ky', **k)[1]  # noqa: E731
    ke = lambda m=ql, **k: m.get('dv/ke-ky', **k)[1]  # noqa: E731

    # ---------- Mã kỳ, chia kỳ ----------
    ok('phân biệt tháng và quý dù cùng dài 7', [R.loai_ky(k) for k in ('2026-12-28', '2026-12', '2026-Q4', '2026', 'HD-3', '2026-Q5', 'HD-0', 'x')] == ['tuan', 'thang', 'quy', 'nam', 'hd', '', '', ''])
    loai, ds = HD.chia('2026-11-15', '2027-05-10')
    ok('hợp đồng chia theo quý, cắt theo thời hạn', loai == 'quy' and [(c['ma'], c['tu'], c['den']) for c in ds] == [('2026-Q4', '2026-11-15', '2026-12-31'), ('2027-Q1', '2027-01-01', '2027-03-31'), ('2027-Q2', '2027-04-01', '2027-05-10')], ds)
    ok('hợp đồng quá dài thì chia theo năm', HD.chia('2020-01-01', '2029-12-31')[0] == 'nam')
    ok('gộp dòng "mục khác", cắt theo số dòng', Q._gon(['a', 'Và 3 mục khác', 'b', 'c'], 2) == ['a', 'b', 'Và 4 mục khác'])

    # ---------- Quyền, kỳ sai ----------
    ok('nhân viên và người chưa đăng nhập bị chặn', a.get('dv/bct/ky', loai='quy')[0] == 403 and a.post('dv/bct/ky/soan', loai='quy')[0] == 403 and la.get('dv/bct/ky', loai='quy')[0] == 401)
    ok('kỳ chưa tới, kỳ sai, loại sai thì báo', [ql.get('dv/bct/ky', **k)[0] for k in (dict(loai='quy', ky='2099-Q1'), dict(loai='quy', ky='2026-12'), dict(loai='nam', ky='0001'), dict(loai='tuan'), dict(loai='quy', ky='2026-Q9'), dict())] == [400] * 6)
    ok('chưa có hợp đồng thì trả rỗng, soạn thì báo', ky(loai='hd')['cac_hd'] == [] and ky(loai='hd')['bc'] is None and ql.post('dv/bct/ky/soan', loai='hd')[0] == 400 and ke(loai='hd')['ky'] == '' and ke(loai='hd')['ds'] == [])

    # ---------- Dữ liệu: quý trước, để mọi tháng đã hết ----------
    q0 = H.ma_ky('quy', core.cong_ngay(H.khoang(H.ma_ky('quy', nay))[0], -1))
    tu, den = H.khoang(q0)
    th = [H.ma_ky('thang', d) for d in (tu, core.cong_ngay(tu, 45), den)]
    t.sql('UPDATE users SET name=? WHERE id=?', 'Trần Thị Nhân Viên', A)
    kin = dict(vuong=MAT, tra=MAT, mo_ta=MAT, gio=7.5, han_goc='1999-09-09', khach_ten=MAT)
    hm('Trang chủ mới', tt=3, xong_luc=tu + 'T09:00:00', **kin)
    hm('Bộ ảnh do Trần Thị Nhân Viên chụp', tt=3, xong_luc=den + 'T23:00:00', **kin)
    hm(f'{MAT} nội bộ', tt=3, xong_luc=tu + 'T09:00:00', khach_duyet=0)
    hm('Chờ khách xem', tt=2, khach_han=ng(3))
    for i in range(30):
        hm(f'Bài nhỏ {i}', tt=3, xong_luc=core.cong_ngay(tu, 45) + 'T09:00:00')
    chen('dv_bai', ten='Bài cuối quý', kenh='in', tt=5, viet_id=B, ngay=den, dang_ngay=den)
    hd = chen('dv_hd', so='HD1', ten='Hợp đồng thử', tu=tu, den=ng(200), tt=1, tien=int(TIEN), chia=1)
    dk = lambda ten, **k: chen('dv_dk', **(dict(hd_id=hd, ten=ten, nhom='pham_vi', ben='hp', lam_id=A, chu_ky='thang', chia=1) | k))  # noqa: E731
    k1 = dk('Bài website', so='1', sl=8, don_vi='bài')
    dk(f'{MAT} chưa chia', so='2', sl=2, don_vi='video', chia=0)
    dk(f'Thanh toán {TIEN} đồng', nhom='thanh_toan', sl=5)
    dk('Ngân sách quảng cáo', sl=50, don_vi='triệu')
    dk('Tư vấn gói 5.000.000 đồng', so='5', sl=1, don_vi='buổi')
    for m, giao, nhan in ((th[0], 8, 8), (th[1], 6, None)):
        t.sql('INSERT INTO dv_dk_ky(dk_id,ky,giao,nhan,luc) VALUES(?,?,?,?,?)', k1, m, giao, nhan, luc)

    # ---------- Báo cáo quý ----------
    r = ql.post('dv/bct/ky/soan', loai='quy', ky=q0)
    d = ky(loai='quy', ky=q0)
    nd, chu = d['bc']['nd'], d['bc']['chu']
    ok('quý chia theo tháng dương lịch, việc nằm đúng tháng', r[0] == 200 and 'Trang chủ mới' in nd[f'xong_{th[0]}'] and 'Bộ ảnh do' in nd[f'xong_{th[2]}'] and 'Bài cuối quý' in nd[f'bai_{th[2]}'] and [k for k in nd if k.startswith('xong_')] == [f'xong_{m}' for m in th], nd)
    ok('tóm gọn có giới hạn dòng, ghi rõ phần còn lại', nd[f'xong_{th[1]}'].split('\n')[-1] == 'Và 10 mục khác' and nd[f'xong_{th[1]}'].count('\n') == 20, nd[f'xong_{th[1]}'])
    ok('cam kết cộng ba tháng, tháng chưa ghi thì nói chưa đủ số', '1 Bài website: cam kết 24 bài, đã giao 14 bài, đã nghiệm thu 8 bài, chưa đủ số các kỳ' in nd['hd'], nd['hd'])
    ok('không có số thì ghi chưa có số', 'cam kết 3 buổi, đã giao chưa có số, đã nghiệm thu chưa có số' in nd['hd'], nd['hd'])
    ok('điều khoản chưa chia, thanh toán, lượng tính bằng tiền không vào', len(nd['hd'].split('\n')) == 2 and 'Ngân sách' not in nd['hd'] and '5.000.000' not in nd['hd'] and TIEN not in str(d), nd['hd'])
    ok('không lộ chuyện nội bộ, tên nhân viên', MAT not in str(d) and 'Nhân Viên' not in chu and '1999' not in chu and '7.5' not in chu, chu)
    ok('đầu đề và các phần', chu.startswith(f'Báo cáo quý {q0[6:]}/{q0[:4]}') and all(s in chu for s in ('Cam kết hợp đồng', 'Chỉ số', 'Đang chờ anh chị', 'Kế hoạch quý tới', 'Duyệt: Chờ khách xem')), chu)
    ok('kỳ trước, kỳ sau', d['sau'] == H.ma_ky('quy', nay) and ky(loai='quy')['sau'] == '' and ky(loai='quy')['truoc'] == q0)
    t.sql('UPDATE dv_hd SET chia=0')
    ok('hợp đồng chưa chia thì không đưa cam kết vào', ql.post('dv/bct/lay-lai', id=d['bc']['id'], so=d['bc']['so'])[0] == 200 and ky(loai='quy', ky=q0)['bc']['nd']['hd'] == '' and 'Cam kết hợp đồng' not in ky(loai='quy', ky=q0)['bc']['chu'])
    t.sql('UPDATE dv_hd SET chia=1')
    d = ky(loai='quy', ky=q0)
    ql.post('dv/bct/lay-lai', id=d['bc']['id'], so=d['bc']['so'])

    # ---------- Sửa, duyệt, ghi đã gửi ----------
    d = ky(loai='quy', ky=q0)
    i = d['bc']['id']
    ok('sửa được, thiếu mục thì báo', ql.post('dv/bct/luu', id=i, so=d['bc']['so'], nd=d['bc']['nd'] | {'mo': 'Kính gửi anh chị'})[0] == 200 and ql.post('dv/bct/luu', id=i, so=d['bc']['so'] + 1, nd={'mo': 'x'})[0] == 400)
    vai(A, 'pho_ql')
    buoc = lambda m, viec, **k: m.post('dv/bct/buoc', id=i, so=ky(loai='quy', ky=q0)['bc']['so'], viec=viec, **k)  # noqa: E731
    ok('gửi duyệt, người khác duyệt, giữ nguyên văn', buoc(ql, 'gui')[0] == 200 and buoc(a, 'duyet', da_xem=True)[0] == 200 and ky(loai='quy', ky=q0)['duyet']['chu'] == ky(loai='quy', ky=q0)['bc']['chu'])
    ok('ghi đã gửi được với bản quý', ql.post('dv/bct/da-gui', id=i, lan=1, ngay=nay)[0] == 200 and ky(loai='quy', ky=q0)['da_gui'][0]['lan'] == 1 and 'quý' in ky(loai='quy', ky=q0)['tieu_de'])
    ok('bản tháng cùng quý vẫn riêng', ql.post('dv/bct/thang/soan', thang=th[2])[0] == 200 and ql.get('dv/bct/thang', thang=th[2])[1]['bc']['id'] != i)

    # ---------- Năm ----------
    n0 = q0[:4]
    ql.post('dv/bct/ky/soan', loai='nam', ky=n0)
    nd = ky(loai='nam', ky=n0)['bc']['nd']
    ok('năm chia theo quý, giới hạn 12 dòng', nd[f'xong_{q0}'].split('\n')[-1] == 'Và 20 mục khác' and [k[5:] for k in nd if k.startswith('xong_')] == [f'{n0}-Q{n}' for n in (1, 2, 3, 4)], nd)

    # ---------- Cả hợp đồng ----------
    ma = f'HD-{hd}'
    ok('soạn bản cả hợp đồng', ql.post('dv/bct/ky/soan', loai='hd')[0] == 200)
    d = ky(loai='hd')
    ok('bản hợp đồng: theo quý trong thời hạn, phần còn lại, tên hợp đồng đã chia, không tiền', d['ky'] == ma and f'xong_{q0}' in d['bc']['nd'] and 'Phần còn lại của hợp đồng' in d['bc']['chu'] and 'HD1: Hợp đồng thử' in d['bc']['chu'].split('\n')[0] and TIEN not in str(d) and MAT not in str(d), d['bc']['chu'])
    ok('chỉ số mỗi quý một dòng hoặc ghi chưa có số', d['bc']['nd']['so'] != '')
    vai(B, 'truong_nhom')  # xem cả dự án, lập kế hoạch, nhưng không có quyền Hợp đồng
    hid = d['bc']['id']
    ok('thiếu quyền Hợp đồng: không xem, soạn, sửa, duyệt, mở bản cũ của báo cáo hợp đồng', [r[0] for r in (b.get('dv/bct/ky', loai='hd'), b.post('dv/bct/ky/soan', loai='hd'), b.post('dv/bct/lay-lai', id=hid, so=1), b.post('dv/bct/luu', id=hid, so=1, nd={}), b.post('dv/bct/buoc', id=hid, so=1, viec='gui'), b.get('dv/bct/ban', id=hid, lan=1), b.post('dv/bct/da-gui', id=hid, lan=1))] == [403] * 7)
    r = b.get('dv/ke-ky', loai='hd')
    ok('thiếu quyền Hợp đồng: không đọc được tên hợp đồng ở Kế hoạch', r[0] == 403 and 'Hợp đồng thử' not in str(r) and 'Hợp đồng thử' not in str(ke(b, loai='quy')) and a.get('dv/ke-ky', loai='hd')[0] == 200, r)
    q1 = H.ma_ky('quy', nay)
    b.post('dv/bct/ky/soan', loai='quy', ky=q1)
    ok('người thiếu quyền soạn bản quý thì mục cam kết để trống', ky(b, loai='quy', ky=q1)['bc']['nd']['hd'] == '')
    d = ky(loai='quy', ky=q0)
    b.post('dv/bct/lay-lai', id=i, so=d['bc']['so'])
    ok('người thiếu quyền lấy lại số thì giữ mục cam kết cũ', ky(loai='quy', ky=q0)['bc']['nd']['hd'] == d['bc']['nd']['hd'] != '')
    vai(A, 'nv')
    ok('nhân viên không mở kế hoạch theo hợp đồng', a.get('dv/ke-ky', loai='hd')[0] == 403)

    # ---------- Kế hoạch cả hợp đồng ----------
    for bang in ('dv_hm',):
        t.sql(f'DELETE FROM {bang}')
    hm('Việc trong hạn', han=nay, dk_id=k1)
    hm('Việc quá hạn hợp đồng', han=ng(400))
    k = ke(loai='hd', ky=ma)
    ok('kế hoạch cả hợp đồng: đủ quý, đếm trong thời hạn, đối chiếu riêng hợp đồng đó', k['ky'] == ma and k['so']['tong'] == 1 == sum(c['tong'] for c in k['con']) and k['con'][0]['ma'] == q0 and k['con'][-1]['den'] == ng(200) and any(r['id'] == k1 and r['tong'] == 1 for r in k['hd']['dk']), k)
    hd2 = chen('dv_hd', ten='Hợp đồng hai', tu=ng(-10), tt=1)
    dk('Riêng bản hai', hd_id=hd2, sl=1)
    k2 = ke(loai='hd', ky=f'HD-{hd2}')
    ok('nhiều hợp đồng thì chọn được, thiếu ngày hết thì báo', len(k2['cac_hd']) == 2 and k2['thieu_den'] and k2['den'] == H.khoang(q1)[1] and [r['ten'] for r in k2['hd']['dk']] == ['Riêng bản hai'], k2)
    ok('hợp đồng không có, mã lạ thì báo', [ql.get('dv/ke-ky', loai='hd', ky=m)[0] for m in ('HD-999', 'abc', "HD-1' OR 1")] == [404] * 3)
    t.sql('UPDATE dv_hd SET tt=3 WHERE id=?', hd)
    d = ky(loai='hd', ky=ma)
    ok('hợp đồng đã hết thì đọc lại được bản cũ, không lấy số mới', d['bc'] and ql.post('dv/bct/lay-lai', id=hid, so=d['bc']['so'])[0] == 404 and ke(loai='hd')['cac_hd'] == [dict(ma=f'HD-{hd2}', ten='Hợp đồng hai')], d)

    # ---------- Nhiều tầng ----------
    t.sql('DELETE FROM dv_hm')
    xa, cap = ng(900), []
    for n in range(5):
        cap.append(hm(f'Tầng {n + 1}', nhom='Website' if not n else 'Video', han=nay if n == 4 else xa, cha_id=cap[-1] if cap else None))
    k = ke(loai='thang')
    ok('việc tầng 5 kéo đủ tổ tiên làm nền, đếm một, theo danh mục cao nhất', k['so']['tong'] == 1 and {h['id']: h.get('nen', False) for h in k['ds']} == {c: c != cap[4] for c in cap} and [(n['ten'], n['tong']) for n in k['nhom']] == [('Website', 1)], k)
    t.sql('UPDATE dv_hm SET cha_id=? WHERE id=?', cap[4], cap[0])
    ok('dữ liệu lỡ thành vòng vẫn trả lời', ql.get('dv/ke-ky', loai='thang')[0] == 200 and ke(loai='thang')['so']['tong'] == 1)
    t.sql('UPDATE dv_hm SET cha_id=NULL WHERE id=?', cap[0])
    t.sql('UPDATE dv_hm SET lam_id=? WHERE id=?', B, cap[2])
    ok('tổ tiên người xem không được thấy thì không lộ', 'Tầng 3' not in str(ke(a, loai='thang')) and ke(a, loai='thang')['so']['tong'] == 1)

    # ---------- Từng người ----------
    ok('kỳ của báo cáo từng người', N.khoang('thang', '2026-12-10')[1:] == ('2026-12-01', '2026-12-31', '2027-01-31') and N.khoang('quy', '2026-11-10')[1:] == ('2026-10-01', '2026-12-31', '2027-03-31') and N.khoang('nam', '2026-05-05')[1:] == ('2026-01-01', '2026-12-31', '2027-12-31'))
    t.sql('DELETE FROM dv_hm')
    for n in range(45):
        hm(f'Xong {n}', tt=3, xong_luc=luc)
    for loai in ('thang', 'quy', 'nam'):
        p = a.get('dv/bc-nguoi', ky=loai)[1]
        ok(f'{loai}: đếm đủ, danh sách có giới hạn, chỉ phần mình', len(p['nguoi']) == 1 and p['nguoi'][0]['phan']['xong']['so'] == 45 and len(p['nguoi'][0]['phan']['xong']['ds']) == N.DAI, p)
    ok('nhận xét tháng ghi riêng', a.post('dv/bc-nguoi', ky='thang', ngay=nay, nd='Ổn')[0] == 200 and a.get('dv/bc-nguoi', ky='thang')[1]['nguoi'][0]['ghi'] == 'Ổn' and a.get('dv/bc-nguoi', ky='quy')[1]['nguoi'][0]['ghi'] == '')


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
