"""Bật tính năng riêng đã có sẵn mã của một dự án, ngay trong CRM, không cần máy cá nhân. Chủ dự án đồng ý ngày 31/12/2026.

Bản mã lên từ GitHub không được đổi du_an.json. Phần cần khai thêm nằm ở du_an/<ma>/tinh_nang.json, đi cùng bản mã; người giao việc cho đội xem trước rồi nhập mật khẩu để bật.
Chỉ thêm, không bớt, không sửa quyền và vai trò đang có, không gán vai trò cho ai. Nội dung thêm chỉ lấy từ tệp trong bản mã, không nhận từ trình duyệt.
Bản khai cũ cất ở lich-su của dự án. Dự án không mở được thì tự trả bản cũ (api_du_an.doi_khai)."""
import copy
import logging
import os

from . import api_du_an as A, du_an, goi_thue, len_ban, nen, so_yeu_cau as S
from .nen import Loi, nhat_ky, route

THEM = ('quyen', 'vai_tro', 'api', 'js', 'css', 'js_sau')


def _tinh_nang(ma):
    p = os.path.join(nen.DU_AN, ma, 'tinh_nang.json')
    try:
        ds = A._json(p) if os.path.isfile(p) else []
    except (OSError, ValueError):
        return []
    return [t for t in ds if isinstance(t, dict) and isinstance(t.get('them'), dict) and not set(t['them']) - set(THEM)] if isinstance(ds, list) else []


def them_vao(khai, t):
    """Khai báo mới sau khi thêm tính năng t. Mục nào đã có thì giữ nguyên bản đang có."""
    d, them = copy.deepcopy(khai), t['them']
    for nhom, ds in them.get('quyen', []):
        da = {q[0] for _, x in d.get('quyen', []) for q in x}
        moi = [q for q in ds if q[0] not in da]
        if moi:
            cu = next((x for ten, x in d.setdefault('quyen', []) if ten == nhom), None)
            cu.extend(moi) if cu is not None else d['quyen'].append([nhom, moi])
    for k in ('api', 'js', 'css'):
        if moi := [x for x in them.get(k, []) if x not in d.get(k, [])]:
            d[k] = [*d.get(k, []), *moi]
    for k in ('vai_tro', 'js_sau'):
        if moi := {m: v for m, v in them.get(k, {}).items() if m not in d.get(k, {})}:
            d[k] = {**d.get(k, {}), **moi}
    return d


def _san():
    """Dự án đội đã soạn sẵn mà CRM chưa có. Tạo vẫn đi qua đường tạo thường, với đủ phép kiểm của nó."""
    try:
        ds = A._json(os.path.join(nen.GOC, 'trung_tam', 'du_an_san.json'))
    except (OSError, ValueError):
        return []
    co = {d['ma'] for d in du_an.danh_sach()}
    return [d for d in ds if d['ma'] not in co and not os.path.exists(A._thu_muc(d['ma']))]


def _duoc(x):
    return not goi_thue.LA_KHACH and S.duoc_xem(x.user)


def _ke(d, ds):
    ra, khai, phien = [], A._doc_khai(d['ma']), A._phien(d['ma'])
    for t in ds:
        q = {k: (ten, mo) for _, ds_q in t['them'].get('quyen', []) for k, ten, mo in ds_q}
        ra.append({'ma_da': d['ma'], 'ten_da': d['ten'], **{k: str(t.get(k) or '') for k in ('ma', 'ten', 'mo_ta', 'ai_thay')}, 'co': them_vao(khai, t) == khai, 'phien': phien, 'quyen': list(q.values()),
                   'vai': [{'ten': v['ten'], 'mo_ta': v['mo_ta'], 'quyen': [q[k][0] for k in v['quyen'] if k in q]} for v in t['them'].get('vai_tro', {}).values()]})
    return ra


@route('GET', '/tt/api/du-an/tinh-nang', vai=('chu',))
def xem(x):
    """-> {ds: [{ma_da, ten_da, ma, ten, mo_ta, ai_thay, co, phien, quyen: [[tên, mô tả]], vai: [{ten, mo_ta, quyen: [tên]}]}], san: [thân của POST /tt/api/du-an/tao]}. Người không được bật thì danh sách rỗng."""
    ra = []
    for d in du_an.danh_sach() if _duoc(x) else []:
        ds = _tinh_nang(d['ma']) if d['trang_thai'] != 'thieu' else []
        if not ds:
            continue
        try:
            ra += _ke(d, ds)
        except (Loi, TypeError, ValueError, KeyError, AttributeError) as e:  # một dự án khai sai không được làm mất nút của dự án khác
            logging.warning('Tính năng của %s khai chưa đúng: %s', d['ma'], type(e).__name__)
    return {'ds': ra, 'san': _san() if _duoc(x) else []}


@route('POST', '/tt/api/du-an/tinh-nang', vai=('chu',))
def bat(x):
    """{ma_da, ma, phien, mat_khau} -> {doi}."""
    if not _duoc(x):
        raise Loi('Chỉ người giao việc cho đội mới bật được tính năng', 403)
    len_ban.can_mk(x)
    b = x.body
    with A._khoa_viec():
        khai = A._doc_khai(b.get('ma_da'))
        ma = khai['ma']
        r = du_an.theo_ma(ma)
        t = next((t for t in _tinh_nang(ma) if t.get('ma') == b.get('ma')), None)
        if not t:
            raise Loi('Không có tính năng này', 404)
        if b.get('phien') != A._phien(ma):
            raise Loi('Thiết lập dự án vừa đổi. Tải lại trang rồi bật lại', 409)
        moi = them_vao(khai, t)
        if moi == khai:
            return {'doi': False}
        if loi := A._kiem(moi):
            raise Loi('; '.join(loi[:5]))
        A.doi_khai(x.user['id'], ma, r['bat'], moi)
    nhat_ky(x.user['id'], 'Bật tính năng dự án', str(t.get('ten')), ma=ma)
    return {'doi': True}
