"""Ai đọc được bài hướng dẫn nào. Chủ dự án chốt ngày 30/12/2026: phần lõi ai cũng đọc, bài của màn nào thì chỉ người mở được màn đó đọc, bài vận hành chỉ Chủ hệ thống đọc.
Bảng bài với màn, màn với quyền nằm ở quyen-bai.json do huong-dan/dung.py tính từ mã. Quyền trong từng dự án hỏi chính dự án đó (GET /noi-bo/quyen)."""
import json
import threading
import time

from . import du_an, goi_thue, huong_dan, nen, phan_luong, tai_khoan, tinh_nang
from .nen import Loi, one

GIU_NGUOI, GIU_DU_AN, GIU_HONG, CHO = 15, 60, 5, 3  # giây: nhớ kết quả của một người, quyền của một dự án, lần hỏi hỏng; chờ dự án trả lời
TRONG = {'man': {}, 'bai': {}}
_khoa, _nguoi, _da = threading.Lock(), {}, {}


def bang():
    f = huong_dan.lay('quyen-bai.json')
    return json.loads(f[0].data) if f else TRONG


def nguoi(uid):
    return one(nen.db().execute('SELECT * FROM tai_khoan WHERE id=?', (uid,)))


def quyen_da(ma):
    """Quyền trong một dự án. Dự án đang tắt hoặc chậm thì dùng lần hỏi được gần nhất, chưa có lần nào thì coi như chưa có quyền gì ở đó."""
    nay = time.monotonic()
    het, kq = _da.get(ma, (0, None))
    if nay < het:
        return kq
    try:
        kq, giu = phan_luong.gop(('huong-dan', ma), lambda: du_an.goi(ma, 'GET', '/noi-bo/quyen', cho=CHO), CHO + 1), GIU_DU_AN
    except Loi:
        giu = GIU_HONG
    _da[ma] = nay + giu, kq
    return kq


def man_o(u, ma, q, bang):
    """Màn người này mở được ở một dự án. q: câu trả lời của quyen_da."""
    v = tai_khoan.vao_du_an(u, ma)
    return man_ho_so(v['nguoi_id'], ma, q, bang) if v else set()


def man_ho_so(nguoi_id, ma, q, bang):
    """Như man_o, khi đã biết mã hồ sơ của người này trong dự án."""
    if not isinstance(q, dict):
        return set()
    cua, co = set(q['quyen'].get(q['vai'].get(str(nguoi_id)), ())), set()
    for man, noi in bang['man'].items():
        can = noi.get(ma, noi.get(q['loai']))
        if can is not None and man not in q['tat'] and (not can or cua & set(can)):
            co.add(man)
    return co


def _man_da(u, bang):
    """Màn người này mở được, gộp từ mọi dự án họ đang vào được."""
    cac = [d['ma'] for d in tai_khoan.du_an_cua(u['id'])]
    hoi, co = phan_luong.hoi(cac, quyen_da, CHO + 1, 'Hướng dẫn') if cac else {}, set()
    for ma in cac:
        co |= man_o(u, ma, hoi[ma], bang)
    return co


def _tat():
    """Màn không có ở bản của công ty thuê: phần riêng của đơn vị vận hành, và tính năng ngoài gói."""
    if not goi_thue.LA_KHACH:
        return set()
    da, tt = tinh_nang.man_tat(goi_thue.tinh_nang_co())
    return goi_thue.CAM_MAN - goi_thue.TRUNG_MAN | da | tt


def _tinh(u):
    b_ = bang()
    chu, tat = u['vai_he_thong'] == 'chu', _tat()
    if chu and not goi_thue.LA_KHACH:
        return frozenset(b_['bai'])
    co = set(tai_khoan.man_tt(u)) | _man_da(u, b_)
    if chu:  # chủ công ty thuê: mọi bài của các màn có trong gói, kể cả dự án chưa mở
        co |= {m for m, noi in b_['man'].items() if set(noi) & {'tt', 'bl', 'dv'}}
    ra = set()
    for ma, b in b_['bai'].items():
        man = set(b['man']) - tat - {'chon'}  # màn Vào dự án ai cũng mở được, không nói lên quyền gì
        if b['man'] and not man or b['chu'] and not chu:
            continue
        if b['moi'] or not b['man'] or man & co:
            ra.add(ma)
    return frozenset(ra)


def thay(u):
    """Mã các bài người này đọc được."""
    if not u:
        return frozenset()
    k, nay = (u['id'], u['vai_he_thong']), time.monotonic()
    het, kq = _nguoi.get(k, (0, None))
    if nay >= het:
        kq = _tinh(u)
        with _khoa:
            if len(_nguoi) > 500:
                _nguoi.clear()
            _nguoi[k] = nay + GIU_NGUOI, kq
    return kq


def duoc(ma, u):
    """ma trống: mục lục hoặc đường dẫn không phải bài nào, không có gì để giấu."""
    return not ma or ma in thay(u)
