"""Cập nhật dòng đã có khi nhập lại bảng cũ. dv_nhap.py gọi.

ke() chỉ tính, không ghi: trả đúng những gì sẽ đổi, nên màn xem trước và lần ghi luôn khớp nhau. ap() ghi và để lại lịch sử giá trị cũ thành mới.
Luật: ô trống, tên chưa khớp thì không xóa gì. Không đổi tên, không bỏ dòng. Trạng thái chỉ đi tới, trừ khi bảng cũ ghi cần sửa. Việc đã xong giữ nguyên người, ngày, link, chỉ điền chỗ còn trống.
Một ô người ghi đủ tên đã khớp thì thay người của đúng bên có trong ô; còn tên chưa khớp thì chỉ thêm, không thay ai."""
import json

from . import dich_vu as dv, dv_bai, dv_ben_khach as bk, dv_cung_lam as cl, dv_duyet_cap as cap, dv_ht, dv_ket_qua, dv_mkt as M, dv_sx, dv_tl_kt, dv_vai
from .core import bay_gio, chen, hom_nay, ngay_vn
from .dv_nhap_cot import la_link, y
from .dv_nhap_ghi import duyet, loi_sua, tt_bai, tt_hm, tt_kt, tt_sx, vai_khach
from .dv_nhap_nguoi import NGUOI, cu_vai, sot


class Ke:
    """Phần sẽ đổi của một dòng. cot: cột ghi vào bảng chính; ph: danh sách người ở dv_ph; doi: [{muc, cu, moi}] cho người đọc; giu: vì sao có chỗ không đổi."""

    def __init__(self, cu, xong):
        self.cu, self.xong, self.cot, self.ph, self.doi, self.giu, self.nhan = cu, xong, {}, {}, [], [], []

    def nay(self, c):
        return self.cot.get(c, self.cu[c])

    def dat(self, c, v, muc, hien=str):
        if v and v != self.cu[c] and not (self.xong and self.cu[c]):
            self.cot[c] = v
            self.ghi(muc, hien(self.cu[c]) if self.cu[c] else '', hien(v))

    def ghi(self, muc, cu, moi):
        self.doi.append({'muc': muc, 'cu': cu, 'moi': moi})

    def ngay(self, v, ds):
        for c, muc in ds:
            self.dat(c, v.get(c), muc, ngay_vn)
        if 'tu' in self.cu and self.nay('tu') and self.nay('han') and self.nay('tu') > self.nay('han'):  # bỏ phần vừa đổi, không để dòng sai
            self.giu.append('Ngày bắt đầu trên bảng cũ sau hạn nên giữ ngày đang có')
            for c, muc in (('tu', 'Bắt đầu'), ('han', 'Hạn')):
                if self.cot.pop(c, None):
                    self.doi = [d for d in self.doi if d['muc'] != muc]


def _hop(cu, moi, du):
    """Danh sách sau khi cập nhật: thay khi mọi tên trong ô đã khớp, còn lại chỉ thêm."""
    return list(dict.fromkeys(moi if du else [*cu, *moi])) if moi else list(cu)


# ---------- Hạng mục ----------
def _hm_lam(db, k, ai, ten):
    """Người làm, cùng làm phía mình. Trả (người mình, người phía khách) chưa có chỗ ở vai làm."""
    cu, U = k.cu, ai.u['lam']
    if cu['ben'] == 'khach':
        dt = next((i for i in ai.k['lam'] if i in ten.lam), None)
        if dt and cu['dt_lam'] not in ai.k['lam'] and (ai.du['lam'] or not cu['dt_lam']) and not (k.xong and cu['dt_lam']):
            k.cot |= dict(dt_lam=dt, lam_ngoai=ten.k[dt])
            k.ghi('Người làm phía khách', ten.nguoi(k=[cu['dt_lam']]), ten.nguoi(k=[dt]))
        return U, ai.k['lam']
    giu_duyet = {cu['duyet_id'], cu['duyet2_id'], cu['duyet3_id'], *(i for v in cap.dong(cu).values() for i in v)} - {None}
    if trung := [i for i in U if i in giu_duyet]:
        k.giu.append(f'{ten.nguoi(trung)} đang là người duyệt nên không ghi thêm là người làm')
    U = [i for i in U if i not in giu_duyet]
    if U and not (k.xong and cu['lam_id']):
        cung = cl.cung(cu)
        chinh = cu['lam_id'] if cu['lam_id'] and (cu['lam_id'] in U or not ai.du['lam']) else U[0]
        moi = sorted(list(dict.fromkeys(i for i in (U if ai.du['lam'] and len(U) > 1 else [*cung, *U]) if i != chinh))[:cl.TOI_DA])
        if chinh != cu['lam_id']:
            k.cot |= dict(lam_id=chinh, lam_ngoai='')
            k.ghi('Người làm', ten.nguoi([cu['lam_id']]) or cu['lam_ngoai'], ten.nguoi([chinh]))
        if moi != cung:
            k.ph['cl'] = moi
            k.ghi('Người cùng làm', ten.nguoi(cung), ten.nguoi(moi))
    dt = next((i for i in ai.k['lam'] if i in ten.lam), None)
    if dt and not ai.u['lam'] and not k.nay('lam_id') and cu['tt'] in (dv.LAM, dv.XONG):
        k.cot |= dict(ben='khach', chia=1, dt_lam=dt, lam_ngoai=ten.k[dt], khach_duyet=0, dt_duyet=None)
        k.ghi('Người làm phía khách', cu['lam_ngoai'], ten.nguoi(k=[dt]))
        if not cu['chia']:
            k.ghi('Khách xem ở cổng đối tác', 'Không', 'Có, vì khách làm việc này')
            if cu['mo_ta']:
                k.cot['mo_ta'] = ''
                k.ghi('Mô tả', 'Đang có', 'Chuyển vào lịch sử nội bộ, khách không thấy')
        if cu['dt_duyet']:
            return [], [*ai.k['lam'], cu['dt_duyet']]
    return [], ai.k['lam']


def _hm_tt(k, v):
    cu, (tt, sua), luc = k.cu, tt_hm(v, k.nay('ben') == 'khach' or not k.nay('khach_duyet')), bay_gio()
    ten = lambda t: 'Cần sửa' if t == dv.LAM and k.cot.get('tra') else dv.TT[t]  # noqa: E731
    if cu['ap_id'] and not cu['ap_dat']:
        if tt != cu['tt'] or sua:
            k.giu.append('Đi theo đơn ở Xưởng ấn phẩm nên giữ nguyên trạng thái')
        return
    if cu['tt'] == dv.XONG:
        if tt != dv.XONG and (sua or y(v.get('tt', '')) or v.get('tt_duyet')):
            k.giu.append('Đã xong trong CRM nên giữ nguyên trạng thái')
        return
    if sua:
        if cu['tt'] == dv.LAM and cu['tra']:
            return
        k.cot |= dict(tt=dv.LAM, tra=loi_sua(v), **cap.VE_DAU)
    elif tt > cu['tt']:
        nay = hom_nay()
        k.cot |= dict(tt=tt, tra='') | {dv.XONG: dict(xong_luc=f"{min(k.nay('han') or nay, nay)}T17:00:00", hoan=''), dv.KHACH: dict(duyet_luc=luc), dv.HP: dict(gui_luc=luc, lan=cu['lan'] + 1, **cap.VE_DAU)}[tt]
    elif y(v.get('tt', '')) == 'hoan' and cu['tt'] == dv.LAM and not cu['hoan']:
        k.cot['hoan'] = 'Bảng cũ ghi hoãn hoặc dừng'
        return k.ghi('Trạng thái', dv.TT[cu['tt']], 'Đang hoãn')
    else:
        return
    k.ghi('Trạng thái', dv.TT[cu['tt']], ten(k.cot['tt']))


def _hm(db, _bang, cu, v, ai, ten):
    k = Ke(cu, cu['tt'] == dv.XONG)
    k.ngay(v, (('tu', 'Bắt đầu'), ('han', 'Hạn')))
    du_u, du_k = _hm_lam(db, k, ai, ten)
    k.dat('link', dv.doc_link(v.get('link')), 'Link')
    nhom = {k.nay('lam_id'), *k.ph.get('cl', cl.cung(cu))} - {None}
    U, tranh = ai.u['duyet'], nhom | {cu['duyet2_id'], cu['duyet3_id'], *(i for ds in cap.dong(cu).values() for i in ds)}
    if U and cu['duyet_id'] not in U and (ai.du['duyet'] or not cu['duyet_id']):
        k.dat('duyet_id', duyet(db, U, tranh), 'Người duyệt', lambda i: ten.nguoi([i]))
    dt = next((i for i in ai.k['duyet'] if i in ten.duyet), None)
    if k.nay('ben') == 'hp' and dt and cu['dt_duyet'] not in ai.k['duyet'] and (ai.du['duyet'] or not cu['dt_duyet']):
        k.dat('dt_duyet', dt, 'Người duyệt phía khách', lambda i: ten.nguoi(k=[i]))
    vai = {}
    for loai, i in db.execute("SELECT loai,ai FROM dv_ph WHERE hm_id=? AND loai IN('u','gs','dt') ORDER BY ai", (cu['id'],)):
        vai.setdefault(loai, []).append(i)
    for loai, m, ds in (('u', 'ho_tro', [*du_u, *ai.u['ho_tro']]), ('gs', 'gs', ai.u['gs'][:1])):
        co = vai.get(loai, [])
        moi = sorted(i for i in _hop(co, ds, ai.du[m] and not du_u or loai == 'gs') if loai == 'gs' or i not in nhom)[:dv_vai.HO_TRO]
        if ds and moi != co and not (k.xong and co):
            k.ph[loai] = moi
            k.ghi(NGUOI[m], ten.nguoi(co), ten.nguoi(moi))
    co, chinh = vai.get('dt', []), {k.nay('dt_lam'), k.nay('dt_duyet')}
    moi = sorted(i for i in {*co, *du_k, *ai.moi_khach('duyet', 'gs', 'ho_tro')} if i not in chinh)
    if len(moi) > bk.TOI_DA:
        k.giu.append(f'Chỉ ghi được {bk.TOI_DA} người phía khách cùng tham gia')
        moi = (co + [i for i in moi if i not in co])[:bk.TOI_DA]
    if moi != co:
        k.ph['dt'] = moi
        k.ghi('Phía khách cùng tham gia', ten.nguoi(k=co), ten.nguoi(k=moi))
    k.giu += sot(ai, ten, {'lam': ai.u['lam'], 'ho_tro': ai.u['ho_tro'], 'duyet': {k.nay('duyet_id')}, 'gs': k.ph.get('gs', vai.get('gs', ()))}, ai.k)
    _hm_tt(k, v)
    if 'han' in k.cot:
        k.cot |= dv_ht.doi_han(cu, k.cot['han'])
    return k


def _ap_hm(x, k):
    db, i = x.db, k.cu['id']
    if 'cl' in k.ph:
        cl.luu(db, i, k.ph['cl'])
    elif 'lam_id' in k.cot:
        cl.luu(db, i, [n for n in cl.cung(k.cu) if n != k.cot['lam_id']])
    for loai in ('u', 'gs', 'dt'):
        if loai in k.ph:
            db.execute('DELETE FROM dv_ph WHERE hm_id=? AND loai=?', (i, loai))
            for n in k.ph[loai]:
                chen(db, 'dv_ph', dict(hm_id=i, loai=loai, ai=n))
    dv._ghi(db, i, dict(k.cot))
    if k.cot.get('tt') == dv.XONG:
        dv_ket_qua.duyet(db, i)
    if k.cot.get('mo_ta') == '':
        dv.ghi_buoc(db, i, x.user['id'], 'Mô tả cũ, khách không thấy', k.cu['mo_ta'])


# ---------- Bài mạng xã hội, sản xuất nội dung ----------
def _vai(db, k, ai, ten, cac):
    """Người hai bên ở từng vai. cac: [(cột, vai ở cột dt, cột bảng cũ, tên vai)], vai duyệt đứng cuối."""
    khach, moi_ai = cu_vai(k.cu), vai_khach([c[1] for c in cac], ai)
    for cot, vai, m, muc in cac:
        U, cu, lam = ai.u[m], k.cu[cot], {k.nay(c[0]) for c in cac[:-1]}
        if vai == 'duyet':
            U = [i for i in (duyet(db, U, lam),) if i]
        elif k.cu['duyet_id'] in U:
            k.giu.append(f"{ten.nguoi([k.cu['duyet_id']])} đang là người duyệt nên không ghi là {muc.lower()}")
            U = [i for i in U if i != k.cu['duyet_id']]
        if U and cu not in ai.u[m] and (ai.du[m] or not cu):
            k.dat(cot, U[0], muc, lambda i: ten.nguoi([i]))
        co = khach.get(vai, [])
        moi = _hop(co, moi_ai.get(vai, []), ai.du[m])[:bk.TOI_DA]
        if set(moi) != set(co) and not (k.xong and co):
            khach[vai] = moi
            k.cot['dt'] = json.dumps({c[1]: khach[c[1]] for c in cac if khach.get(c[1])})
            k.ghi(f'{muc} phía khách', ten.nguoi(k=co), ten.nguoi(k=moi))
    k.giu += sot(ai, ten, {m: {k.nay(c)} for c, _, m, _ in cac}, {m: khach.get(vai, ()) for _, vai, m, _ in cac})


def _bai(db, _bang, cu, v, ai, ten):
    k = Ke(cu, cu['tt'] == dv_bai.DANG)
    _vai(db, k, ai, ten, [('viet_id', 'viet', 'lam', 'Người viết'), ('duyet_id', 'duyet', 'duyet', 'Người duyệt')])
    k.ngay(v, (('ngay', 'Ngày đăng'),))
    k.dat('link', dv.doc_link(v.get('link')), 'Link bài đã đăng')
    if (l := dv.doc_link(v.get('thiet_ke'))) and l != cu['thiet_ke']:
        if cu['tt'] >= dv_bai.CHO and cu['thiet_ke']:
            k.giu.append('Link thiết kế đã gửi duyệt nên giữ nguyên')
        else:
            k.dat('thiet_ke', l, 'Link thiết kế')
    tt, sua = tt_bai(v, k.nay('ngay'))
    if _tien(k, v, tt, sua, dv_bai.TT, dv_bai.CHO):
        k.cot |= dict(dang_ngay=min(k.nay('ngay') or hom_nay(), hom_nay())) if tt == dv_bai.DANG else dict(gui_luc=bay_gio()) if tt == dv_bai.CHO else {}
    return k


def _tien(k, v, tt, sua, ten, cho):
    """Đổi bước: đi tới, hoặc về bước làm khi bảng cũ ghi cần sửa. cho: bước chờ duyệt xa nhất còn được kéo về từ đó. Trả True khi bước đi tới."""
    cu = k.cu
    if k.xong:
        if tt < cu['tt'] and (sua or tt):
            k.giu.append('Đã xong trong CRM nên giữ nguyên trạng thái')
        return False
    if sua:
        if cu['tt'] > cho:
            k.giu.append('Bước này đã duyệt trong CRM nên không kéo về sửa')
        elif cu['tt'] == cho or not cu['tra']:
            k.cot |= dict(tt=tt, tra=loi_sua(v))
            k.ghi('Trạng thái', ten[cu['tt']], f'{ten[tt]}, cần sửa')
        return False
    if tt <= cu['tt']:
        return False
    k.cot |= dict(tt=tt, tra='')
    k.ghi('Trạng thái', ten[cu['tt']], ten[tt])
    return True


def _sx(db, bang, cu, v, ai, ten):
    L = dv_sx.LOAI[bang]
    k, kieu = Ke(cu, bool(cu['xong'])), [b[1] for b in L['buoc']]
    _vai(db, k, ai, ten, [(c, c[:-3], c[:-3], t) for c, t in L['nguoi'].items()] + [('duyet_id', 'duyet', 'duyet', 'Người duyệt')])
    k.ngay(v, (('tu', 'Bắt đầu'), ('han', 'Hạn'), ('ngay', 'Dự kiến đăng')))
    nd = json.loads(cu['nd'])
    moi, khoa = dict(nd), {c for _, _, c in L['buoc'][:cu['tt']] if c}
    for c in L['cot']:
        l = v.get('o_' + c[0]) if la_link(bang, c[0]) else ''
        if l and l != nd.get(c[0]):
            if nd.get(c[0]) and (k.xong or c[0] in khoa):
                k.giu.append(f'{c[1]} đã nộp nên giữ nguyên')
                continue
            moi |= dv_sx.doc_nd(bang, {c[0]: l})
            k.ghi(c[1], nd.get(c[0], ''), l)
    if moi != nd:
        k.cot['nd'] = json.dumps(moi, ensure_ascii=False)
    tt, sua = tt_sx(bang, v)
    if _tien(k, v, tt, sua, [b[0] for b in L['buoc']], tt + 1):
        k.cot |= dict(xong=1, xong_ngay=min(v.get('xong_ngay') or k.nay('ngay') or k.nay('han') or hom_nay(), hom_nay())) if kieu[tt] == 'xong' else dict(gui_luc=bay_gio()) if kieu[tt] == 'duyet' else {}
    return k


def _kt(_db, _bang, cu, v, ai, ten):
    k = Ke(cu, False)
    k.ngay(v, (('ngay', 'Ngày tài liệu'),))
    k.dat('link', dv.doc_link(v.get('link')), 'Link')
    tt = tt_kt(v | {'link': k.nay('link')})
    if tt != 'cho':
        k.dat('tt', tt, 'Phạm vi dùng', dv_tl_kt.TT.get)
    return k


# ---------- Cửa ----------
def ke(db, bang, i, v, ai, ten):
    """Phần sẽ đổi của mục i. Chỉ đọc."""
    loai = bang if bang in ('hm', 'bai', 'kt') else 'sx'
    cu = dv.lay(db, i) if loai == 'hm' else M.lay(db, loai, i)
    k = {'hm': _hm, 'bai': _bai, 'kt': _kt}.get(bang, _sx)(db, bang, cu, v, ai, ten)
    if ai.la:
        k.nhan.append(f"Người trên bảng cũ chưa có tài khoản: {', '.join(ai.la)}")
    return k


def ap(x, bang, k):
    """Ghi phần đã tính và một dòng lịch sử cũ → mới."""
    chu = '\n'.join([*(f"{d['muc']}: {d['cu'] or 'trống'} → {d['moi']}" for d in k.doi), *k.giu, *k.nhan])[:4000]
    if bang == 'hm':
        _ap_hm(x, k)
        return dv.ghi_buoc(x.db, k.cu['id'], x.user['id'], 'Cập nhật từ bảng cũ', chu)
    loai = bang if bang in ('bai', 'kt') else 'sx'
    M.ghi(x.db, loai, k.cu, k.cot, x.user['id'])
    M.nk(x.db, loai, k.cu['id'], x.user['id'], 'Cập nhật từ bảng cũ', chu)
