"""Chỉ số theo tuần, tháng, quý, năm của dự án Dịch vụ: phép cộng đối chiếu tay, tuần vắt qua hai tháng, tháng 2, năm nhuận, mục tiêu suy ra, đổi tên không đứt xu hướng, hồ sơ chỉ số, phần chia cho khách, điểm mù, quyền."""
import sqlite3

from kiem.dich_vu import ng, sua_khai

NAY = '2026-12-25'  # ngày giả định của phần tính tay: tháng 12 đã qua trọn 3 tuần


def _kho():
    """Cơ sở dữ liệu trong bộ nhớ, chỉ có các bảng phần tính cần."""
    from crm import core, dich_vu  # noqa: F401 nạp để khai đủ bảng
    c = sqlite3.connect(':memory:')
    c.row_factory = sqlite3.Row
    c.create_function('bo_dau', 1, core.bo_dau, deterministic=True)
    c.executescript(''.join(x + ';' for x in core.SCHEMA.split(';') if any(f'EXISTS {b}(' in x for b in ('dv_kpi', 'dv_kpi_so', 'dv_cs', 'dv_cs_muc', 'dv_bai', 'dv_dk', 'dv_hd', 'dv_nk'))))
    return c


def _kpi(c, ten, thang, so, muc=None, cach='cong', nguoc=0, dv='khách', nhap=1):
    i = c.execute("INSERT INTO dv_kpi(thang,ten,don_vi,cach,nguoc,muc,nhap_id,updated) VALUES(?,?,?,?,?,?,?,'')", (thang, ten, dv, cach, nguoc, muc, nhap)).lastrowid
    c.executemany("INSERT INTO dv_kpi_so(kpi_id,tuan,so,luc) VALUES(?,?,?,'')", [(i, t, s) for t, s in so.items()])
    return i


def _cs(c, ten, loai='muc_tieu', chia=0, muc=None, **k):
    i = c.execute(f"INSERT INTO dv_cs(ten,loai,chia,created,updated{''.join(',' + x for x in k)}) VALUES(?,?,?,'',''{',?' * len(k)})", (ten, loai, chia, *k.values())).lastrowid
    c.executemany("INSERT INTO dv_cs_muc(cs_id,ky,muc,luc) VALUES(?,?,?,'')", [(i, a, b) for a, b in (muc or {}).items()])
    return i


def _tinh_tay(ok):
    from crm import dv_kpi as K, dv_ky as Y, dv_ky_o as O
    from crm.core import Loi
    # ---------- Kỳ và ô ----------
    dem = lambda ky: sum(Y._so_ngay(*x) for x in O.o_cua(ky))  # noqa: E731
    ok('tháng 2 thường có 4 ô, năm nhuận có 5 ô, ô cuối chỉ một ngày', (len(O.o_cua('2026-02')), len(O.o_cua('2028-02')), O.ngay_o('2028-02', 5)) == (4, 5, ('2028-02-29', '2028-02-29')))
    ok('quý, năm đủ ngày, không sót không trùng', [dem(k) for k in ('2026-Q1', '2028-Q1', '2026-Q4', '2026', '2028')] == [90, 91, 92, 365, 366])
    ok('tuần vắt qua hai tháng: 28/12 tới 03/01 chỉ lấy ô 29 tới 31/12', O.o_cua('2026-W53') == [('2026-12', 5)] and O.khoang('2026-W53') == ('2026-12-29', '2026-12-31'), O.o_cua('2026-W53'))
    hai = '2026-W14'  # thứ Hai 30/03 tới Chủ nhật 05/04
    ok('tuần lịch gồm phần của hai tháng', O.o_cua(hai) == [('2026-03', 5), ('2026-04', 1)] and O.khoang(hai) == ('2026-03-29', '2026-04-07'), O.o_cua(hai))
    ky, qua = '2026-W01', []
    while ky[:4] < '2029':  # ba năm liền, có năm nhuận 2028: mỗi ô nằm trong đúng một tuần lịch
        qua += O.o_cua(ky)
        ky = O.ke(ky, 1)
    ok('ba năm: không ô nào nằm trong hai tuần, không ô nào bị sót, tuần nào cũng có ô', len(qua) == len(set(qua)) and set(O.o_cua('2027')) | set(O.o_cua('2028')) <= set(qua))
    ok('lùi, tiến một kỳ', [O.ke('2026-03-T1'), O.ke('2028-02-T5', 1), O.ke('2026-01'), O.ke('2026-Q4', 1), O.ke('2026'), O.ke('2026-W53', 1), O.ke('2028-03-T1'), O.ke('2026-02-T4', 1)] == ['2026-02-T4', '2028-03-T1', '2025-12', '2027-Q1', '2025', '2027-W01', '2028-02-T5', '2026-03-T1'])
    for sai in ('2026-02-T5', '2026-13', '2026-Q5', '2025-W53', '26', '2026-12-T6', '2026-1', 'abcd', ''):
        try:
            O.o_cua(sai)
            ok('mã kỳ sai bị chặn: ' + sai, False)
        except Loi:
            ok('mã kỳ sai bị chặn: ' + sai, True)
    # ---------- Cộng tay ----------
    c = _kho()
    _kpi(c, 'Khách', '2026-10', {1: 10, 2: 20, 3: 30, 4: 40, 5: 5}, 100)
    _kpi(c, 'Khách', '2026-11', {1: 11, 2: 22, 4: 44, 5: 2}, 100)
    _kpi(c, 'KHÁCH', '2026-12', {1: 25, 2: 25, 3: 25}, 100)
    _kpi(c, 'Từ khóa', '2026-10', {1: 3, 5: 8}, 10, 'cuoi')
    _kpi(c, 'Từ khóa', '2026-12', {1: 9, 2: 12}, 15, 'cuoi')
    for th, so in (('2026-10', {1: 100, 2: 200}), ('2026-11', {1: 600}), ('2026-12', {1: 300, 2: 300, 3: 300})):
        _kpi(c, 'Chi phí mỗi khách', th, so, 350, 'tb', 1, 'đồng')
    y = lambda loai, ky, ten, nay=NAY: next(k for k in Y.tong_hop(c, loai, ky, nay)['ds'] if k['khoa'] == ten)  # noqa: E731
    k = y('quy', '2026-Q4', 'khach')
    ok('quý: cộng mọi tuần của ba tháng, 105 + 79 + 75 = 259', k['thuc'] == 259 and [p['thuc'] for p in k['phan']] == [105, 79, 75], k)
    ok('chưa đặt mục tiêu quý thì cộng ba tháng và nói rõ', (k['muc'], k['muc_tu'], k['lech']) == (300, 'cong', None))
    # hết 21/12: tháng 10, 11 trọn, tháng 12 được 21 trên 31 ngày = (100 + 100 + 100*21/31) / 300 = 89%
    ok('phần phải đạt tính theo mục tiêu từng tháng', (k['can'], k['dat'], k['muc_do']) == (89, 86, 'cam'), (k['can'], k['dat'], k['muc_do']))
    ok('chỉ ra đúng tuần thiếu', k['thieu'] == [{'thang': '2026-11', 'tuan': 3}], k['thieu'])
    ok('tên viết hoa khác nhau vẫn là một chỉ số', k['ten'] == 'KHÁCH' and not k['vang'])
    t = y('quy', '2026-Q4', 'tu khoa')
    ok('số mới nhất lấy ô cuối có số, tháng thiếu thì báo', t['thuc'] == 12 and t['vang'] == ['2026-11'], t)
    ok('số mới nhất: đích của tháng cuối kỳ là đích của quý', (t['muc'], t['muc_tu'], t['dat'], t['muc_do'], t['chu']) == (15, 'thang', 80, 'cam', 'Đạt 80% mục tiêu'), t)
    p = y('quy', '2026-Q4', 'chi phi moi khach')
    ok('trung bình tính lại từ sáu tuần gốc: 1800 / 6 = 300, không phải trung bình ba tháng (350)', p['thuc'] == 300, p['thuc'])
    ok('trung bình: mọi tháng cùng một mức thì quý dùng mức đó', (p['muc'], p['muc_tu'], p['muc_do']) == (350, 'thang', 'la'), p)
    ok('năm: cộng đúng bằng tổng bốn quý', y('nam', '2026', 'khach')['thuc'] == 259 and [x['thuc'] for x in y('nam', '2026', 'khach')['phan']] == [None, None, None, 259])
    ok('năm thiếu tháng thì chưa suy ra mục tiêu', y('nam', '2026', 'khach')['muc'] is None and len(y('nam', '2026', 'khach')['vang']) == 9)
    # ---------- Tháng tính ra phải y như màn tháng ----------
    for nay in ('2026-12-05', NAY, '2027-01-03'):
        cu = {x['ten']: x for x in K.thang(c, '2026-12', nay)}
        ok('kỳ tháng khớp màn tháng, ngày ' + nay, all({f: k[f] for f in ('thuc', 'muc', 'dat', 'can', 'muc_do', 'chu')} == {f: cu[k['ten']][f] for f in ('thuc', 'muc', 'dat', 'can', 'muc_do', 'chu')} for k in Y.tong_hop(c, 'thang', '2026-12', nay)['ds']))
    # ---------- Tuần ----------
    k = y('tuan', '2026-12-T3', 'khach')
    ok('mục tiêu tuần suy từ tháng theo số ngày: 100 x 7 / 31 = 22,6', (k['muc'], k['muc_tu'], k['thuc'], k['muc_do']) == (22.6, 'suy', 25, 'la'), k)
    ok('tuần cuối tháng 3 ngày thì mục tiêu cũng nhỏ theo: 9,7', y('tuan', '2026-12-T5', 'khach', '2027-01-02')['muc'] == 9.7)
    ok('chi phí so thẳng với mức của tháng', (lambda x: (x['muc'], x['muc_tu'], x['muc_do']))(y('tuan', '2026-12-T3', 'chi phi moi khach')) == (350, 'thang', 'la'))
    ok('số cộng dồn tới cuối tháng: giữa tháng chưa tới đích thì chưa phải là chậm', y('tuan', '2026-12-T2', 'tu khoa')['muc_do'] == 'cam' and y('tuan', '2026-12-T1', 'tu khoa')['muc_do'] == 'cam')
    ok('tuần chưa nhập thì ghi là chưa nhập, không phải số 0', (lambda x: (x['thuc'], x['muc_do'], len(x['thieu'])))(y('tuan', '2026-11-T3', 'khach')) == (None, 'xam', 1))
    _kpi(c, 'Vắt', '2026-01', {4: 9, 5: 31}, 310)
    _kpi(c, 'Vắt', '2026-02', {1: 28, 2: 5}, 280)
    _kpi(c, 'Qua tháng', '2026-03', {4: 50, 5: 31}, 310)
    _kpi(c, 'Qua tháng', '2026-04', {1: 40, 2: 99}, 300)
    o = Y.tong_hop(c, 'tuan', hai, NAY)
    x = next(k for k in o['ds'] if k['khoa'] == 'qua thang')
    ok('tuần vắt qua hai tháng: 31 + 40 = 71, mục tiêu 310 x 3/31 + 300 x 7/30 = 100', (x['thuc'], x['muc'], o['tu'], o['den']) == (71, 100, '2026-03-29', '2026-04-07'), x)
    tay = {('2026-01', 4): (9, 70), ('2026-01', 5): (31, 30), ('2026-02', 1): (28, 70), ('2026-02', 2): (5, 70)}  # số đã nhập, mục tiêu theo số ngày (10 mỗi ngày ở cả hai tháng)
    for v in ('2026-W04', '2026-W05', '2026-W06', '2026-W07'):
        x = next(k for k in Y.tong_hop(c, 'tuan', v, NAY)['ds'] if k['khoa'] == 'vat')
        ok('tuần lịch cộng đúng các ô: ' + v, (x['thuc'], x['muc']) == tuple(map(sum, zip(*(tay[a] for a in O.o_cua(v))))), (O.o_cua(v), x['thuc'], x['muc']))
    ok('cộng bốn tuần lịch bằng cộng bốn ô gốc', sum(next(k for k in Y.tong_hop(c, 'tuan', v, NAY)['ds'] if k['khoa'] == 'vat')['thuc'] for v in ('2026-W04', '2026-W05', '2026-W06', '2026-W07')) == 73)
    # ---------- Mục tiêu quý, lệch, chậm hai kỳ ----------
    _cs(c, 'Khách', muc={'2026-Q4': 400, '2026': 1000})
    k = y('quy', '2026-Q4', 'khach')
    ok('mục tiêu quý đặt riêng thắng tổng tháng, lệch thì báo mà không sửa', (k['muc'], k['muc_tu'], k['lech']) == (400, 'dat', {'tong': 300, 'muc': 400, 'chua': 0}), k['lech'])
    c.execute('UPDATE dv_cs_muc SET muc=301 WHERE ky=?', ('2026-Q4',))
    ok('lệch dưới nửa phần trăm là do làm tròn, không báo', y('quy', '2026-Q4', 'khach')['lech'] is None)
    k = y('nam', '2026', 'khach')  # chỉ số bắt đầu từ tháng 10: phải đạt = (31 + 30 + 21) / 92 ngày = 89%, không phải 355 / 365 ngày
    ok('dự án bắt đầu giữa năm thì đếm từ tháng đầu có chỉ số', (k['muc'], k['can'], k['dat']) == (1000, 89, 26), k)
    ok('năm chưa đặt đủ bốn quý, tổng còn dưới đích thì không coi là lệch', y('nam', '2026', 'khach')['lech'] is None)
    ok('kỳ chưa tới vẫn hiện bộ chỉ số để đặt mục tiêu trước, không chấm', (lambda x: (x['thuc'], x['muc_do'], x['chu']))(y('quy', '2027-Q1', 'khach')) == (None, 'xam', 'Chưa tới kỳ này'))
    _kpi(c, 'Đỏ', '2026-11', {t: 1 for t in range(1, 6)}, 100)
    _kpi(c, 'Đỏ', '2026-12', {1: 1, 2: 1, 3: 1}, 100)
    ok('chậm hai tháng liền thì đếm 2, tháng đầu chậm thì 1', (y('thang', '2026-12', 'do')['do_lien'], y('thang', '2026-11', 'do')['do_lien'], y('tuan', '2026-12-T3', 'do')['do_lien']) == (2, 1, 2))
    # ---------- Đổi cách tính giữa chừng, loại chỉ số ----------
    _kpi(c, 'Đổi cách', '2026-11', {1: 5}, 10)
    _kpi(c, 'Đổi cách', '2026-12', {1: 5}, 10, 'cuoi')
    k = y('quy', '2026-Q4', 'doi cach')
    ok('hai tháng khác cách tính thì không cộng bừa', k['thuc'] is None and k['muc'] is None and 'khác cách tính' in k['chu'], k)
    _cs(c, 'Đỏ', 'theo_doi')
    ok('chỉ theo dõi thì không chấm ở mọi kỳ, kể cả màn tháng', y('quy', '2026-Q4', 'do')['muc_do'] == 'xam' and next(x for x in K.thang(c, '2026-12', NAY) if x['ten'] == 'Đỏ')['chu'] == 'Chỉ theo dõi')
    # ---------- Bài tự đếm ----------
    c.executemany("INSERT INTO dv_bai(ten,kenh,ngay,dang_ngay,tt,created,updated) VALUES('b','fb',?,?,5,'','')", [('2026-10-31', '2026-10-31'), ('2026-11-01', '2026-11-02'), ('2026-12-07', '2026-12-07'), ('2026-12-08', '2026-12-08')])
    for th in ('2026-10', '2026-11', '2026-12'):
        _kpi(c, 'Bài đúng hẹn', th, {}, 2, 'bai_hen', dv='bài')
        _kpi(c, 'Bài đã đăng', th, {}, 2, 'bai_dang', dv='bài')
    ok('bài đếm thẳng, bài đăng trễ không tính vào đúng hẹn', (y('quy', '2026-Q4', 'bai dung hen')['thuc'], y('quy', '2026-Q4', 'bai da dang')['thuc'], y('tuan', '2026-12-T1', 'bai da dang')['thuc'], y('tuan', '2026-12-T2', 'bai da dang')['thuc']) == (3, 4, 1, 1))
    # ---------- Phần chia cho khách ----------
    ok('mặc định không chia gì', Y.cho_chia(c, 'thang', '2026-11') == [])
    c.execute("UPDATE dv_cs SET chia=1 WHERE ten='Khách'")
    x = Y.cho_chia(c, 'thang', '2026-11')
    ok('chỉ chỉ số đã chia, đúng năm cột', len(x) == 1 and set(x[0]) == {'ten', 'don_vi', 'muc', 'thuc', 'muc_do'} and x[0]['thuc'] == 79, x)
    ok('thiếu số tuần thì không nói với khách là chậm', x[0]['muc_do'] == 'xam' and Y.cho_chia(c, 'thang', '2026-10')[0]['muc_do'] == 'la')
    # ---------- Điểm mù ----------
    _cs(c, 'Từ khóa', 'cam_ket')
    _kpi(c, 'Tỷ lệ mở', '2026-12', {1: 20, 2: 22, 3: 21}, 25, dv='%', nhap=None)
    chu = ' | '.join(d['muc'] + ' ' + d['chu'] for d in Y.diem_mu(c, NAY))
    ok('điểm mù bắt đúng các chỗ hở', all(s in chu for s in ('do 1 chỉ số ghi là cam kết mà chưa gắn điều khoản đang hiệu lực: Từ khóa', 'do 1 chỉ số là tỷ lệ hoặc mức trung bình mà đang cộng các tuần', 'chưa có người nhập số: Tỷ lệ mở', 'chưa ghi cách tính', 'chưa ghi lấy số từ đâu')), chu)
    ok('điểm mù có đường tới đúng chỗ', all(d['duong'].startswith('#kpi') and d['muc'] in ('do', 'cam') for d in Y.diem_mu(c, NAY)))
    ok('chưa có chỉ số nào thì nói đúng điều đó', len(Y.diem_mu(_kho(), NAY)) == 1)


def kiem(t):
    ok, ql, a, b, la = t.ok, t.ql, t.s1, t.s2, t.la
    A = t.id1
    _tinh_tay(ok)

    def ko(ten, kq, ma=(400, 403, 404, 409)):
        ok(ten, kq[0] in ma and kq[1].get('loi'), kq)

    from crm import dv_kpi as K, dv_ky as Y, dv_ky_o as O
    nay = ng(0)
    th, truoc, quy, nam = nay[:7], K.lui_thang(nay[:7], 1), O.ma_ky('quy', nay), nay[:4]
    k0, k1 = (ql.post('dv/kpi', thang=x, ten='Khách mới', don_vi='khách', cach='cong', muc='100', nhap_id=A)[1]['id'] for x in (truoc, th))
    a.post('dv/kpi/so', thang=truoc, tuan=1, so={str(k0): '30'})
    lay = lambda m=ql, **q: m.get('dv/ky', **q)  # noqa: E731
    r = lay(loai='thang', ky=truoc)
    ok('đọc được kỳ, có kỳ trước, kỳ sau', r[0] == 200 and r[1]['ds'][0]['thuc'] == 30 and r[1]['truoc'] == K.lui_thang(truoc, 1) and r[1]['sau'] == th, r)
    ok('bốn loại kỳ đều mở được, trống thì lấy kỳ này', all(lay(loai=x)[0] == 200 and lay(loai=x)[1]['loai'] == x for x in ('tuan', 'thang', 'quy', 'nam')) and lay(loai='quy')[1]['ky'] == quy)
    ok('tuần chưa ai nhập thì mở tuần vừa qua', lay(loai='tuan')[1]['ky'] == O.ke(O.ma_ky('tuan', nay)))
    for q in (dict(loai='x'), dict(loai='quy', ky='2026-12'), dict(loai='tuan', ky='2026-02-T5'), dict(loai='nam', ky='9999'), dict(loai='quy', nhom='x'), dict(loai='quy', trang='x'), dict(loai='quy', moi_trang=1000), dict(loai='tuan', ky="2026-12-T1' OR 1")):
        ko(f'tham số sai bị chặn: {q}', lay(**q), (400,))
    ok('phân trang', len(lay(loai='quy', moi_trang=1)[1]['ds']) == 1 and lay(loai='quy', moi_trang=1, trang=99)[1]['trang'] == lay(loai='quy', moi_trang=1)[1]['tong'])

    # ---------- Hồ sơ, sửa chồng, bấm hai lần ----------
    hs = dict(ten='khách MỚI', loai='muc_tieu', cong_thuc='Người để lại số', nguon='Biểu mẫu', ben='hp', updated='')
    r1, r2 = (ql.post('dv/ky/ho-so', **hs, ma_gui='cs-1')[1] for _ in range(2))
    ok('bấm lưu hai lần chỉ ra một hồ sơ', r1 == r2 and t.sql('SELECT COUNT(*),MAX(ten) FROM dv_cs')[0] == (1, 'Khách mới'), (r1, r2))
    ko('người thứ hai lập hồ sơ cùng lúc thì báo, không đè', ql.post('dv/ky/ho-so', **hs | {'cong_thuc': 'Khác'}), (409,))
    h = lay(loai='thang', ky=th)[1]['ds'][0]['ho_so']
    ok('sửa đúng bản thì được', ql.post('dv/ky/ho-so', **hs | {'cong_thuc': 'Mỗi người một lần', 'updated': h['updated']})[0] == 200)
    ko('sửa trên bản cũ thì báo', ql.post('dv/ky/ho-so', **hs | {'updated': '2020-01-01T00:00:00'}), (409,))
    ko('chỉ số không có thật', ql.post('dv/ky/ho-so', ten='Không có'), (404,))
    for x in (dict(loai='x'), dict(ben='x'), dict(loai='cam_ket', dk_id=999)):
        ko(f'hồ sơ sai bị chặn: {x}', ql.post('dv/ky/ho-so', **{k: v for k, v in hs.items() if k != 'updated'} | x), (400,))
    hd = t.sql("INSERT INTO dv_hd(ten,tt,created,updated) VALUES('Hợp đồng thử',1,'','') RETURNING id")[0][0]
    dk = t.sql("INSERT INTO dv_dk(hd_id,so,ten,nhom,created,updated) VALUES(?,'4.2','Số khách mỗi tháng','kpi','','') RETURNING id", hd)[0][0]
    ok('chọn được điều khoản đang hiệu lực', [x['id'] for x in ql.get('dv/ky/dk')[1]['ds']] == [dk])
    ql.post('dv/ky/ho-so', ten='Khách mới', loai='cam_ket', cong_thuc='Người để lại số', nguon='Biểu mẫu', dk_id=dk, chia=True)
    k = lay(loai='quy')[1]['ds'][0]
    ok('hồ sơ hiện đúng điều khoản, đang chia', k['ho_so']['dk'] == '4.2 Số khách mỗi tháng' and k['ho_so']['dk_con'] and k['ho_so']['chia'] == 1 and k['loai'] == 'cam_ket', k['ho_so'])
    ok('đếm riêng từng loại', lay(loai='quy')[1]['so']['cam_ket']['tong'] == 1 and lay(loai='quy')[1]['so']['muc_tieu']['tong'] == 0 and lay(loai='quy', nhom='muc_tieu')[1]['tong'] == 0)
    t.sql('UPDATE dv_hd SET tt=3 WHERE id=?', hd)
    ok('hợp đồng hết hiệu lực thì điểm mù nhắc cam kết mất chỗ dựa', any('điều khoản đang hiệu lực' in x['chu'] for x in ql.get('dv/ky/mu')[1]['ds']) and not lay(loai='quy')[1]['ds'][0]['ho_so']['dk_con'])

    # ---------- Mục tiêu quý ----------
    m = lambda **x: ql.post('dv/ky/muc', **dict(ten='Khách mới', ky=quy) | x)  # noqa: E731
    ok('đặt mục tiêu quý', m(muc='1.000')[0] == 200 and lay(loai='quy')[1]['ds'][0]['muc'] == 1000 and lay(loai='quy')[1]['ds'][0]['muc_tu'] == 'dat')
    ko('hai người cùng đổi thì người sau được báo', m(muc='900', cu='800'), (409,))
    ok('đổi đúng số đang thấy thì được, để lại dấu là đã nới', m(muc='800', cu='1000')[0] == 200 and lay(loai='quy')[1]['ds'][0]['doi_muc']['viec'] == 'Nới mục tiêu' and '1.000 thành 800' in lay(loai='quy')[1]['ds'][0]['doi_muc']['nd'], lay(loai='quy')[1]['ds'][0]['doi_muc'])
    for x in (dict(muc='0'), dict(muc='-1'), dict(muc='abc'), dict(muc='5', ky=th), dict(muc='5', ky='2026-Q9'), dict(muc='5', ten='Không có'), dict(muc=[1]), dict(muc='5', ky=None)):
        ko(f'mục tiêu sai bị chặn: {x}', m(**x), (400, 404))
    ok('mục tiêu năm riêng với quý', ql.post('dv/ky/muc', ten='Khách mới', ky=nam, muc=5000)[0] == 200 and lay(loai='nam')[1]['ds'][0]['muc'] == 5000)
    ok('bỏ mục tiêu thì về trạng thái chưa đặt riêng', m(muc='', cu='800')[0] == 200 and lay(loai='quy')[1]['ds'][0]['muc_tu'] != 'dat')
    ql.post('dv/kpi', id=k1, ten='Khách mới', don_vi='khách', cach='cong', muc='60', nhap_id=A)
    ok('nới mục tiêu tháng cũng để lại dấu', ql.get('dv/kpi')[1]['ds'][0]['doi_muc']['nd'] == '100 thành 60', ql.get('dv/kpi')[1]['ds'][0]['doi_muc'])

    # ---------- Đổi tên ----------
    ko('đổi tên ở một tháng thì chặn, vì đứt xu hướng', ql.post('dv/kpi', id=k1, ten='Khách để lại số', don_vi='khách', cach='cong', muc='60', nhap_id=A), (409,))
    ok('xem trước: đang có ở hai tháng', ql.get('dv/ky/ten', ten='Khách mới', moi='Khách để lại số')[1] == {'thang': 2, 'trung': [], 'gop': [], 'khac': False})
    ok('đồng ý thì đổi ở mọi tháng', ql.post('dv/kpi', id=k1, ten='Khách để lại số', don_vi='khách', cach='cong', muc='60', nhap_id=A, moi_thang=True)[0] == 200 and {r[0] for r in t.sql('SELECT ten FROM dv_kpi WHERE bo=0')} == {'Khách để lại số'})
    k = ql.get('dv/kpi')[1]['ds'][0]
    ok('xu hướng không đứt, hồ sơ đi theo tên mới', k['xu_huong'][-2] == 30 and k['ho_so'] and k['ho_so']['cong_thuc'] == 'Người để lại số', k)
    ql.post('dv/kpi', thang=truoc, ten='Khách gọi tới', don_vi='khách', cach='cong')
    ko('tháng có sẵn cả hai tên thì không gộp được', ql.post('dv/ky/ten', ten='Khách gọi tới', moi='Khách để lại số', gop=True), (400,))
    xa = K.lui_thang(truoc, 1)
    ql.post('dv/kpi', thang=xa, ten='Khách để lại', don_vi='khách', cach='cong')
    ko('tên mới đang là chỉ số khác thì phải xác nhận gộp', ql.post('dv/ky/ten', ten='Khách để lại', moi='Khách để lại số'), (409,))
    ok('gộp để nối lại xu hướng bị đứt', ql.post('dv/ky/ten', ten='Khách để lại', moi='Khách để lại số', gop=True)[0] == 200 and t.sql("SELECT COUNT(*) FROM dv_kpi WHERE bo=0 AND ten='Khách để lại số'")[0][0] == 3)
    ok('gộp với chỉ số chưa chia thì thôi chia, để khách không thấy số cũ', t.sql('SELECT chia FROM dv_cs WHERE bo=0')[0][0] == 0)
    ql.post('dv/kpi', thang=xa, ten='Điểm trung bình', don_vi='điểm', cach='tb')
    ko('khác cách tính thì không cho gộp', ql.post('dv/ky/ten', ten='Điểm trung bình', moi='Khách gọi tới', gop=True), (400,))
    ko('tên mới trống', ql.post('dv/ky/ten', ten='Khách gọi tới', moi=' '), (400,))

    # ---------- Vấn đề mở từ chỉ số ----------
    v = ql.post('dv/rr', loai='vd', ten='Chỉ số chậm: Khách để lại số', kha=3, anh=4)[1]['id']
    ok('đã ghi vấn đề thì màn biết, không mời ghi lần nữa', ql.get('dv/kpi')[1]['ds'][0]['vd'] == v and next(k for k in lay(loai='quy')[1]['ds'] if k['khoa'] == 'khach de lai so')['vd'] == v)

    ql.post('dv/ky/ten', ten='Khách để lại số', moi='Khách để số')
    ok('đổi tên chỉ số thì vấn đề đang mở đổi theo, không mất liên kết', ql.get('dv/kpi')[1]['ds'][0]['vd'] == v and t.sql('SELECT ten FROM dv_rr WHERE id=?', v)[0][0] == 'Chỉ số chậm: Khách để số')
    ql.post('dv/ky/ten', ten='Khách để số', moi='Khách để lại số')
    ok('lọc chỉ số chậm hai kỳ liền', lay(loai='quy', nhom='lien')[0] == 200)

    # ---------- Quyền ----------
    ql.post('dv/ky/ho-so', ten='Khách để lại số', loai='cam_ket', dk_id=dk, chia=True)
    k = next(x for x in lay(a, loai='quy')[1]['ds'] if x['khoa'] == 'khach de lai so')
    ok('không xem cả dự án: thấy con số chung, không thấy điều khoản, việc chia cho khách, lần đổi mục tiêu, vấn đề của người khác', not {'dk', 'dk_id', 'chia'} & set(k['ho_so']) and k['doi_muc'] is None and k['vd'] is None and lay(a, loai='quy')[1]['sua'] is False and a.get('dv/ky/mu')[1]['ds'] == [], k)
    ko('nhân viên không xem được điều khoản', a.get('dv/ky/dk'), (403,))
    ok('nhân viên không sửa được gì', all(a.post('dv/ky/' + p, ten='Khách để lại số', moi='X', ky=quy, muc=1)[0] == 403 for p in ('ho-so', 'muc', 'ten')) and a.get('dv/ky/ten', ten='a', moi='b')[0] == 403)
    t.sql("UPDATE users SET role='truong_nhom' WHERE id=?", t.id2)
    h = next(x for x in lay(b, loai='quy')[1]['ds'] if x['khoa'] == 'khach de lai so')['ho_so']
    ok('trưởng nhóm không có quyền Hợp đồng: không thấy điều khoản, sửa hồ sơ vẫn giữ điều khoản đang gắn', 'dk' not in h and b.post('dv/ky/ho-so', ten='Khách để lại số', loai='cam_ket', cong_thuc='Rõ hơn', updated=h['updated'])[0] == 200 and t.sql('SELECT dk_id,chia FROM dv_cs WHERE bo=0')[0] == (dk, 1), h)
    ko('trưởng nhóm không tự bỏ, bật chia cho khách', b.post('dv/ky/ho-so', ten='Khách để lại số', loai='cam_ket', chia=False), (403,))
    ko('trưởng nhóm không gắn điều khoản', b.post('dv/ky/ho-so', ten='Khách gọi tới', loai='cam_ket', dk_id=dk), (403,))
    ok('chưa đăng nhập thì không vào được', la.get('dv/ky')[0] == 401 and la.get('dv/ky/mu')[0] == 401 and all(la.post('dv/ky/' + p)[0] in (401, 403) for p in ('ho-so', 'muc', 'ten')))
    r = ql.post('vai_tro/luu', id='nv', ten='Nhân viên làm', mo_ta='', quyen=['dashboard', 'ke-hoach', 'ghi'])
    ok('vai không có quyền Chỉ số bị chặn', r[0] == 200 and all(a.get('dv/' + p)[0] == 403 for p in ('ky', 'ky/dk', 'ky/ten', 'ky/mu')), r)
    sai = [(p, v) for p in ('ho-so', 'muc', 'ten') for v in ('x', -1, None, [], {}, True, 1.5) if ql.post('dv/ky/' + p, ten=v, moi=v, ky=v, muc=v, cu=v, loai=v, ben=v, dk_id=v, chia=v, updated=v, cong_thuc=v)[0] >= 500]
    sai += [(p, v) for p in ('ho-so', 'muc') for v in ('x', -1, [], {}, True) if ql.post('dv/ky/' + p, ten='Khách để lại số', ky=v, muc=v, cu=v, loai=v, ben=v, dk_id=v, chia=v, cong_thuc=v)[0] >= 500]
    ok('gửi sai kiểu không làm hỏng máy chủ', not sai, sai)

    # ---------- Dữ liệu mẫu ----------
    from crm import mau_dv_ky, mau_dv_mkt
    c = sqlite3.connect(t.db_path, timeout=10)
    c.row_factory = sqlite3.Row
    from crm import core
    c.create_function('bo_dau', 1, core.bo_dau, deterministic=True)
    that = [c.execute(f'SELECT COUNT(*) FROM {x}').fetchone()[0] for x in ('dv_kpi', 'dv_kpi_so', 'dv_cs', 'dv_cs_muc')]
    mau_dv_ky.tao(c, t.id1, [t.id1, t.id2])
    ok('mẫu tạo được hồ sơ và mục tiêu quý', c.execute('SELECT COUNT(*) FROM dv_cs WHERE mau=1').fetchone()[0] == len(mau_dv_ky.HS) and c.execute('SELECT COUNT(*) FROM dv_cs_muc').fetchone()[0] > that[3])
    mau_dv_ky.xoa(c)
    ok('xóa mẫu thì sạch, dữ liệu thật còn nguyên', [c.execute(f'SELECT COUNT(*) FROM {x}').fetchone()[0] for x in ('dv_kpi', 'dv_kpi_so', 'dv_cs', 'dv_cs_muc')] == that)
    c.rollback()
    c.close()


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
