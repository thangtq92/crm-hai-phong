"""Khóa của từng kết nối, cho màn Kết nối và khóa ở Trung tâm (GET, POST /noi-bo/khoa, GIAO-KEO.md mục 5).

Khóa vẫn nằm riêng ở từng dự án: Trung tâm chỉ chuyển lệnh, không giữ bản nào. Khóa mới luôn được hỏi thử bên kia trước, không dùng được thì khóa cũ còn nguyên.
Trung tâm đã kiểm người gọi là Chủ và mật khẩu. Không bao giờ trả khóa, chỉ 4 chữ cuối.
Dự án có kết nối riêng thì thêm một mục vào KHAI."""
from collections import namedtuple
from contextlib import nullcontext

from . import core, du_an, khoa_rieng
from .core import Loi, nhat_ky
from .nguon import ai_chat, lay_khoa, luu_khoa, nhip_api, pk_chat

# co(): dự án này có dùng kết nối này không. o: ô trong tệp khóa. dang(k): ném Loi khi sai dạng. thu: (doc, hoi), doc(db) đọc CSDL trước, hoi(k, đã đọc) gọi bên kia
# lúc đã nhả khóa ghi nên không được đụng CSDL, trả (một câu ngắn, thứ cần cho luu). luu(db, k, thứ đó), bo(db): lưu, xóa khóa cùng những việc phải đổi theo
Muc = namedtuple('Muc', 'co o dang thu luu bo')
AI = 'Khóa dùng được'


def _hoi_ai(ham, *a):
    try:
        return ham(*a)
    except ai_chat.LoiAI as e:
        raise Loi(e.msg.replace(' rồi bật lại', '')) from None


def _claude():
    """Một khóa dùng cho cả đọc tin nhắn, Phòng Media và Trợ lý chuyên môn."""
    def dang(k):
        if not ai_chat.DANG_KHOA.fullmatch(k):
            raise Loi('Khóa Claude bắt đầu bằng sk-ant-, lấy ở platform.claude.com, mục API keys. Chép lại cả dòng khóa')

    def doc(db):
        if du_an.DV:
            from . import dv_tc_cong
            return dv_tc_cong.model(db, 'claude')
        return ai_chat.cai(db)['model']

    def hoi(k, model):
        _hoi_ai(ai_chat.thu_khoa, k, model)
        return AI, None

    def luu(db, k, _):
        luu_khoa(ai_chat.KHOA, k)
        if ai_chat.cai(db)['dung']:
            ai_chat.luu_cai(db, dung='')

    def bo(db):
        luu_khoa(ai_chat.KHOA, '')
        if ai_chat.cai(db)['bat']:
            ai_chat.luu_cai(db, bat=False)
    return Muc(lambda: du_an.DV or pk_chat.co(), ai_chat.KHOA, dang, (doc, hoi), luu, bo)


def _ai_dv(cong):
    from . import dv_tc as T, dv_tc_cong as C

    def dang(k):
        if not C.DANG[cong][0].fullmatch(k):
            raise Loi(f'Khóa {C.TEN[cong]} bắt đầu bằng {C.DANG[cong][1]}. Chép lại cả dòng khóa')

    def hoi(k, _):
        ds = _hoi_ai(C.ds_model, cong, k)
        return f'{AI}, có {len(ds)} loại AI', ds

    def luu(db, k, ds):  # tài khoản mới có thể không có loại AI đang chọn
        luu_khoa(C.KHOA[cong], k)
        h = C.cau_hinh(db, cong)
        T.luu_cai(db, cong=T.cai(db)['cong'] | {cong: h | dict(ds=ds, model=h['model'] if h['model'] in {d['ma'] for d in ds} else '')})
    return Muc(lambda: True, C.KHOA[cong], dang, (lambda db: None, hoi), luu, lambda db: luu_khoa(C.KHOA[cong], ''))


KHAI = {'claude': _claude()}  # POS khai ở api_nguon.py, Facebook ở du_an/msmile/ads_that.py
if du_an.DV:
    KHAI |= {c: _ai_dv(c) for c in ('gpt', 'gemini')}


def xem(db, b, q):
    """-> {ds: [{ma, co, duoi}], them: khoa_rieng.xem}. ds: chỉ các kết nối dự án này có dùng và đặt được khóa từ Trung tâm."""
    ds = []
    for ma, m in KHAI.items():
        if m.co():
            k = lay_khoa(m.o)
            ds.append({'ma': ma, 'co': bool(k), 'duoi': k[-4:] if len(k) >= 16 else ''})
    return {'ds': ds, 'them': khoa_rieng.xem(db)}


def dat(db, b, q):
    """{ma, viec: thu | luu | bo, khoa} -> {chu}. thu: hỏi bằng khóa đang dùng. Nhả khóa ghi trong lúc chờ bên kia trả lời."""
    m, viec = KHAI.get(str(b.get('ma'))), b.get('viec')
    if not m or not m.co():
        raise Loi('Dự án này không dùng kết nối đó', 404)
    if viec == 'bo':
        m.bo(db)
        nhat_ky(db, None, 'Kết nối và khóa', f"Bỏ khóa {b['ma']} từ Trung tâm")
        return {'chu': 'Đã bỏ khóa'}
    if viec not in ('thu', 'luu'):
        raise Loi('Yêu cầu chưa đúng')
    k = lay_khoa(m.o) if viec == 'thu' else b['khoa'].strip() if isinstance(b.get('khoa'), str) else ''
    if not k:
        raise Loi('Chưa có khóa' if viec == 'thu' else 'Dán khóa vào ô trước khi lưu')
    m.dang(k)
    doc, hoi = m.thu
    can = doc(db)
    with core.ngoai_khoa(), nhip_api.thu_khoa_moi() if viec == 'luu' else nullcontext():
        chu, kem = hoi(k, can)
    if viec == 'luu':
        m.luu(db, k, kem)
        nhip_api.khoa_moi(b['ma'])
        nhat_ky(db, None, 'Kết nối và khóa', f"Đổi khóa {b['ma']} từ Trung tâm")
    return {'chu': chu}
