"""Số của báo cáo "Ads từ POS, Facebook": đơn lấy từ POS Cake đã đồng bộ, chi phí lấy thẳng từ Facebook, ghép với nhau bằng ID quảng cáo.

Chưa dán khóa Facebook thì tạm dùng tiền chi theo chiến dịch mà POS Cake có. Có số Facebook rồi thì bỏ hẳn số tạm, không cộng hai nguồn.
Báo cáo theo Google Sheet (bảng ads_ngay, ds_dong) không đụng tới."""
import datetime as dt
import json
import logging
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from crm import core, ket_noi_api, khoa_ket_noi
from crm.core import Loi, bay_gio, chuoi, cong_ngay, hom_nay, ngoai_khoa, nhat_ky, route, rows
from crm.doanh_so import CHO_XN, TINH_TU
from crm.nguon import can_mk, cau_hinh, facebook as fb, ghi_cau_hinh, lay_khoa, luu_khoa, nhip_api, pancake as pc, pk_ban

from . import anh_qc, hang
from .api_nap_ads import KHOA_TEN_PAGE, _ma

KHOA_PAGE_TAY = 'ms_ten_page'  # tên Page người dùng tự gõ
GOC, QUYEN_NOI = '/api/ads/pos_fb', 'cd_du_lieu'
LUI, DOC_LAI, NGAY_DEM = 30, 3, 28  # lần đầu lấy từng này ngày; mỗi giờ đọc lại 3 ngày; mỗi đêm đọc lại 28 ngày vì Facebook còn sửa số cũ
CUNG_LUC = 4  # số tài khoản hỏi Facebook cùng lúc; nhiều hơn thì dễ bị Facebook giới hạn, máy chủ cũng ít bộ nhớ
GAN = 75  # dùng từ chừng này phần trăm lượt Facebook cho phép thì nhắc
NHIP_FB, NHIP_POS, NHIP_LOI = 3600, 3 * 3600, 900
UU = {'CONVERSATIONS': 'Tin nhắn', 'MESSAGING_PURCHASE_CONVERSION': 'Mua qua tin nhắn', 'OFFSITE_CONVERSIONS': 'Chuyển đổi', 'LINK_CLICKS': 'Click link', 'POST_ENGAGEMENT': 'Tương tác', 'REACH': 'Tiếp cận', 'THRUPLAY': 'Xem video'}

_CHO = f' AND NOT {CHO_XN}' if TINH_TU else ''  # đơn chờ xác nhận chưa cộng doanh thu
_HET = "('Hủy đơn','Hoàn hàng')"
DON_THAT = f"o.status NOT IN{_HET} AND NOT(o.hang='' AND o.total=0){_CHO}"  # đơn o được tính cho quảng cáo; màn nào tự đếm đơn cũng dùng đúng câu này
_PAGE = "COALESCE(NULLIF(g.page,'Chưa rõ'),NULLIF(c.page,'Chưa rõ'){})"
HOAN_THAT = f"o.status='Hoàn hàng' AND NOT(o.hang='' AND o.total=0){_CHO}"  # đơn đã chốt rồi bị hoàn: chỉ góp vào doanh số tính hoa hồng (muc_hoan.py)
ADS = f"""(SELECT n.ngay, c.ten camp, c.tk, c.tk_id, COALESCE(g.ten,'') nhom_qc, n.nhom_id, n.qc_id, COALESCE(NULLIF(g.ma,''),c.ma) ma, {_PAGE.format(",'Chưa rõ'")} page,
  CASE WHEN c.bat=1 AND COALESCE(g.bat,1)=1 THEN 'Đang chạy' ELSE '' END trang_thai, COALESCE(g.toi_uu,'') toi_uu, c.mess, n.chi, n.hien_thi, n.click, n.tin_nhan, n.don_fb, n.dt_fb
  FROM fb_qc_ngay n JOIN fb_camp c ON c.id=n.camp_id LEFT JOIN fb_nhom g ON g.id=n.nhom_id)"""
# Đơn thật ở POS Cake: đã lên món, chưa hủy, chưa hoàn. Người mới để lại số không phải đơn
_DON = f"""(SELECT o.id, o.customer_id kh, substr(o.created,1,10) ngay, k.phone sdt, COALESCE((SELECT ma FROM don_dong WHERE order_id=o.id ORDER BY id LIMIT 1),'') ma, o.so_luong, o.total doanh_thu,
  o.loai='Bán' chot, o.loai='Đổi' doi, COALESCE(p.quang_cao,'') qc_id, COALESCE(c.ten,'') camp, COALESCE(c.tk,'') tk, COALESCE(g.ten,'') nhom_qc, {_PAGE.format(",pg.so,NULLIF(p.page,''),'Chưa rõ'")} page, COALESCE(c.mess,1) mess
  FROM orders o LEFT JOIN don_pos p ON p.order_id=o.id JOIN customers k ON k.id=o.customer_id LEFT JOIN fb_qc q ON q.id=p.quang_cao LEFT JOIN fb_camp c ON c.id=q.camp_id
  LEFT JOIN fb_nhom g ON g.id=q.nhom_id LEFT JOIN fb_page pg ON pg.ten=p.page WHERE (p.order_id IS NOT NULL OR o.cu=0) AND {{}})"""
DON, HOAN = _DON.format(DON_THAT), _DON.format(HOAN_THAT)
NGAN = """(SELECT c.tk, c.ten camp, '' nhom_qc, CASE WHEN c.ngan_sach>0 THEN c.ngan_sach ELSE (SELECT COALESCE(SUM(ngan_sach),0) FROM fb_nhom WHERE camp_id=c.id AND bat=1) END ngan_sach, c.ma, c.page, c.mess FROM fb_camp c WHERE c.bat=1
  UNION ALL SELECT c.tk, c.ten, g.ten, g.ngan_sach, COALESCE(NULLIF(g.ma,''),c.ma), COALESCE(NULLIF(g.page,'Chưa rõ'),c.page), c.mess FROM fb_nhom g JOIN fb_camp c ON c.id=g.camp_id WHERE g.bat=1 AND c.bat=1)"""
# Khách đã có đơn thật ở ngày trước đó
CU = f"EXISTS(SELECT 1 FROM orders t WHERE t.customer_id=d.kh AND t.loai='Bán' AND t.status NOT IN{_HET} AND NOT(t.hang='' AND t.total=0) AND substr(t.created,1,10)<d.ngay)"


def co_id(db):
    """Ngày đầu có cả đơn ghi ID quảng cáo lẫn tiền chi. Trước đó mà tính thì camp nào cũng thành lãng phí."""
    r = db.execute("SELECT (SELECT MIN(substr(o.created,1,10)) FROM orders o JOIN don_pos p ON p.order_id=o.id WHERE p.quang_cao<>''), (SELECT MIN(ngay) FROM fb_qc_ngay)").fetchone()
    return max(r[0], r[1]) if r[0] and r[1] else '9999-12-31'


def ten_page(db):
    """{'Page 3': tên Page thật ở POS Cake}."""
    return {r['so']: r['ten'] for r in db.execute('SELECT so,ten FROM fb_page')}


def ten_page_du(db, goc=None):
    """{'Page 3': tên}, gộp ba nơi, nơi sau thắng: POS Cake (hoặc goc), Sheet, gõ tay."""
    r = {k: json.loads(v) for k, v in db.execute('SELECT key,value FROM settings WHERE key IN (?,?)', (KHOA_TEN_PAGE, KHOA_PAGE_TAY))}
    return (ten_page(db) if goc is None else goc) | r.get(KHOA_TEN_PAGE, {}) | r.get(KHOA_PAGE_TAY, {})


def so_page(db):
    """{tên Page: 3}. Tên thật ở POS Cake và tên gõ tay cùng chỉ về một số."""
    return {t: int(s[5:]) for bang in (ten_page_du(db), ten_page(db)) for s, t in bang.items() if t and s[5:].isdigit()}


def thieu_fb(db, tu, den):
    """Có ngày còn dùng số tạm của POS Cake: số đó không có đơn Facebook báo."""
    return bool(db.execute("SELECT 1 FROM fb_qc_ngay WHERE nguon='pos' AND ngay BETWEEN ? AND ? LIMIT 1", (tu, den)).fetchone())


def nap_luc(db):
    return cau_hinh(db, 'ads_that').get('luc', '')


def ngay_du(db):
    """Ngày cuối đủ số: hôm lấy số thì ngày đó còn dở."""
    cuoi, luc = db.execute('SELECT MAX(ngay) FROM fb_qc_ngay').fetchone()[0], nap_luc(db)
    return min(cuoi, cong_ngay((luc or bay_gio())[:10], -1)) if cuoi else None


def du_tk(db):
    """{ID tài khoản: ngày cuối đủ số}. Một tài khoản lấy hỏng thì đứng lại ở lần lấy được gần nhất, trong khi ngay_du vẫn đi tiếp."""
    return {i: cong_ngay(luc[:10], -1) for i, luc in cau_hinh(db, 'ads_that').get('luc_tk', {}).items() if luc}


# ---------- Ghi ----------
def _page(*chu):
    m = next((m for m in (re.search(r'Page\s?\d+', t or '', re.I) for t in chu) if m), None)
    return hang.chuan_page(re.sub(r'(?i)page', 'Page ', m[0]) if m else '')


def _ghi_camp(db, i, ten, tk, tk_id, **them):
    d = dict(id=i, ten=ten[:300], tk=tk, tk_id=tk_id, ma=_ma({'m': '', 'c': ten}, 'm', 'c'), page=_page(ten), mess=int(hang.la_mess(tk)), **them)
    db.execute(f"INSERT INTO fb_camp({','.join(d)}) VALUES({','.join('?' * len(d))}) ON CONFLICT(id) DO UPDATE SET {','.join(f'{k}=excluded.{k}' for k in d if k != 'id')}", list(d.values()))


def _ghi_nhom(db, i, ten, camp_id, **them):
    d = dict(id=i, ten=ten[:300], camp_id=camp_id, ma=_ma({'m': '', 'c': ten}, 'm', 'c'), page=_page(ten), **them)
    db.execute(f"INSERT INTO fb_nhom({','.join(d)}) VALUES({','.join('?' * len(d))}) ON CONFLICT(id) DO UPDATE SET {','.join(f'{k}=excluded.{k}' for k in d if k != 'id')}", list(d.values()))


def ten_tk(ds):
    """{ID: tên gọn như trên Sheet}. Hai tài khoản ra cùng một tên gọn thì giữ nguyên tên dài để không cộng lẫn."""
    gon = {t['id']: hang.chuan_tk(t['ten']) or t['ten'] for t in ds}
    return {t['id']: gon[t['id']] if list(gon.values()).count(gon[t['id']]) == 1 else ' '.join(t['ten'].split())[:60] for t in ds}


def _ghi_ngay(db, ds, nguon):
    db.executemany('INSERT OR REPLACE INTO fb_qc_ngay(ngay,qc_id,nhom_id,camp_id,chi,hien_thi,click,tin_nhan,don_fb,dt_fb,nguon) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                   [(r['ngay'], r['id'], r['nhom_id'], r['camp_id'], *(r[k] for k in ('chi', 'hien_thi', 'click', 'tin_nhan', 'don_fb', 'dt_fb')), nguon) for r in ds])


def ghi_fb(db, tk_id, tk, tu, den, ds, bat):
    """Thay trọn số của một tài khoản trong khoảng tu..den."""
    db.execute("DELETE FROM fb_qc_ngay WHERE nguon='pos'")  # đã có số Facebook thì bỏ số tạm của POS Cake
    db.execute('DELETE FROM fb_qc_ngay WHERE ngay BETWEEN ? AND ? AND camp_id IN(SELECT id FROM fb_camp WHERE tk_id=?)', (tu, den, tk_id))
    for r in {r['camp_id']: r for r in sorted(ds, key=lambda r: r['ngay'])}.values():
        _ghi_camp(db, r['camp_id'], r['camp'], tk, tk_id)
    for r in {r['nhom_id']: r for r in sorted(ds, key=lambda r: r['ngay']) if r['nhom_id']}.values():
        _ghi_nhom(db, r['nhom_id'], r['nhom'], r['camp_id'])
    db.executemany('INSERT OR REPLACE INTO fb_qc(id,ten,nhom_id,camp_id,luc) VALUES(?,?,?,?,?)', [(r['id'], r['ten'][:300], r['nhom_id'], r['camp_id'], bay_gio()) for r in {r['id']: r for r in ds}.values()])
    _ghi_ngay(db, ds, 'fb')
    camp, nhom = bat
    db.execute('UPDATE fb_nhom SET bat=0 WHERE camp_id IN(SELECT id FROM fb_camp WHERE tk_id=?)', (tk_id,))
    db.execute('UPDATE fb_camp SET bat=0, ngan_sach=0 WHERE tk_id=?', (tk_id,))
    for c in camp:
        _ghi_camp(db, str(c['id']), str(c.get('name') or c['id']), tk, tk_id, bat=1, ngan_sach=fb.so(c.get('daily_budget')))
    for g in nhom:
        u = str(g.get('optimization_goal') or '')
        _ghi_nhom(db, str(g['id']), str(g.get('name') or g['id']), str(g.get('campaign_id') or ''), bat=1, ngan_sach=fb.so(g.get('daily_budget')), toi_uu=UU.get(u, u.replace('_', ' ').capitalize()))


def ghi_id(db, kq, tk):
    """Ghi nơi ở của các ID quảng cáo có trong đơn mà không có trong bảng số."""
    for i, d in kq.items():
        c, g = ((d or {}).get(k) or {} for k in ('campaign', 'adset'))
        if c.get('id'):
            a = re.sub(r'\D', '', str(d.get('account_id') or ''))
            if not db.execute('SELECT 1 FROM fb_camp WHERE id=?', (str(c['id']),)).fetchone():
                _ghi_camp(db, str(c['id']), str(c.get('name') or c['id']), tk.get(a, f'Tài khoản {a[-4:]}'), a)
            if g.get('id') and not db.execute('SELECT 1 FROM fb_nhom WHERE id=?', (str(g['id']),)).fetchone():
                _ghi_nhom(db, str(g['id']), str(g.get('name') or g['id']), str(c['id']))
        db.execute('INSERT OR REPLACE INTO fb_qc(id,ten,nhom_id,camp_id,luc) VALUES(?,?,?,?,?)', (i, str((d or {}).get('name') or '')[:300], str(g.get('id') or ''), str(c.get('id') or ''), bay_gio()))


def ghi_pos(db, ngay, ds):
    """Số tạm từ POS Cake cho một ngày: mỗi chiến dịch một dòng."""
    db.execute("DELETE FROM fb_qc_ngay WHERE ngay=? AND nguon='pos'", (ngay,))
    for r in ds:
        _ghi_camp(db, r['camp_id'], r['camp'], r['tk'], r['tk_id'], bat=r['bat'])
        db.executemany('INSERT OR IGNORE INTO fb_qc(id,ten,nhom_id,camp_id,luc) VALUES(?,?,?,?,?)', [(i, '', '', r['camp_id'], bay_gio()) for i in r['qc']])
    _ghi_ngay(db, [{**r, 'id': 'c' + r['camp_id'], 'nhom_id': ''} for r in ds], 'pos')


def doan_page(db):
    """Tên Page thật ở POS Cake ứng với "Page 3" trong tên camp: từ 3 đơn trở lên, chiếm từ 80%, không trùng cho hai số."""
    dem = {}
    for r in db.execute(f"""SELECT p.page ten, {_PAGE.format('')} so, COUNT(*) n FROM don_pos p JOIN fb_qc q ON q.id=p.quang_cao JOIN fb_camp c ON c.id=q.camp_id
            LEFT JOIN fb_nhom g ON g.id=q.nhom_id WHERE p.page<>'' AND p.quang_cao<>'' GROUP BY 1,2"""):
        if r['so']:
            dem.setdefault(r['ten'], {})[r['so']] = r['n']
    kq = {t: max(c, key=c.get) for t, c in dem.items() if max(c.values()) >= 3 and max(c.values()) >= .8 * sum(c.values())}
    db.execute('DELETE FROM fb_page')
    db.executemany('INSERT INTO fb_page(ten,so) VALUES(?,?)', [(t, s) for t, s in kq.items() if list(kq.values()).count(s) == 1])


# ---------- Lấy số ----------
CHAY = {'dang': False, 'xong': 0, 'tong': 0, 'viec': ''}
_mot = threading.Lock()


def _ghi_ch(**d):
    with pc._ghi() as db:
        ghi_cau_hinh(db, 'ads_that', {**cau_hinh(db, 'ads_that'), **d})


def _doc_ch():
    with core.doc() as db:
        return cau_hinh(db, 'ads_that'), cau_hinh(db, pc.NGUON)


def _sau(giay):
    return (dt.datetime.now() + dt.timedelta(seconds=giay)).isoformat(timespec='seconds')


def _han_moi(goi, ch, chan=False):
    """Mức Facebook cho phép sau lượt vừa hỏi, để cất vào cấu hình. chan: vừa bị giới hạn chung."""
    return dict(luc=bay_gio(), chan=chan, muc={**((ch.get('han') or {}).get('muc') or {}), **goi.muc})


def _chung(e):
    return e.loai == 'gioi_han' and int(e.ma or 0) in fb.CHUNG


def xem_han(ch):
    """Tình trạng giới hạn cho màn hình. tt: chan (đang bị giới hạn chung), mot (vài tài khoản bị), gan (sắp chạm), on, '' (chưa biết).
    het: lúc lấy lại được, '' nếu Facebook không nói."""
    h, nay = ch.get('han') or {}, bay_gio()
    ten, muc = ten_tk(ch.get('tk', [])), {i: m for i, m in (h.get('muc') or {}).items() if m['het'] > nay or m['luc'] > _sau(-3600)}
    chung, rieng = muc.pop('', dict(pct=0, het='')), {ten[i]: m for i, m in muc.items() if i in ten}
    pct = max([chung['pct'], *(m['pct'] for m in rieng.values())])
    bi, gan = ([t for t, m in rieng.items() if f(m)] for f in (lambda m: m['het'] > nay, lambda m: m['pct'] >= GAN))
    kq = lambda tt, het='', tk=(): dict(tt=tt, pct=pct, het=het if het > nay else '', tk=list(tk), luc=h.get('luc', ''))  # noqa: E731
    if chung['het'] > nay or (h.get('chan') and h['luc'] > _sau(-NHIP_LOI)):
        return kq('chan', chung['het'])
    if bi:
        return kq('mot', max(rieng[t]['het'] for t in bi), bi)
    return kq('gan', tk=gan) if pct >= GAN else kq('on' if muc or chung['pct'] else '')


def _keo_fb(khoa, ch, tu, den, chi=None):
    goi = fb.Goi(khoa)
    try:
        return _keo_fb_goi(goi, ch, tu, den, chi)
    except fb.LoiFacebook as e:
        _ghi_ch(han=_han_moi(goi, ch, _chung(e)))
        raise


def _keo_fb_goi(goi, ch, tu, den, chi=None):
    """chi: chỉ hỏi các tài khoản này, None là tất cả. Tài khoản không hỏi thì giữ nguyên tình trạng của lượt trước."""
    ten, hong, hoi = ten_tk(ch['tk']), {}, [t for t in ch['tk'] if chi is None or t['id'] in chi]
    cam = {i: m['het'] for i, m in ((ch.get('han') or {}).get('muc') or {}).items() if m['het'] > bay_gio()}
    truoc, luc_tk, dem_tk = {h['id']: h for h in ch.get('hong', [])}, dict(ch.get('luc_tk', {})), dict(ch.get('dem_tk', {}))
    du_dem = den == hom_nay() and tu <= cong_ngay(den, 1 - NGAY_DEM)  # lượt này đủ dài để tính là đã đọc lại số cũ của hôm nay
    CHAY.update(tong=len(hoi) + 1, xong=0, viec='Đang lấy số các tài khoản')
    dung = []  # Facebook đã báo giới hạn: tài khoản chưa hỏi thì thôi, hỏi tiếp chỉ bị khóa lâu hơn

    def doc(t):
        if dung:
            raise dung[0]
        if t['id'] in cam:  # Facebook đã hẹn giờ: hỏi sớm chỉ bị khóa lâu hơn
            raise fb.LoiFacebook('Facebook đang giới hạn số lần đọc. CRM sẽ tự thử lại sau', tam=True, loai='gioi_han', ma='80000')
        try:
            return goi.theo_ngay(t['id'], tu, den), goi.dang_bat(t['id'])
        except fb.LoiFacebook as e:
            if (e.khoa and 'hết hạn' in e.msg) or _chung(e):
                dung.append(e)
            raise

    def nhan(t, lay):
        """Ghi số của một tài khoản. Trả False nếu phải bỏ cả lượt vì danh sách tài khoản vừa đổi."""
        try:
            ds, bat = lay()
            with pc._ghi() as db:
                if [x['id'] for x in cau_hinh(db, 'ads_that').get('tk', [])] != [x['id'] for x in ch['tk']]:
                    return False
                ghi_fb(db, t['id'], ten[t['id']], tu, den, ds, bat)
            hong.pop(t['id'], None)
            luc_tk[t['id']] = bay_gio()
            if du_dem:
                dem_tk[t['id']] = den
        except fb.LoiFacebook as e:
            if e.khoa and 'hết hạn' in e.msg:
                raise
            hong[t['id']] = e
        return True
    # Nhiều luồng chỉ để chờ Facebook trả lời; ghi vào CRM vẫn lần lượt ở luồng này, mỗi tài khoản một lượt ngắn
    with ThreadPoolExecutor(CUNG_LUC) as nhom:
        viec = {nhom.submit(doc, t): t for t in hoi}
        try:
            for v in as_completed(viec):
                if not nhan(viec[v], v.result):
                    return 'Đã dừng vì danh sách tài khoản vừa đổi'
                CHAY['xong'] += 1
        finally:
            nhom.shutdown(wait=False, cancel_futures=True)
    # Facebook quá tải hay mạng chập chờn: nghỉ một nhịp rồi hỏi lại từng tài khoản một. Hai tài khoản liền vẫn hỏng thì thôi, để lượt sau
    lien = 0
    for t in [t for t in hoi if t['id'] in hong and hong[t['id']].loai in ('su_co', 'mang', 'cham')]:
        if dung or lien == 2:
            break
        CHAY['viec'] = f"Đang thử lại {ten[t['id']]}"
        time.sleep(5 if fb.goc().startswith('https:') else 0)
        if not nhan(t, lambda t=t: doc(t)):
            return 'Đã dừng vì danh sách tài khoản vừa đổi'
        lien = lien + 1 if t['id'] in hong else 0
    for i, e in hong.items():
        logging.warning('Số quảng cáo: một tài khoản chưa lấy được (%s, mã %s)', e.loai, e.ma)
    da_hoi = {t['id'] for t in hoi}
    con_hong = [truoc[i] if i not in da_hoi else dict(id=i, tk=ten[i], loai=hong[i].loai, ma=hong[i].ma, loi=hong[i].msg, lan=truoc.get(i, {}).get('lan', 0) + 1)
                for i in (t['id'] for t in ch['tk']) if (i in hong if i in da_hoi else i in truoc)]
    _ghi_ch(han=_han_moi(goi, ch, any(_chung(e) for e in hong.values())), hong=con_hong, **{k: {t['id']: v[t['id']] for t in ch['tk'] if t['id'] in v} for k, v in (('luc_tk', luc_tk), ('dem_tk', dem_tk))})
    CHAY['viec'] = 'Đang ghép đơn với quảng cáo'
    with core.doc() as db:
        thieu = [r[0] for r in db.execute("""SELECT DISTINCT p.quang_cao FROM don_pos p LEFT JOIN fb_qc q ON q.id=p.quang_cao WHERE p.quang_cao GLOB '[0-9]*' AND length(p.quang_cao)>5
            AND (q.id IS NULL OR (q.camp_id='' AND q.luc<?)) ORDER BY p.order_id DESC LIMIT 1000""", (cong_ngay(hom_nay(), -7),))]
    thieu = [i for i in thieu if i.isdigit()]
    if thieu:
        kq = goi.tra_id(thieu)
        with pc._ghi() as db:
            ghi_id(db, kq, ten)
    if not dung:  # đang bị Facebook giới hạn thì đừng hỏi thêm
        try:
            anh_qc.lay(goi)
        except Exception as e:  # thiếu ảnh không được làm hỏng lượt lấy số
            logging.warning('Ảnh quảng cáo: chưa lấy được (%s)', type(e).__name__)
    if chi is None and len(hong) == len(hoi):
        e = next(iter(hong.values()))
        raise fb.LoiFacebook(e.msg, loai=e.loai, ma=e.ma)
    return '. '.join(f"{h['tk']}: {h['loi']}" for h in con_hong[:3])


def _doc_pos(goi, shop, ngay):
    dau = pk_ban._dau_ngay(ngay)
    kq = []
    for c in goi.doc_het(f'/shops/{shop}/ads_manager/campaigns_v2', 'page', start_time=int(dau.timestamp()), end_time=min(int((dau + dt.timedelta(1)).timestamp()) - 1, int(time.time()))):
        so, tk = (c.get(k) if isinstance(c.get(k), dict) else {} for k in ('insights', 'ad_account'))
        chi, qc = pk_ban._thuc(so.get('spend')), so.get('ad_ids') if isinstance(so.get('ad_ids'), list) else []
        if c.get('id') and (chi or qc) and str(tk.get('currency') or 'VND') == 'VND':
            ten = chuoi(tk.get('name') or tk.get('id'), 100)
            kq.append(dict(ngay=ngay, camp_id=chuoi(c['id'], 60), camp=chuoi(c.get('name'), 300) or f"Chiến dịch {c['id']}", tk=hang.chuan_tk(ten) or 'Chưa rõ', tk_id=re.sub(r'\D', '', str(tk.get('id') or '')),
                           bat=int(str(c.get('effective_status') or c.get('status') or '').upper() == 'ACTIVE'), qc=[str(i)[:60] for i in qc[:2000]],
                           chi=round(chi), hien_thi=fb.so(so.get('impressions')), click=fb.so(so.get('inline_link_clicks')), tin_nhan=0, don_fb=0, dt_fb=0))
    return kq


def _keo_pos(khoa, pos, tu, den):
    goi, ngay = pc.Goi(khoa), []
    while tu <= den:
        ngay.append(tu)
        tu = cong_ngay(tu, 1)
    CHAY.update(tong=len(ngay), xong=0)
    for n in ngay:  # cũ trước, để trạng thái bật tắt cuối cùng là của ngày mới nhất
        CHAY['viec'] = f'Đang lấy ngày {core.ngay_vn(n)} từ POS Cake'
        ds = _doc_pos(goi, pos['shop'], n)
        with pc._ghi() as db:
            ghi_pos(db, n, ds)
        CHAY['xong'] += 1
    return ''


def _nguon(ch, pos):
    """fb: đọc thẳng Facebook. pos: tạm lấy tiền chi POS Cake có. '': chưa nối gì."""
    return 'fb' if ch.get('tk') and lay_khoa(fb.NGUON) else 'pos' if pos.get('bat') and lay_khoa(pc.NGUON) else ''


def _moc_rieng(ch, tk, den):
    """Mốc sau lượt chỉ hỏi vài tài khoản: `luc` theo tài khoản tốt đọc lâu nhất, để không báo đủ số sớm hơn thật."""
    moi = _doc_ch()[0]
    hong, luc = {h['id'] for h in moi.get('hong', [])}, moi.get('luc_tk', {})
    co = any(luc.get(i) != ch.get('luc_tk', {}).get(i) for i in tk)
    return dict(luc=max(ch.get('luc', ''), min((luc.get(t['id'], '') for t in moi['tk'] if t['id'] not in hong), default='')), cuoi=max(den, ch['cuoi']) if co else ch['cuoi'], dung='')


def lay_so(tu='', den='', tk=None):
    """Một lượt lấy chi phí quảng cáo. Không ghi khoảng thì lấy ngày mới, bù cả ngày chưa có. tk: chỉ hỏi các tài khoản Facebook này. Trả câu lỗi, '' là xong; None là đang có lượt khác."""
    if not _mot.acquire(blocking=False):
        return None
    try:
        ch, pos = _doc_ch()
        ng, nay = _nguon(ch, pos), hom_nay()
        if not ng:
            return 'Chưa nối Facebook hoặc POS Cake'
        cung = ch.get('nguon') == ng and ch.get('dau') and ch.get('cuoi')  # đổi nguồn thì lấy lại từ đầu
        if cung and not tu:
            tu = min(cong_ngay(nay, 1 - (DOC_LAI if ng == 'fb' else 2)), ch['cuoi'])
        elif cung:  # xin khoảng cũ hơn: lấy liền tới chỗ đã có để không hở ngày nào
            den = max(den, cong_ngay(ch['dau'], -1)) if tu < ch['dau'] else den
            tu = min(tu, ch['cuoi'])
        else:
            tu, den = min(tu or nay, cong_ngay(nay, 1 - LUI)), nay
        den = min(den or nay, nay)
        if not cung or ng != 'fb' or tk is not None and set(tk) >= {t['id'] for t in ch['tk']}:
            tk = None
        CHAY.update(dang=True, viec='Đang bắt đầu', xong=0, tong=0)
        them, loi = {}, ''
        try:
            loi = _keo_fb(lay_khoa(fb.NGUON), ch, tu, den, tk) if ng == 'fb' else _keo_pos(lay_khoa(pc.NGUON), pos, tu, den)
            with pc._ghi() as db:
                doan_page(db)
            them = _moc_rieng(ch, tk, den) if tk is not None else dict(luc=bay_gio(), nguon=ng, dau=min(tu, ch['dau']) if cung else tu, cuoi=max(den, ch['cuoi']) if cung else den, dung='')
        except (fb.LoiFacebook, pc.LoiPancake) as e:
            loi = 'Khóa API của POS Cake chưa được xem quảng cáo' if e.khoa and ng == 'pos' else e.msg
            them = dict(dung=loi) if e.khoa else {}
        except Exception as e:
            logging.error('Số quảng cáo: lượt lấy hỏng (%s)', type(e).__name__)
            loi = 'CRM chưa đọc được số quảng cáo, sẽ thử lại sau'
        _ghi_ch(kiem_luc=bay_gio(), loi=loi, **them)
        return loi
    finally:
        CHAY.update(dang=False, viec='')
        _mot.release()


def chay_nen(tu='', den=''):
    if CHAY['dang'] or _mot.locked():
        return False
    CHAY.update(dang=True, viec='Đang bắt đầu', xong=0, tong=0)
    threading.Thread(target=lay_so, args=(tu, den), daemon=True).start()
    return True


def den_luot(ch, ng, nay=None):
    if not ng or (ch.get('dung') and ch.get('nguon', ng) == ng):  # khóa hỏng thì chờ người sửa
        return False
    if not ch.get('kiem_luc'):
        return True
    if ng == 'fb' and (((ch.get('han') or {}).get('muc') or {}).get('') or {}).get('het', '') > (nay or dt.datetime.now()).isoformat():
        return False  # Facebook đã hẹn giờ lấy lại
    qua = ((nay or dt.datetime.now()) - dt.datetime.fromisoformat(ch['kiem_luc'])).total_seconds()
    return qua < 0 or qua >= (NHIP_LOI if ch.get('loi') else NHIP_FB if ng == 'fb' else NHIP_POS)


def tu_sua(db, luc_loi):
    """Nút Tự sửa lỗi ở Sổ lỗi: đã lấy lại đủ số sau lúc cảnh báo thì xong, chưa thì lấy lại ngay."""
    ch, pos = cau_hinh(db, 'ads_that'), cau_hinh(db, pc.NGUON)
    han, luc = xem_han(ch), ch.get('luc', '')
    if not _nguon(ch, pos):
        return 'doi', 'Chưa nối Facebook. Mở Phân tích Ads, Nguồn số liệu để nối'
    if ch.get('dung'):
        return 'doi', f"{ch['dung']}. Mở Phân tích Ads, Nguồn số liệu để nối lại"
    if han['tt'] == 'chan':
        return 'doi', 'Facebook đang giới hạn số lần đọc' + (f", mở lại lúc {han['het'][11:16]}" if han['het'] else '') + '. CRM sẽ tự lấy lại'
    if luc > luc_loi and not ch.get('hong') and not ch.get('loi'):
        return 'xong', f"Đã lấy lại đủ số quảng cáo lúc {luc[11:16]} {core.ngay_vn(luc[:10])}"
    chay_nen()
    return 'doi', 'Đang lấy lại số quảng cáo. Vài phút nữa bấm lại'


core.TU_SUA.update({'Số quảng cáo': tu_sua, 'Ảnh quảng cáo': tu_sua, 'Mẫu quảng cáo': tu_sua})


def ket_noi_fb(db):
    """Facebook Ads trong khung Kết nối API ở màn Sức khỏe hệ thống."""
    ch, lenh = cau_hinh(db, 'ads_that'), cau_hinh(db, 'fb_lenh')
    han = xem_han(ch)
    kq = ket_noi_api.mot('facebook', 'Facebook Ads', 'Lấy chi phí, chiến dịch; bật tắt, lên camp', 'ads-pos', ch.get('tk') and lay_khoa(fb.NGUON), ch.get('luc', ''), ch.get('dung', ''), ch.get('loi', ''), 3 * NHIP_FB // 60,
                         [('Tài khoản quảng cáo', len(ch.get('tk', []))), ('Mức gọi đã dùng', f"{han['pct']}%"), ('Điều khiển từ CRM', 'Đang mở' if lenh.get('bat') else 'Đang khóa')])
    if kq['muc'] in ('tot', 'canh') and han['tt'] == 'chan':
        kq.update(muc='canh', chu='Facebook đang giới hạn', ct='Facebook đang giới hạn số lần đọc' + (f", mở lại lúc {han['het'][11:16]}" if han['het'] else '') + '. CRM sẽ tự lấy lại')
    return kq


ket_noi_api.KHAI.append(ket_noi_fb)


def toi_luot_tk(ch, nay=None):
    """(đọc lại 28 ngày, đọc ngày mới): ID tài khoản Facebook cần hỏi ở lượt này. Mỗi tài khoản một dấu riêng, nên một tài khoản hỏng lâu chỉ làm mình nó được thử lại dày."""
    nay = nay or dt.datetime.now()
    moc, luc, hong = (nay - dt.timedelta(seconds=NHIP_FB - 60)).isoformat(timespec='seconds'), ch.get('luc_tk', {}), {h['id'] for h in ch.get('hong', [])}
    ids = [t['id'] for t in ch.get('tk', [])]
    toi = [i for i in ids if i in hong or not moc < luc.get(i, '') <= nay.isoformat()] or ids
    sau = [i for i in toi if ch.get('dem_tk', {}).get(i) != nay.date().isoformat()]
    return sau, [i for i in toi if i not in sau]


def _luot_nen(ch, ng):
    """Một lượt tự lấy của vòng nền."""
    if ng != 'fb' or ch.get('nguon') != ng:
        return lay_so()
    sau, moi = toi_luot_tk(ch)
    if sau:
        lay_so(cong_ngay(hom_nay(), 1 - NGAY_DEM), hom_nay(), sau)
        ch = _doc_ch()[0]
    if moi and not ch.get('dung') and xem_han(ch)['tt'] != 'chan':
        lay_so(tk=moi)


def _vong_lap():
    while True:
        time.sleep(60)
        if core._db is None:
            continue
        try:
            ch, pos = _doc_ch()
            ng = _nguon(ch, pos)
            if den_luot(ch, ng):
                _luot_nen(ch, ng)
        except Exception as e:
            logging.error('Số quảng cáo: vòng tự lấy gặp lỗi (%s)', type(e).__name__)


# Chỉ máy chủ thật mới tự lấy; bài kiểm và lệnh lẻ nạp tệp này thì không
if os.path.basename(getattr(sys.modules.get('__main__'), '__file__', None) or '') == 'server.py' and fb.goc().startswith('https:') and pc.goc().startswith('https:'):
    threading.Thread(target=_vong_lap, daemon=True, name='ads-that').start()


# ---------- API ----------
@route('GET', GOC + '/nguon', quyen='ms_ads')
def xem_nguon(x):
    """Tình trạng hai nguồn cho khối Nguồn số liệu. Không bao giờ trả khóa."""
    db, ch, pos = x.db, cau_hinh(x.db, 'ads_that'), cau_hinh(x.db, pc.NGUON)
    khoa = lay_khoa(fb.NGUON)
    lan = rows(db.execute("SELECT xong,loi FROM nguon_chay WHERE nguon=? AND xong<>'' ORDER BY id DESC LIMIT 1", (pc.NGUON,)))
    d = db.execute(f"""SELECT COUNT(*) don, COALESCE(SUM(qc_id<>''),0) co, COALESCE(SUM(camp<>''),0) khop, COALESCE(MIN(ngay),'') tu FROM {DON} WHERE chot=1""").fetchone()
    return dict(nguon=_nguon(ch, pos), chay=dict(CHAY), noi=x.co(QUYEN_NOI),
                fb=dict(han=xem_han(ch), khoa=khoa[-4:] if khoa and x.co(QUYEN_NOI) else '', co_khoa=bool(khoa), tk=[t['ten'] for t in ch.get('tk', [])], luc=ch.get('luc', ''), loi=ch.get('loi', ''), dau=ch.get('dau', ''), cuoi=ch.get('cuoi', ''),
                        hong=[{**{k: h[k] for k in ('tk', 'loai', 'ma', 'loi', 'lan')}, 'luc': ch.get('luc_tk', {}).get(h['id'], '')} for h in ch.get('hong', []) if ch.get('loi')],
                        thu_lai=(dt.datetime.fromisoformat(ch['kiem_luc']) + dt.timedelta(seconds=NHIP_LOI)).isoformat(timespec='seconds') if ch.get('loi') and ch.get('kiem_luc') and not ch.get('dung') else ''),
                pos=dict(bat=bool(pos.get('bat')), dang=bool(pc.TRANG_THAI['dang']), luc=lan[0]['xong'] if lan else '', loi=(pos.get('dung') or (lan[0]['loi'] if lan else '')), don=d['don'], co_id=d['co'], khop=d['khop'], tu=d['tu']))


_bat_nho, NHO_BAT = core.NHO_KHAC.setdefault('qc_dang_chay', {}), 600  # {quảng cáo: (lúc hỏi, đang chạy)}: mở lại trong 10 phút thì khỏi hỏi Facebook


@route('POST', GOC + '/mau', quyen='ms_ads', chi_xem=True)
def mau(x):
    """Ảnh mẫu và trạng thái của các quảng cáo đang nhìn. Chỉ đọc. Facebook bận hay bị giới hạn thì trả phần đã có, không báo hỏng cả màn."""
    ids = x.body.get('ids')
    if not isinstance(ids, list) or not 1 <= len(ids) <= 60 or not all(isinstance(i, str) and re.fullmatch(r'[0-9]{5,30}', i) for i in ids):
        raise Loi('Mỗi lần xem từ 1 đến 60 quảng cáo')
    db, ids = x.db, list(dict.fromkeys(ids))
    cho = ','.join('?' * len(ids))
    thuoc = {r[0]: r[1] for r in db.execute(f'SELECT q.id,c.tk_id FROM fb_qc q JOIN fb_camp c ON c.id=q.camp_id WHERE q.id IN({cho})', ids)}
    ids, luc = [i for i in ids if i in thuoc], time.time()
    co, ch, khoa = anh_qc.da_co(db, ids), cau_hinh(db, 'ads_that'), lay_khoa(fb.NGUON)
    can = [i for i in ids if i not in co]
    hoi = [i for i in ids if i in can or luc - _bat_nho.get(i, (0,))[0] > NHO_BAT]
    if hoi and khoa and ch.get('tk') and xem_han(ch)['tt'] != 'chan':
        moi = {}
        with ngoai_khoa():
            try:
                d = anh_qc.nhieu(fb.Goi(khoa, 20), hoi, 'effective_status,' + anh_qc.COT)
                moi = anh_qc.tai_mau(d, can)
                if len(_bat_nho) > 5000:
                    _bat_nho.clear()
                _bat_nho.update({i: (luc, str(v.get('effective_status') or '') == 'ACTIVE') for i, v in d.items() if isinstance(v, dict) and v.get('effective_status')})
            except fb.LoiFacebook as e:
                logging.warning('Mẫu quảng cáo: chưa hỏi được Facebook (%s, mã %s)', e.loai, e.ma)
        anh_qc.ghi_mau(db, moi)
        co |= moi
    return dict(anh={i: a for i, a in co.items() if a}, bat={i: _bat_nho[i][1] for i in ids if i in _bat_nho})


@route('POST', GOC + '/dong_bo', quyen='ms_ads')
def dong_bo(x):
    """phan: tat | pos | fb. Có tu, den thì lấy lại trọn khoảng đó."""
    phan, tu, den = chuoi(x.body.get('phan')) or 'tat', '', ''
    if phan not in ('tat', 'pos', 'fb'):
        raise Loi('Không rõ cần lấy số nào')
    if x.body.get('tu'):
        tu, den = core.doc_ngay(x.body.get('tu'), 'Từ ngày'), min(core.doc_ngay(x.body.get('den'), 'Đến ngày'), hom_nay())
        if tu > den or tu < cong_ngay(den, -92):
            raise Loi('Mỗi lần lấy lại tối đa 93 ngày')
    ch, pos = cau_hinh(x.db, 'ads_that'), cau_hinh(x.db, pc.NGUON)
    bat, kq = bool(pos.get('bat') and lay_khoa(pc.NGUON)), []
    if phan == 'pos' and not bat:
        raise Loi('Chưa bật kết nối POS Cake')
    if phan == 'fb' and not _nguon(ch, pos):
        raise Loi('Chưa nối Facebook')
    if phan != 'fb' and bat:
        pc.danh_thuc(bool(tu))
        kq.append('pos')
    ng, han = _nguon(ch, pos), None
    if phan != 'pos' and ng:
        han = xem_han(ch)
        if ng == 'fb' and not CHAY['dang'] and not (han['tt'] == 'chan' and han['het']):  # đã được hẹn giờ thì khỏi hỏi
            goi = fb.Goi(lay_khoa(fb.NGUON), 6)
            with ngoai_khoa():
                chan = goi.hoi_han()
            ch = cau_hinh(x.db, 'ads_that')
            ch = {**ch, 'han': _han_moi(goi, ch, chan)}
            han = xem_han(ch)
        if han['tt'] == 'chan':
            ghi_cau_hinh(x.db, 'ads_that', ch)
            return {'dang_lay': kq, 'han': han}
        ghi_cau_hinh(x.db, 'ads_that', {**ch, 'dung': ''})
        x.db.commit()
        chay_nen(tu, den)
        kq.append('fb')
    if not kq:
        raise Loi('Chưa nối POS Cake hay Facebook')
    return {'dang_lay': kq, 'han': han}


def _tai_khoan(khoa, doc=None):
    """doc: kết nối của API GET, nhả chỗ đọc trong lúc chờ Facebook."""
    with core.nha_doc(doc) if doc else ngoai_khoa():
        try:
            return fb.Goi(khoa, 12).tai_khoan()
        except fb.LoiFacebook as e:
            raise Loi(e.msg)


def _kem_chon(x, ds):
    chon = {t['id'] for t in cau_hinh(x.db, 'ads_that').get('tk', [])}
    goi_y = lambda t: t['id'] in chon if chon else t['chay'] and 'msmile' in core.bo_dau(t['ten']).replace(' ', '')  # noqa: E731
    return {'tk': sorted(({**t, 'chon': t['tien_te'] == 'VND' and goi_y(t)} for t in ds), key=lambda t: (not t['chon'], not t['chay'], t['ten']))}


def _dang(k):
    if not re.fullmatch(r'[A-Za-z0-9_\-|.]{40,1000}', k):
        raise Loi('Khóa chưa đúng. Chép lại nguyên khóa Facebook, thường bắt đầu bằng EAA')


def _luu(db, k):
    luu_khoa(fb.NGUON, k)
    ghi_cau_hinh(db, 'ads_that', {**cau_hinh(db, 'ads_that'), 'dung': '', 'loi': ''})


@route('POST', GOC + '/khoa', quyen=QUYEN_NOI)
def dat_khoa(x):
    can_mk(x)
    k = str(x.body.get('khoa') or '').strip()
    _dang(k)
    with nhip_api.thu_khoa_moi():
        ds = _tai_khoan(k)
    if not ds:
        raise Loi('Khóa này chưa được giao tài khoản quảng cáo nào')
    _luu(x.db, k)
    nhip_api.khoa_moi(fb.NGUON)
    nhat_ky(x.db, x.user['id'], 'Nối Facebook Ads', 'Lưu khóa chỉ đọc')
    return _kem_chon(x, ds)


def _hoi_khoa(k, dang_chon):
    """Khóa mới phải xem được đủ các tài khoản quảng cáo đang lấy số, thiếu là báo cáo hụt tiền mà không ai biết."""
    try:
        co = {t['id'] for t in fb.Goi(k, 12).tai_khoan()}
    except fb.LoiFacebook as e:
        raise Loi(e.msg) from None
    if not co:
        raise Loi('Khóa này chưa được giao tài khoản quảng cáo nào')
    if thieu := [t['ten'] for t in dang_chon if t['id'] not in co]:
        raise Loi(f"Khóa này không xem được {len(thieu)} tài khoản quảng cáo đang lấy số: {', '.join(thieu[:3])}. Giao thêm tài khoản đó cho khóa rồi làm lại")
    return f'Xem được {len(co)} tài khoản quảng cáo', None


khoa_ket_noi.KHAI['facebook'] = khoa_ket_noi.Muc(lambda: True, fb.NGUON, _dang, (lambda db: cau_hinh(db, 'ads_that').get('tk', []), _hoi_khoa), lambda db, k, _: _luu(db, k), lambda db: luu_khoa(fb.NGUON, ''))


@route('GET', GOC + '/tk', quyen=QUYEN_NOI)
def ds_tk(x):
    k = lay_khoa(fb.NGUON)
    if not k:
        raise Loi('Chưa có khóa Facebook')
    return _kem_chon(x, _tai_khoan(k, doc=x.db))


@route('POST', GOC + '/tk', quyen=QUYEN_NOI)
def chon_tk(x):
    k, ids = lay_khoa(fb.NGUON), x.body.get('tk')
    if not k or not isinstance(ids, list) or not ids or len(ids) > 60:
        raise Loi('Chọn ít nhất một tài khoản quảng cáo')
    co = {t['id']: t for t in _tai_khoan(k)}
    ds = [co[i] for i in dict.fromkeys(map(str, ids)) if i in co and co[i]['tien_te'] == 'VND']
    if not ds:
        raise Loi('Tài khoản đã chọn không xem được hoặc không tính bằng tiền Việt')
    cu = cau_hinh(x.db, 'ads_that')
    if cu.get('nguon') == 'fb':  # bỏ tài khoản nào thì số của tài khoản đó cũng ra khỏi báo cáo
        cho = ','.join('?' * len(ds))
        x.db.execute(f'DELETE FROM fb_qc_ngay WHERE camp_id IN(SELECT id FROM fb_camp WHERE tk_id NOT IN({cho}))', [t['id'] for t in ds])
        x.db.execute(f'UPDATE fb_camp SET bat=0 WHERE tk_id NOT IN({cho})', [t['id'] for t in ds])
    ghi_cau_hinh(x.db, 'ads_that', {**cu, 'tk': [dict(id=t['id'], ten=t['ten']) for t in ds], 'nguon': '', 'dung': '', 'loi': '', 'dem_tk': {}})
    nhat_ky(x.db, x.user['id'], 'Nối Facebook Ads', f'Chọn {len(ds)} tài khoản quảng cáo')
    x.db.commit()
    chay_nen()
    return {'so': len(ds)}


@route('POST', GOC + '/xoa_khoa', quyen=QUYEN_NOI)
def xoa_khoa(x):
    can_mk(x)
    luu_khoa(fb.NGUON, '')
    nhat_ky(x.db, x.user['id'], 'Nối Facebook Ads', 'Xóa khóa')
    return {'ok': True}
