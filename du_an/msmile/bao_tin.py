"""Tin quảng cáo của Msmile cho chuông thông báo (xem crm/bao_tin.py). Lời khuyên lấy đúng luật của màn Tăng, tắt, lên camp và Ads từ POS, không tự đặt luật mới."""
import json
import threading

from crm.bao_tin import mo
from crm.core import cong_ngay, hom_nay, rows
from crm.nguon import cau_hinh

from . import ads_that, api_camp, fb_lenh, so_thu_qc
from . import api_phan_tich as pt

_nho, _khoa = {}, threading.Lock()  # tính cả trăm camp tốn hơn các việc khác, nên chỉ tính lại khi số liệu đổi


def _dau(db):
    """Đổi khi nạp số mới, lấy số Facebook mới, có người đánh dấu đã làm, hoặc sang ngày."""
    return (hom_nay(), cau_hinh(db, 'ads_that').get('luc', ''), *db.execute("SELECT (SELECT MAX(luc) FROM nap_ads), (SELECT COUNT(*)||MAX(luc) FROM camp_lenh WHERE da_lam=1), (SELECT MAX(xong_luc) FROM fb_lenh)").fetchone())


def _nen_tat(db):
    """Camp đang bật mà màn Tăng, tắt, lên camp khuyên tắt, trừ camp hôm nay đã đánh dấu làm rồi. Số đã cũ thì không khuyên."""
    s = api_camp.So(db)
    if not s.co or s.cu:
        return []
    xong = {(r[0], r[1]) for r in db.execute('SELECT camp,tk FROM camp_lenh WHERE ngay=? AND da_lam=1', (s.nay,))}
    return [(r['camp'], r['tk']) for r in s.dang_chay() if r['hanh_dong'] == 'tat' and (r['camp'], r['tk']) not in xong]


def _dung_tat(db):
    """Camp đang bật, nhìn Facebook thì thấy lỗ nhưng đơn thật 3 ngày nay vẫn trên hòa vốn."""
    if not ads_that.nap_luc(db):
        return []
    hv = pt.hoa_von(pt.con_lai(db, hom_nay()))
    t = pt.tinh(db, cong_ngay(hom_nay(), -2), hom_nay(), pt._loc({}), 'camp', pt.THAT)
    return [(d['ten'], d['tk']) for d in t['canh'] if d['bat'] and d['canh']['giu'] and (d['roas_fb'] or 0) < hv]


def _camp(db):
    with _khoa:
        dau = _dau(db)
        if _nho.get('dau') != dau:
            giu = _dung_tat(db)
            ten = {k[0] for k in giu}
            _nho.update(dau=dau, giu=giu, tat=[k for k in _nen_tat(db) if k[0] not in ten])  # hai nơi nói ngược nhau thì theo đơn thật, đừng xúi tắt
        return _nho['tat'], _nho['giu']


def _nhan_ban(db, moc):
    nay = db.execute("SELECT COALESCE(MAX(xong_luc),'') FROM fb_lenh").fetchone()[0]
    if not isinstance(moc, str):
        return nay, []
    kq = {}
    for r in rows(db.execute("SELECT cap,tt,user_id,buoc FROM fb_lenh WHERE loai='nhan_ban' AND tt IN('xong','hong') AND user_id IS NOT NULL AND xong_luc>? AND xong_luc<=?", (moc, nay))):
        bat = bool(json.loads(r['buoc'] or '{}').get('bat'))
        k = (r['user_id'], r['tt'], fb_lenh.CAP.get(r['cap'], 'Mục').lower(), bat)
        kq[k] = kq.get(k, 0) + 1
    return nay, [dict(loai='nhan_ban', ai=[u], n=n, nhieu=('Nhân bản xong {n} ' if tt == 'xong' else 'Nhân bản hỏng {n} ') + cap,
                      nd=('Bản mới đang chạy.' if bat else 'Bản mới đang tắt, chờ bạn bật.') if tt == 'xong' else 'Mở Lịch sử lệnh để xem lý do rồi bấm Làm tiếp.',
                      duong='#dao-ads?the=nhan-ban', nut='Xem') for (u, tt, cap, bat), n in kq.items()]


def _khoa_fb(db, ng):
    ch = cau_hinh(db, 'ads_that')
    if not ch.get('tk'):
        return
    han = ads_that.xem_han(ch)
    if ch.get('dung') and ch.get('nguon', 'fb') == 'fb':
        yield mo('khoa_fb', 'khoa_fb', ng.co('ms_ads', ads_that.QUYEN_NOI), ['khoa'], 'Khóa Facebook không dùng được nữa', 'Số quảng cáo ngừng cập nhật cho tới khi dán khóa mới.', '#ads-pos', 'Mở nguồn số', chu=True)
    elif han['tt'] == 'chan':
        yield mo('khoa_fb', 'khoa_fb', ng.co('ms_camp'), ['han'], 'Facebook đang giới hạn, số quảng cáo tạm dừng', f"CRM tự lấy lại lúc {han['het'][11:16]}." if han['het'] else 'CRM tự thử lại sau ít phút.', '#ads-pos', 'Xem', 360)


def tin(db, moc, ng):
    ai = ng.co('ms_camp')
    tat, giu = _camp(db) if ai else ([], [])
    ma = lambda ds: ['|'.join(k)[:120] for k in ds]  # noqa: E731
    luc, su_kien = _nhan_ban(db, moc.get('nb'))
    ds = list(_khoa_fb(db, ng))
    if tat:
        ds.append(mo('camp_tat', 'camp', ai, ma(tat), f'{len(tat)} camp nên tắt hôm nay', 'Đang lỗ hoặc đã chi nhiều mà chưa ra đơn.', '#dao-ads', 'Xem camp', 180))
    if giu:
        nay = hom_nay()
        ds.append(mo('camp_giu', 'camp', ng.co('ms_camp', 'ms_ads'), ma(giu), f'{len(giu)} camp đừng tắt vội', 'Facebook báo ít đơn, đơn thật vẫn có lãi.', f'#ads-pos?ky=chon&tu={cong_ngay(nay, -2)}&den={nay}&muc=canh', 'Xem đối chiếu', 180))
    if vuot := so_thu_qc.vuot_ngan_sach(db) if ai else []:
        ds.append(mo('camp_vuot', 'camp', ai, [f"{hom_nay()}|{r['camp']}|{r['tk']}"[:130] for r in vuot], f'{len(vuot)} camp chi quá 150% ngân sách ngày', 'CRM chỉ báo, không tự tắt. Mở xem rồi quyết định.', '#dao-ads?the=mau&phan=so', 'Xem camp', 180))
    return {'moc': {'nb': luc}, 'tin': ds, 'su_kien': su_kien, 'nhan': {'camp': ai, 'nhan_ban': ai, 'khoa_fb': ai}}
