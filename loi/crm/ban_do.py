"""Số cho Bản đồ giao hàng: mỗi đơn đã giao xong, đã hoàn hoặc đang trên đường là một dòng số không danh tính
(không mã đơn, tên, số điện thoại, địa chỉ). Màn trong dự án và màn tổng của Trung tâm cùng lấy ở đây nên luôn khớp nhau.

Tính theo NGÀY ĐƠN KẾT THÚC (giao xong hoặc hoàn về), chỉ đơn loại Bán. Khác màn Báo cáo ở chỗ gồm cả đơn cũ nạp từ trước mà Báo cáo không tính
(doanh_so.TINH), vì đó vẫn là hàng thật đã giao; phần chênh trả riêng để màn hình giải thích, luôn đúng:
tiền giao trên bản đồ - dem.tien_cu + bc.tien_doi_bc = bc.tien_giao. Thiếu phí, giá vốn, giờ gửi thì để trống, không coi là 0."""
import datetime as dt
import json
import os
import re
import threading
import time
from collections import Counter

from . import don_pos, du_an
from .core import DB_PATH, bay_gio, bo_dau, cong_ngay, hom_nay
from .don_may import nho_gon
from .doanh_so import CHUA_LEN, LUC_XONG, TINH as TRONG_BC
from .luat import bo_mau

# 34 tỉnh, thành từ 1/7/2025: (tên, các cách gọi của tỉnh cũ gộp vào và nơi nổi tiếng trong tỉnh). THỨ TỰ phải trùng ban-do-dia.js, có phép kiểm.
TINH = (
    ('Hà Nội', 'ha noi|hanoi|hn|cau giay|dong da|hoan kiem|ha dong|long bien|gia lam|dong anh|soc son|hoai duc|ba dinh|hai ba trung|hoang mai|thanh xuan|nam tu liem|bac tu liem|thach that|chuong my|me linh|son tay|dan phuong|thuong tin|phu xuyen|ung hoa|quoc oai|thanh oai|thanh tri|phuc tho|ba vi|my duc'),
    ('Huế', 'thua thien hue|tt hue|hue'), ('Quảng Ninh', 'quang ninh|ha long|cam pha|mong cai|uong bi'), ('Cao Bằng', 'cao bang'), ('Lạng Sơn', 'lang son'),
    ('Lai Châu', 'lai chau'), ('Điện Biên', 'dien bien|dien bien phu'), ('Sơn La', 'son la|moc chau'), ('Thanh Hóa', 'thanh hoa|sam son'), ('Nghệ An', 'nghe an|tp vinh|cua lo'),
    ('Hà Tĩnh', 'ha tinh|ky anh'), ('Tuyên Quang', 'tuyen quang|ha giang'), ('Lào Cai', 'lao cai|yen bai|sa pa'), ('Thái Nguyên', 'thai nguyen|bac kan|bac can|song cong|pho yen'),
    ('Phú Thọ', 'phu tho|vinh phuc|hoa binh|viet tri|vinh yen|phuc yen'), ('Bắc Ninh', 'bac ninh|bac giang|tu son'), ('Hưng Yên', 'hung yen|thai binh|my hao'),
    ('Hải Phòng', 'hai phong|hai duong|chi linh|hp'), ('Ninh Bình', 'ninh binh|ha nam|nam dinh|phu ly|tam diep|hai hau'), ('Quảng Trị', 'quang tri|quang binh|dong hoi|dong ha'),
    ('Đà Nẵng', 'da nang|quang nam|tam ky|hoi an|dien ban'), ('Quảng Ngãi', 'quang ngai|kon tum|kontum'), ('Gia Lai', 'gia lai|binh dinh|pleiku|quy nhon'),
    ('Khánh Hòa', 'khanh hoa|ninh thuan|nha trang|cam ranh|phan rang'), ('Lâm Đồng', 'lam dong|dak nong|dac nong|binh thuan|da lat|dalat|bao loc|phan thiet'),
    ('Đắk Lắk', 'dak lak|dac lac|daklak|dak lac|dac lak|phu yen|buon ma thuot|buon me thuot|tuy hoa'),
    ('TP. Hồ Chí Minh', 'ho chi minh|hcm|tphcm|tp hcm|tp ho chi minh|sai gon|saigon|sg|binh duong|ba ria vung tau|vung tau|ba ria|brvt|thu duc|go vap|binh thanh|phu nhuan|binh tan|hoc mon|cu chi|nha be|binh chanh|thu dau mot|di an|thuan an|ben cat|tan uyen|can gio'),
    ('Đồng Nai', 'dong nai|binh phuoc|bien hoa|long khanh|dong xoai'), ('Tây Ninh', 'tay ninh|long an|tan an'), ('Cần Thơ', 'can tho|soc trang|hau giang|ninh kieu|vi thanh'),
    ('Vĩnh Long', 'vinh long|ben tre|tra vinh'), ('Đồng Tháp', 'dong thap|tien giang|my tho|cao lanh|sa dec|go cong'), ('Cà Mau', 'ca mau|bac lieu'),
    ('An Giang', 'an giang|kien giang|rach gia|phu quoc|long xuyen|chau doc|ha tien'))
TEN_TINH = tuple(t for t, _ in TINH)
CHUA_RO = len(TINH)  # không đọc được tỉnh: vẫn tính vào tổng, không vẽ lên bản đồ
_GOI = {k: i for i, (t, ds) in enumerate(TINH) for k in ds.split('|')}
# "Nguyễn Huệ" là tên đường, không phải Huế; "Hòa Bình", "Hai Bà Trưng"... là tên phường, đường phổ biến nên chỉ nhận khi đứng gần cuối địa chỉ
_TIM = re.compile(r'(?<![a-z0-9])(?<!nguyen )(' + '|'.join(sorted(map(re.escape, _GOI), key=len, reverse=True)) + r')(?![a-z0-9])')
_DUOI = 5  # sau tên tỉnh còn quá số chữ này thì tên đó nhiều khả năng là tên đường
COT = ('e', 't', 's', 'd', 'v', 'tien', 'phi', 'von', 'g', 'k', 'h')  # thứ tự đúng như dòng dựng trong _tinh_so, sau cờ đang giao
CHO_GUI = 46  # giờ: đơn không ghi giờ gửi thì cho xe đi trước chừng này, chỉ để có hình
TOI_DA_KENH = 8
_GH_GG, _GH_FB = re.compile(r'\bGG|\bgoogle|guuads', re.I), re.compile(r'\bFB\b|\bfacebook\b', re.I)  # người bán ghi kênh vào tên gian hàng
KHO_MD = {'ten': '', 'kd': 105.85, 'vd': 21.03, 'khai': False}  # chưa khai kho thì cho xe xuất phát ở Hà Nội và nói rõ trên màn hình
KHOA_KHO = 'ban_do_kho'


@nho_gon(60000)
def tinh_cua(chu):
    """Số thứ tự tỉnh trong một địa chỉ, lấy tên đứng cuối cùng. CHUA_RO nếu không thấy."""
    s = re.sub(r'[^a-z0-9]+', ' ', bo_dau.__wrapped__(chu)).strip()  # không qua chỗ nhớ của bo_dau: địa chỉ dài, mỗi câu chỉ cần một lần
    s = re.sub(r'( viet nam| vn)+$', '', s)
    m = None
    for m in _TIM.finditer(s):
        pass
    return _GOI[m[1]] if m and s[m.end():].count(' ') <= _DUOI else CHUA_RO


def tinh_don(d):
    """Tỉnh của một đơn: ô tỉnh ở POS Cake, không đọc được thì địa chỉ giao, rồi khu vực của khách. d có tinh, address, area."""
    return next((t for c in ('tinh', 'address', 'area') if (t := tinh_cua(d[c])) != CHUA_RO), CHUA_RO)


def kho(db):
    r = db.execute('SELECT value FROM settings WHERE key=?', (KHOA_KHO,)).fetchone()
    return {**KHO_MD, **json.loads(r[0]), 'khai': True} if r else dict(KHO_MD)


def _gio(s, moc):
    """Số giờ từ mốc, None nếu chỉ có ngày hoặc trống."""
    try:
        return (dt.datetime.fromisoformat(s) - moc).total_seconds() / 3600 if s and len(s) >= 16 else None
    except (ValueError, TypeError):  # giờ viết sai, hoặc kèm múi giờ
        return None


def _kenh(d, phieu):
    """Kênh của một đơn. Đơn POS Cake không ghi kênh thì ô nguồn của khách thường là tên gian hàng hay tên sản phẩm: đọc ra kênh nếu được, không thì nói là chưa rõ."""
    nguon = (d['source'] or '').strip()
    if d['page_id']:
        return 'Tin nhắn Page'
    k = don_pos.kenh(d['utm_nguon']) if d['utm_nguon'] else ''
    if k in don_pos_ten:
        return k
    ch = d['cua_hang'] or ''
    k = 'Google' if _GH_GG.search(ch) else 'Facebook' if _GH_FB.search(ch) else phieu.get(ch)
    if k or not d['co_pos']:
        return k or nguon or CHUA_RO_KENH
    if phieu:  # dự án có ghi kênh theo tên chuẩn thì gộp vào đó
        k = 'Google' if _GH_GG.search(nguon) else don_pos.kenh(nguon)
    return k if k in don_pos_ten else nguon if nguon in du_an.D['nguon'] else CHUA_RO_KENH


CHUA_RO_KENH = 'Chưa rõ kênh'
don_pos_ten = {t for t, _ in don_pos.KENH}


def _phieu(db):
    """Đơn không ghi kênh thì theo kênh chính của gian hàng nó thuộc về."""
    dem = {}
    for r in db.execute("""SELECT o.cua_hang ch,p.utm_nguon u,COUNT(*) n FROM don_pos p JOIN orders o ON o.id=p.order_id
            WHERE o.cua_hang<>'' AND p.utm_nguon<>'' AND p.page_id='' GROUP BY 1,2"""):
        k = don_pos.kenh(r['u'])
        if k in don_pos_ten:
            dem.setdefault(r['ch'], Counter())[k] += r['n']
    return {ch: c.most_common(1)[0][0] for ch, c in dem.items()}


def _danh_sach(gt, toi_da, khac):
    """Đổi tên thành số thứ tự, nhiều đơn đứng trước; quá nhiều tên thì phần đuôi gộp vào một nhóm."""
    dem = Counter(gt)
    ten = [t for t, _ in sorted(dem.items(), key=lambda x: (-x[1], x[0])) if t]
    if len(ten) > toi_da:
        ten = ten[:toi_da - 1]
    if any(t not in ten for t in dem):
        ten = [t for t in ten if t != khac] + [khac]
    vt = {t: i for i, t in enumerate(ten)}
    return ten, [vt.get(t, len(ten) - 1) for t in gt]


def _tinh_so(db, tu, den, ca_mau):
    moc, cuoi = dt.datetime.fromisoformat(tu), cong_ngay(den, 1)
    dang, that = den >= hom_nay(), '1' if ca_mau else bo_mau(db)
    dk = f"""o.loai='Bán' AND NOT {CHUA_LEN} AND ((o.status IN('Giao thành công','Hoàn hàng') AND {LUC_XONG}>=? AND {LUC_XONG}<?) OR (? AND o.status='Đang giao')) AND {that}"""
    a = (tu, cuoi, dang)
    ds = db.execute(f"""SELECT o.id,o.status,o.total,o.created,{LUC_XONG} xong,o.van_chuyen,o.cua_hang,NOT ({TRONG_BC}) cu,o.address,c.area,c.source,c.mau,p.order_id co_pos,
            COALESCE(p.utm_nguon,'') utm_nguon,COALESCE(p.page_id,'') page_id,COALESCE(p.tinh,'') tinh,p.gui_luc,p.ve_luc,COALESCE(p.phi_vc,0) phi
        FROM orders o JOIN customers c ON c.id=o.customer_id LEFT JOIN don_pos p ON p.order_id=o.id WHERE {dk}""", a).fetchall()
    co_von = db.execute('SELECT 1 FROM san_pham WHERE gia_von>0 LIMIT 1').fetchone()  # chưa mã nào ghi giá vốn thì khỏi cộng từng món
    von = {} if not co_von else {r[0]: (r[1], r[2]) for r in db.execute(f"""SELECT d.order_id,SUM(d.so_luong*COALESCE(s.gia_von,0)),SUM(COALESCE(s.gia_von,0)=0)
        FROM orders o JOIN don_dong d ON d.order_id=o.id LEFT JOIN san_pham s ON s.ma=d.ma WHERE {dk} GROUP BY 1""", a)}
    phieu, dong = _phieu(db), []
    dem = dict(cu=0, tien_cu=0, mau=0, khong_gui=0, ngay_khong=0, thieu_von=0, khong_tinh=0)
    for d in ds:
        st = {'Giao thành công': 0, 'Hoàn hàng': 1}.get(d['status'], 2)
        gui = _gio(d['gui_luc'], moc)
        t = tinh_don(d)
        g, quay = 0, -1
        if st == 2:
            e = int(gui if gui is not None else _gio(d['created'], moc) or 0)
            dai = 0
        else:
            x = _gio(d['xong'], moc)
            if x is None:  # chỉ ghi ngày: rải vào giờ giao hàng trong ngày cho dễ nhìn, không dùng để tính giờ
                e = (dt.date.fromisoformat(d['xong'][:10]) - moc.date()).days * 24 + 8 + d['id'] * 7 % 12
                dem['ngay_khong'] += 1
            else:
                e = int(x)
                if gui is not None and x > gui:
                    g, dai = 1, max(1, round(x - gui))
                ve = _gio(d['ve_luc'], moc)
                if st and ve is not None and ve < x:
                    quay = round(x - ve)
            if not g:
                dai = CHO_GUI
            quay = quay if quay < dai else -1
        v, thieu = von.get(d['id'], (0, 1))
        if st < 2:
            dem['khong_gui'] += not g
            dem['khong_tinh'] += t == CHUA_RO
        if st == 0:
            dem['cu'] += d['cu']
            dem['tien_cu'] += d['total'] * d['cu']
            dem['thieu_von'] += bool(thieu)
        dem['mau'] += bool(d['mau'])
        dong.append((st == 2, e, t, st, dai, quay, d['total'], d['phi'] or -1, v or -1, g, _kenh(d, phieu), (d['van_chuyen'] or '').strip() or 'Chưa ghi hãng'))
    dong.sort()
    cot = {k: [r[i] for r in dong] for i, k in enumerate(COT, 1)}
    tk, cot['k'] = _danh_sach(cot['k'], TOI_DA_KENH, 'Kênh khác')
    th, cot['h'] = _danh_sach(cot['h'], 6, 'Hãng khác')
    bc = du_an.luat().so_ngay(db, tu, den, ca_mau=ca_mau)
    doi = db.execute(f"SELECT COUNT(*),COALESCE(SUM(o.total),0),COALESCE(SUM(CASE WHEN {TRONG_BC} THEN o.total END),0) FROM orders o WHERE o.loai<>'Bán' AND o.status='Giao thành công' AND {that} AND {LUC_XONG}>=? AND {LUC_XONG}<?", a[:2]).fetchone()
    return {'ma': du_an.MA, 'ten': du_an.TEN, 'tu': tu, 'den': den, 'luc': bay_gio(), 'kho': kho(db), 'kenh': tk, 'hang': th, 'cot': cot, 'dem': dem,
            'bc': {'doanh_so': sum(n.get('doanh_so') or 0 for n in bc['ngay'].values()), 'tien_giao': sum(n.get('tien_giao') or 0 for n in bc['ngay'].values()),
                   'ghi_chu': bc.get('ghi_chu', {}).get('doanh_so', ''), 'doi': doi[0], 'tien_doi': doi[1], 'tien_doi_bc': doi[2]}}


# Nhiều người mở cùng khoảng ngày thì chỉ tính một lần. Dấu là lần ghi cuối của tệp dữ liệu nên có đơn mới là tính lại ngay;
# hạn 60 giây phòng khi lượt đọc bắt đầu ngay trước một lần ghi
_kho, _khoa, HAN = {}, threading.Lock(), 60


def _dau():
    kq = [hom_nay()]
    for f in (DB_PATH, DB_PATH + '-wal'):
        try:
            s = os.stat(f)
            kq.append((s.st_mtime_ns, s.st_size))
        except OSError:
            kq.append(None)
    return kq


def du_lieu(db, tu, den, ca_mau=True):
    """ca_mau=False: bỏ đơn của khách mẫu, cho màn tổng của Trung tâm."""
    dau, nay = _dau(), time.monotonic()
    with _khoa:
        cu = _kho.get((tu, den, ca_mau))
    if cu and cu[0] == dau and nay - cu[1] < HAN:
        return cu[2]
    kq = _tinh_so(db, tu, den, ca_mau)
    with _khoa:
        _kho.pop((tu, den, ca_mau), None)
        _kho[tu, den, ca_mau] = dau, nay, kq
        while len(_kho) > 4:
            _kho.pop(next(iter(_kho)))
    return kq


def giau_von(kq):
    """Bản cho người không được xem giá vốn. Không sửa kq vì đang nằm trong bộ nhớ đệm."""
    return {**kq, 'cot': {**kq['cot'], 'von': None}}
