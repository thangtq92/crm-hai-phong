"""Phòng Media, Kho mẫu: video mẫu và kịch bản mẫu để học cấu trúc (nhịp cắt, chặng, độ dài), không để chép hình, lời, nhạc.
Trình duyệt tự soi video tại chỗ rồi gửi số đo và vài khung hình nhỏ; video không bao giờ được gửi lên. Link chỉ giữ chữ, máy chủ không mở."""
import json
import re
from urllib.parse import parse_qs, urlsplit

from . import media as M
from . import media_lenh, media_nghe, media_soi, media_tep
from .core import Loi, bay_gio, chen, chuoi, cong_ngay, dk_tim, doc_int, doc_ngay, hom_nay, one, rows, sua

LOAI = {'tep': 'Tệp video', 'link': 'Link', 'kich_ban': 'Kịch bản'}
NEN = {'tiktok': 'TikTok', 'youtube': 'YouTube', 'facebook': 'Facebook', 'instagram': 'Instagram', 'shopee': 'Shopee', 'drive': 'Google Drive', 'khac': 'Nơi khác'}
# nền tảng: (tên miền, các mẫu đọc mã video trong đường dẫn). Link rút gọn thì mã là chính đoạn rút gọn
_DOC = {
    'tiktok': (('tiktok.com',), (r'^/@[^/]+/(?:video|photo)/(\d{6,25})', r'^/(?:t/)?([A-Za-z0-9]{6,20})/?$', r'^/v/(\d{6,25})')),
    'youtube': (('youtube.com', 'youtu.be'), (r'^/(?:shorts|embed|live)/([\w-]{11})', r'^/([\w-]{11})$')),
    'facebook': (('facebook.com', 'fb.watch', 'fb.com'), (r'/(?:videos|reel|reels)/(?:[^/]+/)?(\d{6,25})', r'^/share/(?:v|r)/([\w-]{6,40})', r'^/([\w-]{6,30})/?$')),
    'instagram': (('instagram.com',), (r'/(?:reel|reels|p|tv)/([\w-]{6,40})',)),
    'shopee': (('shopee.vn', 'shp.ee', 'shope.ee'), (r'/video/([\w-]{6,60})', r'^/([\w-]{6,60})/?$')),
    'drive': (('drive.google.com',), (r'/file/d/([\w-]{20,80})',)),
}
O_SO = (('xem', 'Lượt xem'), ('tim', 'Lượt tim'), ('binh_luan', 'Bình luận'))


def nhan_link(v):
    """(link đã kiểm, nền tảng, mã video hoặc ''). Hai link cùng một video (khác đuôi theo dõi) ra cùng một mã."""
    v = M.doc_link(v, 'Link video', bat_buoc=True)
    u = urlsplit(v)
    h, d = u.hostname.lower(), re.sub(r'/{2,}', '/', u.path)
    for nen, (mien, mau) in _DOC.items():
        if not any(h == m or h.endswith('.' + m) for m in mien):
            continue
        q = parse_qs(u.query).get('v' if nen in ('youtube', 'facebook') else 'id' if nen == 'drive' else '_', [''])[0]
        if d.rstrip('/') in ('/watch', '/watch/live', '/open', '/uc') or not d.strip('/'):
            return v, nen, q[:80] if re.fullmatch(r'[\w-]{6,80}', q) else ''
        return v, nen, next((m[1] for k in mau if (m := re.search(k, d))), '')
    return v, 'khac', (h.removeprefix('www.') + d.rstrip('/') + ('?' + u.query if u.query else ''))[:200]


def trung(db, nen, ma, bo_id=None):
    """Mẫu đang có cùng video này, hoặc None."""
    return one(db.execute("SELECT id,ten FROM md_mau WHERE nen=? AND ma_video=? AND ma_video<>'' AND bo=0 AND id<>?", (nen, ma, bo_id or 0)))


# ---------- Số đo trình duyệt gửi lên ----------
def _so_thuc(v, thap, cao, ten):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not thap <= v <= cao:
        raise Loi(f'{ten} chưa đúng. Soi lại video giúp')
    return round(float(v), 2)


def doc_do(d):
    """Kiểm số đo rồi tính lại phần suy ra được. Trả (cột giay, kho, so_canh, do)."""
    if not isinstance(d, dict):
        raise Loi('Số đo video chưa đúng. Soi lại video giúp')
    giay = _so_thuc(d.get('giay'), .3, 36000, 'Thời lượng')
    rong, cao = (doc_int(d.get(k), 'Khổ video', 16, 16384) for k in ('rong', 'cao'))
    cat, am, lang = d.get('cat') or [], d.get('am') or [], d.get('lang') or []
    if not all(isinstance(x, list) for x in (cat, am, lang)) or len(cat) > 2000 or len(am) > 1200 or len(lang) > 400:
        raise Loi('Số đo video chưa đúng. Soi lại video giúp')
    cat = [_so_thuc(t, 0, giay + 1, 'Mốc cắt') for t in cat]
    if any(b <= a for a, b in zip(cat, cat[1:])):
        raise Loi('Mốc cắt chưa đúng thứ tự. Soi lại video giúp')
    moc = [0, *cat, giay]
    canh = [round(b - a, 2) for a, b in zip(moc, moc[1:])]
    lang = [[_so_thuc(k[0], 0, giay + 1, 'Khoảng lặng'), _so_thuc(k[1], 0, giay + 1, 'Khoảng lặng')] for k in lang if isinstance(k, list) and len(k) == 2]
    return giay, kho_gan(rong, cao), len(canh), dict(rong=rong, cao=cao, cat=cat, dau=canh[0], tb=round(giay / len(canh), 2), dai_nhat=max(canh), am=[int(_so_thuc(a, 0, 100, 'Mức âm thanh')) for a in am],
                                                     lang=lang, thua=bool(d.get('thua')), buoc=_so_thuc(d.get('buoc') or 0, 0, 60, 'Nhịp lấy khung'), tieng=bool(am))


def kho_gan(r, c):
    """Khổ chuẩn gần nhất với cỡ thật."""
    return min((('9:16', 9 / 16), ('4:5', 4 / 5), ('1:1', 1), ('16:9', 16 / 9)), key=lambda k: abs(k[1] - r / c))[0]


# ---------- Ghi ----------
def luu(x, b):
    """{id? v? ten, loai, cua, doi_thu, nganh, dang, link, hoc, khong_chep, xem, tim, binh_luan, ngay_xem, loi, do, khung:[{giay, anh}]}. Trả mã mẫu."""
    db, uid, cu = x.db, x.user['id'], lay_sua(x, b['id']) if b.get('id') else None
    if cu:
        M.khop_ban(cu, b, 'Mẫu')
    g, rieng = cu or {}, M.rieng()
    d = dict(ten=chuoi(b.get('ten'), 200), loai=g.get('loai') or M.khoa_trong(b.get('loai'), LOAI, 'Loại mẫu', rong=False), cua=M.khoa_trong(b.get('cua') or 'tham_khao', M.CUA, 'Mẫu của ai'), doi_thu=chuoi(b.get('doi_thu'), 120),
             nganh=M.khoa_trong(b.get('nganh'), media_nghe.NGANH, 'Ngành'), dang=M.khoa_trong(b.get('dang'), {**media_nghe.DANG, **(rieng.get('dang') or {})}, 'Dạng video'), ngay_xem=doc_ngay(b.get('ngay_xem'), 'Ngày xem số', False),
             hoc=json.dumps(M.dong_chu(b.get('hoc'), 'Điểm học được'), ensure_ascii=False), khong_chep=json.dumps(M.dong_chu(b.get('khong_chep'), 'Điều không được chép'), ensure_ascii=False),
             **{k: M.so_dem(b.get(k), t) for k, t in O_SO})
    d['link'], d['nen'], d['ma_video'] = nhan_link(b['link']) if b.get('link') else ('', '', '')
    if d['loai'] == 'link' and not d['link']:
        raise Loi('Dán link video')
    if d['ngay_xem'] > hom_nay():
        raise Loi('Ngày xem số không được ở tương lai')
    co = trung(db, d['nen'], d['ma_video'], g.get('id'))
    if co:
        raise Loi(f"Video này đã có trong kho với tên \"{co['ten']}\"", 409)
    if 'loi' in b:
        loi = media_tep.tach(b['loi']) if isinstance(b['loi'], str) else []
        d['loi'] = media_tep.doc_xlsx.sach(b['loi'] if isinstance(b['loi'], str) else '', media_tep.CHU_TOI_DA)
        d['chang'] = json.dumps(media_soi.chang(loi) if loi else [], ensure_ascii=False)
    if d['loai'] == 'tep' and not cu and not b.get('do'):
        raise Loi('Chọn video để soi trước')
    if d['loai'] == 'kich_ban' and not (d.get('loi') or g.get('loi')):
        raise Loi('Dán lời kịch bản, hoặc chọn tệp .txt, .srt, .docx')
    if b.get('do'):
        d['giay'], d['kho'], d['so_canh'], do = doc_do(b['do'])
        d['do'] = json.dumps(do)
    if b.get('khung'):
        khung = media_tep.bo_khung(b['khung'], uid)
        d['khung'], d['bia'] = json.dumps(khung), khung[0]['ma'] if khung else ''
    if not d['ten']:
        d['ten'] = ' '.join(t for t in (d['doi_thu'] or M.CUA[d['cua']], f"trên {NEN[d['nen']]}" if d['nen'] else LOAI[d['loai']].lower(), hom_nay()[8:] + '/' + hom_nay()[5:7]) if t)
    if cu:
        sua(db, 'md_mau', cu['id'], d | dict(updated=bay_gio(), v=cu['v'] + 1))
        return cu['id']
    return chen(db, 'md_mau', d | dict(boi=uid, created=bay_gio(), updated=bay_gio()))


def lay(x, id_):
    r = one(x.db.execute('SELECT * FROM md_mau WHERE id=? AND bo=0', (doc_int(id_, 'Mã mẫu'),)))
    if not r:
        raise Loi('Mẫu này không còn trong kho', 404)
    return r


def lay_sua(x, id_):
    m = lay(x, id_)
    if not (x.co(M.DUYET) or x.co(M.GHI) and m['boi'] == x.user['id']):
        raise Loi('Bạn chỉ sửa được mẫu mình thêm', 403)
    return m


def bo(x, id_):
    """Bỏ khỏi kho. Video đang tham chiếu mẫu này vẫn giữ, chỉ mất tham chiếu."""
    m = lay_sua(x, id_)
    x.db.execute('DELETE FROM md_bai_mau WHERE mau_id=?', (m['id'],))
    sua(x.db, 'md_mau', m['id'], dict(bo=1, updated=bay_gio()))
    return m


# ---------- Đọc ----------
def danh_sach(x):
    """Lọc: q, cua, nganh, loai. Kèm số mẫu theo của ai, để vẽ hàng ô lọc."""
    dk, a = ['m.bo=0'], []
    if x.q.get('q'):
        s, t = dk_tim(x.q['q'], ['m.ten', 'm.doi_thu'], [])
        if s != '1=1':
            dk.append(s)
            a += t
    for k, ds in (('nganh', dict(media_nghe.NGANH)), ('loai', LOAI)):
        if x.q.get(k) in ds:
            dk.append(f'm.{k}=?')
            a.append(x.q[k])
    dem = {r[0]: r[1] for r in x.db.execute(f"SELECT m.cua,COUNT(*) FROM md_mau m WHERE {' AND '.join(dk)} GROUP BY 1", a)}
    if x.q.get('cua') in M.CUA:
        dk.append('m.cua=?')
        a.append(x.q['cua'])
    dk = ' AND '.join(dk)
    moi, trang, tu = M.trang(x, 12)
    tong = x.db.execute(f'SELECT COUNT(*) FROM md_mau m WHERE {dk}', a).fetchone()[0]
    ds = rows(x.db.execute(f"""SELECT m.id,m.ten,m.loai,m.cua,m.doi_thu,m.nganh,m.dang,m.link,m.nen,m.xem,m.tim,m.binh_luan,m.giay,m.kho,m.so_canh,m.bia,m.hoc,m.boi,m.updated,m.mau,
        (SELECT COUNT(*) FROM md_bai_mau t JOIN md_bai b ON b.id=t.bai_id AND b.bo=0 WHERE t.mau_id=m.id) dung FROM md_mau m WHERE {dk} ORDER BY m.updated DESC,m.id DESC LIMIT ? OFFSET ?""", [*a, moi, tu]))
    for m in ds:
        m['hoc'] = json.loads(m['hoc'])[:2]
    return dict(ds=ds, tong=tong, trang=trang, moi=moi, dem=dem, thang=x.db.execute('SELECT COUNT(*) FROM md_mau WHERE bo=0 AND created>=?', (cong_ngay(hom_nay(), -30),)).fetchone()[0])


def mo_ra(m):
    """Các cột JSON của một mẫu thành danh sách."""
    return {**m, **{k: json.loads(m[k]) for k in ('hoc', 'khong_chep', 'do', 'chang', 'khung')}}


def chi_tiet(x, id_):
    m = mo_ra(lay(x, id_))
    m['duoc_sua'] = x.co(M.DUYET) or x.co(M.GHI) and m['boi'] == x.user['id']
    m['nghi'] = media_lenh.nghi_lenh(m['loi']) if m['loi'] else []
    m['dung'] = rows(x.db.execute('SELECT b.id,b.ten FROM md_bai_mau t JOIN md_bai b ON b.id=t.bai_id AND b.bo=0 WHERE t.mau_id=? ORDER BY b.id DESC LIMIT 20', (m['id'],))) if not M.du_an.DV or x.co('xem_het', M.DUYET) else []
    return m


def cho_lenh(ds):
    """Mẫu theo dạng media_lenh.soan cần."""
    return [dict(ten=m['ten'], cua=M.CUA[m['cua']], giay=m['giay'], so_canh=m['so_canh'], nhip=m['do'].get('tb'), canh=m['do'].get('cat') or [], chang=m['chang'], hoc=m['hoc'], khong_chep=m['khong_chep'], loi=m['loi']) for m in map(mo_ra, ds)]


def cua_bai(db, bai_id):
    return rows(db.execute('SELECT m.* FROM md_bai_mau t JOIN md_mau m ON m.id=t.mau_id AND m.bo=0 WHERE t.bai_id=? ORDER BY m.id', (bai_id,)))


def ghi_phan_tich(db, mau_id, kq):
    """Kết quả phân tích (AI hoặc dán từ Claude về) điền vào chỗ còn trống của mẫu, không đè thứ người dùng đã viết."""
    m = one(db.execute('SELECT * FROM md_mau WHERE id=? AND bo=0', (mau_id,)))
    if not m:
        return
    d = {k: json.dumps(kq[k][:8], ensure_ascii=False) for k in ('hoc', 'khong_chep') if kq.get(k) and m[k] == '[]'}
    if not m['dang'] and kq.get('dang') in media_nghe.DANG:
        d['dang'] = kq['dang']
    if d:
        sua(db, 'md_mau', mau_id, d | dict(updated=bay_gio(), v=m['v'] + 1))
