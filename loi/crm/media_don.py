"""Phòng Media, từ video tới đơn, doanh thu, mua lại. API ở api_media_don.py. Chỉ dự án bán lẻ.

Nối bằng mã có thật: đơn POS Cake mang mã quảng cáo và mã bài viết (don_pos.quang_cao, bai_viet). Video có mã do người gắn tay (md_ma_qc),
hoặc mã bài đọc từ link bài đã đăng. Không so tên, không chia đều.
Một đơn chỉ tính cho một video: xem mã quảng cáo trước, mã đó chưa gắn video nào thì xem mã bài viết. Một mã chỉ thuộc một video. Không nối được thì nằm ở "chưa rõ video".
Đơn nào được tính lấy ở doanh_so.py, nên các video cộng với phần chưa rõ đúng bằng báo cáo Doanh số cùng kỳ."""
import json
import re
from urllib.parse import parse_qs, urlsplit

from . import core
from . import media as M
from .bc_chung import _ky
from .bc_tuy_chinh import DU_SO, LAI
from .core import Loi, bay_gio, chuoi, doc_int, hom_nay, one, rows
from .doanh_so import DON, MUA, TINH
from .media_kq import DU_KET_LUAN
from .nguon import cau_hinh, pancake as pc, pk_ban

LOAI = {'qc': 'Mã quảng cáo', 'bai': 'Mã bài viết'}
NGAY_LAI = (30, 60, 90)  # mua lại trong bao nhiêu ngày kể từ đơn đầu tiên của video
XEM = ('bc_hieu_qua', 'mkt_tien')  # cùng quyền với báo cáo Nguồn bán, màn Quảng cáo
TOI_DA_MA, CHON = 200, 200

# CHỖ GẮN LÃI THẬT THEO ĐƠN (NV-01). Đặt bằng hàm (db, [mã đơn]) -> {mã đơn: lãi, hoặc None khi đơn còn thiếu khoản}.
# Được gọi với mọi đơn của video, gồm cả đơn hủy, hoàn, vì chi phí hoàn cũng là lỗ. Chưa đặt thì màn ghi "Chưa có lãi". Không viết công thức lãi ở tệp này.
LAI_DON = None

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS md_ma_qc(loai TEXT NOT NULL, ma TEXT NOT NULL, bai_id INTEGER NOT NULL, luc TEXT NOT NULL, PRIMARY KEY(loai, ma)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS mdma_bai ON md_ma_qc(bai_id);
"""


# ---------- Mã ----------
def ma_tu_link(link):
    """(loại, mã) đọc thẳng từ link Facebook, hoặc None. Link reel, video, link rút gọn không mang mã bài nên không đoán."""
    try:
        u = urlsplit(link)
        may, q = u.hostname or '', parse_qs(u.query)
    except ValueError:
        return None
    if may != 'facebook.com' and not may.endswith('.facebook.com'):
        return None
    qc = q.get('selected_ad_ids', [''])[0]
    if re.fullmatch(r'\d{5,30}', qc):
        return 'qc', qc
    m = re.search(r'/(?:posts|permalink)/(?:[^/]+/)?(\d{5,30})/?$', u.path)
    bai = m[1] if m else q.get('story_fbid', [''])[0]
    return ('bai', bai) if re.fullmatch(r'\d{5,30}', bai) else None


def doc_ma(loai, v):
    """Chữ người dùng dán: dãy số, mã dạng <Page>_<bài>, hoặc link."""
    v = chuoi(v, 1000)
    if not v:
        raise Loi('Dán mã quảng cáo hoặc link bài viết')
    if '/' in v:
        kq = ma_tu_link(v)
        if not kq:
            raise Loi('Link này không có mã bài viết hay mã quảng cáo. Mở quảng cáo trong Trình quản lý quảng cáo rồi chép dãy số ở cột Mã quảng cáo')
        return kq
    if m := re.fullmatch(r'\d+_(\d{5,30})', v):
        return 'bai', m[1]
    if not re.fullmatch(r'\d{5,30}', v):
        raise Loi('Mã là dãy số từ 5 đến 30 chữ số')
    return M.khoa_trong(loai, LOAI, 'Loại mã', rong=False), v


def ban_do(db):
    """({(loại, mã): (mã video, gắn tay)}, [mã bài nằm ở link của nhiều video]). Gắn tay được ưu tiên hơn link; mã nằm ở hai video thì không tính cho video nào."""
    kq = {(r[0], r[1]): (r[2], True) for r in db.execute('SELECT m.loai,m.ma,m.bai_id FROM md_ma_qc m JOIN md_bai b ON b.id=m.bai_id AND b.bo=0')}
    link = {}
    for bai, u in db.execute("""SELECT k.bai_id,k.link_dang FROM md_kq k JOIN md_bai b ON b.id=k.bai_id AND b.bo=0 AND b.mau=0 WHERE k.tt=1 AND instr(k.link_dang,'facebook.com/')
            UNION SELECT k.bai_id,d.link FROM md_kq k JOIN md_bai b ON b.id=k.bai_id AND b.bo=0 AND b.mau=0 JOIN mkt_dang d ON d.bai_id=k.lich_id WHERE k.tt=1 AND instr(d.link,'facebook.com/')"""):
        if (m := ma_tu_link(u)) and m not in kq:
            link.setdefault(m, set()).add(bai)
    kq.update({m: (next(iter(ds)), False) for m, ds in link.items() if len(ds) == 1})
    return kq, sorted(m[1] for m, ds in link.items() if len(ds) > 1)


def _ma_theo_video(bd):
    kq = {}
    for (loai, ma), (bai, tay) in sorted(bd.items()):
        kq.setdefault(bai, []).append(dict(loai=loai, ma=ma, tay=tay))
    return kq


def cua_video(x, id_):
    """{ds: mã của một video, sua: người này gắn, gỡ được không}."""
    b = M.lay(x, id_)
    return dict(ds=_ma_theo_video(ban_do(x.db)[0]).get(b['id'], []), sua=bool(M.duoc_sua(x, b) and _gan_duoc(b)))


def _gan_duoc(b):
    return not b['mau'] and b['buoc'] >= M.DANG


def gan(x, b):
    """{id: mã video, loai: qc|bai, ma: dãy số hoặc link}. Mã đang ở video khác thì báo, không tự chuyển."""
    v, db = M.lay_sua(x, b.get('id')), x.db
    if not _gan_duoc(v):
        raise Loi('Đây là video mẫu nên không gắn được với đơn thật' if v['mau'] else 'Duyệt video xong mới gắn được mã quảng cáo', 409)
    khoa = loai, ma = doc_ma(b.get('loai'), b.get('ma'))
    cu = ban_do(db)[0].get(khoa)
    if cu and cu[0] != v['id']:
        ten = db.execute('SELECT ten FROM md_bai WHERE id=?', (cu[0],)).fetchone()[0]
        raise Loi(f'Mã này đang thuộc video "{ten}". ' + ('Gỡ ở video đó trước' if cu[1] else 'Video đó có link bài đã đăng mang mã này, sửa link trước'), 409)
    if not (cu and cu[1]):
        if db.execute('SELECT COUNT(*) FROM md_ma_qc WHERE bai_id=?', (v['id'],)).fetchone()[0] >= TOI_DA_MA:
            raise Loi(f'Mỗi video gắn tối đa {TOI_DA_MA} mã')
        db.execute('INSERT OR REPLACE INTO md_ma_qc(loai,ma,bai_id,luc) VALUES(?,?,?,?)', (loai, ma, v['id'], bay_gio()))
        M.nk(db, v['id'], x.user['id'], f'Gắn {LOAI[loai].lower()}', ma)
    return dict(loai=loai, ma=ma)


def go(x, b):
    """{loai, ma}: gỡ mã gắn tay. Phải sửa được video đang giữ mã đó."""
    r = one(x.db.execute('SELECT * FROM md_ma_qc WHERE loai=? AND ma=?', (chuoi(b.get('loai'), 10), chuoi(b.get('ma'), 30))))
    if not r:
        raise Loi('Mã này chưa gắn tay ở video nào', 404)
    M.lay_sua(x, r['bai_id'])
    x.db.execute('DELETE FROM md_ma_qc WHERE loai=? AND ma=?', (r['loai'], r['ma']))
    M.nk(x.db, r['bai_id'], x.user['id'], f"Gỡ {LOAI[r['loai']].lower()}", r['ma'])


def chon_video(x):
    """Video đã duyệt mà người này sửa được, mới nhất trước, để chọn lúc gắn mã."""
    u, them, a = x.user['id'], '', []
    if not x.co(M.DUYET):
        them, a = ' AND (b.boi=? OR b.giu_id=? OR b.id IN(SELECT bai_id FROM md_buoc WHERE nguoi_id=?))', [u] * 3
    return dict(ds=rows(x.db.execute(f'SELECT b.id,b.ten FROM md_bai b WHERE b.bo=0 AND b.mau=0 AND b.buoc>=?{them} ORDER BY b.id DESC LIMIT ?', (M.DANG, *a, CHON))))


# ---------- Số ----------
def duoc_xem(x):
    if not (x.co('xem_het') and x.co(*XEM)):
        raise Loi('Phần này có doanh thu cả đội. Bạn chưa được xem số cả đội và báo cáo hiệu quả', 403)


def _don(bd, tu, den):
    """(câu WITH, tham số) của bảng d: mỗi đơn trong kỳ đúng một dòng, bai = video được tính hoặc NULL, hai = hai mã của đơn chỉ hai video khác nhau."""
    ma = json.dumps([[loai, ma, bai] for (loai, ma), (bai, _) in bd.items()])
    return f"""WITH v AS MATERIALIZED (SELECT json_extract(value,'$[0]') loai, json_extract(value,'$[1]') ma, json_extract(value,'$[2]') bai FROM json_each(?)),
      t AS MATERIALIZED (SELECT o.id, o.customer_id kh, o.created, o.total, o.status, o.loai='Bán' ban, ({DON}) con, p.order_id pos, p.page, COALESCE(p.quang_cao,'') qc, substr(COALESCE(p.bai_viet,''),instr(COALESCE(p.bai_viet,''),'_')+1) bv
        FROM orders o LEFT JOIN don_pos p ON p.order_id=o.id WHERE {TINH} AND o.created>=? AND o.created<?),
      d AS MATERIALIZED (SELECT t.*, COALESCE(a.bai,b.bai) bai, COALESCE(a.bai<>b.bai,0) hai FROM t LEFT JOIN v a ON a.loai='qc' AND a.ma=t.qc LEFT JOIN v b ON b.loai='bai' AND b.ma=t.bv)""", [ma, tu, core.cong_ngay(den, 1)]


SO = "COALESCE(SUM(con AND ban),0) don, COALESCE(SUM(CASE WHEN con THEN total ELSE 0 END),0) tien, COALESCE(SUM(ban AND status='Hoàn hàng'),0) hoan"


def _mua_lai(db, w, a, ngay):
    """{video: (khách, đã đủ ngày theo dõi, trong đó mua lại)}; khóa 0 là mọi video, mỗi khách một lần.
    Tính từ đơn đầu của khách từ video đó trong kỳ. Đơn sau cùng ngày không tính là mua lại. Chưa qua hết số ngày thì khách nằm ngoài tỷ lệ, kể cả đã mua lại."""
    r = db.execute(f"""{w}, n AS (SELECT bai, kh, MIN(substr(created,1,10)) dau FROM d WHERE bai IS NOT NULL AND con AND ban GROUP BY 1,2
          UNION ALL SELECT 0, kh, MIN(substr(created,1,10)) FROM d WHERE bai IS NOT NULL AND con AND ban GROUP BY kh)
        SELECT bai, COUNT(*), SUM(du), SUM(du AND EXISTS(SELECT 1 FROM orders o WHERE o.customer_id=n.kh AND {MUA} AND o.created>=date(n.dau,'+1 day') AND o.created<date(n.dau,?)))
        FROM (SELECT *, date(dau,?)<? du FROM n) n GROUP BY 1""", [*a, f'+{ngay + 1} days', f'+{ngay} days', hom_nay()])
    return {b: dict(khach=k, du=d, lai_mua=m) for b, k, d, m in r}


def _lai(db, w, a):
    """{video: (lãi hoặc None, số đơn thiếu khoản)}. Có một đơn thiếu khoản thì cả video chưa ra lãi, không coi là 0."""
    if LAI_DON is None:
        return {}
    cua = {r[0]: r[1] for r in db.execute(f'{w} SELECT id,bai FROM d WHERE bai IS NOT NULL', a)}
    so, kq = LAI_DON(db, list(cua)), {}
    for don, bai in cua.items():
        kq.setdefault(bai, []).append(so.get(don))
    return {b: (None if None in ds else sum(ds), ds.count(None)) for b, ds in kq.items()}


def _cong(ds):
    return {c: sum(r[c] for r in ds) for c in ('don', 'tien', 'hoan')}


def _theo_dang(ds):
    """Loại video nào ra tiền: trung bình mỗi video. Dưới DU_KET_LUAN video hoặc cả nhóm dưới DU_SO đơn thì du=False."""
    nhom = {}
    for r in ds:
        nhom.setdefault(r['dang'], []).append(r)
    kq = [dict(dang=k, so=len(g), du=len(g) >= DU_KET_LUAN and sum(r['don'] for r in g) >= DU_SO, tb=round(sum(r['tien'] for r in g) / len(g)), **_cong(g)) for k, g in nhom.items()]
    return sorted(kq, key=lambda r: (not r['du'], -r['tb']))


def tinh(x):
    """?tu, den, ngay (30|60|90), trang, moi."""
    duoc_xem(x)
    db, (tu, den, _) = x.db, _ky(x.q)
    ngay = doc_int(x.q.get('ngay') or NGAY_LAI[0], 'Số ngày mua lại')
    if ngay not in NGAY_LAI:
        raise Loi(f"Số ngày mua lại là {', '.join(map(str, NGAY_LAI))}")
    bd, trung = ban_do(db)
    w, a = _don(bd, tu, den)
    nhom = rows(db.execute(f"""{w} SELECT COALESCE(bai,0) bai, CASE WHEN bai IS NOT NULL THEN '' WHEN pos IS NULL THEN 'ngoai_pos' WHEN qc<>'' OR bv<>'' THEN 'co_ma' ELSE 'khong_ma' END ly, {SO}, COALESCE(SUM(hai),0) hai
        FROM d GROUP BY 1,2""", a))
    so, chua = {r['bai']: r for r in nhom if r['bai']}, [r for r in nhom if not r['bai']]
    lai_mua, ma, xem_lai = _mua_lai(db, w, a, ngay), _ma_theo_video(bd), x.co(*LAI)
    lai = _lai(db, w, a) if xem_lai else {}
    ds = rows(db.execute('SELECT id,ten,dang FROM md_bai WHERE id IN(SELECT value FROM json_each(?))', (json.dumps([*ma]),)))
    for r in ds:
        s = so.get(r['id'], dict(don=0, tien=0, hoan=0))
        r.update({c: s[c] for c in ('don', 'tien', 'hoan')}, ma=ma[r['id']], **lai_mua.get(r['id'], dict(khach=0, du=0, lai_mua=0)))
        if xem_lai:
            r['lai'], r['lai_thieu'] = lai.get(r['id'], (0 if LAI_DON else None, 0))
    ds.sort(key=lambda r: (-r['tien'], -r['don'], -r['id']))
    moi, trang, dau = M.trang(x)
    het = db.execute('SELECT COUNT(*) FROM md_bai WHERE bo=0 AND mau=0 AND buoc>=? AND id NOT IN(SELECT value FROM json_each(?))', (M.DANG, json.dumps([*ma]))).fetchone()[0]
    kq = dict(tu=tu, den=den, ngay=ngay, cac_ngay=NGAY_LAI, ds=ds[dau:dau + moi], tong=len(ds), trang=trang, moi=moi, theo_dang=_theo_dang(ds), du=DU_KET_LUAN, du_don=DU_SO, chua_gan=het, ma_trung=trung[:20],
              hai=sum(r['hai'] for r in nhom), ca_ky=_cong(nhom), ro={**_cong(so.values()), **lai_mua.get(0, dict(khach=0, du=0, lai_mua=0))},
              chua={**_cong(chua), **{k: next((r['don'] for r in chua if r['ly'] == k), 0) for k in ('co_ma', 'khong_ma', 'ngoai_pos')}})
    return kq | ({'co_lai': LAI_DON is not None} if xem_lai else {})


def ma_chua_gan(x):
    """Mã có trên đơn trong kỳ mà chưa thuộc video nào, nhiều đơn nhất trước, kèm tên quảng cáo nếu CRM đã có."""
    duoc_xem(x)
    db, (tu, den, _) = x.db, _ky(x.q)
    w, a = _don(ban_do(db)[0], tu, den)
    nhom = f"""{w}, m AS (SELECT CASE WHEN qc<>'' THEN 'qc' ELSE 'bai' END loai, CASE WHEN qc<>'' THEN qc ELSE bv END ma, MAX(page) page, {SO} FROM d WHERE bai IS NULL AND (qc<>'' OR bv<>'') GROUP BY 1,2)"""
    moi, trang, dau = M.trang(x)
    tong = db.execute(f'{nhom} SELECT COUNT(*) FROM m', a).fetchone()[0]
    ds = rows(db.execute(f'{nhom} SELECT * FROM m ORDER BY don DESC,tien DESC,ma LIMIT ? OFFSET ?', [*a, moi, dau]))
    ten, camp = _ten_qc(db, [r['ma'] for r in ds if r['loai'] == 'qc']), pk_ban._camp(db, cau_hinh(db, pc.NGUON).get('shop', ''))[1]
    for r in ds:
        t = ten.get(r['ma'], ('', '')) if r['loai'] == 'qc' else ('', '')
        r['ten'], r['camp'] = t[0], t[1] or (camp[r['ma']]['ten'] if r['loai'] == 'qc' and r['ma'] in camp else '')
    return dict(ds=ds, tong=tong, trang=trang, moi=moi)


def _ten_qc(db, ds):
    """{mã quảng cáo: (tên, chiến dịch)} với dự án đã lấy tên từ Facebook về."""
    if not ds or db.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name IN('fb_qc','fb_camp')").fetchone()[0] < 2:
        return {}
    return {r[0]: (r[1], r[2] or '') for r in db.execute('SELECT q.id,q.ten,c.ten FROM fb_qc q LEFT JOIN fb_camp c ON c.id=q.camp_id WHERE q.id IN(SELECT value FROM json_each(?))', (json.dumps(ds),))}
