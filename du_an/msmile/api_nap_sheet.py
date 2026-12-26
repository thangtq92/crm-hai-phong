"""Msmile đọc gì từ Google Sheet: ba bảng số liệu (quảng cáo, doanh số, vận đơn) và, nếu Sheet có, các tab khách và đơn cũ.
Link, khóa, lịch tự lấy nằm ở lõi: crm/google_sheet.py."""
import hashlib
import json

from crm import google_sheet
from crm.core import Loi, bay_gio

from . import api_nap_ads as na
from . import api_nap_khach as nk
from .doc_xlsx import mo

TEP = 'Google Sheet'
VD_CU = 'Du_lieu_phan_loai'
CU = {'ads': na.TAB_ADS, 'ds': na.TAB_DS, 'vd': VD_CU}  # đoạn Apps Script đời đầu gửi khóa ngắn thay cho tên tab


def doc(nguon):
    """{'ads'|'ds'|'vd'|'ns': (dữ liệu đã dịch hoặc câu lỗi, dấu nội dung), 'khach': (tep, dấu)}."""
    if isinstance(nguon, dict):
        nguon = {CU.get(t, t): d for t, d in nguon.items()}
    ra = {}
    for loai, dong in na.doc_tep(nguon)[0].items():
        try:
            ra[loai] = na.dich(loai, dong), _dau(dong)
        except Loi as e:
            ra[loai] = e.msg, ''
    with mo(nguon) as s:
        co_khach = s.tim_tab(nk.TAB['kh']) and s.tim_tab(nk.TAB['don'])
    if co_khach:
        tep = nk.doc(nguon)
        dau = _dau([tep[k] for k in nk.TAB])
        tep['_don'] = nk.phan_don(tep)
        ra['khach'] = tep, dau
    if not ra:
        raise Loi(f'Sheet không có tab nào CRM đọc được. Cần tab "{na.TAB_ADS}", "{na.TAB_DS}", tab vận đơn, hoặc hai tab "{nk.TAB["kh"]}" và "{nk.TAB["don"]}"')
    return ra


def _dau(v):
    return hashlib.sha1(json.dumps(v, ensure_ascii=False).encode()).hexdigest()


def _loi(loai, msg):
    return dict(ten=na.TEN.get(loai, 'Khách và đơn cũ'), moi=0, doi=0, giu=0, bo=0, canh_bao=[], loi=msg)


def _mat_tab(dl, the):
    """Lần trước có mà nay không thấy: báo lỗi, số cũ giữ nguyên."""
    return [_loi(k, f"Sheet không còn tab {na.TEN.get(k, 'Khách hàng và Đơn hàng')}, số cũ giữ nguyên") for k in (*na.TEN, 'khach') if k in the and k not in dl]


def xem(db, user, dl, k):
    the, muc = k.get('the') or {}, []
    for loai in na.TEN:
        if loai in dl:
            p = dl[loai][0]
            muc.append(_loi(loai, p) if isinstance(p, str) else na.xem_truoc(db, loai, p))
    if 'khach' in dl:
        tep = {**dl['khach'][0], '_da_thay': the.get('da_thay', ())}
        muc += nk.xem_muc(db, tep)
    return {'muc': muc}


def nap(viet, user, dl, k):
    uid, the, muc = user and user['id'], dict(k.get('the') or {}), []
    muc += _mat_tab(dl, the)
    for loai in na.TEN:
        if loai not in dl:
            continue
        p, dau = dl[loai]
        if isinstance(p, str):
            muc.append(_loi(loai, p))
            continue
        with viet() as db:
            cu = db.execute('SELECT id,tep,luc FROM nap_ads WHERE bang=? ORDER BY id DESC LIMIT 1', (loai,)).fetchone()
            tu_sheet = cu and cu['tep'] == TEP  # vừa nạp tay một tệp khác thì phải so lại từ đầu
            if tu_sheet and the.get(loai) == dau:
                db.execute('UPDATE nap_ads SET luc=? WHERE id=?', (bay_gio(), cu['id']))
                na.luu_ten_page(db, p)
                muc.append(dict(ten=na.TEN[loai], moi=0, doi=0, giu=len(p['ra']), bo=p['bo'], canh_bao=[]))
                continue
            muc.append(na.ghi(db, loai, p, uid, TEP))
            if tu_sheet and cu['luc'][:10] == bay_gio()[:10]:  # tự lấy nhiều lần trong ngày thì lịch sử chỉ giữ một dòng
                db.execute('DELETE FROM nap_ads WHERE id=?', (cu['id'],))
            the[loai] = dau
    if 'khach' in dl:
        tep, dau = dl['khach']
        if the.get('khach') == dau:
            muc += [dict(ten=t, moi=0, doi=0, giu=n, bo=0, canh_bao=[]) for t, n in (('Khách hàng', len(nk.cac_so(tep))), ('Đơn cũ', len(tep['_don'][0])))]
        else:
            tep['_da_thay'] = set(the.get('da_thay', ()))
            with viet() as db:
                r = nk.nap(db, tep, uid, so_lai=False)
            with viet() as db:
                na.gan_vd(db)  # vận đơn nối với khách vừa thêm
            t, bo = r['them'], r['bo_qua']
            muc += nk.muc(tep, t['khach'] + t['tiem_nang'] + t['vip'], t['khach_dien_them'], t['don'], bo.get(nk.DA_CO, 0), bo)
            the.update(khach=dau, da_thay=sorted(tep['_da_thay'] | nk.cac_so(tep)))
    return muc, the


google_sheet.dang_ky('du_an', 'ms_nap', doc, xem, nap, tab=[na.TAB_ADS, na.TAB_DS, na.TAB_NS, na.TAB_VD, VD_CU, *nk.TAB.values()])
