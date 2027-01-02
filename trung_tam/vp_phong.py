"""Màn Văn phòng, phần theo phòng: mô tả công việc từng phòng (sửa được), con số riêng của phòng, kết quả việc được giao của từng người.
Số bán hàng chỉ thuộc phòng Sale. Phòng nào chưa có nguồn số thì không trả số, không đoán."""
import re

from . import giao_viec, nen, so_loi, viec_han
from . import ns_nen as N
from .nen import Loi, route

# Mã phòng là mã chỗ ngồi trong hình (vp-mat-bang.js). viec: mỗi dòng một đầu việc
MAU = {
    'gd': ('Định hướng, duyệt việc và quyết định chung.', ('Giao mục tiêu cho từng phòng', 'Duyệt việc, duyệt đơn từ', 'Xem số cả công ty, gỡ chỗ vướng')),
    'mkt': ('Mang khách mới về đúng nhóm, đúng chi phí.', ('Lên, tăng, tắt quảng cáo', 'Viết bài, chữ quảng cáo, trang bán hàng', 'Xem chi phí, hiệu quả mỗi ngày', 'Báo Media hình ảnh, video cần làm')),
    'media': ('Làm hình ảnh, video cho quảng cáo và bán hàng.', ('Quay, chụp sản phẩm', 'Dựng video theo yêu cầu của Marketing', 'Sắp xếp kho hình, video')),
    'it': ('Giữ phần mềm chạy ổn, số liệu đúng.', ('Theo dõi máy chủ, sửa lỗi phần mềm', 'Nối dữ liệu POS, Facebook, Pancake', 'Cấp tài khoản, phân quyền')),
    'vh': ('Đưa hàng tới khách và lo việc nội bộ.', ('Chuẩn bị hàng, gửi vận đơn', 'Theo dõi giao hàng, hàng hoàn', 'Xử lý sự cố đơn hàng', 'Chấm công, đơn từ, thu chi')),
    'sale': ('Tư vấn, chốt đơn và chăm khách quay lại.', ('Gọi khách mới, trả lời tin nhắn', 'Lên đơn, xác nhận đơn', 'Chăm sóc sau mua, chăm lại khách cũ')),
    'le': ('Đón khách, nhận điện thoại, chuyển đúng người.', ('Tiếp khách tới văn phòng', 'Nhận hàng, thư gửi tới')),
    'hop2': ('Nơi phối hợp: từ hai người cùng mở Chat nội bộ thì vào đây.', ()),
    'hop1': ('Chỗ phối hợp thêm khi Phòng họp dự án đã đông.', ()),
    'tra': ('Người chưa sẵn sàng làm việc ở đây. Mở CRM và thao tác là về lại phòng mình.', ()),
}


def mo_ta():
    """{mã phòng: {mo_ta, viec: [...], sua: đã sửa khác mẫu}}"""
    sua = N.cai_dat()['vp_phong']
    return {k: {'mo_ta': a, 'viec': list(b), 'sua': False} | ({**sua[k], 'sua': True} if k in sua else {}) for k, (a, b) in MAU.items()}


def _dong(v, ten, dai):
    if not isinstance(v, str):
        raise Loi(f'{ten} chưa đúng')
    v = re.sub(r'\s+', ' ', v).strip()
    if len(v) > dai:
        raise Loi(f'{ten} dài quá {dai} chữ')
    return v


@route('POST', '/tt/api/van-phong/phong', vai=('lanh_dao',))
def luu(x):
    """{ph, mo_ta, viec: [tối đa 8 dòng]} lưu mô tả công việc của phòng; {ph, mau: true} về lại mẫu. Trả {phong: mô tả mọi phòng}."""
    ph = x.body.get('ph')
    if not isinstance(ph, str) or ph not in MAU:
        raise Loi('Không có phòng này', 404)
    moi = None
    if x.body.get('mau') is not True:
        ds = x.body.get('viec')
        if not isinstance(ds, list) or len(ds) > 8:
            raise Loi('Mỗi phòng tối đa 8 đầu việc')
        moi = {'mo_ta': _dong(x.body.get('mo_ta'), 'Mô tả', 200), 'viec': [v for v in (_dong(v, 'Đầu việc', 120) for v in ds) if v]}
        if not moi['mo_ta']:
            raise Loi('Viết một câu mô tả phòng này làm gì')
    with N.ghi():
        sua = {k: v for k, v in N.cai_dat()['vp_phong'].items() if k != ph}
        N.dat_cai('vp_phong', sua | ({ph: moi} if moi else {}))
    nen.nhat_ky(x.user['id'], 'Sửa mô tả công việc của phòng' if moi else 'Đưa mô tả phòng về mẫu', ph)
    return {'phong': mo_ta()}


def _loi_dang_mo():
    c = so_loi.mo()
    try:
        return c.execute("SELECT COUNT(*) FROM su_co WHERE tt IN('moi','tai_phat')").fetchone()[0]
    finally:
        c.close()


def so_du_an(k, nay):
    """Số của một dự án cho các phòng, từ số Tổng quan đã có sẵn. Tồn đơn là của lúc này nên xem ngày cũ thì không có."""
    if not isinstance(k, dict):
        return {}
    kq, ads, ton = {}, (k.get('nay') or {}).get('ads') or {}, k.get('ton') or {}
    if ads.get('chi') is not None:
        kq['ads'] = {c: ads.get(c) for c in ('chi', 'dt', 'don')}
    if nay and ton:
        kq['ton'] = {c: (ton.get(c) or {}).get('so', 0) for c in ('cho_giao', 'dang_giao', 'chua_thu')} | {'su_co': ton.get('su_co') or 0}
    return kq


def so_chung(x):
    """Số chung cả công ty của lúc này: đơn từ chờ duyệt, việc chờ mình duyệt, lỗi phần mềm (chỉ Chủ hệ thống)."""
    return {'don_tu': N.db().execute("SELECT COUNT(*) FROM don WHERE trang_thai='cho'").fetchone()[0], 'cho_duyet': len(giao_viec.cho_duyet(x.user)), 'loi': _loi_dang_mo() if x.la('chu') else None}


def viec_xong(u, ids, ngay):
    """{tài khoản: {nay, bay, han, dung, thieu?}}: việc được giao đã xong trong ngày, trong 7 ngày; 7 ngày qua có mấy việc tới hạn, mấy việc nộp đúng hạn (viec_han.py). thieu: mấy việc tới hạn đang chờ duyệt mà chưa có số lúc nộp, không nằm trong han; chỉ có khi khác 0.
    Gồm giao việc và việc trong chat, chỉ đếm số. Người mà người xem không được thấy việc thì không có trong kết quả."""
    thay = None if giao_viec.het(u) else giao_viec.duoi(u) | {u['id']}
    ids = [i for i in ids if i and (thay is None or i in thay)]
    if not ids:
        return {}
    o, tu = ','.join('?' * len(ids)), nen.lui_ngay(6, ngay)[:10]
    kq = {i: dict.fromkeys(('nay', 'bay', 'han', 'dung'), 0) for i in ids}
    for r in nen.db().execute(f"""SELECT ai,SUM(substr(xong,1,10)=?),SUM(substr(xong,1,10) BETWEEN ? AND ?),SUM(han BETWEEN ? AND ? AND co),SUM(han BETWEEN ? AND ? AND co AND dung),SUM(han BETWEEN ? AND ? AND NOT co) FROM (
            SELECT v.ai,CASE WHEN v.tt=3 THEN v.xong_luc ELSE '' END xong,v.han,{viec_han.DUNG} dung,{viec_han.CO_SO} co FROM giao_viec v WHERE v.bo=0 AND v.ai IN({o}) AND (v.han>=? OR v.xong_luc>=?)
            UNION ALL SELECT w.tk_id,w.xong,substr(w.han,1,10),(w.xong<>'' AND substr(w.xong,1,length(w.han))<=w.han),1 FROM tc_viec w JOIN tc_tin t ON t.id=w.tin_id AND t.xoa='' WHERE w.dong=0 AND w.tk_id IN({o}) AND (w.han>=? OR w.xong>=?)) GROUP BY ai""",
                              (ngay, tu, ngay, tu, ngay, tu, ngay, tu, ngay, *ids, tu, tu, *ids, tu, tu)):
        kq[r[0]] = dict(zip(kq[r[0]], r[1:5])) | ({'thieu': r[5]} if r[5] else {})
    return kq
