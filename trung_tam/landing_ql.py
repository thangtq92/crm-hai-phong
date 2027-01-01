"""Màn Landing quảng cáo: năm trang bán phần mềm CRM, hồ sơ từng trang, danh sách chuẩn bị, số chạy. Chủ dự án yêu cầu 02/01/2027. Đường gọi: api_landing.py.

Nội dung cố định (khách, nỗi đau, thông điệp, kế hoạch, mẫu bài, video) nằm ở landing/ho-so.json, sửa bằng mã để trang và màn luôn nói cùng một câu.
Phần người dùng nhập nằm ở CSDL: trạng thái, link chạy thật, nơi nhận khách, việc đã chuẩn bị, tiền và lượt xem từng ngày.
Số khách lấy thẳng từ Khách từ landing (kw_khach) theo nơi nhận và utm_campaign, không nhập tay. Chưa có số thì trả None, màn ghi là chưa có."""
import json
import os
import re
from datetime import date

from . import nen
from .nen import Loi, bay_gio, chuoi, ghi, hom_nay, nhat_ky, one, rows, so_nguyen

VIEC = 'Landing quảng cáo'
TEP = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'landing', 'ho-so.json')
TT = {'soan': 'Đang soạn', 'duyet': 'Chờ duyệt', 'san': 'Sẵn sàng chạy', 'chay': 'Đang chạy', 'dung': 'Tạm dừng'}
NHOM = {'text': 'Text', 'anh': 'Ảnh', 'video': 'Video', 'landing': 'Landing', 'tk': 'Tài khoản quảng cáo'}
# (khóa, nhóm, việc, tự tính). Việc tự tính do máy xét theo dữ liệu thật, không cho tích tay
CBI = (('bai', 'text', 'Ba mẫu bài quảng cáo, mỗi bài một góc nói', True),
       ('tieu-de', 'text', 'Hai tiêu đề A và B để thử', True),
       ('doc-duyet', 'text', 'Chủ dự án đọc và duyệt chữ', False),
       ('anh-bia', 'anh', 'Ảnh màn hình CRM trên trang, dữ liệu mẫu', True),
       ('anh-ads', 'anh', 'Ảnh quảng cáo vuông và dọc cho ba mẫu bài', False),
       ('video', 'video', 'Video dọc có link trên Drive', True),
       ('video-duyet', 'video', 'Xem và duyệt video', False),
       ('trang', 'landing', 'Trang đã dựng, mở xem được trong CRM', True),
       ('link', 'landing', 'Địa chỉ công khai để chạy quảng cáo', True),
       ('form', 'landing', 'Nơi nhận khách đã nối', True),
       ('thu', 'landing', 'Tự gửi thử, thấy khách về CRM', False))
# Dùng chung cho cả năm trang
CBI_CHUNG = (('tk-ads', 'tk', 'Tài khoản quảng cáo riêng cho phần mềm CRM, đã thêm thẻ', False),
             ('page', 'tk', 'Trang Facebook đứng tên quảng cáo', False),
             ('pixel', 'tk', 'Mã đo Facebook nhận được sự kiện để lại thông tin', False),
             ('nguoi-goi', 'tk', 'Người gọi lại khách trong ngày', False),
             ('tra-gia', 'tk', 'Câu trả lời khi khách hỏi giá', False))
TIEN, LUOT = 10**11, 10**10
SCHEMA = """
CREATE TABLE IF NOT EXISTS ld_trang(ma TEXT PRIMARY KEY, tt TEXT NOT NULL DEFAULT 'duyet', link TEXT NOT NULL DEFAULT '', form_id INTEGER, ghi_chu TEXT NOT NULL DEFAULT '', sua INTEGER NOT NULL DEFAULT 0, luc TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ld_cbi(ma TEXT NOT NULL, khoa TEXT NOT NULL, boi INTEGER NOT NULL, luc TEXT NOT NULL, PRIMARY KEY(ma, khoa));
CREATE TABLE IF NOT EXISTS ld_chi(ma TEXT NOT NULL, ngay TEXT NOT NULL, chi INTEGER NOT NULL, xem INTEGER NOT NULL, bam INTEGER NOT NULL, boi INTEGER NOT NULL, PRIMARY KEY(ma, ngay));
"""
_nho = {}


def khoi_tao():
    nen.db().executescript(SCHEMA)


def ho_so():
    """Nội dung landing/ho-so.json, đọc lại khi tệp đổi."""
    dau = os.stat(TEP).st_mtime_ns
    if _nho.get('dau') != dau:
        with open(TEP, encoding='utf-8') as f:
            _nho.update(d=json.load(f), dau=dau)
    return _nho['d']


def _trang(ma):
    for t in ho_so()['trang']:
        if t['ma'] == ma:
            return t
    raise Loi('Không có trang này')


def _khach():
    """{(nơi nhận, camp): số khách}. Bỏ ngăn nghi gửi rác."""
    camp = [t['chay']['camp'] for t in ho_so()['trang']]
    r = rows(nen.db().execute(
        "SELECT form_id,utm_campaign camp,COUNT(*) tong,SUM(tt<>'moi') da_goi,SUM(tt IN ('hen','chot')) hen,SUM(tt='chot') chot,"
        "SUM(utm_content LIKE '%ban-a') a,SUM(utm_content LIKE '%ban-b') b FROM kw_khach "
        f"WHERE tt<>'rac' AND utm_campaign IN ({','.join('?' * len(camp))}) GROUP BY form_id,utm_campaign", camp))
    return {(k.pop('form_id'), k.pop('camp')): k for k in r}


def _khach_ngay(chi):
    """Số khách của từng trang chỉ trong những ngày đã ghi tiền, để giá mỗi khách không lệch kỳ."""
    return {r[0]: r[1] for r in nen.db().execute(
        "SELECT c.ma,COUNT(k.id) FROM ld_chi c JOIN ld_trang t ON t.ma=c.ma JOIN kw_khach k ON k.form_id=t.form_id "
        "AND k.utm_campaign='crm-'||c.ma AND k.tt<>'rac' AND substr(k.luc,1,10)=c.ngay WHERE c.chi>0 GROUP BY c.ma")} if chi else {}


def _so(kh, chi, trong_ky):
    """Các con số của một trang. Thiếu gốc để chia thì None."""
    c, xem, bam = (chi or {}).get('chi', 0), (chi or {}).get('xem', 0), (chi or {}).get('bam', 0)
    kh = kh or {'tong': 0, 'da_goi': 0, 'hen': 0, 'chot': 0, 'a': 0, 'b': 0}
    return {**kh, 'chi': c, 'xem': xem, 'bam': bam, 'ngay': (chi or {}).get('ngay', 0), 'trong_ky': trong_ky,
            'ti_bam': round(bam * 100 / xem, 2) if xem else None, 'ti_de_lai': round(trong_ky * 100 / bam, 1) if bam else None, 'gia': round(c / trong_ky) if c and trong_ky else None}


def _may_xet(t, r, form):
    """Việc nào đã có thật. Khóa phải khớp các dòng tự tính ở CBI."""
    goc = os.path.dirname(TEP)
    return {'bai': len(t['bai']) >= 3, 'tieu-de': bool(t['tieu_de']['a'] and t['tieu_de']['b']), 'anh-bia': os.path.isfile(os.path.join(goc, 'anh', f"xem-{t['ma']}.webp")),
            'video': any(v.get('link') for v in t['video']), 'trang': os.path.isfile(os.path.join(goc, t['ma'] + '.html')), 'link': bool(r['link']), 'form': r['form_id'] in form}


def _viec(ds, xong, may=None):
    return [{'khoa': k, 'nhom': n, 'ten': v, 'may': tu, 'xong': bool(may[k]) if tu else k in xong} for k, n, v, tu in ds]


def _chan(ds, thieu, tong):
    """Việc chặn trước khi chạy. Dòng có khóa link tự đổi theo số trang còn thiếu địa chỉ, đủ thì ẩn."""
    ra = []
    for c in ds:
        if c.get('khoa') != 'link' or thieu == tong:
            ra.append(c)
        elif thieu:
            ra.append({**c, 'ten': f'Còn {thieu} trang chưa có địa chỉ công khai'})
    return ra


def xem():
    """Cả màn: {chung, tt, nhom, chuan_bi_chung, form, trang, hom_nay}."""
    d, h = nen.db(), ho_so()
    luu = {r['ma']: r for r in rows(d.execute('SELECT * FROM ld_trang'))}
    chi = {r['ma']: r for r in rows(d.execute('SELECT ma,SUM(chi) chi,SUM(xem) xem,SUM(bam) bam,COUNT(*) ngay FROM ld_chi GROUP BY ma'))}
    xong = {}
    for r in d.execute('SELECT ma,khoa FROM ld_cbi'):
        xong.setdefault(r[0], set()).add(r[1])
    form = rows(d.execute('SELECT id,ten,bat FROM kw_form ORDER BY id'))
    co, kh, ky, ds = {f['id'] for f in form if f['bat']}, _khach(), _khach_ngay(chi), []
    for t in h['trang']:
        r = luu.get(t['ma']) or {'tt': 'duyet', 'link': '', 'form_id': None, 'ghi_chu': '', 'sua': 0}
        ds.append({**t, **{k: r[k] for k in ('tt', 'link', 'form_id', 'ghi_chu', 'sua')}, 'xem_thu': f"/tt/landing/{t['ma']}.html",
                   'so': _so(kh.get((r['form_id'], t['chay']['camp'])), chi.get(t['ma']), ky.get(t['ma'], 0)), 'chuan_bi': _viec(CBI, xong.get(t['ma'], ()), _may_xet(t, r, co))})
    return {'chung': {**h['chung'], 'chan': _chan(h['chung']['chan'], sum(not t['link'] for t in ds), len(ds))}, 'tt': TT, 'nhom': NHOM, 'chuan_bi_chung': _viec(CBI_CHUNG, xong.get('', ())), 'form': form, 'trang': ds, 'hom_nay': hom_nay()}


def _link(v):
    v = chuoi(v, 300)
    if v and not re.fullmatch(r'https://[A-Za-z0-9](?:[A-Za-z0-9.-]{0,250})\.[A-Za-z]{2,30}(?:/[A-Za-z0-9._~/%-]*)?', v):
        raise Loi('Link phải là địa chỉ https đầy đủ, không kèm phần sau dấu hỏi')
    return v


def luu(uid, b):
    """Trạng thái, link chạy thật, nơi nhận, ghi chú. Chuyển sang Đang chạy thì phải có link và nơi nhận, không thì mất khách."""
    t, tt, link = _trang(chuoi(b.get('ma'), 40)), chuoi(b.get('tt'), 10), _link(b.get('link'))
    if tt not in TT:
        raise Loi('Trạng thái chưa đúng')
    fid = so_nguyen(b['form_id'], 'Nơi nhận khách') if b.get('form_id') else None
    with ghi() as d:
        f = one(d.execute('SELECT bat FROM kw_form WHERE id=?', (fid,))) if fid else None
        if fid and not f:
            raise Loi('Nơi nhận khách này không còn')
        if tt == 'chay' and not (link and f and f['bat']):
            raise Loi('Chưa chạy được: cần link công khai và nơi nhận khách đang bật')
        cu = one(d.execute('SELECT sua,tt FROM ld_trang WHERE ma=?', (t['ma'],))) or {'sua': 0, 'tt': 'duyet'}
        if b.get('sua') != cu['sua']:
            raise Loi('Trang này vừa được người khác sửa. Tải lại rồi sửa tiếp', 409)
        d.execute('INSERT INTO ld_trang(ma,tt,link,form_id,ghi_chu,sua,luc) VALUES(?,?,?,?,?,1,?) ON CONFLICT(ma) DO UPDATE SET tt=excluded.tt,link=excluded.link,form_id=excluded.form_id,ghi_chu=excluded.ghi_chu,sua=sua+1,luc=excluded.luc',
                  (t['ma'], tt, link, fid, chuoi(b.get('ghi_chu'), 1000), bay_gio()))
        nhat_ky(uid, VIEC, f"{t['ten']}: {TT[cu['tt']]} sang {TT[tt]}" if cu['tt'] != tt else f"{t['ten']}: sửa thông tin chạy")
    return {'ok': True}


def chuan_bi(uid, b):
    """Tích, bỏ tích một việc chuẩn bị. ma rỗng là việc dùng chung cho cả năm trang."""
    ma, khoa = chuoi(b.get('ma'), 40), chuoi(b.get('khoa'), 20)
    ten = _trang(ma)['ten'] if ma else 'Dùng chung'
    v = next((c for c in (CBI if ma else CBI_CHUNG) if c[0] == khoa), None)
    if not v or v[3] or not isinstance(b.get('xong'), bool):
        raise Loi('Việc này máy tự xét, không tích tay' if v and v[3] else 'Việc chuẩn bị chưa đúng')
    with ghi() as d:
        if b['xong']:
            d.execute('INSERT OR IGNORE INTO ld_cbi(ma,khoa,boi,luc) VALUES(?,?,?,?)', (ma, khoa, uid, bay_gio()))
        else:
            d.execute('DELETE FROM ld_cbi WHERE ma=? AND khoa=?', (ma, khoa))
        nhat_ky(uid, VIEC, f"{ten}: {v[2]}, {'xong' if b['xong'] else 'bỏ tích'}")
    return {'ok': True}


def _dem(v, ten, tran):
    if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= tran:
        raise Loi(ten + ' phải là số từ 0 trở lên')
    return v


def chi(uid, b):
    """Ghi số chạy của một ngày. Ghi lại cùng ngày thì thay; cả ba số bằng 0 thì bỏ ngày đó."""
    t, ngay = _trang(chuoi(b.get('ma'), 40)), chuoi(b.get('ngay'), 10)
    try:
        dung = date.fromisoformat(ngay).isoformat() == ngay
    except ValueError:
        dung = False
    if not dung or not '2027-01-01' <= ngay <= hom_nay():
        raise Loi('Ngày chưa đúng hoặc chưa tới')
    c, x, m = _dem(b.get('chi'), 'Tiền chi', TIEN), _dem(b.get('xem'), 'Lượt hiện', LUOT), _dem(b.get('bam'), 'Lượt bấm', LUOT)
    if m > x:
        raise Loi('Lượt bấm không thể nhiều hơn lượt hiện')
    with ghi() as d:
        if c or x or m:
            d.execute('INSERT OR REPLACE INTO ld_chi(ma,ngay,chi,xem,bam,boi) VALUES(?,?,?,?,?,?)', (t['ma'], ngay, c, x, m, uid))
        else:
            d.execute('DELETE FROM ld_chi WHERE ma=? AND ngay=?', (t['ma'], ngay))
        nhat_ky(uid, VIEC, f"{t['ten']}: ghi số chạy ngày {ngay}")
    return {'ok': True}


def cac_ngay(ma):
    """400 ngày gần nhất đã ghi số của một trang, màn dùng để điền sẵn khi sửa."""
    return {'ds': rows(nen.db().execute('SELECT ngay,chi,xem,bam FROM ld_chi WHERE ma=? ORDER BY ngay DESC LIMIT 400', (_trang(chuoi(ma, 40))['ma'],)))}
