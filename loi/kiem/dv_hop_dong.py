"""Hợp đồng của dự án Dịch vụ: cây hợp đồng, phụ lục thay điều khoản, cam kết từng kỳ, nghiệm thu, đợt thanh toán, hạn báo trước, quyền và chống ghi trùng."""
import datetime as dt

from kiem.dich_vu import ng, sua_khai

GET = 'dv/hd dv/hd/mot dv/hd/chon dv/dk dv/dk/mot dv/dk/ky dv/dk/ky/mot dv/dot'.split()
POST = 'dv/hd dv/hd/tt dv/hd/ra dv/hd/bo dv/hd/loi dv/hd/chia dv/dk dv/dk/loat dv/dk/bo dv/dk/loi dv/dk/ky dv/dk/ky/loat dv/dot dv/dot/xong dv/dot/bo'.split()


def _thuan(ok):
    """Luật tính một ô, với ngày cố định."""
    from crm import dv_hd_ky as K
    d = dict(id=1, bd='2026-01-01', kt='', han='', sl=10, ben='hp', chu_ky='thang')
    r = dict(dk_id=1, cam=None, giao=None, nhan=None, bang='', ghi_chu='', dt_id=None, dt_ten=None, luc='2026-02-02 08:00:00', nhan_luc='')

    def o(nay, ky='2026-01', d2=None, **k):
        return K.o_ky(d | (d2 or {}), ky, r | k if k else None, nay)
    for ten, a, tt in (('kỳ qua chưa ghi thì không coi là 0', o('2026-02-01'), 'chua_ghi'), ('thiếu', o('2026-02-01', giao=7), 'thieu'), ('đủ mà chưa ai nghiệm thu thì vẫn chờ', o('2026-12-31', giao=10), 'cho_nt'), ('nghiệm thu một phần vẫn chờ', o('2026-02-01', giao=10, nhan=6), 'cho_nt'),
                       ('nghiệm thu đủ', o('2026-02-01', giao=10, nhan=10), 'xong'), ('tháng không cam kết', o('2026-02-01', cam=0), 'khong'), ('tháng chưa tới', o('2025-12-31'), 'toi'), ('đang làm, đã đủ', o('2026-01-10', giao=10), 'du'), ('không có khối lượng, đã làm', o('2026-02-01', d2={'sl': None}, giao=1), 'cho_nt')):
        ok('ô kỳ: ' + ten, a['tt'] == tt, a)
    a = o('2026-01-16', giao=4)
    ok('ô kỳ này so khối lượng với thời gian đã qua', a['dung'] == 40 and a['tg'] == 52 and a['muc'] == 'cam', a)
    ok('đầu kỳ chưa làm được gì thì chưa báo chậm', o('2026-01-01', giao=0)['muc'] == 'la' and o('2026-01-01')['muc'] == 'xam')
    ok('làm vượt được đánh dấu', o('2026-02-01', giao=12)['vuot'] == 2)
    ok('chờ nghiệm thu quá 7 ngày làm việc mới nhắc', not o('2026-02-10', giao=10)['lau'] and o('2026-02-12', giao=10)['lau'], [K.ngay_lam('2026-02-02', x) for x in ('2026-02-10', '2026-02-12')])
    cu, moi = d | dict(id=1, kt='2026-12-31', thay_tu='2026-03-15', thay_boi=2, sl=10), d | dict(id=2, bd='2026-03-15', kt='2026-12-31', thay_tu='', thay_boi=None, sl=20)
    ch = [moi, cu]
    ok('phụ lục hiệu lực giữa tháng: tháng đó theo bản cũ, tháng sau theo bản mới', [K.ban_cua(ch, k)['sl'] for k in ('2026-02', '2026-03', '2026-04')] == [10, 10, 20] and K.ban_cua(ch, '2025-12') is None and K.ban_cua(ch, '2027-01') is None)
    ok('số lẻ, số nghìn hiện đúng kiểu Việt', [K.gon(n) for n in (10, 2.5, 1200, 0)] == ['10', '2,5', '1.200', '0'], [K.gon(n) for n in (10, 2.5, 1200, 0)])


def kiem(t):
    ok, ql, a, b, la, A = t.ok, t.ql, t.s1, t.s2, t.la, t.id1
    from crm import dv_ht as H
    _thuan(ok)

    def moi(duong, m=ql, **k):
        st, r = m.post(duong, **k)
        ok(f'thêm được {duong}', st == 200 and r.get('id'), (st, r, k))
        return (r or {}).get('id')

    def ko(ten, kq, ma=(400,)):
        ok(ten, kq[0] in ma and kq[1].get('loi'), kq)

    def sua(m, duong, i, **k):
        r = m.get(duong + '/mot', id=i)[1]
        return m.post(duong, **{**r, **k})

    def vai(role):
        ql.post('nhan_vien/luu', name=role, username=role.replace('_', ''), role=role, active=True, password=t.mk)
        m = type(ql)(t.port)
        ok(f'đăng nhập vai {role}', m.post('login', username=role.replace('_', ''), password=t.mk)[0] == 200)
        return m
    cmo, dp, kt = vai('cmo'), vai('dieu_phoi'), vai('ke_toan')
    t.sql("INSERT INTO dv_dt(ten,vai,created,updated) VALUES('Người khách','duyet','2026-01-01','2026-01-01')")
    kh = t.sql('SELECT id FROM dv_dt')[0][0]
    nay = dt.date.today()
    thang = [H.ma_ky('thang', nay.isoformat())]
    while len(thang) < 5:  # thang[0] là tháng này, thang[1] là tháng trước
        thang.append(H.ma_ky('thang', (dt.date.fromisoformat(thang[-1] + '-01') - dt.timedelta(1)).isoformat()))
    dau = [m + '-01' for m in thang]
    mu = lambda m=ql: ' | '.join(v['chu'] for v in m.get('dv/hd')[1]['mu'])

    # ---------- Trống ----------
    ok('chưa có gì thì các đường đọc vẫn chạy', all(ql.get(p)[0] == 200 for p in ('dv/hd', 'dv/hd/chon', 'dv/dk', 'dv/dk/ky', 'dv/dot')))
    ok('đang làm mà chưa ghi hợp đồng thì báo', 'chưa ghi hợp đồng nào' in mu(), mu())

    # ---------- Hợp đồng ----------
    g = dict(ten='Hợp đồng khung', so='01', ky=dau[3], tu=dau[3], den=ng(50), bao_truoc=30, tien='120.000.000', link='https://vidu.vn/hd', lam_id=t.id1)
    h1 = moi('dv/hd', **g, ma_gui='hd-1')
    ok('bấm lại cùng mã gửi không sinh hợp đồng thứ hai', ql.post('dv/hd', **g, ma_gui='hd-1')[1]['id'] == h1 and ql.get('dv/hd')[1]['tong'] == 1)
    h = ql.get('dv/hd/mot', id=h1)[1]
    ok('mặc định là nháp, nội bộ', h['tt'] == 0 and h['chia'] == 0 and h['tien'] == 120_000_000 and h['con'] is None, h)
    for ten, k in (('thiếu tên', dict(ten='')), ('ngày ngược', dict(tu=ng(5), den=ng(1))), ('link lạ', dict(link='javascript:alert(1)')), ('loại lạ', dict(loai='x')), ('phụ lục không có hợp đồng gốc', dict(loai='pl')), ('báo trước âm', dict(bao_truoc=-1)), ('tiền là chữ', dict(tien='nhiều'))):
        ko('hợp đồng sai bị chặn: ' + ten, ql.post('dv/hd', **{**g, **k}))
    p1 = moi('dv/hd', loai='pl', cha_id=h1, ten='Phụ lục 1', tu=dau[1])
    ko('phụ lục không gắn vào phụ lục', ql.post('dv/hd', loai='pl', cha_id=p1, ten='Phụ lục của phụ lục'))
    ko('phụ lục không hiệu lực trước hợp đồng gốc', ql.post('dv/hd/tt', id=p1, tt=1))
    ok('nháp sang hiệu lực không cần lý do', ql.post('dv/hd/tt', id=h1, tt=1)[0] == 200)
    ko('tạm dừng phải có lý do', ql.post('dv/hd/tt', id=h1, tt=2))
    ko('hợp đồng đã hiệu lực, đổi ngày hết phải có lý do', sua(ql, 'dv/hd', h1, den=ng(200)))
    ok('đổi có lý do thì được, lịch sử ghi cũ và mới', sua(ql, 'dv/hd', h1, den=ng(40), ly_do='Gõ nhầm ngày')[0] == 200 and any('Ngày hết' in s['nd'] and 'Gõ nhầm' in s['nd'] for s in ql.get('dv/hd/mot', id=h1)[1]['lich_su']))
    h = ql.get('dv/hd', loc='sap')[1]
    ok('nhắc theo hạn báo trước, không theo ngày hết', h['tong'] == 1 and (h['ds'][0]['con'], h['ds'][0]['con_het'], h['ds'][0]['nhac']) == (10, 40, 30), h['ds'])
    cu = ql.get('dv/hd/mot', id=h1)[1]
    t.sql("UPDATE dv_hd SET updated='2020-01-01 00:00:00' WHERE id=?", h1)
    ko('hai người cùng sửa hợp đồng: báo có bản mới', ql.post('dv/hd', **{**cu, 'ghi_chu': 'x'}), (409,))
    ok('hợp đồng chưa có phạm vi thì báo đỏ', 'chưa có điều khoản phạm vi' in mu(), mu())

    # ---------- Điều khoản, dán hàng loạt ----------
    chu = 'Số | Tên | Bên | Chu kỳ | Khối lượng | Đơn vị\n1.1 | Bài đăng | mình | tháng | 10 | bài\n1.2 | Cung cấp ảnh | khách | hàng tháng | | \n\n1.3 | Website | | một lần | 1 | trang'
    thu = ql.post('dv/dk/loat', hd_id=h1, nhom='pham_vi', chu=chu, thu=True)[1]
    ok('xem trước đọc đúng và chưa lưu gì', thu['moi'] == 3 and thu['sai'] == 0 and [d['ben'] for d in thu['ds']] == ['hp', 'khach', 'hp'] and [d['chu_ky'] for d in thu['ds']] == ['thang', 'thang', ''] and thu['ds'][0]['sl'] == 10 and not ql.get('dv/hd/mot', id=h1)[1]['dk'], thu)
    ko('một dòng sai thì không lưu dòng nào', ql.post('dv/dk/loat', hd_id=h1, chu=chu + '\n1.4 | Lạ | ai đó | tháng'))
    ok('không lưu dở dang', not ql.get('dv/hd/mot', id=h1)[1]['dk'])
    kq = [ql.post('dv/dk/loat', hd_id=h1, nhom='pham_vi', chu=chu, ma_gui='loat-1')[1] for _ in range(2)]
    ok('dán hàng loạt lưu đủ, bấm hai lần không trùng', kq[0] == kq[1] == {'so': 3, 'bo_qua': 0} and len(ql.get('dv/hd/mot', id=h1)[1]['dk']) == 3, kq)
    ko('dán lại đúng các dòng cũ thì báo đã có', ql.post('dv/dk/loat', hd_id=h1, chu=chu))
    ok('dán bảng chép từ Excel', ql.post('dv/dk/loat', hd_id=h1, chu='2.1\tVideo\tmình\ttháng\t2,5\tvideo', thu=True)[1]['ds'][0]['sl'] == 2.5)
    d1, d2, d3 = (d['id'] for d in ql.get('dv/hd/mot', id=h1)[1]['dk'])
    ok('điều khoản chưa có người giữ thì báo', 'chưa có người giữ' in mu(), mu())
    ok('giao người giữ không cần lý do', sua(ql, 'dv/dk', d1, lam_id=A)[0] == 200 and sua(ql, 'dv/dk', d2, dt_id=kh)[0] == 200)
    ko('đổi khối lượng của hợp đồng đã ký phải có lý do', sua(ql, 'dv/dk', d1, sl=12))
    cu = ql.get('dv/dk/mot', id=d1)[1]
    t.sql("UPDATE dv_dk SET updated='2020-01-01 00:00:00' WHERE id=?", d1)
    ko('hai người cùng sửa điều khoản: báo có bản mới', ql.post('dv/dk', **{**cu, 'nd': 'x'}), (409,))
    nt = moi('dv/dk', hd_id=h1, ten='Nghiệm thu bằng báo cáo tháng', nhom='nghiem_thu', ben='hai', lam_id=A, dt_id=kh)
    ds = ql.get('dv/dk')[1]
    ok('danh sách điều khoản đang hiệu lực đủ, lọc theo bên và nhóm đúng', ds['tong'] == 4 and ql.get('dv/dk', ben='khach')[1]['tong'] == 2 and ql.get('dv/dk', nhom='nghiem_thu')[1]['tong'] == 1 and ql.get('dv/dk', q='anh')[1]['tong'] == 1, ds['tong'])
    ok('điều khoản chỉ để đọc thì không đòi ghi kỳ', next(d for d in ds['ds'] if d['id'] == nt)['o_nay'] is None)
    ok('ô đếm khớp danh sách sau khi lọc', all(ql.get('dv/dk', loc=k)[1]['tong'] == n for k, n in ds['so'].items() if k != 'tat_ca'), ds['so'])

    # ---------- Cam kết từng kỳ ----------
    def ghi(m, i, ky, **k):
        return m.post('dv/dk/ky', id=i, ky=ky, **k)

    def o(i, ky):
        return ql.get('dv/dk/ky/mot', id=i, ky=ky)[1]['o']
    bk = ql.get('dv/dk/ky')[1]
    ok('bảng kỳ mở ở chu kỳ tháng, có cả tháng tới để chốt trước', bk['chu_ky'] == 'thang' and len(bk['cot']) == 6 and [c['nay'] for c in bk['cot']] == [False] * 4 + [True, False] and bk['loai'] == {'thang': 2, 'mot': 1}, (bk['cot'], bk['loai']))
    ok('tháng trước chưa ghi thì hiện rõ là chưa ghi, không phải 0', o(d1, thang[1])['tt'] == 'chua_ghi' and o(d1, thang[1])['giao'] is None and bk['cot'][3]['thieu'] == 2, bk['cot'])
    ok('số kỳ chưa ghi đúng ba tháng', next(d for d in ql.get('dv/dk')[1]['ds'] if d['id'] == d1)['chua_ghi'] == 3 and 'chưa ghi đã giao' in mu())
    ok('người giữ điều khoản không có quyền màn Hợp đồng thì không vào được', ghi(a, d1, thang[1], giao=8)[0] == 403)
    ok('ghi thiếu', ghi(ql, d1, thang[1], giao=8, ma_gui='k1')[0] == 200 and (o(d1, thang[1])['tt'], o(d1, thang[1])['chu']) == ('thieu', 'Thiếu 2'))
    ko('nghiệm thu nhiều hơn đã giao', ghi(ql, d1, thang[1], giao=10, nhan=11, ghi_chu='Báo cáo tháng đã ký'))
    ko('nghiệm thu phải có bằng chứng', ghi(ql, d1, thang[1], giao=10, nhan=10))
    ok('ba con số khác nhau cùng lưu', ghi(ql, d1, thang[1], giao=10, nhan=9, dt_id=kh, bang='https://vidu.vn/bao-cao')[0] == 200 and [o(d1, thang[1])[k] for k in ('cam', 'giao', 'nhan', 'tt')] == [10, 10, 9, 'cho_nt'], o(d1, thang[1]))
    ko('ghi đè số người khác vừa ghi', ghi(ql, d1, thang[1], giao=1, luc=''), (409,))
    ko('chốt khối lượng khác hợp đồng phải ghi chốt ở đâu', ghi(ql, d1, thang[2], cam=6, giao=6))
    ok('chốt khác hợp đồng có ghi chú thì theo số chốt', ghi(ql, d1, thang[2], cam=6, giao=6, ghi_chu='Chốt tại kế hoạch tháng')[0] == 200 and (o(d1, thang[2])['cam'], o(d1, thang[2])['sl'], o(d1, thang[2])['tt']) == (6, 10, 'cho_nt'))
    ok('tháng tạm nghỉ, cam kết 0 thì không báo thiếu', ghi(ql, d1, thang[3], cam=0, ghi_chu='Hai bên thỏa thuận nghỉ')[0] == 200 and o(d1, thang[3])['tt'] == 'khong')
    toi = bk['cot'][5]['ky']
    ko('tháng tới chưa ghi được đã giao', ghi(ql, d1, toi, giao=1))
    ok('tháng tới chốt trước được', ghi(ql, d1, toi, cam=12, ghi_chu='Chốt tại cuộc họp')[0] == 200 and o(d1, toi)['cam'] == 12)
    for ten, k in (('kỳ sai chu kỳ', dict(ky='2026-Q1')), ('kỳ lạ', dict(ky='abc')), ('một lần', dict(ky='mot')), ('trước khi có hợp đồng', dict(ky='2020-01')), ('số âm', dict(ky=thang[1], giao=-1))):
        ko('ghi kỳ sai bị chặn: ' + ten, ghi(ql, d1, **{**k, 'ky': k['ky']}))
    ko('điều khoản chỉ để đọc thì không ghi kỳ', ghi(ql, nt, 'mot', giao=1))
    ok('cam kết một lần ghi được', ghi(ql, d3, 'mot', giao=1)[0] == 200 and o(d3, 'mot')['tt'] == 'du')
    ghi(ql, d2, thang[2], giao=1)
    ok('không có khối lượng thì ghi đã làm', o(d2, thang[2])['tt'] == 'cho_nt' and 'mình xác nhận' in o(d2, thang[2])['chu'], o(d2, thang[2]))
    ca = [dict(id=d1, giao=10, nhan=10, luc=o(d1, thang[1])['luc']), dict(id=d2, giao='1', nhan='', luc='')]
    ko('ghi cả kỳ: một dòng sai thì không ghi dòng nào', ql.post('dv/dk/ky/loat', ky=thang[1], ds=[dict(ca[1]), dict(id=d1, giao=1, nhan=2)]))
    ok('ghi cả kỳ sai thì không lưu dở', o(d2, thang[1])['tt'] == 'chua_ghi')
    ko('ghi cả kỳ: có người vừa ghi thì báo', ql.post('dv/dk/ky/loat', ky=thang[1], ds=[dict(id=d1, giao=3, luc='')]), (409,))
    kq = [ql.post('dv/dk/ky/loat', ky=thang[1], ds=ca, dt_id=kh, bang='https://vidu.vn/bao-cao-thang', ma_gui='ca-1') for _ in range(2)]
    ok('ghi cả kỳ một lần, chung bằng chứng, bấm hai lần không ghi lại', kq[0] == kq[1] == (200, {'so': 2}) and o(d1, thang[1])['tt'] == 'xong' and o(d2, thang[1])['tt'] == 'cho_nt' and o(d2, thang[1])['bang'].endswith('bao-cao-thang'), (kq, o(d1, thang[1])))
    cu = o(d1, thang[1])
    t.sql("UPDATE dv_dk_ky SET ghi_chu='Hai bên chốt lại ở cuộc họp', bang='', dt_id=NULL, nhan=NULL WHERE dk_id=? AND ky=?", d1, thang[1])
    ko('ghi cả kỳ: ghi chú cũ không được tính là bằng chứng nghiệm thu', ql.post('dv/dk/ky/loat', ky=thang[1], ds=[dict(id=d1, giao=10, nhan=10)]))
    ql.post('dv/dk/ky/loat', ky=thang[1], ds=[dict(id=d1, giao=10, nhan=10)], ghi_chu='Khách ký báo cáo tháng')
    ok('ghi cả kỳ giữ lại ghi chú cũ', o(d1, thang[1])['ghi_chu'] == 'Hai bên chốt lại ở cuộc họp\nKhách ký báo cáo tháng' and o(d1, thang[1])['nhan'] == cu['nhan'], o(d1, thang[1]))
    ko('ghi cả kỳ mà không đổi số nào thì báo', ql.post('dv/dk/ky/loat', ky=thang[1], ds=[dict(id=d1, giao=10, nhan=10)]))
    t.sql("UPDATE dv_dk_ky SET luc=? WHERE dk_id=? AND ky=?", dau[1] + ' 08:00:00', d1, thang[2])
    ok('chờ nghiệm thu lâu thì nhắc, nói rõ không trả lời không phải đã nhận', 'Không trả lời không phải là đã nghiệm thu' in mu(), mu())

    # ---------- Hạng mục gắn vào điều khoản ----------
    hm = moi('dv/hm', ten='Viết bài', lam_id=A, han=ng(3), khach_duyet=False)
    t.sql('UPDATE dv_hm SET dk_id=? WHERE id=?', d1, hm)
    kq = ql.get('dv/dk/mot', id=d1)[1]
    ok('thấy hạng mục gắn với điều khoản và số đã xong', kq['hm']['so'] == 1 and kq['hm']['xong'] == 0 and kq['hm']['ds'][0]['ten'] == 'Viết bài', kq['hm'])
    ok('phạm vi chưa có việc nào làm thì báo', 'chưa có hạng mục nào làm' in mu() and ql.get('dv/dk', loc='chua_viec')[1]['tong'] == 1, mu())
    ko('điều khoản đã có hạng mục, có số thì không bỏ được', ql.post('dv/dk/bo', id=d1))

    # ---------- Phụ lục thay điều khoản ----------
    ko('điều khoản của hợp đồng gốc không thay điều khoản khác', ql.post('dv/dk', hd_id=h1, ten='Thay', thay_id=d1))
    t1 = moi('dv/dk', hd_id=p1, so='PL1.1', ten='Bài đăng', nhom='pham_vi', chu_ky='thang', sl=20, don_vi='bài', lam_id=A, thay_id=d1)
    ko('một điều khoản không bị thay hai lần', ql.post('dv/dk', hd_id=p1, ten='Thay lần nữa', thay_id=d1))
    hl = lambda: {d['id'] for d in ql.get('dv/dk')[1]['ds']}
    ok('phụ lục còn nháp thì bản cũ vẫn hiệu lực', d1 in hl() and t1 not in hl())
    ql.post('dv/hd/tt', id=p1, tt=1)
    ok('phụ lục hiệu lực thì chỉ còn bản mới', t1 in hl() and d1 not in hl(), hl())
    kq = ql.get('dv/dk/mot', id=t1)[1]
    ok('mở bản mới thấy bản cũ, mở bản cũ thấy bản mới', [c['id'] for c in kq['cu']] == [d1] and ql.get('dv/dk/mot', id=d1)[1]['moi']['id'] == t1, kq['cu'])
    ok('số đã ghi trước phụ lục vẫn còn, tháng này theo khối lượng mới', o(t1, thang[2])['giao'] == 6 and o(t1, thang[1])['giao'] == 10 and o(t1, thang[0])['cam'] == 20 and o(t1, thang[1])['sl'] == 20, (o(t1, thang[1]), o(t1, thang[0])))
    ok('hạng mục gắn bản cũ vẫn tính cho bản mới', kq['hm']['so'] == 1)
    ok('phạm vi để gắn việc chỉ có bản đang hiệu lực', {d['id'] for d in _chon(t)} == {t1, d2, d3}, _chon(t))
    ok('phụ lục chưa rà thì nhắc', 'chưa rà điều khoản cũ' in mu())
    ra = ql.get('dv/hd/mot', id=p1)[1]['ra']
    ok('danh sách rà có đủ điều khoản cũ, cái nào đã thay thì ghi rõ', {(d['id'], d['thay']) for d in ra['ds']} == {(d1, True), (d2, False), (d3, False), (nt, False)}, ra)
    ql.post('dv/hd/ra', id=p1)
    ok('đã rà thì thôi nhắc', 'chưa rà điều khoản cũ' not in mu() and ql.get('dv/hd/mot', id=p1)[1]['ra']['luc'])
    ql.post('dv/hd/tt', id=p1, tt=3, ly_do='Hết hạn phụ lục')
    ok('phụ lục hết hạn: bản cũ không tự sống lại mà báo đỏ', d1 not in hl() and t1 not in hl() and 'không còn bản nào hiệu lực' in mu(), mu())
    ko('hợp đồng đã thanh lý thì không sửa điều khoản', sua(ql, 'dv/dk', t1, nd='x'))
    ql.post('dv/hd/tt', id=p1, tt=1, ly_do='Mở lại để thử tiếp')

    # ---------- Đợt thanh toán ----------
    dot = moi('dv/dot', hd_id=h1, ten='Đợt 1', tien='30.000.000', han=ng(-2), can='Báo cáo tháng đã ký', ma_gui='dot-1')
    moi('dv/dot', hd_id=h1, ten='Đợt 2', tien='30.000.000', han=ng(20))
    ds = ql.get('dv/dot')[1]
    ok('đợt quá hạn, đợt sắp tới đếm đúng, kèm số kỳ chưa nghiệm thu xong', ds['tong'] == 2 and ds['so']['so_qua'] == 1 and ds['so']['tien_mo'] == 60_000_000 and ds['ds'][0]['tre'] and ds['ds'][0]['cho_nt'] > 0, ds)
    ok('soi tiền: quá hạn, tổng đợt lệch giá trị hợp đồng', 'quá hạn chưa ghi thanh toán' in mu() and 'khác giá trị hợp đồng' in mu() and '000' not in mu(), mu())
    ko('ngày thanh toán không ở tương lai', ql.post('dv/dot/xong', id=dot, ngay=ng(1)))
    ok('ghi đã thanh toán ngày nào', ql.post('dv/dot/xong', id=dot, ngay=ng(-1))[0] == 200 and ql.get('dv/dot', loc='xong')[1]['ds'][0]['xong'] == ng(-1))
    ko('đã ghi thanh toán thì không bỏ', ql.post('dv/dot/bo', id=dot))
    ko('đã ghi thanh toán thì không sửa số tiền', ql.post('dv/dot', id=dot, ten='Đợt 1', tien='1', han=ng(-2)))
    ko('hợp đồng còn phụ lục, có số thì không bỏ được', ql.post('dv/hd/bo', id=h1))
    x = moi('dv/hd', ten='Bản nháp thừa')
    ok('bản nháp thừa thì bỏ được', ql.post('dv/hd/bo', id=x)[0] == 200 and ql.get('dv/hd/mot', id=x)[0] == 404)

    # ---------- Quyền ----------
    ok('vai nhân viên không vào được phần hợp đồng', all(a.get(p, id=h1)[0] == 403 for p in GET) and all(a.post(p, id=h1)[0] == 403 for p in POST))
    ok('chưa đăng nhập thì không vào được', all(la.get(p)[0] == 401 for p in GET) and all(la.post(p)[0] in (401, 403) for p in POST))
    d, dpid0 = cmo.get('dv/hd')[1], dp.get('me')[1]['user']['id']
    ok('người sửa hợp đồng không có quyền tiền thì không thấy tiền ở đâu cả', cmo.get('dv/dot')[0] == 403 and all('tien' not in r for r in (d['ds'][0], *d['ds'][0]['con_ds'], cmo.get('dv/hd/mot', id=h1)[1])) and 'dot' not in cmo.get('dv/hd/mot', id=h1)[1] and 'thanh toán chưa' not in mu(cmo) and 'giá trị' not in mu(cmo), mu(cmo))
    ok('người đó sửa hợp đồng thì không xóa mất giá trị', sua(cmo, 'dv/hd', h1, ghi_chu='Thêm ghi chú', tien='1')[0] == 200 and ql.get('dv/hd/mot', id=h1)[1]['tien'] == 120_000_000)
    ok('lịch sử không lộ số tiền', '120' not in str([s for s in cmo.get('dv/hd/mot', id=h1)[1]['lich_su']]))
    ko('không có quyền tiền thì không ghi được đợt thanh toán', cmo.post('dv/dot', hd_id=h1, ten='x'), (403,))
    ok('kế toán xem được tiền, không sửa được', kt.get('dv/dot')[0] == 200 and 'tien' in kt.get('dv/hd/mot', id=h1)[1] and all(kt.post(p, id=h1)[0] == 403 for p in POST if not p.endswith('/loi') and 'dk/ky' not in p) and kt.post('dv/dk/ky/loat', ky=thang[0], ds=[dict(id=t1, giao=1)])[0] == 403 and ghi(kt, t1, thang[0], giao=1)[0] == 403)
    ko('sửa hợp đồng được nhưng không có quyền đối tác thì không chia ra ngoài được', cmo.post('dv/hd/chia', loai='hd', id=h1, chia=True), (403,))
    ok('người có quyền đối tác chia được, tắt được', dp.post('dv/hd/chia', loai='dk', id=t1, chia=True, dau_ban=dp.get('dv/dk/mot', id=t1)[1].get('dau_ban'))[0] == 200 and ql.get('dv/dk/mot', id=t1)[1]['chia'] == 1 and dp.post('dv/hd/chia', loai='dk', id=t1, chia=False)[0] == 200 and ql.get('dv/dk/mot', id=t1)[1]['chia'] == 0)
    chia_hd = lambda m, c=True: m.post('dv/hd/chia', loai='hd', id=h1, chia=c, dau_ban=m.get('dv/hd/mot', id=h1)[1].get('dau_ban'))[0]  # noqa: E731
    ok('không xem được giá trị thì không chia hợp đồng, chỉ gỡ được', chia_hd(dp) == 403 and ql.get('dv/hd/mot', id=h1)[1]['chia'] == 0 and chia_hd(ql) == 200 and dpid0 not in ql.get('dv/hd/mot', id=h1)[1]['ai_chia'] and chia_hd(dp, False) == 200 and ql.get('dv/hd/mot', id=h1)[1]['chia'] == 0)
    ok('gửi chia hay tiền kèm lúc sửa điều khoản thì không lọt', sua(cmo, 'dv/dk', t1, chia=1, mau=1, boi=99)[0] == 200 and ql.get('dv/dk/mot', id=t1)[1]['chia'] == 0)
    ok('điều phối xem được mà không sửa được hợp đồng', dp.get('dv/hd')[0] == 200 and dp.post('dv/hd', ten='x')[0] == 403)
    dpid = dp.get('me')[1]['user']['id']
    sua(ql, 'dv/dk', d2, lam_id=dpid, ben='hai', ly_do='Hai bên cùng giữ')
    ok('người giữ điều khoản ghi được số kỳ của mình, không ghi được của người khác, không đổi được khối lượng chốt', ghi(dp, d2, thang[1], giao=1)[0] == 200 and ghi(dp, t1, thang[0], giao=5)[0] == 403 and ghi(dp, d2, thang[1], cam=99, giao=1)[0] == 200 and o(d2, thang[1])['cam'] is None, o(d2, thang[1]))

    # ---------- Cho phần khác gọi ----------
    n = _goi(t, 'can_nhac')
    ok('chuông có hạn báo trước, kỳ chưa ghi, đợt thanh toán, không kèm số tiền', [h['id'] for h in n['han']] == [h1] and n['ky'] and 'tien' not in str(n['dot']), n)
    m = _goi(t, 'diem_mu')
    ok('điểm mù đúng dạng, nặng đứng trước, mặc định không nói chuyện tiền', m and all(set(v) == {'muc', 'chu', 'duong'} and v['muc'] in ('do', 'cam') and v['duong'].startswith('#') for v in m) and [v['muc'] for v in m] == sorted((v['muc'] for v in m), reverse=True) and not any('giá trị' in v['chu'] for v in m), m)
    ok('mọi câu không có gạch dài', '\u2014' not in str(m) and '\u2013' not in str(m))
    _mau(t, ok)
    sai = [(p, v) for p in POST for v in ('x', -1, None, [], {}, 1e99, True) if ql.post(p, id=v, hd_id=v, cha_id=v, ten=v, tt=v, ky=v, tu=v, giao=v, nhan=v, cam=v, chu=v, tien=v, ngay=v, nhom=v, ben=v, loai=v, thay_id=v, ds=v, lam_id=v, link=v, sl=v, chia=v)[0] >= 500]
    sai += [(p, v) for p in GET for v in ('x', '-1', '', '9' * 30, '%00') if ql.get(p, id=v, ky=v, loc=v, hd_id=v, chu_ky=v, lui=v, trang=v, ben=v, nhom=v, q=v)[0] >= 500]
    ok('gửi sai kiểu không làm hỏng máy chủ', not sai, sai)


def _mo(t):
    import sqlite3
    c = sqlite3.connect(t.db_path, timeout=10)
    c.row_factory = sqlite3.Row
    return c


def _goi(t, ten):
    from crm import dv_hd
    c = _mo(t)
    try:
        return getattr(dv_hd, ten)(c)
    finally:
        c.close()


def _chon(t):
    return _goi(t, 'chon')


def _mau(t, ok):
    """Dữ liệu mẫu tạo được, xóa sạch, không đụng dữ liệu người dùng."""
    from crm import mau_dv_hd as M
    dem = lambda: [t.sql(f'SELECT COUNT(*) FROM {b}')[0][0] for b in ('dv_hd', 'dv_dk', 'dv_dk_ky', 'dv_dot')]
    truoc, c = dem(), _mo(t)
    M.tao(c, t.id1, [t.id1, t.id2])
    c.commit()
    giua = dem()
    ok('dữ liệu mẫu có đủ bốn phần, tên ghi rõ là mẫu', all(g > s for g, s in zip(giua, truoc)) and not c.execute("SELECT 1 FROM dv_hd WHERE mau=1 AND ten NOT LIKE '%(mẫu)%'").fetchone(), (truoc, giua))
    M.xoa(c)
    c.commit()
    c.close()
    ok('xóa dữ liệu mẫu thì sạch, dữ liệu thật còn nguyên', dem() == truoc, (truoc, dem()))


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
