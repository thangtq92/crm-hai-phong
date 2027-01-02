"""Chỉ số theo tháng của dự án Dịch vụ: đặt mục tiêu, nhập kết quả từng tuần, so với tiến độ thời gian. API ở api_dv_kpi.py.

Tuần trong tháng: 1 là ngày 1-7, 2 là 8-14, 3 là 15-21, 4 là 22-28, 5 là 29 tới hết tháng (tháng 2 có 28 ngày thì không có tuần 5).
cach: cong = cộng các tuần (lượt truy cập, bài đăng); cuoi = lấy số của tuần mới nhất (từ khóa top 10); tb = trung bình các tuần (chi phí mỗi khách).
      bai_hen, bai_dang = CRM tự đếm từ Lịch nội dung, không nhập tay.
nguoc=1: càng thấp càng tốt.
Kỳ khác tháng (tuần, quý, năm) ở dv_ky.py, hồ sơ chỉ số ở dv_cs.py. Luật chấm chỉ có một, ở hàm cham."""
import calendar

from . import dv_cs, dv_mkt as M
from .core import Loi, bay_gio, bo_dau, chuoi, doc_int, doc_ngay, hom_nay, nhat_ky, rows

CACH = {'cong': 'Cộng các tuần', 'cuoi': 'Lấy số tuần mới nhất', 'tb': 'Trung bình các tuần', 'bai_hen': 'CRM đếm bài đăng đúng hẹn', 'bai_dang': 'CRM đếm bài đã đăng'}
TU_DEM = ('bai_hen', 'bai_dang')
CONG = ('cong', *TU_DEM)  # cộng dồn được qua các tuần
TOI_DA = 30
VUOT = 1.2  # chỉ số càng thấp càng tốt: vượt mức tới 20% là hơi chậm, quá nữa là chậm
MAU = [('Lượt truy cập website', 'lượt', 'cong', 0), ('Từ khóa vào top 10', 'từ khóa', 'cuoi', 0), ('Khách tiềm năng', 'khách', 'cong', 0), ('Khách tiềm năng đủ điều kiện', 'khách', 'cong', 0),
       ('Chi phí mỗi khách tiềm năng', 'đồng', 'tb', 1), ('Lượt tiếp cận', 'lượt', 'cong', 0), ('Lượt tương tác', 'lượt', 'cong', 0), ('Bài đăng đúng hẹn', 'bài', 'bai_hen', 0)]


def doc_thang(v):
    return doc_ngay(f"{v or hom_nay()[:7]}-01", 'Tháng')[:7]


def so_ngay(thang):
    return calendar.monthrange(int(thang[:4]), int(thang[5:]))[1]


def so_tuan(thang):
    return 4 if so_ngay(thang) == 28 else 5


def cuoi_tuan(thang, t):
    return so_ngay(thang) if t >= 5 else t * 7


def tuan_xong(thang, nay):
    """Số tuần đã qua trọn vẹn: chỉ so với phần này, để giữa tuần không bị coi là chậm."""
    if nay[:7] != thang:
        return so_tuan(thang) if nay[:7] > thang else 0
    return sum(cuoi_tuan(thang, t) < int(nay[8:10]) for t in range(1, so_tuan(thang) + 1))


def lui_thang(thang, n):
    y, m = divmod(int(thang[:4]) * 12 + int(thang[5:]) - 1 - n, 12)
    return f'{y}-{m + 1:02d}'


def dem_bai(db, thangs):
    """{(tháng, cách, tuần): số bài} đếm một lượt cho nhiều tháng."""
    kq = {}
    for ngay, hen, n in db.execute("SELECT dang_ngay,ngay<>'' AND dang_ngay<=ngay,COUNT(*) FROM dv_bai WHERE bo=0 AND tt=5 AND dang_ngay>=? AND dang_ngay<=? GROUP BY 1,2", (min(thangs) + '-01', max(thangs) + '-31')):
        t = min(5, (int(ngay[8:10]) + 6) // 7)
        for cach in ('bai_dang', *(['bai_hen'] if hen else [])):
            kq[ngay[:7], cach, t] = kq.get((ngay[:7], cach, t), 0) + n
    return kq


def gop(cach, so):
    """Kết quả cả tháng từ số các tuần. so: {tuần: số}."""
    if not so:
        return None
    return round(sum(so.values()), 2) if cach == 'cong' or cach in TU_DEM else so[max(so)] if cach == 'cuoi' else round(sum(so.values()) / len(so), 2)


def cham(k, phan, xong, het, ky='tháng'):
    """Chấm k theo muc, thuc, cach, nguoc đã có. phan: phần đáng ra phải đạt tới nay, 0 tới 1; xong: đã qua trọn tuần nào chưa; het: đã hết kỳ. Thêm dat, can, muc_do, chu."""
    k['dat'] = k['can'] = None
    k['muc_do'], k['chu'] = 'xam', ''
    muc, thuc = k['muc'], k['thuc']
    if not muc:
        k['chu'] = 'Chưa đặt mục tiêu'
    elif thuc is None:
        k['chu'] = 'Chưa nhập kết quả' if xong else 'Chưa hết tuần đầu'
    elif k['nguoc']:
        k['dat'] = round(thuc / muc * 100)
        k['muc_do'] = 'la' if thuc <= muc else 'cam' if thuc <= muc * VUOT else 'do'
        k['chu'] = 'Trong mức cho phép' if thuc <= muc else f'Vượt mức {round((thuc / muc - 1) * 100)}%'
    else:
        k['dat'], k['can'] = round(thuc / muc * 100), round(phan * 100)
        if thuc >= muc:
            k['muc_do'], k['chu'] = 'la', f'Đã đạt mục tiêu {ky}'
        elif not xong:
            k['chu'] = 'Chưa hết tuần đầu'
        elif k['cach'] in ('cuoi', 'tb') and not het:  # số mức độ, không cộng dồn: chưa tới mục tiêu thì chưa kết luận là chậm nặng
            k['muc_do'], k['chu'] = 'cam', f"Đạt {k['dat']}% mục tiêu"
        else:
            k['muc_do'] = M.muc_do(thuc / muc / phan)
            k['chu'] = {'la': 'Đúng tiến độ', 'cam': 'Hơi chậm', 'do': 'Chậm'}[k['muc_do']] if not het else f"Hết {ky} đạt {k['dat']}%"
    if k.get('loai') == 'theo_doi':  # người lập kế hoạch đã nói là chỉ để xem, không chấm đạt hay chậm
        k['muc_do'], k['chu'] = 'xam', 'Chỉ theo dõi'
    return k


def tinh(k, thang, nay):
    """Thêm thuc, dat (% so với mục tiêu tháng), can (% đáng ra phải đạt tới nay: hết tuần vừa qua, hoặc hôm nay nếu đã nhập tuần này), muc_do, chu, thieu (các tuần đã qua chưa nhập)."""
    xong, k['thuc'] = tuan_xong(thang, nay), gop(k['cach'], k['so'])
    k['tu_dem'] = k['cach'] in TU_DEM
    k['thieu'] = [] if k['tu_dem'] else [t for t in range(1, xong + 1) if t not in k['so']]
    het, ngay = nay[:7] > thang, cuoi_tuan(thang, xong) if xong else 0
    if not het and not k['tu_dem'] and k['so'] and max(k['so']) > xong:  # đã nhập cả tuần đang chạy thì so với hôm nay, không so với tuần trước
        ngay = max(ngay, int(nay[8:10]))
    return cham(k, 1 if het or k['cach'] in ('cuoi', 'tb') else ngay / so_ngay(thang), xong, het)


def thang(db, th, nay=None):
    """Mọi chỉ số của một tháng, đã tính."""
    nay = nay or hom_nay()
    ds = rows(db.execute('SELECT id,ten,don_vi,cach,nguoc,muc,nhap_id,thu_tu,updated FROM dv_kpi WHERE bo=0 AND thang=? ORDER BY thu_tu,id LIMIT ?', (th, TOI_DA)))
    so = {}
    for i, t, s in db.execute('SELECT kpi_id,tuan,so FROM dv_kpi_so WHERE kpi_id IN(SELECT id FROM dv_kpi WHERE bo=0 AND thang=?)', (th,)):
        so.setdefault(i, {})[t] = s
    dem = dem_bai(db, [th]) if any(k['cach'] in TU_DEM for k in ds) else {}
    co_tuan, xem = min(so_tuan(th), tuan_xong(th, nay) + 1) if nay[:7] >= th else 0, dv_cs.chi_theo_doi(db)
    for k in ds:
        k['loai'] = 'theo_doi' if bo_dau(k['ten']) in xem else ''
        k['so'] = {t: dem.get((th, k['cach'], t), 0) for t in range(1, co_tuan + 1)} if k['cach'] in TU_DEM else so.get(k['id'], {})
        tinh(k, th, nay)
    return ds


def co_truoc(db, th):
    return bool(db.execute('SELECT 1 FROM dv_kpi WHERE bo=0 AND thang<? LIMIT 1', (th,)).fetchone())


def xu_huong(db, th, n=6):
    """{tên chỉ số bỏ dấu: [kết quả n tháng, None nếu không có]} để vẽ đường nhỏ cạnh từng chỉ số."""
    ths = [lui_thang(th, i) for i in range(n - 1, -1, -1)]
    o = ','.join('?' * n)
    ds = rows(db.execute(f'SELECT id,thang,ten,cach FROM dv_kpi WHERE bo=0 AND thang IN({o})', ths))
    so = {}
    for i, t, s in db.execute(f'SELECT s.kpi_id,s.tuan,s.so FROM dv_kpi_so s JOIN dv_kpi k ON k.id=s.kpi_id WHERE k.bo=0 AND k.thang IN({o})', ths):
        so.setdefault(i, {})[t] = s
    dem, kq = dem_bai(db, ths) if any(k['cach'] in TU_DEM for k in ds) else {}, {}
    for k in ds:
        s = {t: v for (a, c, t), v in dem.items() if a == k['thang'] and c == k['cach']} if k['cach'] in TU_DEM else so.get(k['id'], {})
        kq.setdefault(bo_dau(k['ten']), [None] * n)[ths.index(k['thang'])] = gop(k['cach'], s)
    return ths, kq


# ---------- Ghi ----------
def _trung(db, th, ten, tru=0):
    if db.execute('SELECT 1 FROM dv_kpi WHERE bo=0 AND thang=? AND bo_dau(ten)=bo_dau(?) AND id<>?', (th, ten, tru)).fetchone():
        raise Loi(f'Tháng này đã có chỉ số "{ten}"')


def luu(db, user, b):
    cu = M.lay(db, 'kpi', b['id']) if b.get('id') else None
    M.khop_ban(cu, b, 'Chỉ số')
    th = cu['thang'] if cu else doc_thang(b.get('thang'))
    d = dict(ten=chuoi(b.get('ten'), 80), don_vi=chuoi(b.get('don_vi'), 20), cach=M.doc_chon(b.get('cach') or 'cong', CACH, 'Cách tính'), nguoc=int(b.get('nguoc') is True), muc=M.so_thuc(b.get('muc'), 'Mục tiêu'), nhap_id=M.doc_nguoi(db, b.get('nhap_id'), 'Người nhập', cu and cu['nhap_id']))
    if not d['ten']:
        raise Loi('Nhập tên chỉ số')
    _trung(db, th, d['ten'], cu['id'] if cu else 0)
    if not cu:
        n, tt = db.execute('SELECT COUNT(*),COALESCE(MAX(thu_tu),0)+1 FROM dv_kpi WHERE bo=0 AND thang=?', (th,)).fetchone()
        if n >= TOI_DA:
            raise Loi(f'Mỗi tháng tối đa {TOI_DA} chỉ số')
        d |= dict(thang=th, thu_tu=tt)
    if cu and d['ten'] != cu['ten']:  # tên là thứ nối các tháng với nhau: đổi một tháng thì đứt xu hướng, nên đổi ở mọi tháng
        khac = dv_cs.xem_ten(db, cu['ten'], d['ten'])['thang'] - 1
        if khac and b.get('moi_thang') is not True:
            raise Loi(f'Chỉ số "{cu["ten"]}" còn ở {khac} tháng khác. Đổi tên thì đổi ở mọi tháng cùng lúc, để không đứt xu hướng', 409)
        dv_cs.doi_ten(db, user, cu['ten'], d['ten'], b.get('gop') is True)
    if cu:
        dv_cs.ghi_doi_muc(db, 'kpi', cu['id'], user['id'], cu['muc'], d['muc'], d['nguoc'])
    nhat_ky(db, user['id'], 'Sửa chỉ số' if cu else 'Thêm chỉ số', f"{d['ten']}, tháng {th[5:]}/{th[:4]}")
    return M.ghi(db, 'kpi', cu, d, user['id'])


def nhap(x, b):
    """{thang, tuan, so: {mã chỉ số: số hoặc trống}, cu?: {mã chỉ số: số đang thấy}}: nhập các ô đã đổi của một tuần. Số đang lưu khác cu thì 409, không lưu ô nào. Người lập kế hoạch nhập mọi chỉ số, người khác chỉ chỉ số được giao nhập."""
    th, db = doc_thang(b.get('thang')), x.db
    t, so = doc_int(b.get('tuan'), 'Tuần', 1, so_tuan(th)), b.get('so')
    if not isinstance(so, dict) or not so or len(so) > TOI_DA:
        raise Loi('Chưa nhập số nào')
    cu = b.get('cu', {})
    if not isinstance(cu, dict):
        raise Loi('Số đang thấy chưa đúng, tải lại trang rồi nhập lại')
    if f'{th}-{1 + (t - 1) * 7:02d}' > hom_nay():
        raise Loi('Tuần này chưa tới')
    co = {k['id']: k for k in rows(db.execute('SELECT id,ten,cach,nhap_id FROM dv_kpi WHERE bo=0 AND thang=?', (th,)))}
    dang = dict(db.execute('SELECT s.kpi_id,s.so FROM dv_kpi_so s JOIN dv_kpi k ON k.id=s.kpi_id WHERE k.bo=0 AND k.thang=? AND s.tuan=?', (th, t)).fetchall())
    n = 0
    for i, v in so.items():
        k = co.get(doc_int(i, 'Chỉ số'))
        if not k:
            raise Loi('Chỉ số không còn, tải lại để xem bản mới', 409)
        if k['cach'] in TU_DEM:
            raise Loi(f"\"{k['ten']}\" do CRM tự đếm, không nhập tay")
        if not x.co('hm_giao') and k['nhap_id'] != x.user['id']:
            raise Loi(f"Bạn không được giao nhập \"{k['ten']}\"", 403)
        s, co_san = M.so_thuc(v, k['ten']), dang.get(k['id'])
        if s == co_san:  # không đổi thì giữ nguyên người nhập, giờ nhập
            continue
        if i in cu and M.so_thuc(cu[i], k['ten']) != co_san:
            raise Loi(f"Số \"{k['ten']}\" vừa được người khác đổi. Chưa lưu ô nào. Đóng rồi mở lại để xem số mới", 409)
        if s is None:
            db.execute('DELETE FROM dv_kpi_so WHERE kpi_id=? AND tuan=?', (k['id'], t))
        else:
            db.execute('INSERT INTO dv_kpi_so(kpi_id,tuan,so,boi,luc) VALUES(?,?,?,?,?) ON CONFLICT(kpi_id,tuan) DO UPDATE SET so=excluded.so,boi=excluded.boi,luc=excluded.luc', (k['id'], t, s, x.user['id'], bay_gio()))
        n += 1
    if n:
        nhat_ky(db, x.user['id'], 'Nhập chỉ số', f'{n} chỉ số, tuần {t} tháng {th[5:]}/{th[:4]}')
    return n


def them_loat(db, user, th, ds):
    """Thêm nhiều chỉ số một lần, tên đã có trong tháng thì bỏ qua. ds: [(tên, đơn vị, cách, ngược, mục, người nhập)]."""
    co = {r[0] for r in db.execute('SELECT bo_dau(ten) FROM dv_kpi WHERE bo=0 AND thang=?', (th,))}
    tt, n = db.execute('SELECT COALESCE(MAX(thu_tu),0) FROM dv_kpi WHERE bo=0 AND thang=?', (th,)).fetchone()[0], 0
    for ten, don_vi, cach, nguoc, muc, nhap_id in ds:
        if bo_dau(ten) in co or len(co) >= TOI_DA:
            continue
        co.add(bo_dau(ten))
        n += 1
        M.ghi(db, 'kpi', None, dict(thang=th, ten=ten, don_vi=don_vi, cach=cach, nguoc=nguoc, muc=muc, nhap_id=nhap_id, thu_tu=tt + n), user['id'])
    return n


def chep(db, user, b):
    """{thang, tu: 'mau' | 'truoc'}: lấy bộ chỉ số mẫu (chưa có mục tiêu) hoặc chép bộ của tháng gần nhất kèm mục tiêu."""
    th = doc_thang(b.get('thang'))
    if b.get('tu') == 'mau':
        n = them_loat(db, user, th, [(*k, None, None) for k in MAU])
    elif b.get('tu') == 'truoc':
        r = db.execute('SELECT MAX(thang) FROM dv_kpi WHERE bo=0 AND thang<?', (th,)).fetchone()[0]
        if not r:
            raise Loi('Chưa có tháng nào trước đó có chỉ số')
        n = them_loat(db, user, th, [tuple(k) for k in db.execute('SELECT ten,don_vi,cach,nguoc,muc,nhap_id FROM dv_kpi WHERE bo=0 AND thang=? ORDER BY thu_tu,id', (r,))])
    else:
        raise Loi('Chọn lấy bộ mẫu hoặc chép tháng trước')
    if not n:
        raise Loi('Tháng này đã có đủ các chỉ số đó')
    nhat_ky(db, user['id'], 'Thêm chỉ số', f'{n} chỉ số, tháng {th[5:]}/{th[:4]}')
    return n
