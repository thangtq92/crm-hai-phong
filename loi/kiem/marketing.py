"""Marketing: quyền từng vai, duyệt bài, câu cấm, chỉ tiêu kênh, số quảng cáo đối chiếu với số tính tay, nạp Sheet hai lần, nâng cấp quyền một lần."""
import datetime as dt
import json
import os
import sqlite3
import time

from crm import marketing as mk
from crm import mkt_sheet as ms
from crm import quyen
from crm.core import Loi, bay_gio, chen
from kiem.google_sheet import LINK, Google, mo_lai

DRIVE = 'https://drive.google.com/file/d/' + 'a' * 33 + '/view'
NAY, NGAY = dt.date.today().isoformat(), dt.timedelta(days=1)


def _vai(t, role):
    t.ql.post('nhan_vien/luu', name=role, username='v_' + role, role=role, active=True, password=t.mk)
    m = type(t.ql)(t.port)
    m.post('login', username='v_' + role, password=t.mk)
    return m


def _soi(ok):
    cam = mk.CAU_CAM
    for s in ('Dầu gội TRỊ gàu', 'điều trị', 'Không hoá chất', 'kích  mọc', 'không sulfate.', '100% Thiên nhiên', 'Hoàn tiền 100%'):
        ok('bắt câu cấm: ' + s, any('Câu cấm' in v for v in mk.soi(s, cam)), mk.soi(s, cam))
    for s in ('Giá trị của thảo mộc', 'quản trị', 'Gội 2 lần mỗi tuần, ủ 3 phút', 'Chai 300ml', '1.000 khách tin dùng', 'Hơn 5 loại thảo mộc'):
        ok('không bắt nhầm: ' + s, not mk.soi(s, cam, 'facebook'), mk.soi(s, cam, 'facebook'))
    for s in ('chỉ 320.000đ', 'còn 299k', 'giá 320', '2 triệu', 'bộ ba 939.000'):
        ok('bắt giá: ' + s, 'Có giá hoặc số tiền' in mk.soi(s, cam), mk.soi(s, cam))
    ok('bắt phần trăm giảm', all('Có phần trăm giảm' in mk.soi(s, []) for s in ('giảm ngay 20%', '30% off', 'Sale 11.11 tới 50 %')) and not mk.soi('Giúp giảm khô xơ. 80% khách hài lòng', []))
    ok('số điện thoại, địa chỉ chỉ cấm ở Facebook', mk.soi('Gọi 0912 345 678', [], 'facebook') == ['Có số điện thoại'] and mk.soi('Địa chỉ: 12 phố Huế', [], 'facebook') == ['Có địa chỉ'] and not mk.soi('Gọi 0912 345 678', [], 'youtube'))
    for s in ('http://drive.google.com/x', 'javascript:alert(1)', 'https://a@xau.vn/', 'https://x.vn/"onclick', 'drive.google.com/x', 'https://localhost'):
        try:
            mk.link(s)
            ok('link sai bị từ chối: ' + s, False)
        except Loi:
            ok('link sai bị từ chối', True)


def _nang_cap(ok):
    c = sqlite3.connect(':memory:')
    c.executescript("CREATE TABLE vai_tro(id TEXT PRIMARY KEY, ten TEXT, mo_ta TEXT, quyen TEXT, thu_tu INTEGER); CREATE TABLE settings(key TEXT PRIMARY KEY, value TEXT); INSERT INTO settings VALUES('_dashboard_chung','1')")
    c.executemany('INSERT INTO vai_tro VALUES(?,?,?,?,?)', [('quanly', 'Quản lý', '', '[]', 0), ('giam_doc', 'Giám đốc', '', '["dashboard","khach"]', 1), ('sale', 'Sale', '', '["viec"]', 2)])
    lay = lambda i: (lambda r: json.loads(r[0]) if r else None)(c.execute('SELECT quyen FROM vai_tro WHERE id=?', (i,)).fetchone())  # noqa: E731
    quyen.tao_san(c)
    ok('nâng cấp: thêm vai Marketing, giữ quyền cũ của Giám đốc', set(quyen.MKT) <= set(lay('marketing')) and {'dashboard', 'khach', *quyen.MKT} <= set(lay('giam_doc')) and lay('sale') == ['viec'], lay('marketing'))
    c.execute("UPDATE vai_tro SET quyen='[\"dashboard\"]' WHERE id='giam_doc'")
    c.execute("DELETE FROM vai_tro WHERE id='marketing'")
    quyen.tao_san(c)
    ok('nâng cấp chỉ một lần, quản lý chỉnh sau đó thì giữ', lay('giam_doc') == ['dashboard'] and lay('marketing') is None)


def _don(t, kh, dong, ship=0, status='Chờ giao', dong_gia=(('goi', 320000), ('xa', 320000), ('xit', 299000))):
    gia, c = dict(dong_gia), sqlite3.connect(t.db_path, timeout=10)
    tien = sum(gia[m] * n for m, n in dong)
    oid = chen(c, 'orders', dict(customer_id=kh, user_id=t.id1, subtotal=tien, ship=ship, total=tien + ship, receiver='x', phone='0900000000', address='x', pay='COD', eta=NAY, status=status, created=bay_gio(),
                                 closed_at=bay_gio() if status == 'Hoàn hàng' else ''))
    for m, n in dong:
        chen(c, 'don_dong', dict(order_id=oid, ma=m, so_luong=n, gia=gia[m]))
    c.commit()
    c.close()


def _quang_cao(t, mkt, gd):
    ok, ql = t.ok, t.ql
    camp = lambda ten, nen='facebook', **o: ql.post('mkt/camp/luu', ten=ten, nen=nen, o=o)[1]  # noqa: E731
    du = dict(san_pham='goi', muc_tieu='Nhận tin nhắn', ngan_sach=300000, bat_dau=NAY, hook='Tóc khô xơ', content='Gội dịu nhẹ', cta='Gửi tin nhắn', video=DRIVE, khop_video=True, tai_khoan='TK1', page='An Cung')
    st, thieu = mkt.post('mkt/camp/luu', ten='Thiếu nhiều', nen='facebook', o=dict(san_pham='goi', muc_tieu='Mua hàng trên web'))
    ok('camp lưu dở được, nói rõ thiếu gì và ai lo', st == 200 and ('Link video', 'Media') in {(x['ten'], x['phong']) for x in thieu['thieu']} and 'Pixel' in {x['ten'] for x in thieu['thieu']}, thieu)
    st, d = mkt.post('mkt/camp/tt', id=thieu['id'], tt='Đang chạy')
    ok('thiếu thông tin thì chưa chạy được', st == 400 and 'Link video (Media)' in d['loi'], d)
    a, b = camp('Camp A', **du), camp('Camp B', 'tiktok', **{**du, 'san_pham': 'xit'})
    ok('nhắn tin thì không đòi pixel', not a['thieu'] and a['ma'].startswith('QC'), a)
    ok('đủ thì chạy được', all(ql.post('mkt/camp/tt', id=x['id'], tt='Đang chạy')[0] == 200 for x in (a, b)))
    ok('UTM trùng bị từ chối', ql.post('mkt/camp/luu', ten='C', nen='facebook', utm=a['ma'], o={})[0] == 400)
    cu = next(c for c in ql.get('mkt/camp', moi=50)[1]['ds'] if c['id'] == a['id'])
    st, d = ql.post('mkt/camp/luu', id=a['id'], ban=cu['ban'], ten='Camp A', nen='facebook', o={**du, 'video': DRIVE + '?x=1'})
    ok('đổi video thì phải xem lại chữ', d['xem_lai'] and [x['khoa'] for x in d['thieu']] == ['khop_video'], d)

    # Số tính tay: A có 3 đơn giữ: 2 gội + 30.000 phí giao = 670.000; gội + xả = 640.000; gội = 320.000. Đơn hoàn 320.000 không tính.
    # Doanh thu 1.630.000. Giá vốn 4 gội x 100.000 + 1 xả x 110.000 = 510.000. Chi 500.000.
    # ROAS 3,26. Hòa vốn 1.630.000 / 1.120.000 = 1,46. Lợi nhuận 1.630.000 - 510.000 - 500.000 = 620.000
    t.sql("UPDATE san_pham SET gia_von=100000 WHERE ma='goi'")
    t.sql("UPDATE san_pham SET gia_von=110000 WHERE ma='xa'")
    k = [t.khach(source='Facebook Ads', campaign=c) for c in (a['ma'], f"Chị Lan {a['ma'].lower()} video 1", 'Tên lạ', '')]
    k.append(t.khach(source='Giới thiệu'))
    _don(t, k[0], [('goi', 2)], 30000)
    _don(t, k[0], [('goi', 1), ('xa', 1)])
    _don(t, k[1], [('goi', 1)])
    _don(t, k[1], [('goi', 1)], status='Hoàn hàng')
    _don(t, k[2], [('goi', 1)])
    _don(t, k[4], [('xa', 1)])
    ok('nhập chi', ql.post('mkt/chi/luu', ngay=NAY, ds=[dict(camp_id=a['id'], chi=500000)])[1] == {'so': 1})
    hq = lambda m=ql: m.get('mkt/hieu_qua', tu=NAY, den=NAY)[1]  # noqa: E731
    d = hq()
    A = next(c for c in d['camp'] if c['id'] == a['id'])
    ok('khớp mã camp, kể cả mã nằm lẫn trong chữ', (A['khach'], A['don'], A['doanh_thu']) == (2, 3, 1630000), A)
    ok('ROAS, hòa vốn, lợi nhuận, giá một khách đúng số tính tay', (A['gia_von'], A['roas'], A['hoa_von'], A['loi_nhuan'], A['gia_khach']) == (510000, 3.26, 1.46, 620000, 250000), A)
    ok('gợi ý có lý do', A['goi_y'] == 'Tăng' and '3,26' in A['ly_do'], A)
    ok('phần chưa gắn hiện rõ', (d['tong_chua']['khach'], d['tong_chua']['doanh_thu']) == (2, 320000) and {c['chien_dich'] for c in d['chua_gan']} == {'Tên lạ', ''}, d['chua_gan'])
    tong = sum(d[x]['doanh_thu'] for x in ('tong', 'tong_chua', 'khac'))
    ok('ba phần cộng lại bằng Dashboard', tong == ql.get('dashboard', tu=NAY, den=NAY)[1]['nay']['tong']['doanh_thu'] == 2270000, tong)
    fb = next(c for c in d['kenh'] if c['nen'] == 'facebook')
    ok('theo kênh gồm cả phần chưa gắn', (fb['khach'], fb['doanh_thu'], fb['chi']) == (4, 1950000, 500000), fb)
    ok('gắn tên lạ vào camp thì tính cho camp đó', mkt.post('mkt/camp/gan', id=a['id'], chien_dich='Tên lạ')[0] == 200 and hq()['tong']['doanh_thu'] == 1950000)
    ok('tên đã gắn không gắn sang camp khác', mkt.post('mkt/camp/gan', id=b['id'], chien_dich='tên lạ')[0] == 400)
    d = ql.get('mkt/hieu_qua', tu=(dt.date.today() - 9 * NGAY).isoformat(), den=NAY)[1]
    ok('doanh thu theo ngày cộng lại bằng tổng, đủ mọi ngày của kỳ', len(d['theo_ngay']) == 10 and sum(x['doanh_thu'] for x in d['theo_ngay']) == d['tong']['doanh_thu'] > 0, d['theo_ngay'])
    k2 = t.khach(source='TikTok', campaign=b['ma'])
    _don(t, k2, [('xit', 1)])
    d = hq()
    B = next(c for c in d['camp'] if c['id'] == b['id'])
    ok('thiếu giá vốn thì không hiện lãi, nói thiếu mã nào', B['loi_nhuan'] is None and d['tong']['loi_nhuan'] is None and len(B['thieu_gia_von']) == 1 == len(d['tong']['thieu_gia_von']) and B['goi_y'] == 'Chưa đủ số liệu', B)
    t.khach(source='TikTok', campaign=a['ma'])
    ok('nguồn TikTok ghi mã camp Facebook thì không đoán', any(c['chien_dich'] == a['ma'] for c in hq()['chua_gan']))

    # Tiền: Giám đốc thấy, Marketing chỉ thấy số mình nhập
    ok('Giám đốc thấy tiền, không sửa được', hq(gd)['tong']['chi'] == 500000 and gd.post('mkt/chi/luu', ngay=NAY, ds=[dict(camp_id=a['id'], chi=1)])[0] == 403)
    d = json.dumps(hq(mkt))
    ok('Marketing không thấy chi, doanh thu, lãi, giá vốn', not any(f'"{x}"' in d for x in ('chi', 'doanh_thu', 'theo_ngay', 'loi_nhuan', 'gia_von', 'roas', 'hoa_von', 'thieu_gia_von', 'ly_do')), d[:300])
    ok('Marketing không thấy, không đè số người khác nhập', mkt.get('mkt/chi', tu=NAY, den=NAY)[1]['ds'] == [] and mkt.post('mkt/chi/luu', ngay=NAY, ds=[dict(camp_id=a['id'], chi=1)])[0] == 403)
    ok('Marketing nhập được số của mình', mkt.post('mkt/chi/luu', ngay=NAY, ds=[dict(camp_id=b['id'], chi=70000)])[0] == 200 and mkt.get('mkt/chi', tu=NAY, den=NAY)[1]['tien'] == 70000)
    for ten, m in (('Quản lý', ql), ('Marketing', mkt)):
        d = m.get('mkt/chi', tu=NAY, den=NAY, moi=1)[1]
        ok(f'{ten}: chi theo ngày, theo camp cộng lại bằng tổng chi mình được thấy', d['tien'] == sum(x['chi'] for x in d['theo_ngay']) == sum(x['chi'] for x in d['theo_camp']) == (570000 if m is ql else 70000), d)
    nk = lambda: [r[0] for r in t.sql("SELECT chi_tiet FROM nhat_ky WHERE viec='Xóa chi quảng cáo' ORDER BY id")]  # noqa: E731
    hom_qua, n0 = (dt.date.today() - NGAY).isoformat(), len(nk())
    ql.post('mkt/chi/luu', ngay=hom_qua, ds=[dict(camp_id=b['id'], chi=1234567)])
    xoa = [ql.post('mkt/chi/luu', ngay=hom_qua, ds=[dict(camp_id=b['id'], chi=None)])[1].get('so') for _ in range(2)]
    ok('xóa số chi để lại một dòng nhật ký: camp nào, ngày nào, bao nhiêu tiền', xoa == [1, 0] and len(nk()) == n0 + 1 and all(c in nk()[-1] for c in (b['ma'], hom_qua, '1.234.567')), (xoa, nk()))
    mai = (dt.date.today() + NGAY).isoformat()
    ok('không nhập chi cho ngày mai', ql.post('mkt/chi/luu', ngay=mai, ds=[dict(camp_id=a['id'], chi=1)])[0] == 400)
    ok('camp có chi phí thì không xóa', ql.post('mkt/camp/xoa', id=a['id'])[0] == 400)
    return a, b


def _goi_y(ok):
    from crm.mkt_quang_cao import goi_y
    tong = dict(hoa_von=2.0, doanh_thu=5000000, don=10)  # đơn trung bình 500.000
    g = lambda chi, don, roas, hv=2.0, thieu=(): goi_y(dict(chi=chi, don=don, roas=roas, hoa_von=hv, thieu_gia_von=list(thieu)), tong)[0]  # noqa: E731
    kq = [g(0, 5, None), g(400000, 0, 0), g(1000000, 0, 0), g(1000000, 2, 3), g(1000000, 5, 2.6), g(1000000, 5, 2.1), g(1000000, 5, 1.5), g(1000000, 5, 1.3), g(1000000, 5, 9, None, ['xit'])]
    ok('gợi ý theo từng mức', kq == ['Chưa đủ số liệu', 'Chưa đủ số liệu', 'Tắt', 'Chưa đủ số liệu', 'Tăng', 'Giữ', 'Giảm', 'Tắt', 'Chưa đủ số liệu'], kq)


def _sheet(t, mkt, camp):
    ok, ql, hom_kia = t.ok, t.ql, (dt.date.today() - 2 * NGAY)
    ok('đọc giờ hẹn nhiều kiểu', [ms._hen(s) for s in ('25/12/2026 20:00', '11h30 25/12/2026', '2026-12-25', '46381.5', 'abc')] == ['2026-12-25T20:00', '2026-12-25T11:30', '2026-12-25T11:30', '2026-12-25T12:00', ''], ms._hen('46381.5'))
    dau = ['STT', 'Giai đoạn', 'Nhánh', 'Mục tiêu', 'Chủ đề con', 'Media chung', 'Trang Sheet 1', '', '', 'Trang Sheet 2', '', '']
    phu = [''] * 6 + ['Caption', 'Đã đăng', 'Lịch đăng'] * 2
    bang = [dau, phu, ['1', '1. Biết thương hiệu', 'Nguồn gốc', '', 'Chuyện làng nghề', DRIVE, 'Cap 1A\nDòng hai', 'Đã đăng', f'{hom_kia:%d/%m/%Y} 11:30', 'Cap 1B', 'Đã duyệt', f'{hom_kia:%d/%m/%Y} 20:00'],
            ['2', '', '', '', 'Bồ kết', DRIVE, 'Bồ kết trị gàu', 'Đã duyệt', '25/12/2030 11:30', '', '', '']]
    yt = [['STT', 'Ngày giờ đăng', 'Tải video (Drive)', 'Loại', 'Tiêu đề', 'Mô tả', 'Danh sách phát', 'Cài đặt khi đăng', 'Trạng thái'], ['1', '25/12/2030 19:00', DRIVE, 'Shorts', 'Video một', 'Mô tả một', 'Gội đầu', 'Công khai', 'Chờ duyệt']]
    g = Google({'Bai': bang, 'Youtube': yt})
    mo_lai(t, HP_THU_SHEET=g.url)
    p = lambda viec, m=ql, loai='mkt_bai', **b: m.post('nhap_sheet/' + viec, loai=loai, **b)  # noqa: E731
    dem = lambda: (t.sql('SELECT COUNT(*) FROM mkt_bai')[0][0], t.sql('SELECT COUNT(*) FROM mkt_dang')[0][0])  # noqa: E731
    truoc = dem()
    ok('sale không nạp được', p('xem', t.s1, link=LINK)[0] == 403)
    st, d = p('xem', mkt, link=LINK)
    ok('xem trước không ghi gì', st == 200 and [m['moi'] for m in d['muc']] == [2, 1] and dem() == truoc and any('quyền duyệt' in s for s in d['muc'][0]['canh_bao']), d)
    st, d = p('nap', link=LINK, bat='')
    sau = dem()
    ok('nạp đủ bài và kênh', st == 200 and (sau[0] - truoc[0], sau[1] - truoc[1]) == (3, 4), (d, truoc, sau))
    r = dict(t.sql("SELECT caption, trang_thai FROM mkt_dang WHERE caption LIKE 'Cap 1%' OR caption LIKE 'Bồ%'"))
    ok('giữ xuống dòng, trạng thái; bài có câu cấm lùi về Chưa đăng', r == {'Cap 1A\nDòng hai': 'Đã đăng', 'Cap 1B': 'Đã duyệt', 'Bồ kết trị gàu': 'Chưa đăng'}, r)
    ok('ô gộp dọc lấy chữ dòng trên', t.sql("SELECT giai_doan,nhanh FROM mkt_bai WHERE chu_de='Bồ kết'") == [('1. Biết thương hiệu', 'Nguồn gốc')])
    st, d = p('nap')
    ok('nạp lần hai không nhân đôi', st == 200 and dem() == sau and all(m['moi'] == m['doi'] == 0 for m in d['vua_nap']), d)
    t.sql("UPDATE mkt_dang SET caption='CRM sửa' WHERE caption='Cap 1B'")
    bang[2][9], bang[3][6] = 'Sheet sửa', 'Bồ kết quê nhà'
    bang.insert(2, ['1', '2. Hiểu câu chuyện', '', '', 'Bài chèn đầu', DRIVE, 'Cap mới', '', '', '', '', ''])
    bang[3][0], bang[4][0] = '2', '3'
    st, d = p('nap')
    r = {x[0] for x in t.sql('SELECT caption FROM mkt_dang')}
    ok('không đè chỗ đã sửa trong CRM, chỗ chưa sửa thì theo Sheet, chèn dòng không xô lệch', dem() == (sau[0] + 1, sau[1] + 1) and {'CRM sửa', 'Bồ kết quê nhà', 'Cap mới'} <= r and 'Sheet sửa' not in r, (d, dem(), sau))
    # Lịch tự lấy chạy bằng tài khoản quản lý nhưng không duyệt thay: ai sửa được Sheet cũng gõ được chữ "Đã duyệt"
    t.sql("UPDATE mkt_dang SET trang_thai='Đã duyệt' WHERE caption='Bồ kết quê nhà'")
    bang.append(['4', '', '', '', 'Bài tự lấy', DRIVE, 'Cap tự lấy', 'Đã duyệt', '25/12/2030 11:30', 'Cap tự đăng', 'Đã đăng', '25/12/2029 11:30'])
    bang[4][6] = 'Bồ kết sửa lén'
    p('lich', bat='gio')
    tep = os.path.join(os.path.dirname(t.db_path), 'ket-noi-sheet.json')
    with open(tep, encoding='utf-8') as f:
        k = json.load(f)
    k['mkt_bai']['kiem_luc'] = (dt.datetime.now() - dt.timedelta(hours=2)).isoformat(timespec='seconds')
    with open(tep, 'w', encoding='utf-8') as f:
        json.dump(k, f, ensure_ascii=False)
    lay = lambda: dict(t.sql("SELECT caption,trang_thai FROM mkt_dang WHERE caption LIKE 'Cap tự%' OR caption LIKE 'Bồ kết%' OR caption='CRM sửa'"))  # noqa: E731
    for _ in range(100):
        if 'Cap tự lấy' in lay():
            break
        time.sleep(.1)
    r = lay()
    ok('tự lấy: bài mới tới Chờ duyệt, bài đã duyệt bị sửa trong Sheet phải duyệt lại, bài duyệt trong CRM giữ nguyên', (r.get('Cap tự lấy'), r.get('Cap tự đăng'), r.get('Bồ kết sửa lén'), r.get('CRM sửa')) == ('Chờ duyệt', 'Chờ duyệt', 'Chưa đăng', 'Đã duyệt'), r)
    p('lich', bat='')
    if camp:
        a, b = camp
        g.bang = [['Ngày', 'Tên chiến dịch', 'Số tiền đã chi tiêu (VND)'], [f'{hom_kia:%d/%m/%Y}', a['ma'] + ' nhóm 1', '100.000'], [f'{hom_kia:%d/%m/%Y}', a['ma'] + ' nhóm 2', '50000'], [f'{dt.date.today():%d/%m/%Y}', a['ma'], '999'], [NAY, 'Không rõ', '5']]
        hai = [p('nap', loai='mkt_chi', link=LINK, bat='')[1]['vua_nap'][0] for _ in range(2)]
        ok('nạp chi: cộng dòng cùng camp, giữ số nhập tay, báo dòng không khớp', (hai[0]['moi'], hai[0]['giu'], hai[0]['bo'], hai[1]['moi'], hai[1]['doi']) == (1, 1, 1, 0, 0) and any('Không rõ' in s for s in hai[0]['canh_bao']), hai)
        doc = {s: ms._so_tien(s) for s in ('150.000', '150,000', '150.000,00', '150,000.00', '1.234,56', '1,234.56', '1.234.567', '1.234.567,5', '150000', '150000.5', '150000,25', '150.000 ₫', '150.000đ.', '0', '1.234.56', '1.2.3', '-5', '', 'abc')}
        ok('số tiền có dấu ngăn nghìn và phần lẻ đọc đúng, viết lạ thì bỏ chứ không đoán', list(doc.values()) == [150000, 150000, 150000, 150000, 1235, 1235, 1234567, 1234568, 150000, 150000, 150000, 150000, 150000, 0, None, None, None, None, None], doc)
        ok('số chi đúng', sorted(t.sql('SELECT chi FROM mkt_chi WHERE camp_id=?', a['id'])) == [(150000,), (500000,)])
    # Bài nạp vào theo đúng luật duyệt ở màn: người nạp là người viết, còn người khác duyệt được thì không tự duyệt
    lay = lambda ma: {c[len(ma):]: (tt, boi, bool(luc)) for c, tt, boi, luc in t.sql('SELECT caption,trang_thai,duyet_boi,duyet_luc FROM mkt_dang WHERE caption LIKE ?', ma + '%')}  # noqa: E731
    uid, vai = t.sql("SELECT id FROM users WHERE role='quanly' AND active=1 ORDER BY id LIMIT 1")[0][0], t.sql('SELECT role FROM users WHERE id=?', t.id2)[0][0]
    hang = lambda ma, tt1, tt2: [dau, phu, [str(900 + ord(ma[5])), '', '', '', f'Bài {ma}', DRIVE, f'{ma}một', tt1, '25/12/2030 11:30', f'{ma}hai', tt2, f'{hom_kia:%d/%m/%Y} 11:30']]  # noqa: E731
    g.bang = {'Bai': hang('Luật A ', 'Đã duyệt', 'Đã đăng')}
    p('nap', link=LINK, bat='')
    ok('không còn ai khác duyệt được: bài nạp vào đã duyệt, ghi ai duyệt lúc nào', lay('Luật A ') == {'một': ('Đã duyệt', uid, True), 'hai': ('Đã đăng', uid, True)}, lay('Luật A '))
    t.sql("UPDATE users SET role='quanly' WHERE id=?", t.id2)
    p('nap')
    ok('bài đã nạp từ trước giữ nguyên', lay('Luật A ') == {'một': ('Đã duyệt', uid, True), 'hai': ('Đã đăng', uid, True)}, lay('Luật A '))
    g.bang = {'Bai': hang('Luật B ', 'Đã duyệt', 'Đã đăng')}
    d = p('nap')[1]
    ok('bài cũ Sheet ghi Đã đăng không tự vào Chờ duyệt, có đếm để hỏi', lay('Luật B ') == {'một': ('Chờ duyệt', None, False)} and d['vua_nap'][0]['da_dang'] == 1 and any('1 bài cũ' in s for s in d['vua_nap'][0]['canh_bao']), (lay('Luật B '), d))
    d = p('nap')[1]
    ok('chưa trả lời thì lần nạp sau vẫn hỏi, không tự vào', len(lay('Luật B ')) == 1 and d['vua_nap'][0]['da_dang'] == 1, d)
    ok('xem trước có số bài cần hỏi', p('xem', link=LINK)[1]['muc'][0]['da_dang'] == 1)
    t.sql("DELETE FROM mkt_dang WHERE caption LIKE 'Luật B %'")
    t.sql("DELETE FROM mkt_bai WHERE chu_de='Bài Luật B'")
    d = p('nap', da_dang='cho_duyet')[1]
    ok('còn người khác duyệt được: bài của chính người nạp về Chờ duyệt, có báo', lay('Luật B ') == {'một': ('Chờ duyệt', None, False), 'hai': ('Chờ duyệt', None, False)} and any('2 bài' in s and 'Chờ duyệt' in s for s in d['vua_nap'][0]['canh_bao']), (lay('Luật B '), d))
    t.sql("UPDATE mkt_dang SET trang_thai='Đã duyệt',duyet_boi=?,duyet_luc='2026-01-01T08:00:00' WHERE caption='Luật B một'", t.id2)
    g.bang = {'Bai': hang('Luật B ', 'Đã đăng', 'Đã đăng')}
    p('nap')
    ok('bài người khác đã duyệt thì ghi Đã đăng được, giữ tên người duyệt', lay('Luật B ')['một'] == ('Đã đăng', t.id2, True) and lay('Luật B ')['hai'][0] == 'Chờ duyệt', lay('Luật B '))
    t.sql("UPDATE mkt_bai SET nguoi=? WHERE chu_de='Bài Luật B'", t.id1)
    t.sql("UPDATE mkt_dang SET goc=replace(goc,'Đã đăng','Chưa đăng') WHERE caption='Luật B hai'")
    p('nap')
    ok('bài người khác viết thì người nạp duyệt được, ghi tên và có nhật ký', lay('Luật B ')['hai'] == ('Đã đăng', uid, True) and t.sql("SELECT COUNT(*) FROM nhat_ky WHERE viec='Duyệt bài đăng' AND chi_tiet LIKE '%Luật B%'")[0][0] == 1, lay('Luật B '))
    g.bang = {'Bai': hang('Luật C ', 'Đã đăng', 'Đã đăng')}
    g.bang['Bai'][2][8] = f'{hom_kia:%d/%m/%Y} 09:00'
    n_bai = lambda: t.sql("SELECT COUNT(*) FROM mkt_bai WHERE chu_de='Bài Luật C'")[0][0]  # noqa: E731
    d = p('nap')[1]
    ok('mọi kênh của bài đều là bài cũ: không tạo bài trống', n_bai() == 0 and d['vua_nap'][0]['da_dang'] == 2 and d['vua_nap'][0]['moi'] == 0, d)
    g.bang['Bai'][2][7] = g.bang['Bai'][2][10] = 'Chưa đăng'
    p('nap')
    g.bang['Bai'][2][7] = g.bang['Bai'][2][10] = 'Đã đăng'
    d = p('nap')[1]
    ok('bài đang Chưa đăng, Sheet đổi thành Đã đăng: giữ nguyên rồi hỏi', {v[0] for v in lay('Luật C ').values()} == {'Chưa đăng'} and d['vua_nap'][0]['da_dang'] == 2, (lay('Luật C '), d))
    p('nap', da_dang={'a': 1})
    ok('câu trả lời lạ thì coi như chưa trả lời', {v[0] for v in lay('Luật C ').values()} == {'Chưa đăng'})
    d = p('nap', da_dang='cho_duyet')[1]
    ok('đồng ý thì mới vào Chờ duyệt, hết câu hỏi', {v[0] for v in lay('Luật C ').values()} == {'Chờ duyệt'} and d['vua_nap'][0]['da_dang'] == 0, (lay('Luật C '), d))
    t.sql('UPDATE users SET role=? WHERE id=?', vai, t.id2)
    g.sv.shutdown()


def kiem(t):
    ok, ql = t.ok, t.ql
    _soi(ok)
    _nang_cap(ok)
    _goi_y(ok)
    mkt, gd, cskh = (_vai(t, r) for r in ('marketing', 'giam_doc', 'cskh'))
    q = {m: set(m.get('me')[1]['user']['quyen']) for m in (ql, mkt, gd, cskh, t.s1)}
    ok('Marketing có các màn, không tự duyệt, không thấy tiền', set(quyen.MKT) <= q[mkt] and not {'mkt_duyet', 'mkt_tien', 'khach'} & q[mkt], q[mkt])
    ok('Giám đốc xem đủ, không duyệt', set(quyen._MKT_GD) <= q[gd] and 'mkt_duyet' not in q[gd])
    ok('Sale, CSKH không có', not any(k.startswith('mkt') for m in (cskh, t.s1) for k in q[m]))
    ok('máy chủ chặn Sale, CSKH', all(m.get(p)[0] == 403 for m in (cskh, t.s1) for p in ('mkt/viec', 'mkt/bai', 'mkt/kenh', 'mkt/lich', 'mkt/hieu_qua', 'mkt/nghien_cuu')))
    ok('dự án có quảng cáo riêng thì không có màn chung', (ql.get('mkt/hieu_qua')[0] == 403) == quyen.CO_ADS_RIENG)
    if t.kb['ma'] == 'an-cung':
        ok('An Cung có sẵn 8 kênh, không có bài bịa', len(ql.get('mkt/kenh')[1]['ds']) == 8 and ql.get('mkt/bai')[1]['tong'] == 0 and ql.get('mkt/camp')[1]['tong'] == 0)
    else:
        ok('dự án khác bắt đầu trống', ql.get('mkt/kenh')[1]['ds'] == [])

    # Bài: soạn, gửi, duyệt, đăng
    kn = [mkt.post('mkt/kenh/luu', ten=f'Trang {i}', nen='facebook', chi_tieu=2, gio='20:00, 11:30')[1]['id'] for i in (1, 2)]
    hen = [NAY + 'T00:01', NAY + 'T01:30']
    bai = lambda m=mkt, cap=('Cap một', 'Cap hai'), **b: m.post('mkt/bai/luu', **{'chu_de': 'Bài thử', 'link': DRIVE, 'dang': [dict(kenh_id=k, caption=c, hen=h) for k, c, h in zip(kn, cap, hen)], **b})  # noqa: E731
    st, d = bai(gui=True, cap=('Giá 320.000đ', 'Cap hai'))
    ok('máy chủ chặn gửi duyệt bài có giá, kênh sạch vẫn gửi', st == 200 and d['da_gui'] == 1 and len(d['loi']) == 1 and 'giá' in d['loi'][0], d)
    i, mot = d['id'], lambda: ql.get('mkt/bai/mot', id=d['id'])[1]
    st, d2 = bai(id=i, cap=('Cap hai', 'Cap hai'), gui=True)
    ok('hai trang Facebook không dùng chung caption', any('giống hệt' in s for s in d2['loi']), d2)
    ok('bản cũ không ghi đè bản mới', bai(id=i, ban=1)[0] == 409)
    bai(id=i, gui=True)
    b = mot()
    ok('gửi duyệt đủ hai kênh', [x['trang_thai'] for x in b['dang']] == ['Chờ duyệt'] * 2, b['dang'])
    x1, x2 = b['dang']
    ok('chưa duyệt thì không đánh dấu đăng được', mkt.post('mkt/dang/xong', id=x1['id'], link='https://facebook.com/1')[0] == 400)
    ok('Marketing không tự duyệt được', mkt.post('mkt/dang/duyet', ds=[dict(id=x1['id'], ban=x1['ban'])], dat=True)[0] == 403)
    v = ql.get('mkt/viec')[1]
    ok('việc ngay: tới giờ, chờ duyệt, kênh thiếu bài', v['so_toi_gio'] >= 1 and v['cho_duyet'] == 2 and {k['id']: k['thieu'] for k in v['kenh_thieu'] if k['id'] in kn} == {k: 2 for k in kn}, v)
    so_tre = lambda: (ql.get('mkt/viec')[1]['so_toi_gio'], ql.get('mkt/bai', can='tre')[1]['tong'], len({x['bai_id'] for x in ql.get('mkt/viec')[1]['toi_gio']}), len(ql.get('mkt/viec')[1]['toi_gio']))  # noqa: E731
    t.sql("UPDATE mkt_dang SET hen=? WHERE bai_id=?", hen[0], i)
    tre = [so_tre()]
    t.sql(f"UPDATE mkt_kenh SET trang_thai='Tạm ngưng' WHERE id={kn[0]}")
    tre.append(so_tre())
    t.sql(f"UPDATE mkt_kenh SET trang_thai='Tạm ngưng' WHERE id={kn[1]}")
    tre.append(so_tre())
    t.sql(f"UPDATE mkt_kenh SET trang_thai='Đang chạy' WHERE id IN({kn[0]},{kn[1]})")
    t.sql("UPDATE mkt_dang SET hen=? WHERE bai_id=? AND kenh_id=?", hen[1], i, kn[1])
    ok('ô Tới giờ, trễ đăng đếm bài, khớp danh sách bấm vào, kênh ngưng thì cả hai cùng bỏ', tre == [(1, 1, 1, 1), (1, 1, 1, 1), (0, 0, 0, 0)], tre)
    ok('duyệt bản đã đổi thì báo đọc lại', ql.post('mkt/dang/duyet', ds=[dict(id=x1['id'], ban=x1['ban'] - 1)], dat=True)[0] == 409)
    ok('trả lại phải có lý do', ql.post('mkt/dang/duyet', ds=[dict(id=x2['id'], ban=x2['ban'])], dat=False)[0] == 400)
    ok('duyệt', ql.post('mkt/dang/duyet', ds=[dict(id=x['id'], ban=x['ban']) for x in (x1, x2)], dat=True)[0] == 200)
    bai(id=i, cap=('Cap một', 'Cap hai sửa lén'))
    ok('sửa bài đã duyệt thì phải duyệt lại, kênh không đổi thì giữ', [x['trang_thai'] for x in mot()['dang']] == ['Đã duyệt', 'Chưa đăng'])
    ok('đăng phải dán link https', all(mkt.post('mkt/dang/xong', id=x1['id'], link=s)[0] == 400 for s in ('', 'http://facebook.com/1', 'abc')))
    ok('đánh dấu đã đăng', mkt.post('mkt/dang/xong', id=x1['id'], link='https://www.facebook.com/bai/1', luc=bay_gio()[:16])[0] == 200)
    k = next(k for k in ql.get('mkt/kenh')[1]['ds'] if k['id'] == kn[0])
    ok('chỉ tiêu kênh: đã đăng 1, còn thiếu 1', (k['hom_nay'], k['bay_ngay'], k['thieu'], k['bao_ngung'], k['gio']) == (1, 1, 1, False, '11:30, 20:00'), k)
    ok('bài đã đăng không xóa, không sửa', mkt.post('mkt/bai/xoa', id=i)[0] == 400 and bai(id=i, cap=('Khác', 'Cap hai'))[0] == 400)
    t.sql("UPDATE mkt_dang SET dang_luc='2026-01-01T10:00' WHERE id=?", x1['id'])
    ok('ngưng đăng thì cảnh báo', next(k for k in ql.get('mkt/kenh')[1]['ds'] if k['id'] == kn[0])['bao_ngung'])
    ok('lịch theo ngày, kho bài lọc được', len(ql.get('mkt/lich', ngay=NAY)[1]['ds']) == 2 and ql.get('mkt/bai', q='bai thu', tt='Đã đăng', kenh=kn[0])[1]['tong'] == 1 and ql.get('mkt/bai', kenh=kn[1], tt='Đã đăng')[1]['tong'] == 0)
    ok('người theo dõi nhập theo ngày', mkt.post('mkt/theo_doi/luu', ngay=NAY, ds=[dict(kenh_id=kn[0], so='1200')])[0] == 200 and next(k for k in ql.get('mkt/kenh')[1]['ds'] if k['id'] == kn[0])['theo_doi'] == 1200)
    ok('chỉ người duyệt sửa câu cấm', mkt.post('mkt/cau_cam/luu', ds=[])[0] == 403 and ql.post('mkt/cau_cam/luu', ds=[*mk.CAU_CAM, 'thần kỳ'])[0] == 200)
    st, d3 = bai(cap=('Dầu gội thần kỳ', 'Khác'), gui=True)
    ok('câu cấm mới có hiệu lực ngay', 'thần kỳ' in ' '.join(d3['loi']), d3)

    # Nghiên cứu
    nc = lambda **b: mkt.post('mkt/nghien_cuu/luu', **{'loai': 'Đối thủ', 'tieu_de': 'Đối thủ A', 'y': ['Ý một'], 'link': DRIVE, **b})  # noqa: E731
    st, d = nc()
    ok('nghiên cứu: thêm, ghim, tìm, lọc', st == 200 and mkt.post('mkt/nghien_cuu/ghim', id=d['id'])[1]['ghim'] and ql.get('mkt/nghien_cuu', q='doi thu a', loai='Đối thủ')[1]['ds'][0]['y'] == ['Ý một'] and ql.get('mkt/nghien_cuu', loai='Xu hướng')[1]['tong'] == 0)
    ok('nghiên cứu: phải có 1 đến 3 ý, link https', nc(y=[])[0] == nc(y=list('abcd'))[0] == nc(link='http://x.vn')[0] == 400)
    ok('Giám đốc chỉ xem', gd.get('mkt/nghien_cuu')[0] == 200 and gd.post('mkt/nghien_cuu/xoa', id=d['id'])[0] == 403)
    camp = None if quyen.CO_ADS_RIENG else _quang_cao(t, mkt, gd)
    _sheet(t, mkt, camp)
    if t.kb['ma'] == 'an-cung':
        dem = lambda: [t.sql(f'SELECT COUNT(*),SUM(mau) FROM {b}')[0] for b in ('mkt_bai', 'mkt_camp', 'mkt_nghien_cuu')] + t.sql('SELECT COUNT(*) FROM mkt_dang') + t.sql('SELECT COUNT(*) FROM mkt_chi')  # noqa: E731
        truoc = dem()
        st, d = ql.post('mau/tao')
        ok('đã có khách thật thì không tạo được khách mẫu, kho không đổi', st == 409 and 'khách thật' in d['loi'] and dem() == truoc and not t.sql('SELECT 1 FROM customers WHERE mau=1 LIMIT 1') and not ql.get('mau/co')[1]['tao_duoc'], (st, d))
        t.sql('UPDATE customers SET mau=2 WHERE mau=0')  # giấu khách thật một lát để dựng lại cảnh: mẫu tạo từ lúc kho còn trống, khách thật vào sau
        st, d = ql.post('mau/tao')
        t.sql('UPDATE customers SET mau=0 WHERE mau=2')
        giua = dem()
        ok('dữ liệu mẫu có phần Marketing', st == 200 and giua[0][1] == 6 and giua[1][1] == 3 and giua[4][0] > 100, (d, giua))
        hq = ql.get('mkt/hieu_qua', tu=(dt.date.today() - 30 * NGAY).isoformat(), den=NAY)[1]
        ok('camp mẫu khớp được khách mẫu, vẫn còn phần chưa gắn', all(c['khach'] for c in hq['camp'] if '(mẫu)' in c['ten']) and hq['tong_chua']['khach'], hq['tong'])
        ql.post('mau/xoa')
        ok('xóa dữ liệu mẫu thì dọn sạch phần Marketing mẫu, giữ dữ liệu thật', dem() == truoc, (truoc, dem()))
