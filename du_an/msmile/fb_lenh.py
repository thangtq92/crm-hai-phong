"""Điều khiển quảng cáo Facebook ngay trên CRM: bật, tắt, đổi ngân sách, nhân bản camp, nhóm, bài, đưa camp đề xuất lên.

Nguyên tắc, vì đụng tiền thật:
- Mặc định khóa. Người có quyền Sao lưu, dữ liệu mới mở được, và chỉ mở cho tài khoản quảng cáo đã chọn.
- Mỗi lệnh ghi vào fb_lenh TRƯỚC khi gửi. Mã lệnh do màn hình đặt, bấm hai lần vẫn là một lệnh.
- Trước khi sửa thì đọc lại Facebook; khác với số người bấm đang nhìn thì dừng. Sửa xong đọc lại lần nữa mới báo xong.
- Bản nhân bản luôn tạo ở trạng thái tắt, đủ nhóm, đủ bài, đúng ngân sách rồi mới bật nếu được dặn. Đứt giữa chừng thì camp mới vẫn tắt, bấm Làm tiếp là chạy nốt.
- Facebook chỉ cho nhân bản nguyên cây tối đa 3 bài một lần, nên ở đây nhân bản từng tầng: camp, nhóm, bài.
- Bài mới dùng lại đúng mẫu quảng cáo của bài gốc, giữ nguyên lượt thích, bình luận. Trước khi tạo thứ gì, nhờ Facebook kiểm từng bài ở chế độ chỉ kiểm: có lỗi thì dừng khi chưa tạo gì."""
import json
import logging
import re
import threading
import time
import unicodedata

from crm import core, quyen
from crm.core import Loi, bay_gio, chuoi, cong_ngay, doc_int, hom_nay, ngoai_khoa, nhat_ky, one, route
from crm.nguon import cau_hinh, facebook as fb, ghi_cau_hinh, lay_khoa, pancake as pc

from . import ads_that, api_camp, giu_camp
from .api_phan_tich import danh_gia, nguong

GOC, QUYEN_MO = '/api/fb', 'cd_du_lieu'
CAP = {'camp': 'Camp', 'nhom': 'Nhóm', 'bai': 'Bài'}
IT_NHAT, TRAN, TRAN_CAO = 20_000, 1_000_000, 20_000_000  # ngân sách ngày thấp nhất, trần mặc định một camp, trần cao nhất đặt được
BO = ('DELETED', 'ARCHIVED')
_viec = threading.Lock()   # mỗi lúc một việc nhân bản, để không bị Facebook giới hạn
_dang, _khoa_dang = set(), threading.Lock()  # việc đang có luồng chạy; ngoài tập này mà còn ghi "đang chạy" là đã đứt
NGHI = 31  # Facebook chỉ cho sửa một đối tượng 30 giây một lần


# ---------- Dùng chung ----------
def _ch(db):
    ch = {'bat': False, 'tk': [], 'tran': TRAN, 'ai': 'quan_ly', **cau_hinh(db, 'fb_lenh')}
    con = {t['id'] for t in cau_hinh(db, 'ads_that').get('tk', [])}  # tài khoản đã bỏ khỏi CRM thì cũng hết quyền ra lệnh
    return {**ch, 'tk': [i for i in ch['tk'] if i in con]}


def _duoc_bam(x, ch):
    return x.co(QUYEN_MO) or (ch['ai'] == 'camp' and x.co('ms_camp'))


def _mo(x):
    """Cấu hình, nếu người này được ra lệnh."""
    ch = _ch(x.db)
    if not ch['bat'] or not lay_khoa(fb.NGUON):
        raise Loi('Điều khiển Facebook đang tắt', 409)
    if not _duoc_bam(x, ch):
        raise Loi('Bạn chưa được bấm lệnh Facebook. Nhờ quản lý mở quyền', 403)
    return ch


def _so_id(v, ten='Mã trên Facebook'):
    v = str(v or '')
    if not re.fullmatch(r'[0-9]{1,30}', v):
        raise Loi(f'{ten} chưa đúng')
    return v


def _ma_lenh(b):
    m = str(b.get('ma') or '')
    if not re.fullmatch(r'[A-Za-z0-9-]{8,60}', m):
        raise Loi('Thiếu mã lệnh, hãy tải lại trang')
    return m


def _ngan_sach(v, ch):
    n = doc_int(v, 'Ngân sách ngày', IT_NHAT, TRAN_CAO)
    if n > ch['tran']:
        raise Loi(f"Ngân sách {core.tien(n)} vượt mức cao nhất cho một camp là {core.tien(ch['tran'])}. Kiểm lại số 0, hoặc nhờ quản lý nâng mức")
    return n


def _loi_fb(e):
    return Loi(e.msg, 502 if e.tam else 400)


def _hien(r):
    return str(r.get('status') or '') not in BO and str(r.get('effective_status') or '') not in BO


def _con(r, k):
    d = r.get(k)
    return [x for x in (d.get('data') if isinstance(d, dict) else []) or [] if isinstance(x, dict) and x.get('id') and _hien(x)]


# ---------- Đọc Facebook ----------
COT_CAMP = 'id,name,status,effective_status,daily_budget,lifetime_budget,account_id,objective'  # objective chỉ camp mới có: gửi nhầm ID nhóm thì Facebook từ chối
COT_NHOM = 'id,name,status,effective_status,daily_budget,lifetime_budget,end_time,campaign_id,account_id'
COT_BAI = 'id,name,status,effective_status,adset_id,campaign_id,account_id'
COT = {'camp': COT_CAMP, 'nhom': COT_NHOM, 'bai': COT_BAI}


def _doc(goi, cap, id_, ch):
    """Trạng thái thật của một đối tượng. Không thuộc tài khoản đã mở thì từ chối, dù người bấm gửi lên ID gì."""
    d = goi.get('/' + id_, fields=COT[cap])
    if str(d.get('account_id') or '') not in ch['tk']:
        raise Loi('Quảng cáo này thuộc tài khoản chưa mở quyền điều khiển trên CRM')
    if not _hien(d):
        raise Loi('Quảng cáo này đã bị xóa hoặc lưu trữ trên Facebook')
    return d


def _doc_cay(goi, camp_id, ch):
    d = _doc(goi, 'camp', camp_id, ch)
    nhom = [g for g in goi.het_trang(f'/{camp_id}/adsets', fields=COT_NHOM + ',promoted_object', limit=100) if _hien(g)]
    bai = [a for a in goi.het_trang(f'/{camp_id}/ads', fields=COT_BAI, limit=200) if _hien(a)]
    return d, nhom, bai


def _bat(r):
    return r.get('status') == 'ACTIVE'


def _ns(r):
    return fb.so(r.get('daily_budget'))


def _ngan_sach_camp(d, nhom):
    """(ngân sách ngày, ABO?). ABO: cộng các nhóm đang bật."""
    if _ns(d):
        return _ns(d), False
    return sum(_ns(g) for g in nhom if _bat(g)), True


def _so_bai(db, dk, ts, tu, den):
    """{ID bài: chi, đơn, doanh số} trong khoảng ngày. Đơn lấy từ POS Cake, ghép bằng ID quảng cáo, cùng điều kiện đơn với Phân tích Ads."""
    ra = {}
    for r in db.execute(f'SELECT n.qc_id, SUM(n.chi) chi FROM fb_qc_ngay n JOIN fb_camp c ON c.id=n.camp_id WHERE n.ngay BETWEEN ? AND ? AND {dk} GROUP BY 1', (tu, den, *ts)):
        ra[r['qc_id']] = dict(chi=r['chi'] or 0, don=0, dt=0)
    for r in db.execute(f"""SELECT q.id, COUNT(*) don, SUM(o.total) dt FROM fb_qc q JOIN fb_camp c ON c.id=q.camp_id JOIN don_pos p ON p.quang_cao=q.id JOIN orders o ON o.id=p.order_id
            WHERE {dk} AND o.loai='Bán' AND {ads_that.DON_THAT} AND substr(o.created,1,10) BETWEEN ? AND ? GROUP BY 1""", (*ts, tu, den)):
        ra.setdefault(r['id'], dict(chi=0, don=0, dt=0)).update(don=r['don'], dt=r['dt'] or 0)
    return ra


def _gop(ds, n):
    o = {k: sum(x[k] for x in ds) for k in ('chi', 'don', 'dt')}
    return o | dict(roas=round(o['dt'] / o['chi'], 2) if o['chi'] else None, kq=danh_gia(o, n))


TRONG = dict(chi=0, don=0, dt=0)


def _tim_camp(db, ten, tk):
    """Camp trên Facebook có đúng tên này. Trùng tên thì camp đang bật đứng trước."""
    chuan = api_camp._chuan_ten(ten)
    ds = [dict(r) for r in db.execute('SELECT id,ten,tk,tk_id,bat FROM fb_camp') if api_camp._chuan_ten(r['ten']) == chuan]
    dung = [r for r in ds if r['tk'] == tk] or ds
    return sorted(dung, key=lambda r: (-r['bat'], -int(r['id']) if r['id'].isdigit() else 0))


def _mot_camp(db, ten, tk):
    ds = _tim_camp(db, ten, tk)
    bat = [r for r in ds if r['bat']]
    return (bat[0] if len(bat) == 1 else ds[0] if len(ds) == 1 else None), ds


def _kiem_tran(ch, ns, viec):
    if ns > ch['tran']:
        raise Loi(f"{viec} thì camp này chạy {core.tien(ns)}/ngày, vượt mức cao nhất {core.tien(ch['tran'])}. Hạ ngân sách trước, hoặc nhờ quản lý nâng mức")


# ---------- Trạng thái, mở quyền ----------
def _dong_lenh(r):
    r = dict(r)
    ts, b = json.loads(r.pop('tham_so')), json.loads(r.pop('buoc'))
    doi = json.loads(r.pop('doi'))
    dut = r['tt'] in ('cho', 'dang') and r['id'] not in _dang
    if dut:
        r.update(tt='hong', loi='Việc bị ngắt giữa chừng. ' + ('Bấm Làm tiếp để chạy nốt' if r['loai'] == 'nhan_ban' else 'Mở camp để xem trạng thái thật'))
    r['xong_buoc'] = len(b.get('nhom', {})) + len(b.get('bai', {})) + bool(b.get('goc'))
    r['tong_buoc'] = b.get('tong', 0)
    r['ngan_sach'], r['chay'], r['ngay'] = ts.get('ngan_sach'), ts.get('chay'), ts.get('ngay')
    r['doi'] = [dict(ten=d['ten'], cu=d['cu'], moi=d['moi']) for d in doi]
    r['lai'] = r['loai'] != 'nhan_ban' and r['tt'] == 'xong' and not r['hoan_tac'] and r['luc'] > ads_that._sau(-86400)
    r['tiep'] = r['loai'] == 'nhan_ban' and r['tt'] == 'hong'
    return r


@route('GET', GOC + '/trang_thai', quyen='ms_camp')
def trang_thai(x):
    db, ch, tk = x.db, _ch(x.db), cau_hinh(x.db, 'ads_that').get('tk', [])
    ds = [_dong_lenh(r) for r in db.execute('SELECT l.*, u.name nguoi FROM fb_lenh l LEFT JOIN users u ON u.id=l.user_id ORDER BY l.id DESC LIMIT 60')]
    ten, khoa = ads_that.ten_tk(tk), bool(lay_khoa(fb.NGUON))
    return dict(bat=bool(ch['bat'] and khoa), duoc=_duoc_bam(x, ch), mo=x.co(QUYEN_MO), mo_tien=x.co('cd_tien'), co_khoa=khoa, ai=ch['ai'], tran=ch['tran'], it_nhat=IT_NHAT,
                tk=[dict(id=t['id'], ten=ten[t['id']], chon=t['id'] in ch['tk']) for t in tk], ds=ds, dang=sum(r['tt'] in ('cho', 'dang') for r in ds))


@route('POST', GOC + '/cai_dat', quyen=QUYEN_MO)
def cai_dat(x):
    """Mở hoặc khóa phần điều khiển. Mở thì hỏi Facebook xem khóa có quyền sửa không."""
    b, cu = x.body, _ch(x.db)
    if not b.get('bat'):
        ghi_cau_hinh(x.db, 'fb_lenh', {**cu, 'bat': False})
        nhat_ky(x.db, x.user['id'], 'Điều khiển Facebook', 'Khóa')
        return dict(ok=True)
    quyen.can_tien(x)  # khóa lại thì không cần: dừng tiêu tiền lúc nào cũng được
    khoa, co = lay_khoa(fb.NGUON), {t['id'] for t in cau_hinh(x.db, 'ads_that').get('tk', [])}
    if not khoa:
        raise Loi('Chưa có khóa Facebook. Nối ở màn Ads từ POS, Facebook trước')
    tk = [i for i in dict.fromkeys(map(str, b.get('tk') if isinstance(b.get('tk'), list) else [])) if i in co]
    if not tk:
        raise Loi('Chọn ít nhất một tài khoản quảng cáo')
    ai, tran = b.get('ai') or cu['ai'], doc_int(b.get('tran') or cu['tran'], 'Mức cao nhất cho một camp', IT_NHAT, TRAN_CAO)
    if ai not in ('quan_ly', 'camp'):
        raise Loi('Chưa chọn ai được bấm')
    goi = fb.GoiLenh(khoa, 15)
    with ngoai_khoa():
        try:
            q = goi.quyen()
        except fb.LoiFacebook as e:
            raise _loi_fb(e)
    if q and not q.get('ads_management'):
        raise Loi('Khóa Facebook đang dùng chỉ xem được số, chưa có quyền ads_management. Tạo khóa mới có thêm quyền này, dán lại ở màn Ads từ POS, Facebook rồi mở lại')
    ghi_cau_hinh(x.db, 'fb_lenh', dict(bat=True, tk=tk, tran=tran, ai=ai))
    nhat_ky(x.db, x.user['id'], 'Điều khiển Facebook', f'Mở cho {len(tk)} tài khoản, mỗi camp tối đa {core.tien(tran)}/ngày')
    return dict(ok=True, chac=bool(q))


@route('GET', GOC + '/quyen_trang', quyen=QUYEN_MO)
def quyen_trang(x):
    """Khóa có chạy quảng cáo được cho từng Page mà các nhóm đang bật dùng không. Chỉ đọc Facebook."""
    ch, khoa = _ch(x.db), lay_khoa(fb.NGUON)
    if not khoa:
        raise Loi('Chưa có khóa Facebook. Nối ở màn Ads từ POS, Facebook trước')
    goi, dung, het = fb.GoiLenh(khoa, 40), {}, ch['tk'] or [t['id'] for t in cau_hinh(x.db, 'ads_that').get('tk', [])]
    try:
        with core.nha_doc(x.db):
            q, ds = goi.quyen(), goi.trang()
            ai = str(goi.get('/me', fields='id,name').get('name') or '')[:120]
            for tk in het:
                for g in goi.het_trang(f'/act_{tk}/adsets', fields='id,promoted_object', effective_status='["ACTIVE"]', limit=200):
                    p = g.get('promoted_object') if isinstance(g.get('promoted_object'), dict) else {}
                    if str(p.get('page_id') or '').isdigit():
                        dung[str(p['page_id'])] = dung.get(str(p['page_id']), 0) + 1
            ten = {}
            for p in dung:
                try:
                    ten[p] = ds[p]['ten'] if p in ds else str(goi.get('/' + p, fields='name').get('name') or p)
                except fb.LoiFacebook as e:
                    if e.tam:
                        raise
                    ten[p] = p
    except fb.LoiFacebook as e:
        raise _loi_fb(e)
    return dict(ai=ai, thieu=[k for k in ('ads_management', *fb.QUYEN_TRANG) if q and not q.get(k)], ro=bool(q),
                trang=sorted((dict(id=p, ten=ten[p], nhom=n, duoc=bool(ds.get(p, {}).get('duoc'))) for p, n in dung.items()), key=lambda r: (r['duoc'], -r['nhom'])))


# ---------- Xem một camp ----------
@route('GET', GOC + '/cay', quyen='ms_camp')
def cay(x):
    """Trạng thái thật của một camp, từng nhóm, từng bài, kèm kết quả 7 ngày. Trùng tên thì trả danh sách để chọn."""
    db, ch, id_ = x.db, _mo(x), str(x.q.get('id') or '')
    if not id_:
        c, ds = _mot_camp(db, chuoi(x.q.get('camp'), 300), chuoi(x.q.get('tk'), 80))
        if not ds:
            raise Loi('Chưa thấy camp này trong số lấy từ Facebook. Vào Ads từ POS, Facebook bấm lấy số Facebook rồi thử lại', 404)
        if not c:
            return dict(chon=[dict(id=r['id'], ten=r['ten'], tk=r['tk'], bat=bool(r['bat'])) for r in ds])
        id_ = c['id']
    goi = fb.GoiLenh(lay_khoa(fb.NGUON), 25)
    try:
        with core.nha_doc(db):
            d, nhom, bai = _doc_cay(goi, _so_id(id_), ch)
    except fb.LoiFacebook as e:
        raise _loi_fb(e)
    n, so = nguong(db), _so_bai(db, 'c.id=?', (id_,), cong_ngay(hom_nay(), -6), hom_nay())
    cua = {}
    for a in bai:
        cua.setdefault(str(a.get('adset_id')), []).append(dict(id=a['id'], ten=a.get('name') or a['id'], bat=_bat(a), tt=a.get('effective_status') or '', **_gop([so.get(a['id'], TRONG)], n)))
    ns, abo = _ngan_sach_camp(d, nhom)
    xep = lambda r: (not r['bat'], -(r['dt'] or 0), -r['chi'])  # noqa: E731
    return dict(id=id_, ten=d.get('name') or id_, tk_id=str(d['account_id']), bat=_bat(d), tt=d.get('effective_status') or '', ngan_sach=ns, abo=abo, tron_doi=bool(fb.so(d.get('lifetime_budget'))) or any(fb.so(g.get('lifetime_budget')) for g in nhom),
                tran=ch['tran'], **_gop(list(so.values()), n),
                nhom=sorted((dict(id=g['id'], ten=g.get('name') or g['id'], bat=_bat(g), tt=g.get('effective_status') or '', ngan_sach=_ns(g), bai=sorted(cua.get(g['id'], []), key=xep),
                                  **_gop([so.get(a['id'], TRONG) for a in cua.get(g['id'], [])], n)) for g in nhom), key=xep))


# ---------- Bật, tắt, đổi ngân sách ----------
def _chu(v):
    return ' '.join(unicodedata.normalize('NFC', str(v or '')).split())


def _nhu(d, moi):
    """Trên Facebook đã đúng như muốn chưa."""
    return all(fb.so(d.get(k)) == v if k == 'daily_budget' else _chu(d.get(k)) == _chu(v) for k, v in moi.items())


def _cho(giay):
    time.sleep(giay if fb.goc().startswith('https:') else 0)


def _sua(goi, id_, moi, kien=False):
    """Sửa một đối tượng rồi đọc lại. Facebook đã nhận thì chỉ đọc lại, không gửi nữa; không rõ lệnh đã tới chưa thì đọc trước, chưa đổi mới gửi thêm.
    kien: chờ được 30 giây, chỉ dùng ở luồng nền."""
    nhan = ngo = False
    for lan in range(4):
        if not nhan:
            try:
                goi.post('/' + id_, **moi)
                nhan = True
            except fb.LoiFacebook as e:
                if kien and e.loai == 'cho_30' and lan < 3:
                    _cho(NGHI)
                    continue
                if not e.mo_ho and not (ngo and e.loai == 'cho_30'):  # bị chặn 30 giây ngay sau lệnh không rõ: có thể chính lệnh đó đã chạy
                    raise
                ngo = True
        try:
            if _nhu(goi.get('/' + id_, fields=','.join(moi)), moi):
                return
        except fb.LoiFacebook:
            raise fb.LoiFacebook('Đã gửi lệnh nhưng chưa đọc lại được để biết Facebook đổi chưa. Mở camp xem trạng thái thật', tam=True, mo_ho=True) from None
        _cho(2)
    raise fb.LoiFacebook('Đã gửi lệnh nhưng Facebook chưa đổi. Mở camp xem lại sau ít phút', tam=True, mo_ho=True)


def _chia(cu, moi):
    """Chia số tiền `moi` theo tỷ lệ `cu`: tròn nghìn, không phần nào dưới mức thấp nhất, cộng lại đúng `moi`."""
    if moi < IT_NHAT * len(cu):
        raise Loi(f'Chia cho {len(cu)} nhóm thì có nhóm dưới {core.tien(IT_NHAT)}. Tắt bớt nhóm hoặc đặt cao hơn')
    cu, san = cu if sum(cu) else [1] * len(cu), set()
    while True:  # nhóm nào chia ra quá thấp thì giữ ở mức thấp nhất, phần còn lại chia tiếp cho các nhóm khác
        con, tong = moi - IT_NHAT * len(san), sum(v for i, v in enumerate(cu) if i not in san)
        phan = [IT_NHAT if i in san else v * con // tong // 1000 * 1000 for i, v in enumerate(cu)]
        thap = {i for i, v in enumerate(phan) if v < IT_NHAT}
        if not thap:
            break
        san |= thap
        if len(san) == len(cu):
            phan = [IT_NHAT] * len(cu)
            break
    lon = max(range(len(cu)), key=lambda i: (phan[i], cu[i]))
    phan[lon] += moi - sum(phan)
    return phan


def _chia_ns(nhom, moi):
    """ABO: chia ngân sách mới cho các nhóm đang bật theo tỷ lệ cũ, tròn nghìn, cộng lại đúng số đã nhập."""
    bat = [g for g in nhom if _bat(g) and _ns(g)]
    if not bat:
        raise Loi('Camp này chưa có nhóm nào đang bật và có ngân sách ngày')
    return [(g, p) for g, p in zip(bat, _chia([_ns(g) for g in bat], moi)) if p != _ns(g)]


def _ghi_noi_bo(db, cap, id_, moi):
    """Chép trạng thái mới vào số của CRM để các màn khác thấy ngay, không chờ lượt lấy số sau."""
    bang = {'camp': 'fb_camp', 'nhom': 'fb_nhom'}.get(cap)
    if bang and 'status' in moi:
        db.execute(f'UPDATE {bang} SET bat=? WHERE id=?', (int(moi['status'] == 'ACTIVE'), id_))
    if bang and 'daily_budget' in moi:
        db.execute(f'UPDATE {bang} SET ngan_sach=? WHERE id=?', (moi['daily_budget'], id_))


def _lam_doi(x, goi, dong, doi):
    """Ghi lệnh, gửi từng thay đổi, ghi kết quả. doi: [dict(cap, id, ten, cu, moi)]. Trả dòng lệnh."""
    db = x.db
    if one(db.execute('SELECT 1 FROM fb_lenh WHERE ma=?', (dong['ma'],))):
        raise Loi('Lệnh này đã gửi rồi, xem ở Lịch sử lệnh', 409)
    if any(r[0] in _dang for r in db.execute("SELECT id FROM fb_lenh WHERE doi_tuong=? AND tt='dang' AND loai<>'nhan_ban'", (dong['doi_tuong'],))):
        raise Loi('Đang có một lệnh khác chạy cho mục này. Đợi vài giây rồi tải lại', 409)
    lid = int(core.chen(db, 'fb_lenh', {**dong, 'doi': json.dumps(doi, ensure_ascii=False), 'tt': 'dang', 'user_id': x.user['id'], 'luc': bay_gio()}))
    _dang.add(lid)
    db.commit()
    xong, loi = [], None
    try:
        with ngoai_khoa():
            try:
                for d in doi:
                    _sua(goi, d['id'], d['moi'])
                    xong.append(d)
            except fb.LoiFacebook as e:
                loi = e
        for d in xong:
            _ghi_noi_bo(db, d['cap'], d['id'], d['moi'])
        dang_do = f'Mới đổi được {len(xong)}/{len(doi)} nhóm. ' if xong and loi else ''
        core.sua(db, 'fb_lenh', lid, dict(tt='hong' if loi else 'xong', loi=dang_do + loi.msg if loi else '', xong_luc=bay_gio()))
        nhat_ky(db, x.user['id'], 'Lệnh Facebook' + (' chưa được' if loi else ''), f"{_ta(dong['loai'], doi)}: {dong['ten']}")
        db.commit()  # lệnh đã chạy thật, có báo lỗi phía sau cũng không được mất dòng ghi
    finally:
        _dang.discard(lid)
    if loi:
        raise Loi(dang_do + loi.msg, 502 if loi.tam else 400)
    return lid


def _ta(loai, doi):
    tong = lambda k: core.tien(sum(d[k].get('daily_budget', 0) for d in doi))  # noqa: E731
    return {'bat': 'Bật', 'tat': 'Tắt'}.get(loai) or f"Ngân sách {tong('cu')} thành {tong('moi')}"


def _camp_cua(goi, cap, id_, ch):
    """Mã camp chứa đối tượng này, hỏi Facebook."""
    if cap == 'camp':
        return id_
    with ngoai_khoa():
        try:
            return str(_doc(goi, cap, id_, ch).get('campaign_id') or '')
        except fb.LoiFacebook as e:
            raise _loi_fb(e)


@route('POST', GOC + '/lenh', quyen='ms_camp')
def lenh(x):
    """viec: bat | tat | ngan_sach. thay: trạng thái người bấm đang nhìn (bat, ngan_sach), khác Facebook thì dừng."""
    b, ch = x.body, _mo(x)
    cap, id_, viec, thay, ma = b.get('cap'), _so_id(b.get('id')), b.get('viec'), b.get('thay') if isinstance(b.get('thay'), dict) else {}, _ma_lenh(b)
    if cap not in CAP or viec not in ('bat', 'tat', 'ngan_sach') or (viec == 'ngan_sach' and cap == 'bai'):
        raise Loi('Lệnh chưa đúng')
    if viec == 'ngan_sach':
        _ngan_sach(b.get('ngan_sach'), ch)  # số gõ sai thì báo ngay, khỏi hỏi Facebook
    goi = fb.GoiLenh(lay_khoa(fb.NGUON), 40)
    with giu_camp.giu('' if viec == 'tat' or cap == 'bai' else _camp_cua(goi, cap, id_, ch)):  # tắt thì chạy ngay, không xếp hàng
        return _ra_lenh(x, _mo(x), goi, cap, id_, viec, thay, ma)


def _ra_lenh(x, ch, goi, cap, id_, viec, thay, ma):
    """Đọc Facebook, xét mức cao nhất rồi gửi. Lệnh làm camp tiêu thêm thì nơi gọi đang giữ chỗ camp đó."""
    b, db, nhom = x.body, x.db, []
    moi = _ngan_sach(b.get('ngan_sach'), ch) if viec == 'ngan_sach' else None
    with ngoai_khoa():
        try:
            d = _doc(goi, cap, id_, ch)
            if (cap == 'camp' and not _ns(d)) or (cap == 'nhom' and _ns(d) and viec != 'tat'):  # nhóm ABO: cần cả camp để tính tổng
                nhom = [g for g in goi.het_trang(f"/{id_ if cap == 'camp' else d['campaign_id']}/adsets", fields=COT_NHOM, limit=100) if _hien(g)]
        except fb.LoiFacebook as e:
            raise _loi_fb(e)
    ten, khac = str(d.get('name') or id_), sum(_ns(g) for g in nhom if _bat(g) and g['id'] != id_)  # khac: các nhóm khác đang bật cùng camp
    if viec == 'ngan_sach' and 'bat' in thay and bool(thay['bat']) != _bat(d):
        raise Loi(f"{CAP[cap]} này trên Facebook đang {'bật' if _bat(d) else 'tắt'}, khác trạng thái bạn đang thấy. Tải lại, xem rồi bấm lần nữa", 409)
    if viec == 'ngan_sach':
        cu = _ngan_sach_camp(d, nhom)[0] if cap == 'camp' else _ns(d)
        if fb.so(d.get('lifetime_budget')) or (cap == 'camp' and any(fb.so(g.get('lifetime_budget')) for g in nhom)):
            raise Loi(f'{CAP[cap]} này đặt ngân sách trọn đời, chỉ chỉnh được trên Facebook')
        if cap == 'nhom' and not cu:
            raise Loi('Ngân sách đang đặt ở camp, hãy đổi ở camp')
        if 'ngan_sach' in thay and fb.so(thay['ngan_sach']) != cu:
            raise Loi(f'Ngân sách trên Facebook đang là {core.tien(cu)}, khác số bạn đang thấy. Đã tải lại, xem rồi bấm lần nữa', 409)
        if cu == moi:
            raise Loi(f'Ngân sách đang đúng {core.tien(moi)} rồi')
        if cap == 'nhom' and _bat(d) and moi > cu:
            _kiem_tran(ch, khac + moi, 'Đổi xong')
        doi = [dict(cap='nhom', id=g['id'], ten=g.get('name') or '', cu=dict(daily_budget=_ns(g)), moi=dict(daily_budget=p)) for g, p in _chia_ns(nhom, moi)] if cap == 'camp' and not _ns(d) \
            else [dict(cap=cap, id=id_, ten=ten, cu=dict(daily_budget=cu), moi=dict(daily_budget=moi))]
    else:
        tt = 'ACTIVE' if viec == 'bat' else 'PAUSED'
        if d.get('status') == tt:
            raise Loi(f"{CAP[cap]} này đang {'bật' if viec == 'bat' else 'tắt'} sẵn rồi", 409)
        if viec == 'bat' and cap != 'bai':
            if fb.so(d.get('lifetime_budget')) or (cap == 'camp' and any(_bat(g) and fb.so(g.get('lifetime_budget')) for g in nhom)):
                raise Loi(f'{CAP[cap]} này đặt ngân sách trọn đời, CRM không so được với mức cao nhất. Bật trên Facebook')
            ns = _ngan_sach_camp(d, nhom)[0] if cap == 'camp' else _ns(d)
            if 'ngan_sach' in thay and fb.so(thay['ngan_sach']) != ns:
                raise Loi(f'Ngân sách trên Facebook đang là {core.tien(ns)}, khác số bạn đang thấy. Tải lại, xem rồi bấm lần nữa', 409)
            _kiem_tran(ch, ns + (khac if cap == 'nhom' and ns else 0), 'Bật lên')
        doi = [dict(cap=cap, id=id_, ten=ten, cu=dict(status=str(d.get('status') or 'PAUSED')), moi=dict(status=tt))]
    lid = _lam_doi(x, goi, dict(ma=ma, loai=viec, cap=cap, doi_tuong=id_, ten=ten, tk_id=str(d['account_id'])), doi)
    v = b.get('danh_dau') if cap == 'camp' and isinstance(b.get('danh_dau'), dict) else None
    if v and v.get('hanh_dong') in api_camp.LENH:  # bấm từ bảng Quyết định: đánh dấu đã làm để sau đo lại
        api_camp.ghi_da_lam(db, chuoi(v.get('camp'), 300), chuoi(v.get('tk'), 80), v['hanh_dong'], 1, x.user['id'])
        core.sua(db, 'fb_lenh', lid, dict(tham_so=json.dumps(dict(danh_dau=[core.hom_nay(), chuoi(v.get('camp'), 300), chuoi(v.get('tk'), 80), v['hanh_dong']]), ensure_ascii=False)))
    return dict(id=lid, ta=_ta(viec, doi))


def _lenh_lai(db, id_):
    """Lệnh còn hoàn tác được."""
    r = one(db.execute('SELECT * FROM fb_lenh WHERE id=?', (doc_int(id_, 'Lệnh', 1, 10**12),)))
    if not r or not _dong_lenh({**r, 'nguoi': ''})['lai']:
        raise Loi('Lệnh này không hoàn tác được nữa', 409)
    return r


@route('POST', GOC + '/hoan_tac', quyen='ms_camp')
def hoan_tac(x):
    ch, r, goi = _mo(x), _lenh_lai(x.db, x.body.get('id')), fb.GoiLenh(lay_khoa(fb.NGUON), 40)
    with giu_camp.giu('' if r['cap'] == 'bai' or r['loai'] == 'bat' else _camp_cua(goi, r['cap'], r['doi_tuong'], ch)):
        return _tra_lai(x, _mo(x), goi, _lenh_lai(x.db, r['id']))


def _tra_lai(x, ch, goi, r):
    """Trả đối tượng về như trước lệnh r."""
    db, cu = x.db, json.loads(r['doi'])
    with ngoai_khoa():
        try:
            con, tong = [], 0
            for d in cu:
                nay = _doc(goi, d['cap'], d['id'], ch)
                if _nhu(nay, d['moi']):
                    con.append(d)
                elif not _nhu(nay, d['cu']):  # đã về số cũ là lần hoàn tác trước đứt giữa chừng: làm nốt phần còn lại
                    raise Loi('Sau lệnh này đã có người đổi tiếp trên Facebook, nên không tự trả lại được', 409)
            ns = lambda k: sum(d[k].get('daily_budget', 0) for d in cu)  # noqa: E731
            if r['cap'] != 'bai' and (r['loai'] == 'tat' or ns('cu') > ns('moi')):  # trả lại mà tiêu nhiều hơn thì cũng không được vượt mức cao nhất
                goc = _doc(goi, r['cap'], r['doi_tuong'], ch)
                camp = goc if r['cap'] == 'camp' else _doc(goi, 'camp', str(goc['campaign_id']), ch)
                if _ns(camp):
                    tong = next((d['cu']['daily_budget'] for d in cu if d['id'] == camp['id'] and 'daily_budget' in d['cu']), _ns(camp))
                else:
                    ve = {d['id']: d['cu'] for d in cu}
                    nhom = [{**g, **ve.get(g['id'], {})} for g in goi.het_trang(f"/{camp['id']}/adsets", fields=COT_NHOM, limit=100) if _hien(g)]
                    tong = sum(_ns(g) for g in nhom if _bat(g))
        except fb.LoiFacebook as e:
            raise _loi_fb(e)
    if not con:
        raise Loi('Trên Facebook đã về như trước lệnh này rồi', 409)
    _kiem_tran(ch, tong, 'Trả lại')
    if one(db.execute('SELECT 1 FROM fb_lenh WHERE id=? AND hoan_tac IS NOT NULL', (r['id'],))):  # hai người bấm cùng lúc
        raise Loi('Lệnh này không hoàn tác được nữa', 409)
    doi = [{**d, 'cu': d['moi'], 'moi': d['cu']} for d in con]
    lid = _lam_doi(x, goi, dict(ma=_ma_lenh(x.body), loai={'bat': 'tat', 'tat': 'bat'}.get(r['loai'], r['loai']), cap=r['cap'], doi_tuong=r['doi_tuong'], ten=r['ten'], tk_id=r['tk_id']), doi)
    db.execute('UPDATE fb_lenh SET hoan_tac=? WHERE id=?', (lid, r['id']))
    if dau := json.loads(r['tham_so']).get('danh_dau'):  # trả lại rồi thì không còn là đã làm, kẻo lần đo sau tính nhầm
        db.execute('UPDATE camp_lenh SET da_lam=0 WHERE ngay=? AND camp=? AND tk=? AND hanh_dong=?', dau)
    return dict(id=lid)


# ---------- Nhân bản ----------
class _Dung(Exception):
    """Dừng việc nền với lời cho người dùng."""


def _luu(lid, **d):
    with pc._ghi() as db:
        core.sua(db, 'fb_lenh', lid, d)


def _chep(goi, duong, khoa_ra, tim, tiep, **d):
    """Một lần nhân bản. Mất kết nối giữa chừng, hoặc đang làm tiếp việc đứt (tiep), thì tìm bản sao trên Facebook trước, không gửi bừa lần hai."""
    for lan in range(4):
        co = tim() if lan or tiep else ''
        if co:
            return co
        try:
            kq = goi.post(duong, **d)
            i = str(kq.get(khoa_ra) or '')
            if i.isdigit():
                return i
            co = tim()
            if co:
                return co
            raise _Dung('Facebook nhận lệnh nhân bản nhưng không trả mã bản mới. Mở Facebook kiểm tra trước khi làm tiếp')
        except fb.LoiFacebook as e:
            if not (e.mo_ho or e.loai == 'cho_30') or lan == 3:
                raise
            _cho(NGHI if e.loai == 'cho_30' else 8)
    raise _Dung('Facebook chưa nhận lệnh nhân bản')


def _sao_cua(goi, duong, cot, goc, bo=(), duoi=''):
    """ID bản sao của `goc` nằm ở `duong`, hoặc ''."""
    for r in goi.het_trang(duong, fields=f'id,name,{cot}', limit=200):
        if str(r['id']) not in bo and str(r.get(cot) or ('' if not duoi else goc)) == goc and _chu(r.get('name')).endswith(_chu(duoi)):
            return str(r['id'])
    return ''


def _hen(ts):
    if ts['chay'] != 'hen':
        return {}
    if ts['ngay'] <= hom_nay():  # làm tiếp sau khi đã qua giờ hẹn thì chạy ngay khi bật
        return {}
    return dict(start_time=ts['ngay'] + 'T00:00:00+0700')


KHONG_DOI_TEN = {'rename_strategy': 'NO_RENAME'}


def _bai_ten(goi, nhom, ten, bo):
    """ID bài đúng tên này trong nhóm, bỏ những bài đã biết. Dùng khi không rõ lệnh tạo bài đã tới Facebook chưa."""
    return next((str(a['id']) for a in goi.het_trang(f'/{nhom}/ads', fields='id,name', limit=200) if str(a['id']) not in bo and _chu(a.get('name')) == _chu(ten)), '')


def _tao_bai(goi, ts, b, k, nhom, ten, tt, bo):
    goc = b['mau_bai'][k]['mau'].get('chep')
    if goc:  # mọi cách dựng mẫu đều bị từ chối: để Facebook tự sao chép bài gốc
        duoi = re.search(r' CRM\d+$', ten)[0] if k == ':goc' else ''
        doi = dict(rename_strategy='ONLY_TOP_LEVEL_RENAME', rename_suffix=duoi) if duoi else KHONG_DOI_TEN
        return _chep(goi, f'/{goc}/copies', 'copied_ad_id', lambda: _sao_cua(goi, f'/{nhom}/ads', 'source_ad_id', goc, (goc, *bo), duoi), b['tiep'], adset_id=nhom, status_option=tt, rename_options=doi)
    return _chep(goi, f"/act_{ts['tk_id']}/ads", 'id', lambda: _bai_ten(goi, nhom, ten, bo), b['tiep'], name=ten, adset_id=nhom, creative=b['mau_bai'][k]['mau'], status=tt)


def _thu(goi, ts, nhom, ten, mau):
    """Nhờ Facebook kiểm một bài mà không tạo. Trả lỗi, hoặc None là được."""
    for lan in range(3):
        try:
            goi.post(f"/act_{ts['tk_id']}/ads", name=ten, adset_id=nhom, creative=mau, status='PAUSED', execution_options=fb.CHI_KIEM)
            return None
        except fb.LoiFacebook as e:
            if not (e.tam and e.loai in ('cho_30', 'su_co', 'mang')) or lan == 2:
                if e.tam or e.khoa or e.loai == 'gioi_han':
                    raise
                return e
            _cho(NGHI if e.loai == 'cho_30' else 8)


def _chon_mau(goi, ts, b, nhom, ten, ds):
    """Thử lần lượt các cách dựng mẫu, trả (cách Facebook nhận, None) hoặc (None, lỗi đầu tiên). Ghi lại từng cách bị từ chối để lần sau khỏi đoán."""
    dau = None
    for mau in ds:
        loi = _thu(goi, ts, nhom, ten, mau)
        if not loi:
            return mau, None
        b.setdefault('da_thu', []).append(dict(bai=ten[:80], mau='+'.join(mau), loi=loi.msg[:300]))
        del b['da_thu'][:-12]
        dau = dau or loi
        if loi.loai != 'khac':  # thiếu quyền, sai Page: đổi cách dựng mẫu cũng không qua
            return None, loi
    return None, dau


def _mau_bai_viet(goi, nhom, bv, nho):
    """Các cách chạy một bài viết có sẵn trong nhóm. Nhóm nhận tin nhắn thì bài phải mang theo nút nhắn tin, thiếu là Facebook báo mẫu không hợp mục tiêu."""
    if nhom not in nho:
        nho[nhom] = fb.nut_nhan(str(goi.get('/' + nhom, fields='id,destination_type').get('destination_type') or ''))
    return ([dict(object_story_id=bv, call_to_action=nho[nhom])] if nho[nhom] else []) + [dict(object_story_id=bv)]


def _kiem_truoc(goi, r, ts, b, luu):
    """Chọn mẫu quảng cáo cho từng bài và nhờ Facebook kiểm hết trước khi tạo thứ đầu tiên."""
    cho = [(':goc', ts['dich'], r['doi_tuong'])] if r['cap'] == 'bai' else [(f'{_khoa(g)}:{a}', g['id'], a) for g in ts['nhom'] for a in g['bai']]
    da, nho = b.setdefault('mau_bai', {}), {}
    for k, nhom, a in cho:
        if k in da or k in b['bai'] or (r['cap'] == 'bai' and b.get('goc')):
            continue
        d = goi.get('/' + a, fields='id,name,creative{id,object_story_id,effective_object_story_id}')
        m = d.get('creative') if isinstance(d.get('creative'), dict) else {}
        ten, bv = str(d.get('name') or a), str(m.get('object_story_id') or m.get('effective_object_story_id') or '')
        b['trang'] = bv.split('_')[0]
        if not (m.get('id') or bv):
            raise _Dung(f'Không đọc được mẫu quảng cáo của bài {ten}')
        mau, loi = _chon_mau(goi, ts, b, nhom, ten, [{'creative_id': str(m['id'])}] if m.get('id') else [])
        if not mau and bv and (not loi or loi.loai == 'khac'):
            mau, loi2 = _chon_mau(goi, ts, b, nhom, ten, _mau_bai_viet(goi, nhom, bv, nho))
            loi = loi2 if loi2 and loi2.loai != 'khac' else loi or loi2
        if not mau and loi.loai == 'khac':
            mau = dict(chep=a)
        if not mau:
            luu()
            raise _Dung(f'Bài {ten}: {_vi_sao(goi, loi, bv.split("_")[0])}')
        da[k] = dict(ten=ten, mau=mau)
        luu()
    for g in ts['nhom'] if ts.get('bai_viet') else []:
        k = 'bv:' + g['id']
        if k in da or k in b['bai']:
            continue
        mau, loi = _chon_mau(goi, ts, b, g['id'], ts['ten'], _mau_bai_viet(goi, g['id'], ts['bai_viet'], nho))
        if not mau:
            luu()
            raise _Dung('Bài viết trên Page: ' + _vi_sao(goi, loi, ts['bai_viet'].split('_')[0]))
        da[k] = dict(ten='', mau=mau)
        luu()
    b['kiem_xong'] = True
    luu()


def _vi_sao(goi, e, trang):
    """Lời Facebook về Page hay sai chỗ: khóa chưa được giao Page thì có khi lại báo bài viết không thuộc Page. Xem quyền thật của khóa rồi nói đúng việc phải làm."""
    if not trang.isdigit() or e.khoa or e.tam:
        return e.msg
    try:
        ds, q = goi.trang(), goi.quyen()
    except fb.LoiFacebook:
        ds, q = {}, {}
    if ds.get(trang, {}).get('duoc'):
        return e.msg
    if e.loai not in ('quyen_trang', 'quyen') and not ds:
        return e.msg
    try:
        ten = ds[trang]['ten'] if trang in ds else str(goi.get('/' + trang, fields='name').get('name') or trang)
    except fb.LoiFacebook:
        ten = trang
    thieu = [k for k in fb.QUYEN_TRANG if q and not q.get(k)]
    return f'Khóa Facebook trong CRM chưa được chạy quảng cáo cho Page "{ten}"' + (f'. Khóa còn thiếu quyền {", ".join(thieu)}' if thieu else '') + '. Bấm Thiết lập quyền, Kiểm tra quyền Page để xem cách sửa, sửa xong bấm Làm tiếp'


def _khoa(g):
    """Khóa nhớ tiến độ của một nhóm. Tách mỗi bài một nhóm thì một nhóm gốc ra nhiều nhóm mới, nên không dùng ID nhóm gốc được."""
    return g.get('khoa') or g['id']


def _chep_nhom(goi, lid, ts, b, g, camp, moi_camp, luu):
    """Nhân bản một nhóm cùng các bài đã chọn sang camp `camp`. Nhóm và bài để bật sẵn khi nằm trong camp mới còn đang tắt."""
    gid, goc = _khoa(g), g['id']
    if gid not in b['nhom']:
        duoi = '' if moi_camp else f' CRM{lid}'
        doi_ten = KHONG_DOI_TEN if moi_camp else dict(rename_strategy='ONLY_TOP_LEVEL_RENAME', rename_suffix=duoi)
        b['nhom'][gid] = _chep(goi, f'/{goc}/copies', 'copied_adset_id', lambda: _sao_cua(goi, f'/{camp}/adsets', 'source_adset_id', goc, (goc, *b['nhom'].values()), duoi), b['tiep'],
                               campaign_id=camp, deep_copy=False, status_option='ACTIVE' if moi_camp else 'PAUSED', rename_options=doi_ten, **_hen(ts))
        luu()
    moi = b['nhom'][gid]
    ten, sua = g.get('ten_moi') if moi_camp else ts['ten'], {}
    if g.get('ngan_moi'):
        sua['daily_budget'] = g['ngan_moi']
    if ten:
        sua['name'] = ten
    if sua and moi not in b['ngan']:
        _sua(goi, moi, sua, kien=True)
        b['ngan'].append(moi)
        luu()
    for a in g['bai']:
        k = f'{gid}:{a}'
        if k not in b['bai']:
            b['bai'][k] = _tao_bai(goi, ts, b, k, moi, b['mau_bai'][k]['ten'], 'ACTIVE', tuple(b['bai'].values()))
            luu()
    if ts.get('bai_viet') and 'bv:' + gid not in b['bai']:
        ten_bai = f"{ts['ten'][:80].strip()} CRM{lid}"
        b['bai']['bv:' + gid] = _tao_bai(goi, ts, b, 'bv:' + gid, moi, ten_bai, 'ACTIVE', tuple(b['bai'].values()))
        luu()
    return moi


def _soat(goi, camp, ts, so_nhom, so_bai):
    """Đọc lại camp mới: đủ nhóm, đủ bài, đúng ngân sách mới được coi là xong."""
    d = goi.get('/' + camp, fields=COT_CAMP)
    nhom = [g for g in goi.het_trang(f'/{camp}/adsets', fields=COT_NHOM, limit=100) if _hien(g)]
    bai = [a for a in goi.het_trang(f'/{camp}/ads', fields=COT_BAI, limit=200) if _hien(a)]
    ns = _ngan_sach_camp(d, nhom)[0]
    if len(nhom) != so_nhom or len(bai) != so_bai:
        raise _Dung(f'Camp mới có {len(nhom)}/{so_nhom} nhóm, {len(bai)}/{so_bai} bài. Mở Facebook kiểm tra trước khi bật')
    if ns != ts['ngan_sach']:
        raise _Dung(f"Camp mới đang đặt {core.tien(ns)}/ngày, khác {core.tien(ts['ngan_sach'])} đã chọn. Sửa lại trước khi bật")


def _lech_duyet(db, r, ts):
    """Vì sao việc này không còn đúng lời duyệt của dòng kế hoạch, '' là còn đúng. ts['kh']: bốn mục lúc tạo việc."""
    if not r['ke_hoach']:
        return ''
    kh = one(db.execute('SELECT * FROM camp_ke_hoach WHERE id=?', (r['ke_hoach'],)))
    if not kh:
        return 'Dòng kế hoạch của việc này đã bị xóa. Muốn lên camp thì thêm dòng mới và duyệt lại'
    if kh['tt'] != 'duyet':
        return 'Dòng kế hoạch đã đánh dấu đã lên, chạy tiếp là ra hai camp' if kh['tt'] == 'da_len' else 'Dòng kế hoạch đã về chờ duyệt. Sửa dòng về đúng số cũ và duyệt lại rồi mới làm tiếp được'
    chot = ts.get('kh')
    if not chot:  # việc tạo từ bản cũ chưa ghi bốn mục: so với chính camp gốc đã đọc
        c = one(db.execute('SELECT tk,ten FROM fb_camp WHERE id=?', (r['doi_tuong'],)))
        doi_goc = c and kh['kieu'] == 'nb' and api_camp._chuan_ten(c['ten']) != api_camp._chuan_ten(kh['camp_goc'])
        chot = dict(ngan_sach=ts.get('ngan_sach') or 0) | (dict(tk=c['tk']) if c else {}) | (dict(camp_goc=c['ten']) if doi_goc else {})
    doi = api_camp.khac_gi({**kh, **chot}, kh)
    return f"Dòng kế hoạch đã đổi sau khi tạo việc này: {', '.join(doi)}. Sửa dòng về đúng số cũ và duyệt lại rồi mới làm tiếp được" if doi else ''


def _con_mo(r, ts):
    with core.doc() as db:
        ch, lech = _ch(db), _lech_duyet(db, r, ts)
    if not ch['bat'] or r['tk_id'] not in ch['tk']:
        raise _Dung('Điều khiển Facebook đã bị khóa')
    if lech:
        raise _Dung(lech)
    return ch


def _camp_tieu(r, ts, moi):
    """Camp sẽ tiêu thêm khi bật bản mới, '' là không làm tiền của camp nào đổi."""
    return moi if r['cap'] == 'camp' else ts['dich'] if r['cap'] == 'nhom' and ts['abo'] else ''


def _con_trong_muc(goi, r, ts, moi):
    """Ngay trước lúc bật: đọc lại mức cao nhất và tiền thật trên Facebook. Việc nằm chờ lâu thì mức có thể vừa hạ, hoặc việc trước vừa thêm nhóm vào cùng camp."""
    ch, camp = _con_mo(r, ts), _camp_tieu(r, ts, moi)
    if not camp:
        return
    nhom = [g for g in goi.het_trang(f'/{camp}/adsets', fields=COT_NHOM, limit=100) if _hien(g)] if ts['abo'] else []
    ns = sum(_ns(g) for g in nhom if _bat(g) or str(g['id']) == moi) if ts['abo'] else _ns(goi.get('/' + camp, fields=COT_CAMP))
    if ns > ch['tran']:
        raise _Dung(f"Bật lên thì camp này chạy {core.tien(ns)}/ngày, vượt mức cao nhất {core.tien(ch['tran'])}. Hạ ngân sách trên Facebook hoặc nhờ quản lý nâng mức, rồi bấm Làm tiếp")


def _nhan_ban(goi, lid, r, ts, b, luu):
    cap, goc = r['cap'], r['doi_tuong']
    _kiem_truoc(goi, r, ts, b, luu)
    if cap == 'bai':
        moi = b.get('goc') or _tao_bai(goi, ts, b, ':goc', ts['dich'], f"{ts['ten'][:80].strip()} CRM{lid}", 'PAUSED', ())
        b['goc'] = moi
        luu(moi_id=moi)
        _sua(goi, moi, dict(name=ts['ten']), kien=True)
    elif cap == 'nhom':
        moi = b['goc'] = _chep_nhom(goi, lid, ts, b, ts['nhom'][0], ts['dich'], False, luu)
        luu(moi_id=moi)
    else:
        if not b.get('goc'):
            duoi = f' CRM{lid}'
            b['goc'] = _chep(goi, f'/{goc}/copies', 'copied_campaign_id', lambda: _sao_cua(goi, f"/act_{r['tk_id']}/campaigns", 'source_campaign_id', goc, (goc,), duoi), b['tiep'], deep_copy=False, status_option='PAUSED',
                             rename_options=dict(rename_strategy='ONLY_TOP_LEVEL_RENAME', rename_suffix=duoi))
            luu(moi_id=b['goc'])
        moi = b['goc']
        if not b.get('dat'):  # đặt đúng tên, đúng ngân sách ngay khi camp còn rỗng và đang tắt
            _sua(goi, moi, dict(name=ts['ten']) | ({} if ts['abo'] else dict(daily_budget=ts['ngan_sach'])), kien=True)
            b['dat'] = True
            luu()
        for g in ts['nhom']:
            _con_mo(r, ts)
            _chep_nhom(goi, lid, ts, b, g, moi, True, luu)
        _soat(goi, moi, ts, len(ts['nhom']), len(b['bai']))
    if ts['chay'] != 'tat' and not b.get('bat'):
        with giu_camp.giu(_camp_tieu(r, ts, moi), giu_camp.CHO_NEN):  # từ lúc soi mức tới lúc bật xong không ai tăng tiền camp này được
            _con_trong_muc(goi, r, ts, moi)  # việc chạy lâu: quản lý khóa, hạ mức giữa chừng thì không bật
            truoc, b['gui_bat'] = b.get('gui_bat', False), True  # từ đây bản mới có thể đã bật dù chưa đọc lại được
            luu()
            try:
                _sua(goi, moi, dict(status='ACTIVE'), kien=True)
            except fb.LoiFacebook as e:
                b['gui_bat'] = truoc or e.mo_ho  # Facebook từ chối rõ ràng thì chắc chắn chưa bật
                raise
        b['bat'] = True
        luu()
    return moi


def _duoi_loi(b):
    if b.get('bat'):
        return ''
    if not (b.get('goc') or b['nhom']):
        return '' if b.get('kiem_xong') else '. Chưa tạo gì trên Facebook'
    return '. CHÚ Ý: bản mới có thể đã bật, mở Facebook xem ngay' if b.get('gui_bat') else '. Bản mới đang tắt, chưa tiêu tiền'


def _chay(lid):
    try:
        with _viec:
            with core.doc() as db:
                r = one(db.execute('SELECT * FROM fb_lenh WHERE id=?', (lid,)))
            ts, b = json.loads(r['tham_so']), {'nhom': {}, 'bai': {}, 'ngan': [], **json.loads(r['buoc'])}
            b['tong'] = 1 if r['cap'] == 'bai' else len(ts['nhom']) + sum(len(g['bai']) + bool(ts.get('bai_viet')) for g in ts['nhom']) + (r['cap'] == 'camp') + (r['cap'] == 'nhom')
            luu = lambda **d: _luu(lid, buoc=json.dumps(b), **d)  # noqa: E731
            loi = ''
            try:
                _con_mo(r, ts)
                b['tiep'], b['chay'] = bool(b.get('chay')), True  # ghi trước khi gửi lệnh đầu: lần chạy sau phải tìm bản sao dở
                luu(tt='dang', loi='')
                goi = fb.GoiLenh(lay_khoa(fb.NGUON), 1500)
                _nhan_ban(goi, lid, r, ts, b, luu)
            except (fb.LoiFacebook, _Dung, Loi) as e:
                loi = _vi_sao(goi, e, b.get('trang', '')) if getattr(e, 'loai', '') == 'quyen_trang' else getattr(e, 'msg', '') or str(e)
            except Exception as e:
                logging.error('Nhân bản quảng cáo: hỏng (%s)', type(e).__name__)
                loi = 'CRM gặp lỗi khi nhân bản'
            with pc._ghi() as db:
                bat = bool(b.get('bat'))
                core.sua(db, 'fb_lenh', lid, dict(tt='hong' if loi else 'xong', loi=loi and loi.rstrip('.') + _duoi_loi(b), buoc=json.dumps(b), xong_luc=bay_gio()))
                if not loi:
                    _xong(db, r, ts, b, bat)
    except Exception as e:
        logging.error('Nhân bản quảng cáo: không ghi được kết quả (%s)', type(e).__name__)
    finally:
        with _khoa_dang:
            _dang.discard(lid)


def _xong(db, r, ts, b, bat):
    if r['cap'] == 'camp':
        c = one(db.execute('SELECT tk FROM fb_camp WHERE id=?', (r['doi_tuong'],)))
        ads_that._ghi_camp(db, b['goc'], ts['ten'], c['tk'] if c else 'Chưa rõ', r['tk_id'], bat=int(bat), ngan_sach=0 if ts['abo'] else ts['ngan_sach'])
        for g in ts['nhom']:
            ads_that._ghi_nhom(db, b['nhom'][_khoa(g)], g.get('ten_moi') or g['ten'], b['goc'], bat=1, ngan_sach=g.get('ngan_moi') or 0)
        if r['ke_hoach']:
            db.execute("UPDATE camp_ke_hoach SET tt='da_len', du_phong=0, ten_camp=?, ngan_sach=?, len_luc=?, sua_luc=? WHERE id=?", (ts['ten'], ts['ngan_sach'], bay_gio(), bay_gio(), r['ke_hoach']))
    elif r['cap'] == 'nhom':
        ads_that._ghi_nhom(db, b['goc'], ts['ten'], ts['dich'], bat=int(bat), ngan_sach=ts['nhom'][0].get('ngan_moi') or 0)
    nhat_ky(db, r['user_id'], 'Lệnh Facebook', f"Nhân bản {CAP[r['cap']].lower()}{', đã bật' if bat else ', đang tắt'}: {ts['ten']}")


def _xep_hang(db, lid):
    """Cho việc vào hàng chờ sau khi đã ghi xuống đĩa."""
    db.commit()
    with _khoa_dang:
        if lid in _dang:
            raise Loi('Việc này đang chạy rồi', 409)
        _dang.add(lid)
    threading.Thread(target=_chay, args=(lid,), daemon=True).start()


def _cach_chay(b):
    chay = b.get('chay') or 'tat'
    if chay not in ('tat', 'hen', 'ngay'):
        raise Loi('Chưa chọn khi nào chạy')
    ngay = core.doc_ngay(b.get('ngay'), 'Ngày bắt đầu') if chay == 'hen' else ''
    if ngay and not hom_nay() < ngay <= cong_ngay(hom_nay(), 14):
        raise Loi('Ngày hẹn chạy phải từ ngày mai, trong vòng 14 ngày')
    return chay, ngay


def _bai_viet(v, nhom):
    """Đường dẫn hoặc mã bài viết trên Page -> 'page_bài'."""
    v = chuoi(v, 500)
    if not v:
        return ''
    page = next((str(g['promoted_object']['page_id']) for g in nhom if isinstance(g.get('promoted_object'), dict) and g['promoted_object'].get('page_id')), '')
    m = re.fullmatch(r'(\d{5,})_(\d{5,})', v) or re.search(r'story_fbid=(?P<b>\d{5,}).*?[?&]id=(?P<p>\d{5,})', v)
    if m:
        p, bai = (m['p'], m['b']) if m.groupdict() else m.groups()
        if page and p != page:
            raise Loi('Bài viết này thuộc Page khác với Page của camp làm khung')
        return f'{p}_{bai}'
    m = re.fullmatch(r'\d{5,}', v) or re.search(r'facebook\.com/[^?#]*/(?:posts|videos|reel|photos)/(?:[^/?#]*/)*?(\d{5,})', v) or re.search(r'facebook\.com/reel/(\d{5,})', v)
    if not m:
        raise Loi('Chưa đọc được mã bài viết. Mở bài trên Page, chép đường dẫn có dãy số, hoặc dán thẳng mã bài viết')
    if not page:
        raise Loi('Không rõ Page của camp làm khung, hãy dán mã dạng PAGE_BÀIVIẾT')
    return f'{page}_{m[m.lastindex or 0]}'


def _tao(x, ch, b, kh=None, nho=None):
    """Đọc camp gốc trên Facebook, dựng việc nhân bản và cho vào hàng chờ. kh: dòng kế hoạch lên camp. nho: cây đã đọc trong cùng lượt gửi.
    dich: camp nhận nhóm, hoặc nhóm nhận bài; bỏ trống là nằm cùng chỗ với bản gốc. tach: mỗi bài thành một nhóm riêng trong camp mới."""
    db, cap, id_, ma = x.db, b.get('cap') or 'camp', _so_id(b.get('id')), _ma_lenh(b)
    if cap not in CAP:
        raise Loi('Chưa chọn nhân bản gì')
    chay, ngay = _cach_chay(b)
    if chay == 'hen' and cap == 'bai':
        raise Loi('Chỉ hẹn giờ được khi nhân bản camp hoặc nhóm')
    ten = ' '.join(chuoi(b.get('ten'), 200).split())
    if not ten:
        raise Loi('Chưa đặt tên cho bản mới')
    if one(db.execute('SELECT 1 FROM fb_lenh WHERE ma=?', (ma,))):
        raise Loi('Lệnh này đã gửi rồi, xem ở Lịch sử lệnh', 409)
    chon = list(dict.fromkeys(_so_id(i, 'Bài quảng cáo') for i in b['bai'])) if isinstance(b.get('bai'), list) else None
    if chon is not None and len(chon) > 30:
        raise Loi('Mỗi lần nhân bản tối đa 30 bài')
    goi, nho = fb.GoiLenh(lay_khoa(fb.NGUON), 40), {} if nho is None else nho
    dich = _so_id(b['dich'], 'Nơi nhận') if b.get('dich') and cap != 'camp' else ''

    def mot(c, i):
        if (c, i) not in nho:
            nho[c, i] = _doc(goi, c, i, ch)
        return nho[c, i]

    def ca_cay(i):
        if ('cay', i) not in nho:
            nho['cay', i] = _doc_cay(goi, i, ch)
        c, g, a = nho['cay', i]
        return c, [dict(v) for v in g], a
    with ngoai_khoa():
        try:
            d = mot(cap, id_)
            if cap == 'bai':
                nhom, bai, camp = [], [], d
            else:
                camp, nhom, bai = ca_cay(id_ if cap == 'camp' else str(d['campaign_id']))
            la = [mot('bai', i) for i in chon or [] if cap != 'bai' and i not in {a['id'] for a in bai}]
            nhan = mot('nhom', dich) if dich and cap == 'bai' else ca_cay(dich) if dich and dich != str(d['campaign_id']) else None
        except fb.LoiFacebook as e:
            raise _loi_fb(e)
    if any(str(a['account_id']) != str(d['account_id']) for a in la):
        raise Loi('Facebook chỉ cho nhân bản trong cùng một tài khoản quảng cáo. Có bài thuộc tài khoản khác')
    if nhan and str((nhan if cap == 'bai' else nhan[0])['account_id']) != str(d['account_id']):
        raise Loi('Nơi nhận nằm ở tài khoản quảng cáo khác. Facebook chỉ cho nhân bản trong cùng một tài khoản')
    ts = dict(ten=ten, chay=chay, ngay=ngay, tk_id=str(d['account_id']), nhom=[], abo=False)
    if cap == 'bai':
        ts['dich'] = dich or str(d['adset_id'])
    else:
        lay = [g for g in nhom if g['id'] == id_] if cap == 'nhom' else [g for g in nhom if g['id'] == str(b['nhom'])] if b.get('nhom') else [g for g in nhom if any(str(a['adset_id']) == g['id'] and a['id'] in (chon or ()) for a in bai)] or [g for g in nhom if _bat(g)] or nhom[:1]
        if not lay:
            raise Loi('Camp gốc không còn nhóm quảng cáo nào')
        ts['bai_viet'] = _bai_viet(b.get('bai_viet'), lay)
        for g in lay:
            cua = [a for a in bai if str(a['adset_id']) == g['id']]
            g['lay'] = [a['id'] for a in cua if a['id'] in chon] if chon is not None else [a['id'] for a in cua if _bat(a)]
        co = {a for g in lay for a in g['lay']}
        lay[0]['lay'] += [i for i in chon or [] if i not in co]  # bài chọn từ camp khác thì vào nhóm đầu
        lay = [g for g in lay if g['lay']] or (lay[:1] if ts['bai_viet'] else [])
        if not lay:
            raise Loi('Camp gốc không còn bài nào đang bật. Chọn bài muốn nhân bản')
        if any(fb.so(g.get('lifetime_budget')) for g in lay) or fb.so(camp.get('lifetime_budget')):
            raise Loi('Camp gốc đặt ngân sách trọn đời, chỉ nhân bản được trên Facebook')
        if any(str(g.get('end_time') or '')[:4] not in ('', '0', '1969', '1970') for g in lay):  # Facebook có khi trả mốc 1970 thay cho không có
            raise Loi('Nhóm gốc có ngày kết thúc, bản sao sẽ dừng theo. Bỏ ngày kết thúc trên Facebook rồi nhân bản')
        if b.get('tach') and cap == 'camp':  # mỗi bài một nhóm, cùng đối tượng với nhóm gốc
            ten_bai = {a['id']: str(a.get('name') or a['id']) for a in [*bai, *la]}
            lay = [{**g, 'khoa': f"{g['id']}.{i}", 'lay': [a], 'ten_moi': f"{ten_bai[a]} - {g.get('name') or g['id']}"[:200]} for g in lay for i, a in enumerate(g['lay'])]
        ts['abo'] = not _ns(camp)
        if nhan and bool(_ns(nhan[0])) == ts['abo']:
            raise Loi('Camp nhận đặt ngân sách khác kiểu với camp gốc: một bên ở camp, một bên ở từng nhóm. Chọn camp cùng kiểu')
        if nhan and nhan[0].get('objective') != camp.get('objective'):
            raise Loi('Camp nhận có mục tiêu quảng cáo khác camp gốc. Chọn camp cùng mục tiêu')
        ns = _ngan_sach(b.get('ngan_sach'), ch) if cap == 'camp' or ts['abo'] else 0
        ngan = {}
        if ts['abo']:
            ngan = {_khoa(g): p for g, p in zip(lay, _chia([_ns(g) for g in lay], ns))}
            if cap == 'nhom' and chay != 'tat':
                noi = dich or str(d['campaign_id'])
                nho['them', noi] = nho.get(('them', noi), 0) + ns  # nhiều bản cùng thêm vào một camp trong một lượt thì tính cộng dồn
                _kiem_tran(ch, nho['them', noi] + sum(_ns(g) for g in (nhan[1] if nhan else nhom) if _bat(g)), 'Thêm nhóm này')
        ts.update(ngan_sach=ns, nhom=[dict(id=g['id'], ten=str(g.get('name') or g['id']), bai=g['lay'], ngan_moi=ngan.get(_khoa(g), 0), **{k: g[k] for k in ('khoa', 'ten_moi') if g.get(k)}) for g in lay])
        if cap == 'nhom':
            ts['dich'] = dich or str(d['campaign_id'])
    if one(db.execute('SELECT 1 FROM fb_lenh WHERE ma=?', (ma,))):  # bấm đúp: lần kia vừa vào hàng trong lúc lần này còn đọc Facebook
        raise Loi('Lệnh này đã gửi rồi, xem ở Lịch sử lệnh', 409)
    if kh:
        _kh(db, kh['id'])
        _mot_lan(db, kh['id'])
        ts['kh'] = {k: kh[k] for k in api_camp.DUYET_LAI}  # bốn mục đã duyệt, làm tiếp thì so lại
    lid = int(core.chen(db, 'fb_lenh', dict(ma=ma, loai='nhan_ban', cap=cap, doi_tuong=id_, ten=ten, tk_id=ts['tk_id'], tham_so=json.dumps(ts, ensure_ascii=False), tt='cho', ke_hoach=kh['id'] if kh else None, user_id=x.user['id'], luc=bay_gio())))
    _xep_hang(db, lid)
    return lid


def _mot_lan(db, kh_id, tru=0):
    """Mỗi dòng kế hoạch chỉ một việc được chạy. tru: chính việc đang làm tiếp."""
    if one(db.execute("SELECT 1 FROM fb_lenh WHERE ke_hoach=? AND id<>? AND (tt='xong' OR moi_id<>'' OR tt IN('cho','dang'))", (kh_id, tru))):
        raise Loi('Dòng này đã được đưa lên Facebook hoặc đang chạy. Xem ở Lịch sử lệnh', 409)


@route('POST', GOC + '/nhan_ban', quyen='ms_camp')
def nhan_ban(x):
    ch, kh = _mo(x), None
    if x.body.get('ke_hoach'):
        kh = _kh(x.db, x.body['ke_hoach'])
        if kh['tt'] != 'duyet':
            raise Loi('Camp đề xuất này chưa duyệt')
        c = one(x.db.execute('SELECT tk,ten FROM fb_camp WHERE id=?', (str(x.body.get('id') or ''),)))
        if not c or c['tk'] != kh['tk']:
            raise Loi(f"Camp làm khung phải nằm trong {kh['tk']}, đúng tài khoản đã đề xuất")
        if doc_int(x.body.get('ngan_sach'), 'Ngân sách ngày', 0) != kh['ngan_sach']:
            raise Loi(f"Dòng này được duyệt {core.tien(kh['ngan_sach'])}/ngày. Muốn số khác thì sửa ở dòng kế hoạch rồi duyệt lại", 409)
        if kh['kieu'] == 'nb' and api_camp._chuan_ten(c['ten']) != api_camp._chuan_ten(kh['camp_goc']):
            raise Loi(f"Dòng này được duyệt để nhân bản \"{kh['camp_goc']}\". Muốn camp gốc khác thì sửa ở dòng kế hoạch rồi duyệt lại", 409)
        x.body['cap'] = 'camp'
    return dict(id=_tao(x, ch, x.body, kh))


@route('POST', GOC + '/tiep', quyen='ms_camp')
def tiep(x):
    _mo(x)
    r = one(x.db.execute("SELECT * FROM fb_lenh WHERE id=? AND loai='nhan_ban'", (doc_int(x.body.get('id'), 'Việc', 1, 10**12),)))
    if not r or not _dong_lenh({**r, 'nguoi': ''})['tiep']:
        raise Loi('Việc này không cần làm tiếp', 409)
    if r['ke_hoach']:
        _mot_lan(x.db, r['ke_hoach'], r['id'])
        if lech := _lech_duyet(x.db, r, json.loads(r['tham_so'])):
            raise Loi(lech, 409)
    x.db.execute("UPDATE fb_lenh SET tt='cho', loi='' WHERE id=?", (r['id'],))
    _xep_hang(x.db, r['id'])
    return dict(id=r['id'])


# ---------- Đưa camp đề xuất lên ----------
def _kh(db, id_):
    r = api_camp._dong(db, id_)
    if r['tt'] == 'da_len':
        raise Loi('Camp này đã lên rồi', 409)
    return r


@route('GET', GOC + '/khung', quyen='ms_camp')
def khung(x):
    """Cho một dòng đề xuất: camp nào làm khung (cùng tài khoản), bài nào của mã đó đang bán tốt."""
    ch, db = _mo(x), x.db
    r, n, tu = _kh(db, x.q.get('ke_hoach')), nguong(db), cong_ngay(hom_nay(), -13)
    c = [dict(v) for v in db.execute('SELECT id,ten,tk_id,ma,page,bat FROM fb_camp WHERE tk=?', (r['tk'],)) if v['tk_id'] in ch['tk'] and v['id'].isdigit()]
    if not c:
        raise Loi(f"Tài khoản {r['tk']} chưa mở quyền điều khiển, hoặc CRM chưa lấy số của tài khoản này")
    so = _so_bai(db, 'c.tk=?', (r['tk'],), tu, hom_nay())
    qc = {q['id']: dict(q) for q in db.execute('SELECT q.id,q.ten,q.camp_id,q.nhom_id FROM fb_qc q JOIN fb_camp c ON c.id=q.camp_id WHERE c.tk=?', (r['tk'],))}
    theo = {}
    for i, v in so.items():
        if i in qc:
            theo.setdefault(qc[i]['camp_id'], []).append(v)
    goc = api_camp._chuan_ten(r['camp_goc'])
    for v in c:
        v.update(_gop(theo.get(v['id'], []), n), dung=bool(goc) and api_camp._chuan_ten(v['ten']) == goc, bat=bool(v['bat']))
    c.sort(key=lambda v: (not v['dung'], v['page'] != r['page'], v['ma'] != r['ma'], not v['bat'], -v['dt'], -v['chi']))
    if r['kieu'] == 'nb':
        c = [v for v in c if v['dung']] or c
    ma = {v['id']: v for v in c}
    bai = [dict(id=i, ten=qc[i]['ten'] or i, camp=ma[qc[i]['camp_id']]['ten'], page=ma[qc[i]['camp_id']]['page'], **_gop([v], n)) for i, v in so.items()
           if i in qc and i.isdigit() and qc[i]['camp_id'] in ma and ma[qc[i]['camp_id']]['ma'] == r['ma']]
    bai.sort(key=lambda v: (v['page'] != r['page'], -v['dt'], v['chi']))
    return dict(dong=r, camp=c[:15], bai=bai[:12], khop=bool(c and c[0]['dung']), tran=ch['tran'])


@route('POST', GOC + '/len', quyen='ms_camp')
def len_nhieu(x):
    """Đưa nhiều dòng nhân bản đã duyệt lên một lượt. Dòng làm mới phải tự chọn bài nên bỏ qua, có nói rõ."""
    ch, b = _mo(x), x.body
    ids, xong, bo = b.get('ids'), [], []
    if not isinstance(ids, list) or not 1 <= len(ids) <= 30:
        raise Loi('Chưa chọn camp nào, hoặc quá 30 camp một lượt')
    goc_ma = _ma_lenh(b)
    ids = list(dict.fromkeys(i for i in ids if isinstance(i, (int, str))))
    for stt, i in enumerate(ids):
        try:
            r = _kh(x.db, i)
            if r['tt'] != 'duyet':
                raise Loi('Chưa duyệt')
            if r['kieu'] != 'nb':
                raise Loi('Camp làm mới, cần mở ra chọn bài')
            c, ds = _mot_camp(x.db, r['camp_goc'], r['tk'])
            ds = [v for v in ds if v['tk'] == r['tk']]
            if not c or not ds:
                raise Loi('Có nhiều camp gốc trùng tên, cần mở ra chọn' if ds else 'Không thấy camp gốc trong tài khoản này')
            _tao(x, ch, dict(cap='camp', id=c['id'], ten=r['ten_camp'], ngan_sach=r['ngan_sach'], chay=b.get('chay'), ngay=b.get('ngay'), ma=f"{goc_ma[:40]}-{r['id']}"), r)
            xong.append(r['id'])
        except Loi as e:
            bo.append(dict(id=i, loi=e.msg))
            if e.code == 502:  # Facebook đang trục trặc hoặc giới hạn: dừng, đừng hỏi tiếp
                bo += [dict(id=j, loi='Chưa làm tới vì Facebook đang trục trặc') for j in ids[stt + 1:]]
                break
    return dict(xong=xong, bo=bo)
