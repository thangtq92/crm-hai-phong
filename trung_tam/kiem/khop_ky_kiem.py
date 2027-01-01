"""Kiểm cùng một kỳ thì mọi màn đo máy chủ ra cùng một số: Sức khỏe, Báo cáo hiệu năng, Cấu trúc mã, Sổ lỗi. Dữ liệu bịa. Chạy: python -X utf8 -B trung_tam/kiem/khop_ky_kiem.py"""
import contextlib
import datetime as dt
import json
import os
import re
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
with May(8729) as m:
    os.environ['HP_DU_LIEU'] = m.tam
    from trung_tam import cau_truc_da, nen, so_loi, su_dung, suc_khoe as sk  # noqa: E402
    nen.DB_PATH = os.path.join(m.tam, 'trung-tam', 'crm.db')
    chu, O0 = m.nguoi('chu'), json.dumps([0] * (len(sk.MOC) + 1))
    chu.get('/tt/api/suc-khoe')  # đẩy lượt mở lúc dựng máy chủ xuống tệp trước khi xóa

    # ---------- Mốc chung ----------
    nay = dt.datetime(2027, 3, 10, 15, 20)
    m.kt('mốc chung: 24 giờ là 24 ô giờ kể cả giờ này; 7, 30 ngày là ngày lịch kể cả hôm nay', [nen.tu_gio(n, nay) for n in (1, 7, 30)] == ['2027-03-09T16', '2027-03-04T00', '2027-02-09T00'])

    # ---------- Lượt hỏng: ô số, nhóm Tốc độ, hiệu năng, cấu trúc mã ----------
    bay_gio = dt.datetime.now()
    gio = lambda h: (bay_gio - dt.timedelta(hours=h)).isoformat()[:13]  # noqa: E731
    dau7 = (bay_gio - dt.timedelta(days=6)).isoformat()[:10]
    truoc7 = (bay_gio - dt.timedelta(days=7)).isoformat()[:10]
    cac = [gio(0), gio(23), gio(24), dau7 + 'T00', truoc7 + 'T23']
    with contextlib.closing(sk.mo()) as c:
        for b in ('duong', 'luu_luong'):
            c.execute(f'DELETE FROM {b}')
        c.executemany('INSERT INTO duong VALUES(?,?,?,?,?,?,?,?)', [(g, 'trung-tam', 'GET /api/thu-khop', 10, 10, 10, 1, O0) for g in cac])
        c.executemany('INSERT INTO luu_luong VALUES(?,?,?,?,?,?)', [(g, 9, 0, 0, 1, 0) for g in cac])
    mong = {k: sum(g >= tu for g in cac) for k, tu in ((1, gio(23)), (7, dau7 + 'T00'))}
    for ky in (1, 7):
        d = chu.get(f'/tt/api/suc-khoe?ky={ky}')[1]
        b = chu.get(f'/tt/api/suc-khoe/bang?loai=tot&ky={ky}&moi=100')[1]
        so = (d['tong']['hong'], sum(h[3] for h in d['gs']['luu']), sum(r['hong'] for r in b['ds']))
        m.kt(f'kỳ {ky}: nhóm Tốc độ, ô số, bảng từng giờ cùng số lượt hỏng', so == (mong[ky],) * 3, (so, mong))
    dong = next(k['ct'] for k in d['kiem'] if k['ten'] == 'Lượt mở bị hỏng')
    m.kt('xem 7 ngày: dòng Lượt mở bị hỏng vẫn đếm 24 giờ và nói rõ 24 giờ', dong.startswith(f'24 giờ qua có {mong[1]} trong '), dong)
    m.kt('hiệu năng 7 ngày cùng số với Sức khỏe 7 ngày', chu.get('/tt/api/hieu-nang')[1]['hong'] == mong[7])
    with contextlib.closing(su_dung.mo()) as c:
        c.execute('DELETE FROM dung')
        for i in range(32):
            c.execute('INSERT INTO dung(ngay,gio,tk_id,ma,man,lan,giay,viec) VALUES(?,?,?,?,?,?,?,?)', ((bay_gio - dt.timedelta(days=i)).isoformat()[:10], 10, 1, 'tt', 'thu', 1, 1, ''))
    with contextlib.closing(so_loi.mo()) as s:
        s.execute('DELETE FROM su_co')
        for i, luc in enumerate((dau7 + 'T00:00:01', truoc7 + 'T23:59:59')):
            so_loi.ghi(s, 'trung-tam', dict(nguon='may-chu', muc='loi', loai='Thu', noi='x', loi=f'l{i}', van=f'v{i}', dau=[], kem={}, luc=luc))
    cau_truc_da._nho.clear()
    r = cau_truc_da.do()
    m.kt('Cấu trúc mã: lượt hỏng 7 ngày bằng Sức khỏe', r['duong'][('trung-tam', 'GET /api/thu-khop')]['hong'] == mong[7])
    m.kt('Cấu trúc mã: lượt mở màn đủ 7 và 30 ngày', r['mo'][('tt', 'thu')] == (7, 1, 30), r['mo'])
    m.kt('Cấu trúc mã: lỗi tách đúng ở đầu ngày thứ 7', (len(r['loi']), r['loi_cu']) == (1, {'trung-tam': 1}), (r['loi'], r['loi_cu']))

    # ---------- Tệp giao diện hỏng không lẫn vào lượt mở ----------
    with contextlib.closing(sk.mo()) as c:
        c.execute('DELETE FROM duong')
        c.executemany('INSERT INTO duong VALUES(?,?,?,?,?,?,?,?)', [(gio(0), 'trung-tam', 'GET /api/thu-khop', 10, 10, 10, 0, O0), (gio(0), 'trung-tam', 'GET Tệp giao diện, ảnh', 30, 30, 1, 30, O0)])
        t = sk._toc(c, nen.tu_gio(1))
    m.kt('lượt hỏng không quá tổng lượt, bằng cộng theo dự án và theo giờ', t['hong'] == sum(v['hong'] for v in t['theo_ma'].values()) == sum(v['hong'] for v in t['theo_gio'].values()) == 0 and t['lan'] == 10, t)
    d = chu.get('/tt/api/suc-khoe?ky=1')[1]
    dong = next(k for k in d['kiem'] if k['ten'] == 'Lượt mở bị hỏng')
    m.kt('tệp giao diện hỏng vẫn được báo, ở số riêng', t['hong_tep'] == d['tong']['hong_tep'] == 30 and dong['muc'] == 'canh' and 'Thêm 30 lượt tải tệp giao diện' in dong['ct'], dong)

    with contextlib.closing(sk.mo()) as c:
        c.execute("UPDATE duong SET hong=4 WHERE duong='GET /api/thu-khop'")
    cau_truc_da._nho.clear()
    tl = cau_truc_da.tong_loi(cau_truc_da.do(), 'tt', [])
    m.kt('Cấu trúc mã của dự án: lượt hỏng không cộng tệp giao diện, bằng Sức khỏe', tl['ngoai']['hong'] == chu.get('/tt/api/suc-khoe?ky=7')[1]['tong']['hong'] == 4, tl)

    # ---------- Sổ lỗi ----------
    with contextlib.closing(so_loi.mo()) as s:
        s.execute('DELETE FROM su_co')

        def ghi(ma, muc, n):
            for i in range(n):
                so_loi.ghi(s, ma, dict(nguon='trinh-duyet', muc=muc, loai='Thu', noi='Màn x', loi=f'{muc}{i}', van=f'{muc}{i}', dau=[], kem={}))
        ghi('trung-tam', 'loi', 3)
        ghi('trung-tam', 'cham', 7)
        ghi('mau', 'loi', 2)
    d = chu.get('/tt/api/so-loi')[1]
    sk_loi = next(k['ct'] for k in chu.get('/tt/api/suc-khoe')[1]['kiem'] if k['ten'] == 'Lỗi phần mềm chưa sửa')
    m.kt('Sổ lỗi nói rõ mấy lỗi phần mềm, đúng bằng số ở Sức khỏe', (d['dem']['mo'], d['dem']['phan_mem']) == (12, 5) and sk_loi == '5 lỗi', (d['dem'], sk_loi))
    for ma, n, pm in (('trung-tam', 10, 3), ('mau', 2, 2), ("x' OR '1'='1", 0, 0)):
        d = chu.get('/tt/api/so-loi?ma=' + __import__('urllib.parse').parse.quote(ma))[1]
        m.kt(f'lọc dự án {ma}: ô Chưa sửa bằng danh sách', (len(d['ds']), d['dem']['mo'], d['dem']['phan_mem']) == (n, n, pm), d['dem'])
    with contextlib.closing(so_loi.mo()) as s:
        ghi('dai', 'loi', 510)
    d = chu.get('/tt/api/so-loi?ma=dai')[1]
    m.kt('danh sách bị cắt ở 500 thì ô vẫn cho số thật để màn báo', (len(d['ds']), d['dem']['mo']) == (500, 510), d['dem'])
    m.kt('người không phải Chủ hệ thống không xem được Sổ lỗi, dù có lọc dự án', [m.nguoi(t).get('/tt/api/so-loi?ma=mau')[0] for t in ('hr', 'gd', 'a')] == [403] * 3)

    def js(t):
        with open(os.path.join(GOC, 'trung_tam', 'web', 'js', t), encoding='utf-8') as f:
            return f.read()
    m.kt('màn Sổ lỗi báo khi hiện thiếu, tách lỗi phần mềm với báo chậm', 'd.dem[tt] > d.ds.length' in js('so-loi.js') and 'd.dem.phan_mem' in js('so-loi.js'))
    m.kt('Cấu trúc mã: cột cộng lượt hỏng với số lỗi thì ghi đúng như vậy', re.search(r"cn_loi: '([^']+)'", js('cau-truc.js'))[1] == 'Lượt hỏng và lỗi')
