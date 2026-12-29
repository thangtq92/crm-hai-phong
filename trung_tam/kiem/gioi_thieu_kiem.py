"""Đối tác giới thiệu khách thuê phần mềm: công thức tiền, đổi tỷ lệ, hoàn tiền, ghi trùng, chi trả, quyền, đối tác này không thấy của đối tác kia.
Chạy: python -X utf8 -B trung_tam/kiem/gioi_thieu_kiem.py. Mọi thứ nằm trong thư mục tạm, tên và số tiền đều bịa."""
import concurrent.futures as cf
import datetime as dt
import io
import json
import os
import re
import secrets
import sqlite3
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from ns_chung import May, Nguoi  # noqa: E402
from trung_tam import gioi_thieu as G, gt_tien as T, may_chu, nen  # noqa: E402,F401 - may_chu nạp đủ mọi đường

U, KIN = '/tt/api/gioi-thieu', 'BIMATNOIBO'
ngay = lambda n: (dt.date.today() + dt.timedelta(days=n)).isoformat()  # noqa: E731
MK = secrets.token_hex(9)

with May(8795) as m:
    kt, chu = m.kt, m.nguoi('chu')
    thay = []

    def sql(s, *a):
        c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=20)
        try:
            kq = c.execute(s, a).fetchall()
            c.commit()
            return kq
        finally:
            c.close()

    def lay(d='', **q):
        r = chu.get(U + d + '?' + '&'.join(f'{k}={v}' for k, v in q.items()))
        assert r[0] == 200, r
        return r[1]

    def ghi(d, **b):
        return chu.post(U + d, b)

    # ---------- Công thức ----------
    kt('ví dụ tròn: 10 triệu ký mới', T.tinh(10_000_000, 4000, 1000) == {'hoa_hong': 4_000_000, 'thue': 400_000, 'thuc_nhan': 3_600_000})
    kt('tròn tới đồng, nửa đồng thì lên', [T.nhan(v, 1500) for v in (3, 10, 1, 4)] == [0, 2, 0, 1] and T.nhan(5, 1000) == 1 and T.nhan(4, 1000) == 0)
    kt('số lớn không sai một đồng', T.nhan(99_999_999_999, 1500) == 15_000_000_000 and all(T.tinh(v, 4000, 1000)['thue'] + T.tinh(v, 4000, 1000)['thuc_nhan'] == T.tinh(v, 4000, 1000)['hoa_hong'] for v in range(1, 3000, 7)))

    # ---------- Hồ sơ đối tác, khách ----------
    hd = {'so_hd': 'CTV-01', 'ngay_ky': ngay(-300), 'tt_hd': 'hieu_luc'}
    A, B, C = (ghi('/luu', ten=f'Đối tác {t}', lien_he=KIN, ghi_chu=KIN, **h)[1]['id'] for t, h in (('A', hd), ('B', hd | {'so_hd': 'CTV-02'}), ('C', {'tt_hd': 'chua'})))
    kt('hợp đồng đã ký thì phải có số và ngày', ghi('/luu', ten='Đối tác X', tt_hd='hieu_luc')[0] == 400 and ghi('/luu', ten='Đối tác X', tt_hd='la')[0] == 400 and ghi('/luu', ten='X', tt_hd='chua')[0] == 400 and ghi('/luu', ten='Đối tác X', tt_hd=[1])[0] == 400)
    kt('không có cột cho số giấy tờ, số tài khoản ngân hàng', not [c for t in ('gt_dt', 'gt_khach', 'gt_khoan') for _, c, *_ in sql(f'PRAGMA table_info({t})') if re.search('cccd|cmnd|ngan_hang|stk|giay_to', c)])
    sql("INSERT INTO khach_thue(id,ma,ten,mien,goi,so_nguoi,het_han,tao) VALUES(7,'mot','Công ty Một','mot.vd.vn','co_ban',5,?,?)", ngay(30), ngay(0))
    A1, A2, B1, C1 = (ghi('/khach/luu', dt_id=p, ten=t, ngay=ngay(-200), ghi_chu=KIN, khach_thue_id=k)[1]['id'] for p, t, k in ((A, 'Khách A Một', 7), (A, 'Khách A Hai', None), (B, 'Khách B Một', None), (C, 'Khách C Một', None)))
    kt('mỗi khách một đối tác, gõ khác hoa thường, dấu vẫn nhận ra', ghi('/khach/luu', dt_id=B, ten='khach  a mot', ngay=ngay(0))[0] == 409 and ghi('/khach/luu', dt_id=B, ten='Tên khác hẳn', ngay=ngay(0), khach_thue_id=7)[0] == 409)
    kt('khách, đối tác không có thật', ghi('/khach/luu', dt_id=999, ten='Khách lạ', ngay=ngay(0))[0] == 404 and ghi('/khach/luu', dt_id=A, ten='Khách lạ', ngay=ngay(0), khach_thue_id=999)[0] == 404 and lay('/chon')['thue'] == [])

    # ---------- Ghi khoản thu ----------
    def thu(k, loai, n, tien, ct, vat=0, ma=None):
        return ghi('/khoan/ghi', khach_id=k, loai=loai, ngay=ngay(n), truoc_vat=tien, vat=vat, so_ct=ct, ghi_chu=KIN, ma_gui=ma or secrets.token_hex(8))
    khoan = lambda i: next(k for k in lay('/khoan')['ds'] if k['id'] == i)  # noqa: E731
    so = lambda k: (k['truoc_vat'], k['hoa_hong'], k['thue'], k['thuc_nhan'])  # noqa: E731
    kt('chưa ký mới thì chưa gia hạn được', thu(A1, 'gia_han', -100, 1000, 'PT0')[0] == 409)
    kt('máy chủ tính thử đúng số sẽ ghi', lay('/khoan/tinh', loai='moi', ngay=ngay(-100), truoc_vat=12_345_678) == {'ty_le': 4000, 'ty_thue': 1000, 'hoa_hong': 4_938_271, 'thue': 493_827, 'thuc_nhan': 4_444_444})
    K1 = thu(A1, 'moi', -100, 12_345_678, 'pt1', 1_234_568)[1]['id']
    kt('ký mới 40%, thuế 10%, tính trên tiền trước VAT', so(khoan(K1)) == (12_345_678, 4_938_271, 493_827, 4_444_444) and khoan(K1)['tt'] == 'cho', khoan(K1))
    K2 = thu(A1, 'gia_han', -60, 10_000_001, 'PT2')[1]['id']
    kt('gia hạn 15%', so(khoan(K2)) == (10_000_001, 1_500_000, 150_000, 1_350_000), khoan(K2))
    kt('ký mới chỉ một lần mỗi khách', thu(A1, 'moi', -50, 5000, 'PT3')[0] == 409)
    kt('số phiếu thu đã ghi thì không ghi lại, kể cả khách khác', thu(A1, 'gia_han', -30, 7000, 'PT2')[0] == 409 and thu(B1, 'moi', -30, 7000, ' pt1 ')[0] == 409)
    ma = secrets.token_hex(8)
    with cf.ThreadPoolExecutor(5) as ex:
        ds = list(ex.map(lambda _: thu(B1, 'moi', -40, 20_000_000, 'PT9', 2_000_000, ma), range(5)))
    kt('bấm dồn năm lần chỉ ra một khoản', {r[0] for r in ds} == {200} and len({r[1]['id'] for r in ds}) == 1 and lay('/khoan', dt=B)['tong'] == 1, ds)
    KB = ds[0][1]['id']
    n = lay('/khoan')['tong']
    kt('dữ liệu sai thì không ghi gì', all(ghi('/khoan/ghi', **{'khach_id': A2, 'loai': 'moi', 'ngay': ngay(-1), 'truoc_vat': 1000, 'vat': 0, 'so_ct': 'X1', 'ma_gui': 'abcdef12', **s})[0] in (400, 404) for s in (
        {'truoc_vat': 0}, {'truoc_vat': -5}, {'truoc_vat': 1.5}, {'truoc_vat': '1000'}, {'truoc_vat': True}, {'truoc_vat': 10**12}, {'vat': -1}, {'vat': 2000}, {'ngay': ngay(1)}, {'ngay': 'x'}, {'loai': 'hoan'}, {'loai': []}, {'khach_id': 999}, {'so_ct': ' '}, {'ma_gui': ''}, {'ma_gui': None}, {'ma_gui': [1]})) and lay('/khoan')['tong'] == n)
    kt('khách có khoản rồi thì không chuyển đối tác', ghi('/khach/luu', id=A1, dt_id=B, ten='Khách A Một', ngay=ngay(-200))[0] == 409 and ghi('/khach/luu', id=A1, dt_id=A, ten='Khách A Một', ngay=ngay(-200), khach_thue_id=7, ghi_chu=KIN)[0] == 200)

    # ---------- Đổi tỷ lệ ----------
    cu = sql('SELECT * FROM gt_khoan ORDER BY id')
    kt('tỷ lệ sai bị từ chối', all(ghi('/ty-le', **{'tu_ngay': ngay(0), 'moi': 30, 'gia_han': 12.5, 'thue': 10, **s})[0] == 400 for s in ({'moi': 101}, {'moi': -1}, {'moi': '30'}, {'gia_han': 1.234}, {'thue': None}, {'thue': True}, {'tu_ngay': ngay(-1)}, {'tu_ngay': ''})))
    kt('đặt mốc hôm nay và mốc sau này', ghi('/ty-le', tu_ngay=ngay(0), moi=30, gia_han=12.5, thue=5)[0] == 200 and ghi('/ty-le', tu_ngay=ngay(20), moi=1, gia_han=1, thue=1)[0] == 200)
    kt('mức đang áp dụng là mốc hôm nay, chưa phải mốc sau', {k: v for k, v in lay('/ty-le')['nay'].items() if k != 'tu_ngay'} == {'moi': 3000, 'gia_han': 1250, 'thue': 500}, lay('/ty-le'))
    kt('khoản đã ghi không đổi một số nào', sql('SELECT * FROM gt_khoan ORDER BY id') == cu)
    K3 = thu(A1, 'gia_han', 0, 1_000_000, 'PT4')[1]['id']
    K4 = thu(A1, 'gia_han', -1, 1_000_000, 'PT5')[1]['id']
    kt('khoản thu từ hôm nay theo mức mới, thu hôm qua theo mức cũ', so(khoan(K3)) == (1_000_000, 125_000, 6250, 118_750) and so(khoan(K4)) == (1_000_000, 150_000, 15_000, 135_000), (khoan(K3), khoan(K4)))

    # ---------- Hoàn tiền ----------
    def hoan(i, tien, vat=0, n=0, ly_do=KIN, ma=None, ct=''):
        return ghi('/khoan/hoan', id=i, ngay=ngay(n), truoc_vat=tien, vat=vat, ghi_chu=ly_do, so_ct=ct, ma_gui=ma or secrets.token_hex(8))
    kt('hoàn quá số đã thu, thiếu lý do, trước ngày thu', hoan(K1, 12_345_679)[0] == 400 and hoan(K1, 1000, 1_234_569)[0] == 400 and hoan(K1, 1000, ly_do='')[0] == 400 and hoan(K1, 1000, n=-101)[0] == 400 and hoan(999, 1)[0] == 404)
    H1 = hoan(K1, 3_333_333, ma='hoan-lan-mot')[1]['id']
    con = T.tinh(12_345_678 - 3_333_333, 4000, 1000)
    kt('hoàn một phần: khoản âm theo tỷ lệ cũ, tổng bằng hoa hồng của phần còn giữ', khoan(H1)['truoc_vat'] == -3_333_333 and khoan(H1)['ty_le'] == 4000 and all(khoan(K1)[c] + khoan(H1)[c] == con[c] for c in con) and khoan(H1)['goc_id'] == K1, khoan(H1))
    kt('gửi lại đúng lệnh hoàn thì không trừ hai lần', hoan(K1, 3_333_333, ma='hoan-lan-mot')[1]['id'] == H1 and hoan(K1, 3_333_333)[0] == 409)
    H2 = hoan(K1, 12_345_678 - 3_333_333, 1_234_568)[1]['id']
    kt('hoàn hết thì tổng về đúng 0, khoản gốc còn nguyên', all(sum(khoan(i)[c] for i in (K1, H1, H2)) == 0 for c in ('truoc_vat', 'vat', 'hoa_hong', 'thue', 'thuc_nhan')) and so(khoan(K1)) == (12_345_678, 4_938_271, 493_827, 4_444_444) and hoan(K1, 1)[0] == 400)
    kt('không hoàn được khoản hoàn', hoan(H1, 1)[0] == 404)
    kt('hủy hết khoản ký mới ghi nhầm thì ghi lại được đúng số phiếu đó', thu(A1, 'moi', -100, 10_000_000, 'PT1', 1_000_000)[0] == 200)

    # ---------- Duyệt, trả ----------
    buoc = lambda viec, *ids, **b: ghi('/khoan/buoc', ids=list(ids), viec=viec, **b)  # noqa: E731
    KC = thu(C1, 'moi', -1, 1_000_000, 'PT20')[1]['id']
    kt('hợp đồng chưa ký thì chưa duyệt được', buoc('duyet', KC)[0] == 409 and buoc('duyet', K2, KC)[0] == 409 and khoan(K2)['tt'] == 'cho')
    kt('chưa duyệt thì chưa ghi trả được', buoc('tra', K2, ngay=ngay(0))[0] == 409)
    kt('duyệt, bỏ duyệt, duyệt lại', all(buoc(v, K2)[0] == 200 for v in ('duyet', 'bo_duyet', 'duyet')) and khoan(K2)['tt'] == 'duyet' and buoc('duyet', K2)[0] == 409)
    kt('gửi sai kiểu', all(ghi('/khoan/buoc', **s)[0] in (400, 404) for s in ({}, {'ids': [], 'viec': 'duyet'}, {'ids': 'x', 'viec': 'duyet'}, {'ids': [K2], 'viec': 'xoa'}, {'ids': [K2], 'viec': []}, {'ids': [[1]], 'viec': 'duyet'}, {'ids': [9999], 'viec': 'duyet'}, {'ids': list(range(1, 300)), 'viec': 'duyet'})))
    kt('ngày trả không trước ngày thu, không ở ngày sau', buoc('tra', K2, ngay=ngay(-61))[0] == 400 and buoc('tra', K2, ngay=ngay(1))[0] == 400 and buoc('tra', K2)[0] == 400)
    HK = hoan(K2, 1_000_000)[1]['id']
    kt('khoản có hoàn tiền chưa trừ thì không trả nguyên được', buoc('tra', K2, ngay=ngay(0))[0] == 409 and buoc('duyet', HK)[0] == 200 and buoc('tra', HK, ngay=ngay(0))[0] == 409)
    r = buoc('tra', K2, HK, ngay=ngay(0))
    kt('trả gốc cùng khoản hoàn, tổng đã trừ', r[0] == 200 and r[1]['thuc_nhan'] == 1_350_000 - 135_000 and khoan(K2)['tra_ngay'] == ngay(0), r)
    kt('ghi trả nhầm thì lùi lại được', buoc('bo_tra', K2, HK)[0] == 200 and khoan(K2)['tt'] == 'duyet' and khoan(K2)['tra_ngay'] == '' and buoc('tra', K2, HK, ngay=ngay(0))[0] == 200)
    t = lay()['so']
    kt('tổng: còn lại = thực nhận trừ đã trả', t['con_lai'] == t['thuc_nhan'] - t['da_tra'] and t['da_tra'] == 1_215_000 and t['hoa_hong'] - t['thue'] == t['thuc_nhan'] == sum(k['thuc_nhan'] for k in lay('/khoan')['ds']), t)
    kt('mọi việc đều có dòng nhật ký, không có tên khách', len(sql("SELECT 1 FROM nhat_ky WHERE viec LIKE '%giới thiệu%'")) > 15 and not sql("SELECT chi_tiet FROM nhat_ky WHERE chi_tiet LIKE '%Khách A%' OR chi_tiet LIKE '%Khách B%'"))
    kt('không có đường xóa khoản, xóa khách, xóa đối tác', not [d for _, d in nen.ROUTES if d.startswith(U) and 'xoa' in d])

    # ---------- Bảng tháng ----------
    def bang(**q):
        r = chu.get(U + '/excel?' + '&'.join(f'{k}={v}' for k, v in q.items()))
        assert r[0] == 200, r
        x = zipfile.ZipFile(io.BytesIO(r[1])).read('xl/worksheets/sheet1.xml').decode()
        return [re.findall(r'<v>([^<]*)</v>|<t [^>]*>([^<]*)</t>', d) for d in re.findall('<row>(.*?)</row>', x)]
    nay = ngay(0)[:7]
    b1 = [[a or b_ for a, b_ in d] for d in bang(thang=nay, theo='tra', gom=1)]
    kt('bảng theo tháng trả: mỗi đối tác một dòng, đủ hoa hồng, thuế, thực nhận', len(b1) == 2 and b1[1][0] == 'Đối tác A' and b1[1][3:] == ['2', '9000001', '1350000', '135000', '1215000', '1215000'], b1)
    kt('bảng từng khoản', len(bang(thang=nay, theo='tra')) == 3 and len(bang(thang=ngay(-60)[:7])) >= 2 and chu.get(U + '/excel')[0] == 400 and chu.get(U + '/excel?thang=2026-13')[0] == 400)

    # ---------- Chính sách ----------
    kt('chưa sửa thì có bản soạn sẵn', lay('/chinh-sach')['nay']['id'] == 0 and 'cộng tác viên' in lay('/chinh-sach')['nay']['nd'])
    kt('sửa chính sách có ngày hiệu lực, bản sau này chưa hiện', ghi('/chinh-sach', tu_ngay=ngay(0), nd='Chính sách áp dụng từ hôm nay cho đối tác')[0] == 200 and ghi('/chinh-sach', tu_ngay=ngay(9), nd='Chính sách của những ngày sau này')[0] == 200 and 'từ hôm nay' in lay('/chinh-sach')['nay']['nd'] and len(lay('/chinh-sach')['ds']) == 2 and ghi('/chinh-sach', tu_ngay=ngay(0), nd='ngắn')[0] == 400)

    # ---------- Ai vào được ----------
    duong = [(me, d) for me, d in nen.ROUTES if d.startswith(U)]
    kt('mọi đường quản trị chỉ mở cho Chủ hệ thống', len(duong) == 19 and all(nen.ROUTES[k][1] == ('chu',) and not nen.ROUTES[k][3] for k in duong), len(duong))
    kt('mọi vai khác bị chặn, chưa đăng nhập cũng vậy', all(u.goi(me, d)[0] == ma_ for u, ma_ in [(m.nguoi(t), 403) for t in ('hr', 'gd', 'tn', 'a', 'la')] + [(Nguoi(m.cong), 401)] for me, d in duong))
    kt('màn chỉ có trong menu của Chủ hệ thống', 'gioi-thieu' in chu.get('/tt/api/toi')[1]['user']['quyen'] and all('gioi-thieu' not in m.nguoi(t).get('/tt/api/toi')[1]['user']['quyen'] for t in ('hr', 'gd', 'a')))

    # ---------- Cổng của đối tác ----------
    class DT(Nguoi):
        def goi(self, method, d, body=None, dau=None):
            r = super().goi(method, d, body, dau)
            thay.append((d, r[0], json.dumps(r[1], ensure_ascii=False) if not isinstance(r[1], bytes) else ''))
            return r

        def xem(self, viec, **q):
            return self.get(f'/dt/api/gioi-thieu?viec={viec}' + ''.join(f'&{k}={v}' for k, v in q.items()))
    kt('cổng vẫn tắt sẵn: không tạo được link, không đường nào chạy', lay('/tk', dt=A)['mo'] is False and ghi('/tk/moi', dt=A)[0] == 409 and DT(m.cong).xem('tong')[0] == 404)
    kt('cổng tắt vẫn xem trước được đúng trang của đối tác', chu.get(f'{U}/xem?dt={A}&viec=tong')[1]['ten'] == 'Đối tác A')
    chu.post('/tt/api/doi-tac/cong', {'bat': True})
    a, b = DT(m.cong), DT(m.cong)

    def nhan(ai, p, ten):
        ma_ = ghi('/tk/moi', dt=p)[1]['ma']
        return ai.post('/dt/api/moi/xem', {'ma': ma_}), ai.post('/dt/api/moi/nhan', {'ma': ma_, 'ten_dang_nhap': ten, 'mat_khau': MK})
    ra, rb = nhan(a, A, 'a@doitac.test'), nhan(b, B, 'b@doitac.test')
    kt('nhận link, đặt mật khẩu, vào thẳng', ra[0][1].get('gt') is True and ra[1][0] == rb[1][0] == 200 and a.get('/dt/api/toi')[1] == {'user': {'ten': 'Đối tác A', 'ten_dang_nhap': 'a@doitac.test'}, 'du_an': [], 'gt': True}, (ra, a.get('/dt/api/toi')))
    ta, tb = a.xem('tong')[1], b.xem('tong')[1]
    kt('số của từng người đúng bằng tổng các khoản của họ', all(t_['so'][c] == sum(k[c] for k in lay('/khoan', dt=p)['ds']) for t_, p in ((ta, A), (tb, B)) for c in ('hoa_hong', 'thue', 'thuc_nhan')) and ta['so']['da_tra'] == 1_215_000 and tb['so']['doanh_so'] == 20_000_000, (ta, tb))
    ka, kb = a.xem('khach')[1], b.xem('khach')[1]
    kt('mỗi người chỉ thấy khách của mình', [k['ten'] for k in ka['ds']] == ['Khách A Hai', 'Khách A Một'] and [k['ten'] for k in kb['ds']] == ['Khách B Một'], (ka, kb))
    kt('gửi kèm mã đối tác khác cũng vô ích', b.xem('khach', dt=A, id=A, dt_id=A)[1] == kb and b.xem('tong', dt=A)[1] == tb)
    kt('thấy tiền ký và từng lần gia hạn', [k['loai'] for k in ka['ds'][1]['khoan']].count('gia_han') == 3 and set(ka['ds'][1]['khoan'][0]) == {'loai', 'ngay', 'truoc_vat', 'ty_le', 'hoa_hong', 'thue', 'thuc_nhan', 'tt', 'tra_ngay', 'ten_loai', 'ten_tt'})
    th = ngay(-60)[:7]
    kt('lọc theo tháng', all(x['ngay'][:7] == th for k in a.xem('khach', thang=th)[1]['ds'] for x in k['khoan']) and a.xem('tong', thang=th)[1]['so']['doanh_so'] == sum(k['truoc_vat'] for k in lay('/khoan', dt=A, thang=th)['ds']) and a.xem('khach', thang='2020-01')[1]['tong'] == 0 and a.xem('tong', thang="2026-1'")[0] == 400)
    kt('chính sách, mức đang áp dụng', 'từ hôm nay' in a.xem('chinh_sach')[1]['nd'] and a.xem('chinh_sach')[1]['muc']['moi'] == 3000)
    kt('chức năng lạ', a.xem('khoan')[0] == 404 and a.xem('__class__')[0] == 404 and a.get('/dt/api/gioi-thieu')[0] == 404)
    kt('đối tác không gọi được đường nội bộ, không ghi được gì', all(a.goi(me, d)[0] == 401 for me, d in duong) and a.post('/dt/api/gioi-thieu')[0] == 404 and a.get('/tt/api/khach-thue')[0] == 401 and a.get('/dt/api/xem?da=an-cung&viec=tong')[0] == 404)
    kt('mã trang chỉ gửi cho người đã vào', a.get('/dt/gt.js')[0] == a.get('/dt/gt.css')[0] == 200 and Nguoi(m.cong).get('/dt/gt.js')[0] == 401 and Nguoi(m.cong).get('/tt/js/doi-tac-gt.js')[0] == 401)
    lot = [x for x in thay if KIN in x[2] or 'CTV-02' in x[2] and 'Đối tác A' in x[2] or re.search('Người (chu|hr|gd)', x[2])]
    kt('không câu nào lộ ghi chú, liên hệ, lý do hoàn, tên nhân viên', not lot and not [x for x in thay if x[1] >= 500], lot[:1])
    ghi('/tk/thu-hoi', dt=A)
    kt('thu hồi là mất quyền ngay, số liệu còn nguyên, người khác không sao', a.xem('tong')[0] == 401 and a.post('/dt/api/vao', {'ten_dang_nhap': 'a@doitac.test', 'mat_khau': MK})[0] == 403 and b.xem('tong')[0] == 200 and lay()['so'] == t | {'khoan': lay()['so']['khoan']})
    chu.post('/tt/api/doi-tac/cong', {'bat': False})
    kt('tắt cổng thì đối tác ra hết', b.xem('tong')[0] == 404)
    c = sqlite3.connect(':memory:')
    c.executescript(G.SCHEMA + G.SCHEMA)
    kt('dựng bảng lần hai trên dữ liệu cũ không lỗi', len(c.execute("SELECT 1 FROM sqlite_master WHERE type='table'").fetchall()) == 5)
