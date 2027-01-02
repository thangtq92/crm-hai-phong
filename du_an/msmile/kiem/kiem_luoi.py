"""Lưới an toàn các đường riêng của Msmile chưa ai gọi qua máy chủ thật. Dữ liệu bịa, thư mục tạm, cổng trống bất kỳ, không gọi ra ngoài.
Đường: POST /api/nap_vd/xem, /api/nap_vd/luu, /api/nap_khach/xem, /api/nap_khach/luu, /api/ads/phan_tich/nguong, /api/ads/phan_tich/sao; GET /api/camp/chep, /api/camp/tong_quan.
Chạy: python -X utf8 -B du_an/msmile/kiem/kiem_luoi.py"""
import datetime as dt
import io
import json
import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kiem_msmile as km  # noqa: E402
from kiem_msmile import DA, LOI, chay_ma, goi, ng, ok, so  # noqa: E402

VAI = ('quanly', 'sale', 'marketing', 'giam_doc')
vn = lambda n: dt.date.fromisoformat(ng(n)).strftime('%d/%m/%Y')  # noqa: E731


def gui(ai, duong, tep):
    """Gửi nguyên tệp như màn Nạp số liệu."""
    r = urllib.request.Request(f'http://127.0.0.1:{km.CONG}{duong}', tep, {'Cookie': f'crm=t-{ai}', 'X-CRM': '1', 'Content-Type': 'application/octet-stream'})
    try:
        with urllib.request.urlopen(r, timeout=30) as f:
            return f.status, json.loads(f.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'{}')


def bao(r, *ma):
    """Bị từ chối đúng mã và có câu báo cho người dùng."""
    return r[0] in ma and isinstance(r[1], dict) and bool(r[1].get('loi')) and 'Traceback' not in str(r[1])


def q(db, s, *a):
    c = sqlite3.connect(db, timeout=10)
    try:
        with c:
            return c.execute(s, a).fetchall()
    finally:
        c.close()


def hong_ben_trong(tep):
    """Tệp vẫn mở được nhưng trang tính bị cụt, bị mất, hoặc hỏng phần nén."""
    def lam(doi):
        ra = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(tep)) as cu, zipfile.ZipFile(ra, 'w', zipfile.ZIP_DEFLATED) as moi:
            for t in cu.namelist():
                b = cu.read(t)
                if 'worksheets/' in t:
                    b = doi(b)
                if b is not None:
                    moi.writestr(t, b)
        return ra.getvalue()
    nen = bytearray(lam(lambda b: b))
    with zipfile.ZipFile(io.BytesIO(nen)) as z:
        i = next(i for i in z.infolist() if 'worksheets/' in i.filename)
    dau = i.header_offset + 30 + len(i.filename.encode())
    nen[dau:dau + i.compress_size] = b'\xff' * i.compress_size
    return {'trang tính cụt': lam(lambda b: b[:len(b) // 2]), 'mất trang tính': lam(lambda b: None), 'hỏng phần nén': bytes(nen)}


def bao_o_lon(duong, tep, dong, cot, dem):
    truoc = dem()
    for viec in ('xem', 'luu'):
        r = gui('quanly', f'{duong}/{viec}', tep)
        ok(f'{duong}/{viec}: ô số quá lớn thì chỉ đúng dòng, cột', bao(r, 400) and f'dòng {dong}' in r[1]['loi'] and cot in r[1]['loi'], r)
    ok(f'{duong}: ô số quá lớn thì không ghi gì', dem() == truoc)


def tep_hong(duong, xlsx, dem, tep_tot):
    """Mọi tệp không đọc được đều phải báo, không ghi gì."""
    truoc = dem()
    ca = {'trống': b'', 'không phải Excel': b'abc', 'Excel cụt': xlsx({'A': [['x']]})[:200], 'thiếu tab': xlsx({'Lạ': [['a', 'b'], ['1', '2']]}), **hong_ben_trong(tep_tot)}
    for ten, tep in ca.items():
        for viec in ('xem', 'luu'):
            r = gui('quanly', f'{duong}/{viec}', tep)
            ok(f'{duong}/{viec}: tệp {ten} thì báo', bao(r, 400), r)
    ok(f'{duong}: tệp hỏng không ghi gì', dem() == truoc, dem())


def quyen_nap(duong, tep, dem):
    truoc = dem()
    for ai, ma in (('la', 401), ('sale', 403), ('marketing', 403), ('giam_doc', 403)):
        for viec in ('xem', 'luu'):
            r = gui(ai, f'{duong}/{viec}', tep)
            ok(f'{duong}/{viec}: {ai} bị chặn', bao(r, ma), r)
    ok(f'{duong}: bị chặn thì không ghi gì', dem() == truoc)


# ---------- Tệp vận đơn ----------
def van_don(db, xlsx):
    dau = ['Mã vận đơn', 'Thời gian tạo đơn', 'Nội dung hàng hóa', 'Tiền thu hộ COD', 'COD thực thu', 'Trạng thái vận đơn', 'SĐT người nhận']
    a = ['VDT1', vn(-3) + ' 08:30', 'BD522 Xanh L', '500.000', '500.000', 'Giao thành công', '0900000001']
    b = ['VDT2', vn(-2) + ' 09:00', 'BD600 Đen M', '300000', '300000', 'Đang chuyển hoàn', '0900000077']
    c = ['VDT3', vn(-2) + ' 10:00', 'BD600 Đen L', '200000', '0', 'Đang giao hàng', '0900000078']
    tep = xlsx({'Danh sách': [['Bảng xuất từ hãng'], dau, a, b, c, ['', vn(-2), 'BD600', '100000', '0', 'Đang giao hàng', '']]})
    dem = lambda: q(db, "SELECT (SELECT COUNT(*) FROM van_don),(SELECT COUNT(*) FROM nap_ads),(SELECT COUNT(*) FROM nhat_ky WHERE viec='Nạp vận đơn')")[0]  # noqa: E731
    quyen_nap('/api/nap_vd', tep, dem)
    tep_hong('/api/nap_vd', xlsx, dem, tep)
    for so_lon in ('9' * 19, '9' * 400):
        bao_o_lon('/api/nap_vd', xlsx({'A': [dau, a, b[:3] + [so_lon] + b[4:]]}), 3, 'Tiền thu hộ COD', dem)
    r = gui('quanly', '/api/nap_vd/xem', xlsx({'A': [[x for x in dau if x != 'COD thực thu'], a[:4] + a[5:]]}))
    ok('vận đơn: thiếu một cột bắt buộc thì báo', bao(r, 400), r)

    st, d = gui('quanly', '/api/nap_vd/xem', tep)
    ok('vận đơn, xem trước: số đơn, khoảng ngày, dòng bỏ', st == 200 and [d[k] for k in ('so', 'moi', 'doi', 'giu', 'bo', 'tu', 'den')] == [3, 3, 0, 0, 1, ng(-3), ng(-2)], d)
    ok('vận đơn, xem trước: tiền hoàn chỉ tính đơn đã có kết quả', d['hoan'] == dict(don=2, so=1, tien=300000, cod=800000, pt=37.5), d['hoan'])
    ok('vận đơn, xem trước: đếm trạng thái, khách đã có, nhắc dòng thiếu mã', {x['ten']: x['so'] for x in d['tt']} == {'Giao thành công': 1, 'Đang chuyển hoàn': 1, 'Đang giao hàng': 1}
       and d['co_khach'] == 1 and any('1 dòng thiếu mã vận đơn' in x for x in d['canh_bao']), (d['tt'], d['co_khach'], d['canh_bao']))
    ok('vận đơn: xem trước không ghi gì', dem() == (0, 0, 0), dem())

    st, d = gui('quanly', '/api/nap_vd/luu?ten=thu.xlsx', tep)
    ok('vận đơn, lưu: đúng số đã xem trước', st == 200 and [d[k] for k in ('so', 'moi', 'doi', 'giu', 'bo')] == [3, 3, 0, 0, 1], d)
    ds = lambda: q(db, 'SELECT ma_vd,ngay,ma,cod,thuc_thu,tt_goc,sdt,tinh_hoan,customer_id FROM van_don ORDER BY ma_vd')  # noqa: E731
    dung = [('VDT1', ng(-3), 'BD522', 500000, 500000, 'Giao thành công', '0900000001', 1, 1), ('VDT2', ng(-2), 'BD600', 300000, 300000, 'Đang chuyển hoàn', '0900000077', 1, None),
            ('VDT3', ng(-2), 'BD600', 200000, 0, 'Đang giao hàng', '0900000078', 0, None)]
    ok('vận đơn: ghi đúng từng ô, nối đúng khách theo số điện thoại', ds() == dung, ds())
    ls = goi('quanly', '/api/nap_ads')[1]
    ok('vận đơn: lịch sử nạp có tên tệp, số dòng', ls['ds'][0]['tep'] == 'thu.xlsx' and ls['ds'][0]['so'] == 3 and ls['moi_nhat']['vd']['so'] == 3 and ls['moi_nhat']['vd']['ngay'] == ng(-2), ls)
    d = gui('quanly', '/api/nap_vd/luu', tep)[1]
    ok('vận đơn: nạp lại đúng tệp đó thì không đổi gì', [d[k] for k in ('moi', 'doi', 'giu')] == [0, 0, 3] and ds() == dung, d)
    q(db, "UPDATE van_don SET cuu_tt='Hẹn giao lại', cuu_ghi='Khách bận' WHERE ma_vd='VDT3'")
    moi = xlsx({'A': [dau, a[:5] + ['Đang giao hàng', a[6]], c[:4] + ['200000', 'Giao thành công', c[6]]]})
    d = gui('quanly', '/api/nap_vd/luu', moi)[1]
    ok('vận đơn: tệp cũ không kéo đơn đã xong về đang giao, đơn khác vẫn được cập nhật', [d[k] for k in ('moi', 'doi', 'giu')] == [0, 1, 1] and [(r[0], r[4], r[5]) for r in ds()]
       == [('VDT1', 500000, 'Giao thành công'), ('VDT2', 300000, 'Đang chuyển hoàn'), ('VDT3', 200000, 'Giao thành công')], (d, ds()))
    ok('vận đơn: nạp lại không xóa kết quả gọi cứu đơn', q(db, "SELECT cuu_tt,cuu_ghi FROM van_don WHERE ma_vd='VDT3'") == [('Hẹn giao lại', 'Khách bận')])


# ---------- Tệp khách và đơn cũ ----------
def khach_cu(db, xlsx):
    dau_kh = ['Mã KH', 'Họ tên', 'SĐT', 'Tỉnh/TP', 'Số đơn chốt', 'Tổng doanh thu', 'Doanh thu sau hoàn', 'Số bộ đã mua', 'Số đơn hoàn', 'Ngày mua gần nhất']
    dau_don = ['Mã đơn', 'Mã KH', 'Họ tên', 'SĐT', 'Trạng thái đơn', 'Doanh thu', 'Ngày', 'Nội dung đặt gốc', 'Số bộ']
    n1, n2 = '0900000011', '0900000012'
    tab = {'Khách hàng CRM': [dau_kh, ['KH1', 'Khách Một', n1, 'Hà Nội', '2', '900000', '900000', '2', '0', vn(-30)], ['KH2', 'Khách Hai', n2, 'Huế', '1', '300000', '0', '1', '1', vn(-50)],
                              ['KH3', 'Tên trong tệp', '0900000001', 'Đà Nẵng', '0', '0', '0', '0', '0', '']],
           'Đơn hàng': [dau_don, ['DHT1', 'KH1', 'Khách Một', n1, 'Đã chốt', '500000', vn(-60), 'BD522XAL', '1'], ['DHT2', 'KH1', 'Khách Một', n1, 'Đã chốt', '400.000', vn(-30), 'BD600DEM', '1'],
                        ['DHT3', 'KH2', 'Khách Hai', n2, 'Đã hoàn', '300000', vn(-50), 'BD522XAL', '1'], ['DHT4', 'KH1', '', n1, 'Trùng/không tính', '1', vn(-30), 'BD522XAL', '1'],
                        ['DHT5', '', 'Không số', '', 'Đã chốt', '70000', vn(-30), 'BD522XAL', '1']],
           'Khách tiềm năng': [['Mã KH', 'Họ tên', 'SĐT', 'Tình trạng tư vấn'], ['TN1', 'Khách Hỏi', '0900000013', 'Không nghe máy']]}
    tep = xlsx(tab)
    dem = lambda: q(db, 'SELECT (SELECT COUNT(*) FROM customers),(SELECT COUNT(*) FROM orders),(SELECT COUNT(*) FROM don_dong),(SELECT COUNT(*) FROM nhat_ky WHERE viec LIKE \'Nạp khách%\')')[0]  # noqa: E731
    quyen_nap('/api/nap_khach', tep, dem)
    tep_hong('/api/nap_khach', xlsx, dem, tep)
    for so_lon in ('9' * 20, '9' * 400):
        dong = tab['Đơn hàng'][2]
        bao_o_lon('/api/nap_khach', xlsx(tab | {'Đơn hàng': [*tab['Đơn hàng'][:2], [*dong[:5], so_lon, *dong[6:]], *tab['Đơn hàng'][3:]]}), 3, 'Doanh thu', dem)
    for bo in ('Khách hàng CRM', 'Đơn hàng'):
        r = gui('quanly', '/api/nap_khach/luu', xlsx({k: v for k, v in tab.items() if k != bo}))
        ok(f'khách cũ: thiếu tab {bo} thì nói rõ tên tab', bao(r, 400) and bo in r[1]['loi'], r)
    r = gui('quanly', '/api/nap_khach/luu', xlsx(tab | {'Đơn hàng': [['Mã đơn', 'SĐT'], ['DHT1', n1]]}))
    ok('khách cũ: thiếu cột bắt buộc thì báo, không ghi nửa chừng', bao(r, 400) and dem() == (1, 0, 0, 0), (r, dem()))

    st, d = gui('quanly', '/api/nap_khach/xem', tep)
    ok('khách cũ, xem trước: số sẽ nạp', st == 200 and d['du_kien'] == dict(khach=3, tiem_nang=1, vip=0, don=3, dong_hang=3) and d['tab'] == {'Khách hàng CRM': 3, 'Đơn hàng': 5, 'Khách tiềm năng': 1}, d)
    ok('khách cũ, xem trước: đơn bỏ qua có lý do, nhắc tab thiếu và khách đã có', [(x['ma_don'], x['dong']) for x in d['don_bo_qua']] == [('DHT4', 5), ('DHT5', 6)] and any('Khách chỉ có ở tab VIP' in x for x in d['canh_bao'])
       and any(x.startswith('1 khách đã có trong CRM') for x in d['canh_bao']), d)
    ok('khách cũ: xem trước không ghi gì', dem() == (1, 0, 0, 0), dem())

    st, d = gui('quanly', '/api/nap_khach/luu', tep)
    ok('khách cũ, lưu: đúng số đã xem trước', st == 200 and {k: d['them'][k] for k in ('khach', 'tiem_nang', 'vip', 'don', 'dong_hang', 'khach_dien_them')}
       == dict(khach=2, tiem_nang=1, vip=0, don=3, dong_hang=3, khach_dien_them=1) and [x['ma_don'] for x in d['don_bo_qua']] == ['DHT4', 'DHT5'], d)
    dc = {x['ten']: (x['tep'], x['crm'], x['khop']) for x in d['doi_chieu']}
    ok('khách cũ: bảng đối chiếu so đúng tệp với CRM', dc['Khách đã mua'] == (3, 3, True) and dc['Tổng doanh thu'] == (1200000, 1200000, True) and dc['Doanh thu sau hoàn'] == (900000, 900000, True)
       and dc['Đơn đã chốt (cả đơn hoàn, đang giao)'] == (4, 3, False), dc)
    kh = {r[0]: r[1:] for r in q(db, 'SELECT phone,name,area,so_don_mua,tien_mua,status FROM customers')}
    ok('khách cũ: ghi đúng tên, số đơn, tiền đã trừ đơn hoàn', kh[n1][:4] == ('Khách Một', 'Hà Nội', 2, 900000) and kh[n2][:4] == ('Khách Hai', 'Huế', 0, 0) and kh['0900000013'][4] == 'Không nghe máy', kh)
    ok('khách đang có: giữ tên trong CRM, chỉ điền ô trống', kh['0900000001'][:2] == ('Khách có sẵn', 'Đà Nẵng'), kh['0900000001'])
    don = q(db, 'SELECT ma_don_cu,total,status,substr(created,1,10),(SELECT GROUP_CONCAT(ma) FROM don_dong WHERE order_id=o.id) FROM orders o ORDER BY ma_don_cu')
    ok('khách cũ: ghi đúng từng đơn', don == [('DHT1', 500000, 'Giao thành công', ng(-60), 'BD522'), ('DHT2', 400000, 'Giao thành công', ng(-30), 'BD600'), ('DHT3', 300000, 'Hoàn hàng', ng(-50), 'BD522')], don)
    truoc = dem()
    d = gui('quanly', '/api/nap_khach/luu', tep)[1]
    ok('khách cũ: nạp lại không nhân đôi', not any(d['them'].values()) and dem()[:3] == truoc[:3], (d['them'], dem(), truoc))


# ---------- Ngưỡng, sao ở Phân tích Ads ----------
def phan_tich(db):
    khoa = 'SELECT COUNT(*) FROM settings WHERE key LIKE \'ms_phan_tich%\''
    n = dict(tot='5,5', toi_thieu=3, chi='200000')
    for ai, ma in (('la', 401), ('sale', 403), ('giam_doc', 403)):
        ok(f'ngưỡng, sao: {ai} bị chặn', bao(goi(ai, '/api/ads/phan_tich/nguong', n), ma) and bao(goi(ai, '/api/ads/phan_tich/sao', dict(loai='ma', ten='BD522', bat=True)), ma))
    for sai in (dict(tot='x'), dict(tot=None), dict(tot=0), dict(tot=101), dict(tot='nan'), dict(toi_thieu=5.5), dict(toi_thieu=-1), dict(chi=-1), dict(chi='x'), dict(chi=100_000_001)):
        r = goi('marketing', '/api/ads/phan_tich/nguong', n | sai)
        ok(f'ngưỡng sai thì báo: {sai}', bao(r, 400), r)
    for sai in ({}, dict(loai='lạ', ten='x', bat=True), dict(loai='camp', ten=' ', bat=True), dict(loai=['ma'], ten='x', bat=True)):
        r = goi('marketing', '/api/ads/phan_tich/sao', sai)
        ok(f'sao sai thì báo: {sai}', bao(r, 400), r)
    ok('ngưỡng, sao: sai hoặc bị chặn thì không lưu gì', q(db, khoa) == [(0,)])
    xem = lambda: goi('quanly', '/api/ads/phan_tich')[1]  # noqa: E731
    ok('ngưỡng ban đầu', xem()['nguong'] == dict(tot=6, toi_thieu=4, chi=150000), xem().get('nguong'))
    st, d = goi('marketing', '/api/ads/phan_tich/nguong', n)
    ok('ngưỡng: lưu xong cả đội đọc ra đúng, nhận dấu phẩy', st == 200 and d['nguong'] == xem()['nguong'] == dict(tot=5.5, toi_thieu=3, chi=200000), d)
    dat = lambda ten, bat, loai='ma': goi('marketing', '/api/ads/phan_tich/sao', dict(loai=loai, ten=ten, bat=bat))  # noqa: E731
    co = lambda cap: [x['ten'] for x in goi('quanly', f'/api/ads/phan_tich?cap={cap}')[1]['ds'] if x['sao']]  # noqa: E731
    ok('sao: bật hai lần chỉ một dòng, đúng loại', [dat('BD522', True), dat('BD522', True), dat('BD600', True), dat('Page 1', True, 'page')][0] == (200, {'sao': True})
       and sorted(co('ma')) == ['BD522', 'BD600'] and co('page') == ['Page 1'] and co('tk') == [], (co('ma'), co('page')))
    ok('sao: dòng theo dõi luôn nằm trên cùng', [x['sao'] for x in goi('quanly', '/api/ads/phan_tich?cap=ma')[1]['ds']][:2] == [True, True])
    ok('sao: bỏ dòng nào mất dòng đó, bỏ dòng không có thì thôi', dat('BD522', False) == dat('BD999', False) == (200, {'sao': False}) and co('ma') == ['BD600'], co('ma'))
    q(db, "UPDATE settings SET value=? WHERE key='ms_phan_tich_sao'", json.dumps(dict(camp=[f'c{i}' for i in range(200)])))
    ok('sao: quá 200 dòng thì báo, bỏ bớt vẫn được', bao(dat('thêm', True, 'camp'), 400) and dat('c0', False, 'camp')[0] == 200 and dat('thêm', True, 'camp')[0] == 200)


# ---------- Chép kế hoạch lên camp ----------
def chep(db):
    for ai, ma in (('la', 401), ('sale', 403)):
        ok(f'chép kế hoạch, tổng quan: {ai} bị chặn', bao(goi(ai, '/api/camp/chep'), ma) and bao(goi(ai, '/api/camp/tong_quan'), ma))
    ok('chép: ngày trống, ngày sai thì báo', bao(goi('marketing', '/api/camp/chep'), 400) and bao(goi('marketing', '/api/camp/chep?ngay=abc'), 400) and bao(goi('marketing', '/api/camp/chep?ngay=2026-02-31'), 400))
    for ngay, stt, ma, tien, kieu, ten, ly, du in ((1, 2, 'BD600', 250000, 'moi', '=1+1', 'dòng một\nhai\tba', 0), (1, 1, 'BD522', 1500000, 'nb', '01 - BD522', '', 0), (1, 3, 'BD700', 999, 'moi', 'dự phòng', '', 1), (2, 1, 'BD800', 5, 'moi', 'ngày khác', '', 0)):
        q(db, "INSERT INTO camp_ke_hoach(ngay,stt,ma,tk,page,ngan_sach,kieu,camp_goc,ten_camp,ly_do,du_phong) VALUES(?,?,?,'TK 1','Page 1',?,?,?,?,?,?)", ng(ngay), stt, ma, tien, kieu, 'gốc' if kieu == 'nb' else '', ten, ly, du)
    st, d = goi('giam_doc', '/api/camp/chep')
    dong = [x.split('\t') for x in d.get('chu', '').split('\n')]
    ok('chép: mặc định là ngày mai, đúng thứ tự, không lấy dự phòng', st == 200 and d['so'] == 2 and len(dong) == 5 and [x[:2] for x in dong[2:]] == [['1', 'BD522'], ['2', 'BD600'], ['', 'Tổng']], d)
    ok('chép: đủ ô để dán vào Sheet', all(len(x) == 11 for x in dong[1:]) and dong[2] == ['1', 'BD522', 'TK 1', 'Page 1', 'CBO', 'Tin nhắn mua hàng', '1.500.000', 'Nhân bản', 'gốc', '01 - BD522', ''], dong)
    ok('chép: không thành công thức, không vỡ dòng', dong[3][6:] == ['250.000', 'Mới', '', "'=1+1", 'dòng một hai ba'], dong[3])
    ok('chép: dòng tổng cộng đúng ngân sách', dong[4][6:8] == ['1.750.000', '2 camp'], dong[4])
    ok('chép: chọn ngày khác thì ra ngày đó', goi('marketing', f'/api/camp/chep?ngay={ng(2)}')[1]['so'] == 1)


# ---------- Tổng quan đầu thẻ Quyết định ----------
def tong_quan(db):
    lay = lambda ky: goi('marketing', f'/api/camp/tong_quan?ky={ky}')  # noqa: E731
    ok('tổng quan: chưa có số thì nói là chưa có', all(lay(k) == (200, {'co': False}) for k in ('nay', 'qua', 'ba', 'bay')), lay('nay'))
    ok('tổng quan: khoảng ngày lạ thì báo', bao(lay('nam'), 400))
    for i, ten in ((1, 'BD522 có đơn'), (2, 'BD600 không đơn')):
        q(db, "INSERT INTO fb_camp(id,ten,tk,mess) VALUES(?,?,'TK 1',1)", f'k{i}', ten)
        q(db, 'INSERT INTO fb_qc(id,camp_id) VALUES(?,?)', f'10000000{i}', f'k{i}')
        for n in (0, -1):
            q(db, 'INSERT INTO fb_qc_ngay(ngay,qc_id,camp_id,chi,tin_nhan) VALUES(?,?,?,?,3)', ng(n), f'10000000{i}', f'k{i}', 400000 if i == 1 else 100000)
    q(db, "INSERT INTO settings(key,value) VALUES('nguon_ads_that',?)", json.dumps(dict(luc=ng(0) + 'T00:01:00', tu=ng(-1))))
    for i, (n, tien, qc) in enumerate(((0, 2000000, '100000001'), (0, 300000, ''), (-1, 1000000, '100000001')), 1):
        q(db, "INSERT INTO orders(customer_id,user_id,hang,so_luong,loai,subtotal,total,receiver,phone,address,pay,eta,status,created,cu,nguon,ma_ngoai) VALUES(1,1,'BD522',1,'Bán',?,?,'x','0','x','COD','','Chờ giao',?,1,'pancake',?)", tien, tien, ng(n) + 'T00:00:30', f'p{i}')
        q(db, "INSERT INTO don_pos(order_id,shop,ma,tt_goc,quang_cao) SELECT id,'1',ma_ngoai,1,? FROM orders WHERE ma_ngoai=?", qc, f'p{i}')
    d = lay('nay')[1]
    ok('tổng quan hôm nay: tổng đơn, đơn từ ads, chi, ROAS', d.get('co') and d['co_don'] and (d['tu'], d['den'], d['don_tong'], d['dt_tong']) == (ng(0), ng(0), 2, 2300000)
       and {k: d['tong'][k] for k in ('chi', 'dt', 'don', 'roas', 'chi_don')} == dict(chi=500000, dt=2000000, don=1, roas=4.0, chi_don=500000), d)
    ok('tổng quan: tiền lãng phí là camp không ra đơn', (d['lang_phi']['chi'], d['lang_phi']['camp']) == (100000, 1), d['lang_phi'])
    d = lay('qua')[1]
    ok('tổng quan hôm qua tách riêng', (d['tu'], d['dt_tong'], d['tong']['chi'], d['tong']['roas']) == (ng(-1), 1000000, 500000, 2.0), d)
    pt = goi('marketing', f'/api/ads/phan_tich?tu={ng(0)}&den={ng(0)}')[1]
    ok('tổng quan khớp màn Phân tích Ads', (pt['tong']['chi'], pt['dt_tong']) == (500000, 2300000), pt.get('tong'))


# ---------- Chênh lệch giảm giá ----------
def ky_truoc():
    """Kỳ liền trước kỳ này (ngày 15 tới 14 tháng sau), tính riêng để không dùng lại hàm đang kiểm."""
    d = dt.date.today()
    cuoi = (d if d.day >= 15 else d.replace(day=1) - dt.timedelta(days=1)).replace(day=14)
    return dict(tu=(cuoi.replace(day=1) - dt.timedelta(days=1)).replace(day=15).isoformat(), den=cuoi.isoformat())


def so_ky(db):
    """Xem mốc kỳ (theo_ky) thì Dashboard, Báo cáo so đúng đoạn đó của kỳ trước; khoảng khác, kể cả 7 ngày tình cờ bắt đầu ngày 15, giữ cách cũ."""
    r = chay_ma(db, """import datetime as dt
from crm import du_an; du_an.nap_api()
from crm.bc_chung import _ky_truoc
n = lambda s: dt.date.fromisoformat(s)
so = lambda a, b, k=True: _ky_truoc(a, b, (n(b) - n(a)).days + 1, k)
for a, b, c in (('2026-12-15', '2027-01-02', ('2026-11-15', '2026-12-03')),   # kỳ 11 tới hôm nay
                ('2026-12-15', '2027-01-14', ('2026-11-15', '2026-12-14')),   # trọn kỳ 31 ngày so trọn kỳ 30 ngày
                ('2026-12-15', '2027-01-13', ('2026-11-15', '2026-12-14')),
                ('2026-11-15', '2026-12-14', ('2026-10-15', '2026-11-14')),
                ('2027-03-15', '2027-04-13', ('2027-02-15', '2027-03-14')),   # kỳ trước chỉ có 28 ngày thì dừng ở ngày 14
                ('2027-01-15', '2027-01-16', ('2026-12-15', '2026-12-16')),
                ('2026-12-15', '2026-12-15', ('2026-12-14', '2026-12-14')),   # một ngày vẫn so hôm trước
                ('2026-12-16', '2027-01-02', ('2026-11-28', '2026-12-15')),   # không từ đầu kỳ thì lùi đúng số ngày
                ('2026-11-15', '2027-01-02', ('2026-09-27', '2026-11-14')),   # dài hơn một kỳ cũng vậy
                ('2027-01-01', '2027-01-02', ('2026-12-01', '2026-12-02'))):  # từ đầu tháng vẫn so tháng trước
    assert so(a, b) == c, (a, b, so(a, b), c)
assert so('2027-01-15', '2027-01-21', False) == ('2027-01-08', '2027-01-14')   # mốc 7 ngày
from crm import doanh_so as s
s.hom_nay = lambda: '2027-01-02'
assert s.han_truoc('2026-12-15', '2026-11-15') == '2026-12-04'   # hàng đã giao của kỳ trước tính hết ngày 03/12
from crm.bc_chung import thieu_truoc
assert [thieu_truoc(*x) for x in (('2026-12-15', '2027-01-02', '2026-11-15'), ('2027-01-15', '2027-01-20', '2026-12-15'), ('2026-12-28', '2027-01-02', '2026-12-22'), ('2026-11-27', '2026-11-27', '2026-11-26'))] == ['2026-11-27', '', '', '']""", '2026-11-27')
    ok('so kỳ: từ ngày 15 thì so cùng đoạn của kỳ trước, khoảng khác giữ cách cũ', not r.returncode, r.stderr[-400:])
    k = ky_truoc()
    lui = lambda d, n: (dt.date.fromisoformat(d) + dt.timedelta(days=n)).isoformat()
    a = ky_truoc_cua(k['tu'])
    for ten, den, den_truoc in (('một đoạn', lui(k['tu'], 11), lui(a, 11)), ('trọn kỳ', k['den'], lui(k['tu'], -1))):
        q = f"tu={k['tu']}&den={den}&theo_ky=1"
        d, b = goi('quanly', f'/api/dashboard?{q}')[1], goi('quanly', f'/api/bao_cao?{q}&so_sanh=1')[1]
        dung = goi('quanly', f'/api/bao_cao?tu={a}&den={den_truoc}')[1]
        ok(f'so kỳ, {ten}: Dashboard và Báo cáo cùng so với kỳ trước', [(x['truoc']['tu'], x['truoc']['den']) for x in (d, b)] == [(a, den_truoc)] * 2, (d['truoc']['tu'], d['truoc']['den'], a, den_truoc))
        ok(f'so kỳ, {ten}: số đem so bằng số khi mở thẳng đoạn đó', [(x['truoc']['tong']['doanh_thu'], x['truoc']['tong']['so_don']) for x in (d, b)] == [(dung['tong']['doanh_thu'], dung['tong']['so_don'])] * 2 and dung['tong']['so_don'] > 0, (d['truoc']['tong'], dung['tong']))
        t = goi('quanly', f'/api/dashboard/quan_tri?{q}')[1]
        ok(f'so kỳ, {ten}: phần Quản trị so cùng đoạn, bảng sale cộng lại bằng số đó', t['truoc'] == [a, den_truoc] and t['sale']['tong']['truoc'] == dung['tong']['doanh_thu'], (t['truoc'], t['sale']['tong']))
        m = [goi('quanly', f"{p}?tu={k['tu']}&den={den}&so_sanh=1")[1]['truoc'] for p in ('/api/dashboard', '/api/bao_cao')]
        ok(f'so kỳ, {ten}: không gửi mốc kỳ thì lùi đúng số ngày như trước', all(x['den'] == lui(k['tu'], -1) for x in m), [(x['tu'], x['den']) for x in m])
        sp = goi('quanly', '/api/bao_cao/mot_ma/chon')[1]['ds'][0]['ma']
        ok(f'so kỳ, {ten}: trang một sản phẩm cũng báo thiếu số', (lambda y: y['thieu'] == ('2026-11-27' if y['truoc'][0] < '2026-11-27' else ''))(goi('quanly', f'/api/bao_cao/mot_ma?ma={sp}&{q}')[1]))
        ok(f'so kỳ, {ten}: kỳ trước bắt đầu trước ngày CRM có số thì báo thiếu để màn không ghi tăng giảm', d['truoc']['thieu'] == b['truoc']['thieu'] == t['thieu'] == ('2026-11-27' if a < '2026-11-27' else ''), (d['truoc']['thieu'], t['thieu']))


def ky_truoc_cua(tu):
    """Ngày 15 của tháng liền trước ngày tu."""
    return (dt.date.fromisoformat(tu).replace(day=1) - dt.timedelta(days=1)).replace(day=15).isoformat()


def chenh_giam(db):
    """Ví dụ của chủ dự án: 1 bộ 675.000đ được giảm 5% còn 641.000đ, bán 608.000đ thì chênh 33.000đ. Đơn bịa dồn vào một ngày riêng để không lẫn đơn của phần khác."""
    ngay = ng(-1)
    k = ky_truoc()
    lui = lambda d, n: (dt.date.fromisoformat(d) + dt.timedelta(days=n)).isoformat()
    giua, truoc, sau = lui(k['tu'], 10), lui(k['tu'], -1), lui(k['tu'], 11)
    r = chay_ma(db, f"""import json
from crm import core
db = core.db()
db.execute("INSERT INTO customers(id,name,phone,owner_id,status,created,updated) VALUES(701,'K1','0911000701',2,'Data mới','{ngay}','{ngay}'),(702,'K2','0911000702',1,'Data mới','{ngay}','{ngay}')")
def don(i, kh, goc, giam, mon, st='Chờ giao', loai='Bán', ud=0, so=None, ship=30000):
    db.execute("INSERT INTO orders(id,customer_id,user_id,loai,hang,so_luong,subtotal,discount,ship,total,uu_dai,uu_dai_ct,receiver,phone,address,pay,eta,status,created) VALUES(?,?,?,?,'x',?,?,?,?,?,?,?,'x','0','x','COD','{ng(3)}',?,'{ngay}T09:00:00')",
               (i, kh, 2 if kh == 701 else 1, loai, so or sum(m[1] for m in mon), goc - ud, giam, ship, goc - ud - giam + ship, ud, json.dumps([dict(ten='c', tien=ud, ship=0)]) if ud else '', st))
    for ma, n, gia, tang in mon: db.execute('INSERT INTO don_dong(order_id,ma,so_luong,gia,tang) VALUES(?,?,?,?,?)', (i, ma, n, gia, tang))
don(9001, 701, 675000, 67000, [('BD1', 1, 675000, 0)])                                  # 33.000
don(9002, 701, 675000, 34000, [('BD1', 1, 675000, 0)])                                  # đúng quy định
don(9003, 701, 1355000, 135500, [('BD1', 1, 675000, 0), ('BD2', 1, 680000, 0)])         # đúng 10%: cả hai giá đều 1.220.000
don(9004, 702, 3375000, 675000, [('BD1', 5, 675000, 0)])                                # 5 bộ 15%, giảm 20%: 2.869.000 - 2.700.000 = 169.000
don(9005, 702, 4050000, 810000, [('BD1', 6, 675000, 0), ('BD2', 1, 0, 1)])              # 6 bộ 20%, quà không đếm
don(9006, 702, 775000, 77500, [('BD1', 1, 675000, 0), ('LOT', 1, 100000, 0)])           # món khác không đếm là bộ: 736.000 - 698.000 = 38.000
don(9007, 702, 1000000, 0, [('BD1', 1, 1000000, 0)], ud=150000)                         # giảm qua combo cũng là giảm: 100.000
don(9008, 702, 675000, 300000, [('BD1', 1, 675000, 0)], so=2)                           # còn món chưa khớp mã
don(9009, 702, 100000, 50000, [('LOT', 1, 100000, 0)])                                  # không có bộ
db.execute("INSERT OR REPLACE INTO san_pham(ma,ten,gia,gia_duyet) VALUES('BD971','BD971',675000,1),('BD972','BD972',655000,1),('BD973','BD973',900000,0)")
don(9012, 702, 608000, 0, [('BD971', 1, 608000, 0)])                                    # gõ thẳng giá đã giảm: 33.000
don(9013, 702, 1130500, 0, [('BD971', 1, 573000, 0), ('BD972', 1, 557500, 0)])          # gõ gộp -15%: 1.197.000 - 1.131.000 = 66.000
don(9014, 702, 675000, 34000, [('BD973', 1, 675000, 0)])                                # giá danh mục chưa duyệt thì không dùng
don(9015, 702, 742000, 34000, [('BD1', 1, 675000, 0)], ud=67000)                          # POS chép lại giá đủ, ưu đãi còn nguyên: không cộng hai lần, chênh 0
for i, luc in ((9021, '{k['tu']}'), (9022, '{giua}'), (9023, '{truoc}'), (9024, '{sau}'), (9025, '{ky_truoc_cua(k['tu'])}')):  # đầu kỳ, giữa kỳ, trước kỳ một ngày, sau ngày đang xem một ngày
    don(i, 701 if i == 9022 else 702, 675000, 67000, [('BD1', 1, 675000, 0)])
    db.execute("UPDATE orders SET created=? WHERE id=?", (luc + 'T00:00:00', i))
don(9010, 702, 675000, 300000, [('BD1', 1, 675000, 0)], st='Hủy đơn')
don(9011, 702, 675000, 300000, [('BD1', 1, 675000, 0)], loai='Đổi')
db.commit()""")
    ok('chênh giảm giá: dựng đơn bịa', not r.returncode, r.stderr[-800:])
    duong, mot = '/api/don/chenh_giam', f'tu={ngay}&den={ngay}'
    st, d = goi('quanly', f'{duong}?{mot}')
    man = goi('quanly', f'/api/don?{mot}')[1]
    ok('chênh giảm giá: tổng tiền, số đơn đúng theo quy định', st == 200 and [d.get(k) for k in ('tien', 'don', 'xet', 'chua_ro', 'khong_bo', 'thap')] == [33000 + 169000 + 38000 + 100000 + 33000 + 66000, 6, 11, 1, 1, 2], d)
    ok('chênh giảm giá: doanh số bằng Doanh thu của màn, tỷ lệ đúng công thức', d['doanh_so'] == man['tinh']['doanh_thu'] > 0 and d['tl'] == round(d['tien'] / d['doanh_so'] * 100, 1) and d['canh'] is False, (d, man['tinh']))
    ok('chênh giảm giá: bấm ô trạng thái, ô Để lại số thì số giữ nguyên như các ô cạnh', all(goi('quanly', f'{duong}?{mot}&{k}')[1] == d for k in ('status=huy', 'status=cho', 'loc=de_so')))
    ok('chênh giảm giá: lọc theo mã, theo sale thì tính đúng phần đó', goi('quanly', f'{duong}?{mot}&ma_sp=LOT')[1]['tien'] == 38000 and goi('quanly', f'{duong}?{mot}&owner=2')[1]['tien'] == 33000)
    s = goi('sale', f'{duong}?{mot}')[1]
    ok('chênh giảm giá: sale chỉ thấy phần khách của mình', (s['tien'], s['xet']) == (33000, 3) and s['doanh_so'] == goi('sale', f'/api/don?{mot}')[1]['tinh']['doanh_thu'], s)
    lk, g = f'tu={giua}&den={giua}', f"tu={k['tu']}&den={giua}"
    d, man = goi('quanly', f'{duong}?{lk}')[1], goi('quanly', f'/api/don?{g}')[1]
    l = d['luy_ke']
    ok('lũy kế: từ đầu kỳ tới ngày đang xem, đơn trước kỳ và sau ngày đó không tính', (d['tien'], d['don'], l['tien'], l['don']) == (33000, 1, 66000, 2) and (l['tu'], l['den'], l['het']) == (k['tu'], giua, k['den']), d)
    ok('lũy kế: doanh số bằng Doanh thu của màn khi chọn đúng khoảng đó', l['doanh_so'] == man['tinh']['doanh_thu'] > 0 and l['tl'] == round(6600000 / l['doanh_so'], 1), (l, man['tinh']))
    ok('lũy kế: giữ bộ lọc khác, sale chỉ thấy phần mình', goi('quanly', f'{duong}?{lk}&owner=2')[1]['luy_ke']['tien'] == 33000 == goi('sale', f'{duong}?{lk}')[1]['luy_ke']['tien'])
    r = chay_ma(db, f"""from crm import core
db = core.db()
db.execute("UPDATE orders SET user_id=1 WHERE id=9002")  # người khác bán, khách nay do sale này phụ trách
db.commit()""")
    for ai in ('sale', 'quanly'):
        s, m = goi(ai, f'{duong}?{mot}')[1], goi(ai, f'/api/don?{mot}&moi=100')[1]
        bang = sum(o['total'] for o in m['ds'] if o['status'] not in ('Hủy đơn', 'Hoàn hàng') and not o.get('cu'))  # đơn mua từ trước khi dùng CRM màn cũng để riêng
        ok(f'chênh giảm giá: khách đã đổi người, {ai} vẫn thấy doanh số bằng đúng các đơn trong bảng', not r.returncode and s['doanh_so'] == bang > 0 and (m['tinh']['doanh_thu'] == bang) is (ai == 'quanly'), (s, bang, m['tinh']))
    ok('chênh giảm giá: không có đơn thì chưa có tỷ lệ, không báo đỏ', [goi('quanly', f'{duong}?tu={ng(30)}&den={ng(30)}')[1][k] for k in ('tl', 'canh', 'tien')] == [None, False, 0])
    ok('chênh giảm giá: chưa đăng nhập, bộ lọc sai thì báo', goi('la', duong)[0] == 401 and bao(goi('quanly', f'{duong}?loc=bay'), 400))
    r = chay_ma(db, """from types import SimpleNamespace as N
from unittest import mock
from crm import du_an; du_an.nap_api()
from da import chenh_giam as c
assert [c.muc(n) for n in range(9)] == [None, 5, 10, 10, 15, 15, 20, 20, 20]
assert [tuple(c.ky_xem(d, n).values()) for d, n in (('2027-01-02', '2027-01-02'), ('', '2027-01-02'), ('2027-02-01', '2027-01-02'), ('2026-12-14', '2027-01-02'), ('2027-01-15', '2027-01-20'))] == [
    *[('Kỳ 11', '2026-12-15', '2027-01-02', '2027-01-14')] * 3, ('Kỳ 10', '2026-11-15', '2026-12-14', '2026-12-14'), ('Kỳ 12', '2027-01-15', '2027-01-15', '2027-02-14')]
assert [c.tron(x) for x in (641250, 641499, 641500, 641550, 607500)] == [641000, 641000, 642000, 642000, 608000]
assert [c.chenh(675000, x, 1) for x in (608000, 607500, 641250, 640600, 640400, 675000)] == [33000, 33000, 0, 0, 1000, 0]
def tl(tien, ds):
    with mock.patch.object(c.don_so, 'dem_tab', lambda *a: (0, 0, 0, dict(doanh_thu=ds), [])), mock.patch.object(c.don_so, 'cac_nhom', lambda d: {}), mock.patch.object(c, 'nho', lambda *a: dict(tien=tien, xet=1)):
        k = c.tinh(None, N(loc='', moi_muc=[], tach=True, dk=[], a=[])); return k['tl'], k['canh']
assert [tl(x, 1000) for x in (89, 90, 120)] == [(8.9, False), (9.0, True), (12.0, True)], tl(90, 1000)""")
    ok('chênh giảm giá: mức theo số bộ, 8,9% chưa đỏ, 9% đỏ', not r.returncode, r.stderr[-800:])


def chinh():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tam:
        db = os.path.join(tam, 't.db')
        r = chay_ma(db, 'from crm import core; core.db().close()')
        if r.returncode:
            print(r.stderr[-1500:])
            return 1
        for i, v in enumerate(VAI, 1):
            q(db, 'INSERT INTO users(id,name,username,role,active) VALUES(?,?,?,?,1)', i, 'Thử ' + v, v, v)
            q(db, 'INSERT INTO sessions(token,user_id,het_han) VALUES(?,?,?)', 't-' + v, i, ng(1) + 'T00:00:00')
        q(db, "INSERT INTO customers(id,name,phone,owner_id,status,created,updated) VALUES(1,'Khách có sẵn','0900000001',2,'Data mới',?,?)", ng(-90), ng(-90))
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            km.CONG = s.getsockname()[1]
        os.environ.update(CRM_DU_AN=DA, CRM_DB=db, CRM_PORT=str(km.CONG), CRM_HOST='127.0.0.1')
        sys.path.insert(0, LOI)
        from kiem.google_sheet import xlsx
        nk = os.path.join(tam, 'log')
        with open(nk, 'w', encoding='utf-8') as log:
            p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(LOI, 'server.py')], stdout=log, stderr=log)
            try:
                for _ in range(60):
                    try:
                        goi('', '/api/me')
                        break
                    except OSError:
                        time.sleep(0.3)
                van_don(db, xlsx)
                khach_cu(db, xlsx)
                chep(db)
                tong_quan(db)
                chenh_giam(db)
                so_ky(db)
                phan_tich(db)  # sau tổng quan: có số thì màn mới trả ngưỡng, sao
            finally:
                p.kill()
                p.wait()
        chu = ''.join(open(f, encoding='utf-8').read() for f in (nk, os.path.join(tam, 'loi.log')) if os.path.exists(f))
        ok('máy chủ không văng lỗi', 'Traceback' not in chu, chu[-1500:])
    print(f'Đúng {so[0]}, sai {so[1]}')
    return so[1]


if __name__ == '__main__':
    sys.exit(bool(chinh()))
