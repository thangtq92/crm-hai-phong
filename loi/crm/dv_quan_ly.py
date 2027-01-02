"""Quản lý dự án Dịch vụ: giao hàng loạt, việc cần làm trong hạng mục, báo vướng, lặp theo kỳ, khối lượng từng người, báo cáo tuần. API ở api_dv_quan_ly.py, luật của một hạng mục ở dich_vu.py."""
import calendar
import collections
import datetime as dt
import re

from . import dich_vu as dv, dv_cung_lam as cl, dv_duyet_cap, dv_ht, dv_ket_qua, dv_trao_doi
from .core import Loi, bay_gio, chen, chuoi, cong_ngay, doc_int, doc_ngay, hom_nay, ngay_vn, nhat_ky, one, rows, sua

CO_THE = ('lam_id', 'duyet_id', 'han', 'gd_id', 'uu', 'nhom', 'khach_duyet', 'cd_id')  # mục đổi được cho nhiều hạng mục một lần
GIU_KHI_XONG = ('lam_id', 'duyet_id', 'han')
GIO_TUAN = 40  # giờ làm một tuần, dùng để vẽ thanh khối lượng
NHIEU = 8  # quá chừng này việc phải xong trong 7 ngày tới thì coi là quá tải, khi chưa ghi giờ dự tính


# ---------- Ghi ----------
def loat(db, user, b):
    """{ids, dat: {mục: giá trị}, lui: số ngày}. Một dòng không hợp lệ thì không dòng nào đổi. Trả (số đã đổi, số bỏ qua).
    Hạng mục đã xong giữ nguyên người và hạn, để số đúng hạn và thành tích không bị sửa lại."""
    ids, dat, lui = b.get('ids'), b.get('dat') or {}, doc_int(b.get('lui') or 0, 'Số ngày dời hạn', -365, 365)
    if not isinstance(ids, list) or not 1 <= len(ids) <= 100:
        raise Loi('Chọn từ 1 đến 100 hạng mục')
    if not isinstance(dat, dict) or set(dat) - set(CO_THE) or not (dat or lui):
        raise Loi('Chưa chọn gì để đổi')
    ds = [dv.lay(db, i) for i in dict.fromkeys(ids)]
    if not set(dat) - set(GIU_KHI_XONG):
        ds = [h for h in ds if h['tt'] != dv.XONG]
    if not ds:
        raise Loi('Hạng mục đã xong thì giữ nguyên người và hạn')
    bo_qua, han = len(set(ids)) - len(ds), dat.get('han')
    if dat.get('lam_id') and (khach := [h['ten'] for h in ds if h['ben'] == 'khach' and h['tt'] != dv.XONG]):  # trước đây bỏ qua mà vẫn báo đã đổi
        raise Loi(f'"{khach[0]}" là việc phía khách làm, không giao cho người mình được. Bỏ chọn rồi giao lại')
    chung = dat
    for h in ds:
        xong = h['tt'] == dv.XONG
        dat = {k: v for k, v in chung.items() if not xong or k not in GIU_KHI_XONG}
        moi = {**h, **dat, 'khach_duyet': bool(dat.get('khach_duyet', h['khach_duyet'])), 'updated': None}
        if lui and h['han'] and not han and not xong:
            moi['han'] = cong_ngay(h['han'], lui)
        if h['tu'] and moi['han'] and h['tu'] > moi['han']:
            moi['tu'] = moi['han']
        if 'lam_id' in dat and moi['duyet_id'] and moi['duyet_id'] == doc_int(dat['lam_id'] or 0, 'Người làm') and 'duyet_id' not in dat:
            moi['duyet_id'] = None  # người vừa nhận làm đang là người duyệt: để trống cho người khác duyệt
        try:
            dv.luu(db, user, moi)
        except Loi as e:
            raise Loi(f"{h['ten']}: {e.msg}", e.code) from None
    nhat_ky(db, user['id'], 'Đổi nhiều hạng mục', f'{len(ds)} hạng mục')
    return len(ds), bo_qua


def _ky(ngay, cach, n, goc=''):
    """Hạn của kỳ thứ n sau `ngay`. goc: hạn của kỳ đầu, để việc hẹn ngày 31 qua tháng 2 vẫn về lại 31."""
    if cach == 'tuan':
        return cong_ngay(ngay, 7 * n)
    y, m = divmod(int(ngay[:4]) * 12 + int(ngay[5:7]) - 1 + n, 12)
    ngay_cuoi = lambda s: int(s[8:]) == calendar.monthrange(int(s[:4]), int(s[5:7]))[1]  # noqa: E731
    d = max(int(ngay[8:]), int(goc[8:])) if goc and ngay_cuoi(ngay) else int(ngay[8:])
    return f'{y}-{m + 1:02d}-{min(d, calendar.monthrange(y, m + 1)[1]):02d}'


def lap(db, user, b):
    """{id, cach: tuan | thang, so}: tạo `so` kỳ sau hạng mục này, mỗi kỳ một hạn. Kỳ đã có trong cùng chuỗi thì bỏ qua, nên bấm lại không sinh trùng."""
    h, cach, so = dv.lay(db, b.get('id')), b.get('cach'), doc_int(b.get('so'), 'Số kỳ', 1, 12)
    if cach not in ('tuan', 'thang'):
        raise Loi('Chọn lặp theo tuần hoặc theo tháng')
    if not h['han']:
        raise Loi('Đặt hạn cho hạng mục này trước, các kỳ sau tính từ hạn đó')
    muc = [r[0] for r in db.execute('SELECT ten FROM dv_muc WHERE hm_id=? ORDER BY id', (h['id'],))]
    goc = one(db.execute('SELECT id,han FROM dv_hm WHERE id=?', (h['goc_id'],))) or h
    co = {r[0] for r in db.execute('SELECT han FROM dv_hm WHERE bo=0 AND (id=? OR goc_id=?)', (goc['id'], goc['id']))}
    ten, dai, moi = re.sub(r'(, kỳ \d\d/\d\d/\d{4})+$', '', h['ten'])[:140], (dt.date.fromisoformat(h['han']) - dt.date.fromisoformat(h['tu'])).days if h['tu'] else 0, 0
    for n in range(1, so + 1):
        han = _ky(h['han'], cach, n, goc['han'])
        if han in co:
            continue
        i = dv.luu(db, user, {**{k: h[k] for k in ('gd_id', 'nhom', 'mo_ta', 'xong_khi', 'lam_id', 'lam_ngoai', 'duyet_id', 'duyet2_id', 'duyet3_id', 'uu', 'gio', 'cd_id', 'ben', 'chia', 'dt_lam', 'dt_duyet', 'dk_id')}, 'khach_duyet': bool(h['khach_duyet']),
                              'lam_ngoai': '' if h['ai'] else h['lam_ngoai'], 'cung': cl.cung(h), 'dong': [*dv_duyet_cap.dong(h).values()], 'mot_ky': bool(h['mot_ky']), 'ten': f'{ten}, kỳ {ngay_vn(han)}', 'han': han, 'tu': cong_ngay(han, -dai) if h['tu'] else ''})
        db.execute('UPDATE dv_hm SET goc_id=? WHERE id=?', (goc['id'], i))
        moi += 1
        for t in muc:
            chen(db, 'dv_muc', dict(hm_id=i, ten=t))
    if not moi:
        raise Loi('Các kỳ này đã được tạo rồi')
    return moi


def _duoc(x, id_, viec):
    h = dv.lay(x.db, id_, *dv.pham_vi(x))
    if viec not in dv.duoc_lam(h, x.user, set()):
        raise Loi('Bạn không có quyền làm bước này, hoặc hạng mục đã sang bước khác', 403)
    return h


def _ten(db, ds):
    return ', '.join(r[0] for r in db.execute(f"SELECT name FROM users WHERE id IN({','.join('?' * len(ds))}) ORDER BY id", ds))


def vuong(x, b):
    """{id, nd, giai_phap, nho [mã người]}: báo đang vướng, cần người gỡ; ai trong nho thì nhận chuông và thấy hạng mục. nd trống là đã gỡ. Có giai_phap thì nối cả hai vào ô Khó khăn, Giải pháp."""
    h, nd, gp = _duoc(x, b.get('id'), 'vuong'), chuoi(b.get('nd'), 500), chuoi(b.get('giai_phap'), 1000)
    if nd and len(nd) < 5:
        raise Loi('Ghi rõ đang vướng gì, cần ai giúp')
    ai = dv_trao_doi.doc_nguoi(x.db, b.get('nho')) if nd else []
    if nd or h['vuong']:
        dv_trao_doi.nho(x.db, h['id'], ai)
        dv._ghi(x.db, h['id'], dict(vuong=nd, vuong_luc=bay_gio() if nd else '') | (dv_ket_qua.tu_vuong(h, nd, gp) if nd else {}))
        dv.ghi_buoc(x.db, h['id'], x.user['id'], 'Báo vướng' if nd else 'Đã gỡ vướng', (nd + (f'\nĐề xuất giải pháp: {gp}' if gp else '') + (f'\nNhờ gỡ: {_ten(x.db, ai)}' if ai else '')) if nd else h['vuong'])


def muc(x, b):
    """{id: hạng mục, them: [tên]} thêm việc cần làm; {id, muc, xong} tích; {id, muc, bo: true} bỏ."""
    h = _duoc(x, b.get('id'), 'muc')
    if 'them' in b:
        ds = [t for t in (chuoi(i, 200) for i in b['them']) if t] if isinstance(b['them'], list) else []
        if not ds:
            raise Loi('Ghi việc cần làm')
        if x.db.execute('SELECT COUNT(*) FROM dv_muc WHERE hm_id=?', (h['id'],)).fetchone()[0] + len(ds) > 40:
            raise Loi('Mỗi hạng mục tối đa 40 việc cần làm. Phần lớn thì tách thành hạng mục riêng')
        for t in ds:
            chen(x.db, 'dv_muc', dict(hm_id=h['id'], ten=t))
        return dv._ghi(x.db, h['id'], {})  # để phiếu ở Trung tâm cập nhật theo
    m = one(x.db.execute('SELECT id FROM dv_muc WHERE id=? AND hm_id=?', (doc_int(b.get('muc'), 'Việc cần làm'), h['id'])))
    if not m:
        raise Loi('Việc này không còn, tải lại để xem bản mới', 404)
    if b.get('bo') is True:
        x.db.execute('DELETE FROM dv_muc WHERE id=?', (m['id'],))
        return dv._ghi(x.db, h['id'], {})
    if not isinstance(b.get('xong'), bool):
        raise Loi('Thao tác không hợp lệ')
    sua(x.db, 'dv_muc', m['id'], dict(xong=bay_gio() if b['xong'] else '', xong_boi=x.user['id'] if b['xong'] else None))


# ---------- Đọc ----------
def doi_ngu(db, ngay, ky=None):
    """Từng người: đang giữ gì, 7 ngày tới nặng tới đâu, trong `ngay` ngày qua làm ra sao. Người cùng làm được đếm như người làm chính, giờ dự tính thì chia đều. Đúng hạn: lần gửi duyệt cuối không muộn hơn hạn gốc (dv_ht.DUNG_HAN), lui là số lần đã lùi hạn của các việc đó.
    ky (ngày đầu, ngày cuối): đang giữ, trễ, vướng và kết quả chỉ đếm hạng mục có hạn trong kỳ, riêng đúng hạn thì theo hạn gốc như Mục tiêu ở Trung tâm; 7 ngày tới và mức việc vẫn theo hôm nay."""
    nay = hom_nay()
    toi, tu = cong_ngay(nay, 7), cong_ngay(nay, -ngay)
    trong, qua = ('h.han>=:k1 AND h.han<=:k2',) * 2 if ky else ('1', 'h.xong_luc>=:tu')
    k1, k2 = ky or ('', '')
    goc = dv_ht.HAN_TINH.format(h='h.')
    co_han = f"h.tt=3 AND {f'{goc} BETWEEN :k1 AND :k2' if ky else qua} AND {goc}<>''"
    ds = rows(db.execute(f"""SELECT u.id, COALESCE(SUM(h.tt<3 AND {trong}),0) mo, COALESCE(SUM(h.tt=0),0) lam, COALESCE(SUM(h.tt=0 AND h.han<>'' AND h.han<:nay AND {trong}),0) tre, COALESCE(SUM(h.tt=0 AND h.uu=2 AND {trong}),0) gap,
        COALESCE(SUM(h.tt=0 AND h.vuong<>'' AND {trong}),0) vuong, COALESCE(SUM(h.tt=0 AND h.han<>'' AND h.han<=:toi),0) tuan, ROUND(COALESCE(SUM(CASE WHEN h.tt=0 AND h.han<>'' AND h.han<=:toi THEN h.gio/{cl.SO_NGUOI} END),0),1) gio,
        COALESCE(SUM(h.tt=3 AND {qua}),0) xong, COALESCE(SUM({co_han}),0) co_han, COALESCE(SUM({co_han} AND {dv_ht.DUNG_HAN.format(h='h.')}),0) dung, COALESCE(SUM(CASE WHEN {co_han} THEN h.lui END),0) lui,
        COALESCE(SUM(CASE WHEN h.tt=3 AND {qua} THEN MAX(h.lan-1,0) END),0) sua
        FROM users u LEFT JOIN {cl.MOI_NGUOI} n ON n.ai=u.id LEFT JOIN dv_hm h ON h.id=n.hm AND h.bo=0 WHERE u.active=1 GROUP BY u.id ORDER BY tre DESC, tuan DESC, u.name""", dict(nay=nay, toi=toi, tu=tu, k1=k1, k2=k2)))
    cho = collections.Counter(i for h in rows(db.execute(f'SELECT h.duyet_id,h.duyet2_id,h.duyet3_id,h.cap,h.tt,{cl.COT} FROM dv_hm h WHERE h.bo=0 AND h.tt=1')) for i in dv_duyet_cap.cho_ky(h))
    for n in ds:
        n['cho_duyet'] = cho.get(n['id'], 0)
        n['muc'] = 'qua' if n['gio'] > GIO_TUAN or n['tuan'] > NHIEU else 'ranh' if not n['lam'] else 'vua'
    r = one(db.execute("SELECT COALESCE(SUM(lam_id IS NULL AND lam_ngoai=''),0) chua, COALESCE(SUM(lam_id IS NULL AND lam_ngoai<>''),0) ngoai FROM dv_hm WHERE bo=0 AND tt<3"))
    return {'ds': ds, 'chua_giao': r['chua'], 'ngoai': r['ngoai'], 'gio_tuan': GIO_TUAN, 'nhieu': NHIEU, 'ngay': ngay}


def tuan(db, ngay='', khach=False):
    """khach: chỉ hạng mục cần khách duyệt, lọc trước khi đếm và cắt để bản gửi khách không thiếu dòng mà không báo.
    Báo cáo một tuần, thứ Hai tới Chủ nhật. Trễ, vướng, chờ khách là tình trạng lúc xem; bản nội bộ và bản gửi khách do màn tự viết."""
    d = dt.date.fromisoformat(doc_ngay(ngay, 'Ngày', False) or hom_nay())
    t2 = d - dt.timedelta(days=d.weekday())
    tu, het, sau, nay = t2.isoformat(), cong_ngay(t2.isoformat(), 7), cong_ngay(t2.isoformat(), 14), hom_nay()

    loc = ' AND h.khach_duyet=1' if khach else ''

    def lay(dk, *a, xep='h.uu DESC, h.han, h.id'):
        c = f'FROM dv_hm h LEFT JOIN dv_gd g ON g.id=h.gd_id AND g.bo=0 WHERE h.bo=0{loc} AND {dk}'
        return {'so': db.execute('SELECT COUNT(*) ' + c, a).fetchone()[0], 'ds': [cl.hien(h) for h in rows(db.execute(f"""SELECT {cl.COT},h.id,h.ten,h.lam_id,h.lam_ngoai,h.han,h.tt,h.uu,h.vuong,h.vuong_luc,h.xong_luc,h.gui_luc,h.duyet_luc,h.link,h.khach_duyet,g.ten gd
            {c} ORDER BY {xep} LIMIT 60""", a))]}
    return {'tu': tu, 'den': cong_ngay(het, -1), 'nay': nay, 'tong': dv.tong(db), 'xong': lay('h.tt=3 AND h.xong_luc>=? AND h.xong_luc<?', tu, het, xep='h.xong_luc'),
            'gui': lay('h.tt IN(1,2) AND h.gui_luc>=? AND h.gui_luc<?', tu, het, xep='h.gui_luc'), 'khach': lay('h.tt=2', xep='h.duyet_luc'), 'tre': lay("h.tt<2 AND h.ben='hp' AND h.han<>'' AND h.han<?", nay, xep='h.han'),
            'nay_ds': lay("h.tt<3 AND h.han>=? AND h.han<?", max(tu, nay), het, xep='h.han'),
            'vuong': lay("h.tt=0 AND h.vuong<>''", xep='h.vuong_luc'), 'toi': lay("h.tt<3 AND h.han>=? AND h.han<?", max(het, nay), sau, xep='h.han')}
