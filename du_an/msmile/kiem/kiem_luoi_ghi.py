"""Lưới an toàn các đường ghi của Msmile chưa bài nào gọi thành công (YC-116). Dữ liệu bịa, thư mục tạm, cổng trống bất kỳ, không gọi ra ngoài.
Đường: POST /api/nap_ads, /api/camp/lap, /api/camp/sua, /api/camp/xoa, /api/camp/duyet, /api/ads/phan_tich/ten_page.
Mỗi đường: làm đúng rồi đọc lại, người không có quyền, dữ liệu sai, bấm hai lần, bị chặn thì dữ liệu còn nguyên.
Chạy: python -X utf8 -B du_an/msmile/kiem/kiem_luoi_ghi.py"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kiem_msmile as km  # noqa: E402
from kiem_luoi import VAI, bao, gui, hong_ben_trong, q, vn  # noqa: E402
from kiem_msmile import DA, LOI, chay_ma, goi, ng, ok, so  # noqa: E402

LA = (('la', 401), ('sale', 403))
CU = 'SELECT * FROM camp_ke_hoach ORDER BY id'


def nk(db, viec):
    return q(db, 'SELECT COUNT(*) FROM nhat_ky WHERE viec LIKE ?', viec)[0][0]


# ---------- Nạp bảng số liệu quảng cáo ----------
def nap_ads(db, xlsx):
    ads = [['Ngày', 'Tài khoản', 'Chiến dịch', 'Mã SP', 'Page', 'Chi phí (đ)', 'Tin nhắn mới'],
           [vn(-3), 'TK01 - MSmile', '01 - BD522', 'BD522', 'Page 1 - Lụa Thử', '100.000', '5'], [vn(-2), 'TK01 - MSmile', '01 - BD522', 'BD522', 'Page 1 - Lụa Thử', '200000', '7'],
           ['', 'TK01 - MSmile', '01 - BD522', 'BD522', 'Page 1', '9000', '1']]
    ds = [['Ngày', 'Họ Tên', 'SĐT', 'Màu', 'Mã SP', 'Số lượng', 'Doanh thu', 'Xác nhận', 'Page', 'Chiến dịch', 'Tài khoản'],
          [vn(-2), 'Khách Thử', '0900000021', 'BD522 Xanh L', 'BD522', '1', '500.000', 'Đã chốt', 'Page 1', '01 - BD522', 'TK01 - MSmile'],
          [vn(-2), 'Khách Hỏi', '0900000022', 'BD600 Đen M', 'BD600', '1', '300000', '', 'Page 1', '', '']]
    vd = [['Mã vận đơn', 'Ngày tạo', 'Nội dung hàng hóa', 'COD thu hộ', 'COD thực thu', 'Trạng thái'], ['LGT1', vn(-1), 'BD522 Xanh L', '500000', '500000', 'Giao thành công']]
    ba = {'Data Ads MSmile': ads, 'Data Doanh số': ds, 'Vận đơn': vd}
    dem = lambda: tuple(q(db, f'SELECT COUNT(*) FROM {b}')[0][0] for b in ('ads_ngay', 'ds_dong', 'van_don', 'nap_ads', 'nhat_ky'))  # noqa: E731
    nap = lambda tep, ai='quanly': gui(ai, '/api/nap_ads?ten=thu.xlsx', tep)  # noqa: E731
    qc = lambda: q(db, 'SELECT ngay,tk,camp,ma,page,chi,tin_nhan FROM ads_ngay ORDER BY ngay,camp')  # noqa: E731
    tot, truoc = xlsx(ba), dem()
    for ai, ma in (*LA, ('marketing', 403), ('giam_doc', 403)):
        ok(f'nạp quảng cáo: {ai} bị chặn', bao(nap(tot, ai), ma))
    for ten, tep in {'trống': b'', 'không phải Excel': b'abc', 'cụt': tot[:200], 'thiếu tab': xlsx({'Lạ': [['a', 'b'], ['1', '2']]}), **hong_ben_trong(tot)}.items():
        r = nap(tep)
        ok(f'nạp quảng cáo: tệp {ten} thì báo', bao(r, 400), r)
    r = nap(xlsx({'Data Ads MSmile': [[x for x in d if x != 'Chi phí (đ)'] for d in ads[:1]] + ads[1:]}))
    ok('nạp quảng cáo: thiếu cột bắt buộc thì báo', bao(r, 400), r)
    ok('nạp quảng cáo: bị chặn, tệp hỏng thì không ghi gì', dem() == truoc, (truoc, dem()))

    st, d = nap(tot)
    ok('nạp quảng cáo: đủ ba bảng, đúng số dòng, có nhắc dòng thiếu ngày', st == 200 and [(b['ten'], b['so']) for b in d['bang']] == [('Quảng cáo', 2), ('Doanh số', 2), ('Vận đơn', 1)]
       and any('1 dòng' in c for c in d['bang'][0]['canh_bao']), d)
    dung = [(ng(-3), 'TK 1', '01 - BD522', 'BD522', 'Page 1', 100000, 5), (ng(-2), 'TK 1', '01 - BD522', 'BD522', 'Page 1', 200000, 7)]
    ok('nạp quảng cáo: ghi đúng từng ô, tên tài khoản và Page đã chuẩn', qc() == dung, qc())
    ok('nạp quảng cáo: doanh số chỉ đơn ghi Đã chốt mới là chốt', q(db, 'SELECT ngay,sdt,ma,doanh_thu,chot FROM ds_dong ORDER BY dong_so') == [(ng(-2), '0900000021', 'BD522', 500000, 1), (ng(-2), '0900000022', 'BD600', 300000, 0)],
       q(db, 'SELECT ngay,sdt,ma,doanh_thu,chot FROM ds_dong ORDER BY dong_so'))
    ls = goi('quanly', '/api/nap_ads')[1]
    ok('nạp quảng cáo: lịch sử nạp có tên tệp, ngày mới nhất', ls['ds'][0]['tep'] == 'thu.xlsx' and ls['moi_nhat']['ads']['ngay'] == ng(-2), ls)
    cu = dem()
    nap(tot)
    ok('nạp quảng cáo: nạp lại đúng tệp thì không nhân đôi', dem()[:3] == cu[:3] and qc() == dung, (cu, dem()))
    st, d = nap(xlsx({'Data Ads MSmile': [ads[0], [vn(-2), 'TK01 - MSmile', '01 - BD522', 'BD522', 'Page 1', '250000', '8']]}))
    ok('nạp quảng cáo: tệp thiếu tab thì nói rõ, bảng khác giữ nguyên', st == 200 and ['số cũ giữ nguyên' in str(b['canh_bao']) for b in d['bang']] == [False, True, True] and dem()[1:3] == cu[1:3], d)
    ok('nạp quảng cáo: thay đúng ngày có trong tệp, ngày khác còn', qc() == [dung[0], dung[1][:5] + (250000, 8)], qc())


# ---------- Tên Page ----------
def ten_page(db):
    dat = lambda ten, ai='marketing': goi(ai, '/api/ads/phan_tich/ten_page', dict(ten=ten))  # noqa: E731
    luu = lambda: json.loads((q(db, "SELECT value FROM settings WHERE key='ms_ten_page'") or [('{}',)])[0][0])  # noqa: E731
    dat({'Page 1': 'Tên đầu'})
    for ai, ma in (*LA, ('giam_doc', 403)):
        ok(f'tên Page: {ai} bị chặn', bao(dat({'Page 1': 'Đè'}, ai), ma))
    for sai in (None, 'x', ['Page 1'], {'Lạ': 'x'}, {'Page 1234': 'x'}, {'Page x': 'x'}, {f'Page {i}': 'x' for i in range(101)}):
        r = dat(sai)
        ok(f'tên Page: gửi sai thì báo: {str(sai)[:30]}', bao(r, 400), r)
    ok('tên Page: bị chặn thì tên cũ còn nguyên', luu() == {'Page 1': 'Tên đầu'}, luu())
    r = [dat({'Page 2': 'Lụa Hai'}) for _ in (1, 2)][1]
    ok('tên Page: thêm tên này không mất tên kia, bấm hai lần vẫn vậy', r[0] == 200 and luu() == {'Page 1': 'Tên đầu', 'Page 2': 'Lụa Hai'} and r[1]['ten_goi']['page'].get('Page 2') == 'Lụa Hai', (r, luu()))
    ok('tên Page: người khác mở màn cũng thấy', goi('quanly', '/api/ads/phan_tich?cap=page')[1]['ten_goi']['page'].get('Page 2') == 'Lụa Hai')
    r = dat({'Page 1': ' ', 'Page 2': ''})
    ok('tên Page: để trống thì về tên tự lấy từ Sheet', r[0] == 200 and luu() == {} and r[1]['ten_goi']['page'].get('Page 1') == 'Lụa Thử' and 'Page 2' not in r[1]['ten_goi']['page'], (r, luu()))


# ---------- Kế hoạch lên camp ----------
def ke_hoach(ngay, ai='marketing'):
    return goi(ai, f'/api/camp/quyet_dinh?ngay={ngay}')[1]['ds']


def lap(db):
    mai = ng(1)
    lam = lambda ai='marketing', **b: goi(ai, '/api/camp/lap', b)  # noqa: E731
    ok('lập kế hoạch: chưa có số quảng cáo thì báo', bao(lam(ngay=mai), 400) and not q(db, CU))
    # camp 1 còn chạy; camp 2 chi nhiều hơn, vừa tắt nên chừa tiền cho camp mới
    for i, (ma, tien, chi, bat) in enumerate((('BD522', 2400000, 400000, 1), ('BD600', 7200000, 1200000, 0)), 1):
        q(db, "INSERT INTO fb_camp(id,ten,tk,ma,page,mess,bat) VALUES(?,?,'TK 1',?,'Page 1',1,?)", f'k{i}', f'0{i} - {ma}', ma, bat)
        q(db, 'INSERT INTO fb_qc(id,camp_id) VALUES(?,?)', f'10000000{i}', f'k{i}')
        for n in range(-6, 0):
            q(db, 'INSERT INTO fb_qc_ngay(ngay,qc_id,camp_id,chi,tin_nhan) VALUES(?,?,?,?,3)', ng(n), f'10000000{i}', f'k{i}', chi)
            don = f'lg{i}{-n}'
            q(db, """INSERT INTO orders(customer_id,user_id,hang,so_luong,loai,subtotal,total,receiver,phone,address,pay,eta,status,created,cu,nguon,ma_ngoai)
                VALUES(1,1,?,1,'Bán',?,?,'x','0','x','COD','','Chờ giao',?,1,'pancake',?)""", ma, tien, tien, ng(n) + 'T08:00:00', don)
            q(db, "INSERT INTO don_pos(order_id,shop,ma,tt_goc,quang_cao) SELECT id,'1',ma_ngoai,1,? FROM orders WHERE ma_ngoai=?", f'10000000{i}', don)
            q(db, 'INSERT INTO don_dong(order_id,ma,so_luong,gia) SELECT id,?,1,? FROM orders WHERE ma_ngoai=?', ma, tien, don)
    q(db, "INSERT OR REPLACE INTO settings(key,value) VALUES('nguon_ads_that',?)", json.dumps(dict(luc=ng(0) + 'T00:01:00', tu=ng(-6))))
    for ai, ma in (*LA, ('giam_doc', 403)):
        ok(f'lập kế hoạch: {ai} bị chặn', bao(lam(ai, ngay=mai), ma))
    ok('lập kế hoạch: ngày đã qua, ngày sai thì báo', bao(lam(ngay=ng(-1)), 400) and bao(lam(ngay='abc'), 400) and bao(lam(ngay='2026-02-31'), 400))
    ok('lập kế hoạch: bị chặn thì không ghi dòng nào', not q(db, CU))

    st, d = lam(ngay=mai)
    ds = ke_hoach(mai)
    chinh = [r for r in ds if not r['du_phong']]
    con = 1600000 * 1.2 - 400000  # trần trừ camp còn chạy
    ok('lập kế hoạch: ra đề xuất cho đúng mã đang bán tốt', st == 200 and d['them'] == len(ds) > 0 and {r['ma'] for r in ds} == {'BD522', 'BD600'} and all(r['tt'] == 'de_xuat' and r['tk'] == 'TK 1' and r['page'] == 'Page 1' for r in ds), (st, d))
    ok('lập kế hoạch: camp cũ chạy tiếp cộng camp mới không quá trần 1,2 lần mức chi', 0 < sum(r['ngan_sach'] for r in chinh) <= con, (con, chinh))
    ok('lập kế hoạch: tên camp không trùng nhau', len({r['ten_camp'] for r in ds}) == len(ds) and all(r['ten_camp'] for r in ds), ds)
    truoc = q(db, CU)
    ok('lập kế hoạch: bấm lần hai thì hỏi lại, không ghi đè', bao(lam(ngay=mai), 409) and q(db, CU) == truoc)
    giu = chinh[0]['id']
    goi('marketing', '/api/camp/duyet', dict(ids=[giu], tt='duyet'))
    da = q(db, 'SELECT * FROM camp_ke_hoach WHERE id=?', giu)
    st, d = lam(ngay=mai, lam_lai=True)
    sau = ke_hoach(mai)
    ok('lập lại: dòng đã duyệt giữ nguyên, dòng đề xuất thay hết bằng mã dòng mới', st == 200 and (d['giu'], d['bo']) == (1, len(ds) - 1) and q(db, 'SELECT * FROM camp_ke_hoach WHERE id=?', giu) == da
       and not {r['id'] for r in sau} - {giu} & {r[0] for r in truoc}, (d, [r['id'] for r in sau]))
    ok('lập lại: tính cả dòng đã duyệt vào trần', sum(r['ngan_sach'] for r in sau if not r['du_phong']) <= con, sau)
    ok('lập kế hoạch: ghi nhật ký đúng số lần làm được', nk(db, 'Lập kế hoạch camp') == 2)
    q(db, 'DELETE FROM camp_ke_hoach')


def sua(db):
    kia = ng(3)
    lam = lambda ai='marketing', **b: goi(ai, '/api/camp/sua', b)  # noqa: E731
    du = dict(ngay=kia, ma='bd 522', tk='TK01 - MSmile', page='Page 1', ngan_sach=300000)
    st, d = lam(**du)
    r = d.get('dong', {})
    ok('thêm camp: ghi đủ, tự chuẩn mã, tài khoản, tự đặt tên', st == 200 and [r[k] for k in ('ngay', 'stt', 'ma', 'tk', 'page', 'loai', 'kieu', 'ngan_sach', 'tt')] == [kia, 1, 'BD522', 'TK 1', 'Page 1', 'CBO', 'moi', 300000, 'de_xuat'] and 'BD522' in r['ten_camp'], d)
    ok('thêm camp: đọc lại ở màn đúng dòng vừa thêm', [x['id'] for x in ke_hoach(kia)] == [d['id']])
    i, truoc = d['id'], q(db, CU)
    for ai, ma in (*LA, ('giam_doc', 403)):
        ok(f'sửa camp: {ai} bị chặn', bao(lam(ai, id=i, ngan_sach=500000), ma))
    for ten, b in (('mã hàng sai', dict(id=i, ma='xyz')), ('ngân sách quá ít', dict(id=i, ngan_sach=49999)), ('ngân sách quá nhiều', dict(id=i, ngan_sach=10_000_001)), ('ngân sách là chữ', dict(id=i, ngan_sach='x')),
                   ('loại lạ', dict(id=i, loai='X')), ('kiểu lạ', dict(id=i, kieu='X')), ('bỏ trống tài khoản', dict(id=i, tk='')), ('bỏ trống Page', dict(id=i, page='')), ('nhân bản mà không có camp gốc', dict(id=i, kieu='nb')),
                   ('mã dòng là chữ', dict(id='abc', ngan_sach=300000)), ('thêm mà thiếu mã hàng', dict(ngay=kia, tk='TK 1', page='Page 1')), ('thêm mà ngày sai', du | dict(ngay='abc'))):
        x = lam(**b)
        ok(f'sửa camp: {ten} thì báo', bao(x, 400), x)
    ok('sửa camp: dòng không còn thì báo tải lại', bao(lam(id=10**9, ngan_sach=300000), 409))
    ok('sửa camp: bị chặn thì dữ liệu còn nguyên', q(db, CU) == truoc)
    st, d = lam(id=i, ma='BD600', ngan_sach=450000)
    ok('sửa camp: đổi mã thì tên đổi theo, ô khác giữ', st == 200 and (d['dong']['ma'], d['dong']['ngan_sach'], d['dong']['tk'], d['dong']['stt']) == ('BD600', 450000, 'TK 1', 1) and 'BD600' in d['dong']['ten_camp'] and 'BD522' not in d['dong']['ten_camp'], d)
    lam(id=i, ten_camp='Tên tự đặt')
    st, d = lam(id=i, ma='BD522')
    ok('sửa camp: tên tự đặt đi kèm mã cũ vẫn đổi theo mã mới', st == 200 and d['dong']['ma'] == 'BD522', d)
    st, d = lam(id=i, ma='BD600', ten_camp='Giữ tên này')
    ok('sửa camp: gõ tên mới thì lấy đúng tên đó', d['dong']['ten_camp'] == 'Giữ tên này', d)
    q(db, "UPDATE camp_ke_hoach SET tt='da_len' WHERE id=?", i)
    truoc = q(db, CU)
    ok('camp đã lên: không đổi được mã, Page', bao(lam(id=i, ma='BD522'), 400) and bao(lam(id=i, page='Page 2'), 400) and q(db, CU) == truoc)
    st, d = lam(id=i, ngan_sach=600000)
    ok('camp đã lên: vẫn sửa được ngân sách, không lùi trạng thái', st == 200 and (d['dong']['ngan_sach'], d['dong']['tt'], d['dong']['ma']) == (600000, 'da_len', 'BD600'), d)
    q(db, 'DELETE FROM camp_ke_hoach')


def duyet_xoa(db):
    kia = ng(4)
    a, b, c = (goi('marketing', '/api/camp/sua', dict(ngay=kia, ma=m, tk='TK 1', page='Page 1', du_phong=m == 'BD700'))[1]['id'] for m in ('BD522', 'BD600', 'BD700'))
    lam = lambda ids, tt='duyet', ai='marketing': goi(ai, '/api/camp/duyet', dict(ids=ids, tt=tt))  # noqa: E731
    xoa = lambda i, ai='marketing': goi(ai, '/api/camp/xoa', dict(id=i))  # noqa: E731
    tt = lambda: {r[0]: r[1:] for r in q(db, 'SELECT id,tt,du_phong FROM camp_ke_hoach')}  # noqa: E731
    luc = lambda i: q(db, 'SELECT len_luc FROM camp_ke_hoach WHERE id=?', i)[0][0]  # noqa: E731
    truoc = q(db, CU)
    for ai, ma in (*LA, ('giam_doc', 403)):
        ok(f'duyệt, xóa camp: {ai} bị chặn', bao(lam([a], ai=ai), ma) and bao(xoa(a, ai), ma))
    for ten, ids, t in (('chưa chọn', [], 'duyet'), ('không phải danh sách', a, 'duyet'), ('quá 200 dòng', [a] * 201, 'duyet'), ('trạng thái lạ', [a], 'xong'), ('mã là chữ', ['x'], 'duyet')):
        r = lam(ids, t)
        ok(f'duyệt camp: {ten} thì báo', bao(r, 400), r)
    ok('duyệt camp: một dòng không còn thì không duyệt dòng nào', bao(lam([a, 10**9]), 409))
    ok('xóa camp: mã sai, dòng không còn thì báo', bao(xoa('x'), 400) and bao(xoa(10**9), 409))
    ok('duyệt, xóa camp: bị chặn thì dữ liệu còn nguyên', q(db, CU) == truoc)

    r = lam([a, c])
    ok('duyệt camp: đúng dòng chọn, dòng dự phòng thành camp chính', r == (200, {'so': 2}) and tt() == {a: ('duyet', 0), b: ('de_xuat', 0), c: ('duyet', 0)}, (r, tt()))
    lam([a], 'da_len')
    q(db, "UPDATE camp_ke_hoach SET len_luc='2020-01-01T00:00:00' WHERE id=?", a)
    lam([a], 'da_len')
    ok('đánh dấu đã lên hai lần: giữ giờ lên của lần đầu', tt()[a] == ('da_len', 0) and luc(a) == '2020-01-01T00:00:00', luc(a))
    ok('camp đã lên thì không xóa được', bao(xoa(a), 400) and a in tt())
    lam([a], 'duyet')
    ok('bỏ đánh dấu thì bỏ giờ lên', tt()[a] == ('duyet', 0) and luc(a) == '', luc(a))
    ok('duyệt camp: mỗi lần làm được có một dòng nhật ký', nk(db, 'Kế hoạch camp: %') == 5, nk(db, 'Kế hoạch camp: %'))
    ok('xóa camp: chỉ dòng đó mất', xoa(a)[0] == 200 and set(tt()) == {b, c} and {x['id'] for x in ke_hoach(kia)} == {b, c}, tt())
    ok('xóa camp lần hai thì báo tải lại', bao(xoa(a), 409) and set(tt()) == {b, c})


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
        nhat = os.path.join(tam, 'log')
        with open(nhat, 'w', encoding='utf-8') as log:
            p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(LOI, 'server.py')], stdout=log, stderr=log)
            try:
                for _ in range(60):
                    try:
                        goi('', '/api/me')
                        break
                    except OSError:
                        time.sleep(0.3)
                lap(db)  # trước hết: thử cả lúc chưa có số
                nap_ads(db, xlsx)
                ten_page(db)
                sua(db)
                duyet_xoa(db)
            finally:
                p.kill()
                p.wait()
        chu = ''.join(open(f, encoding='utf-8').read() for f in (nhat, os.path.join(tam, 'loi.log')) if os.path.exists(f))
        ok('máy chủ không văng lỗi', 'Traceback' not in chu, chu[-1500:])
    print(f'Đúng {so[0]}, sai {so[1]}')
    return so[1]


if __name__ == '__main__':
    sys.exit(bool(chinh()))
