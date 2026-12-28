"""Phiếu giao việc cho các bước làm video. Dự án cho biết bước nào đã có người làm mà chưa có phiếu; ở đây gom theo người và bước rồi tạo phiếu bằng đúng đường giao việc chung,
nên ai được giao cho ai, giờ phản hồi, chuông báo đều như phiếu thường. Cả loạt 12 video chỉ ra một phiếu "Dựng video, 12 video" cho mỗi người, không bắn 12 chuông.
Phiếu và bảng Phòng Media chưa kéo trạng thái của nhau: người làm bấm Xong ở phiếu, còn video qua bước nào thì theo bảng."""
import threading

from . import du_an, giao_viec, nen, tai_khoan
from .nen import Ctx, Loi, hom_nay, route, so_nguyen

_khoa = {}


def _ngay(s):
    return f'{s[8:10]}/{s[5:7]}'


@route('POST', '/tt/api/media/phieu')
def phieu(x):
    """{ma, bai, loat} -> {so, bo_qua: [câu nói bước nào chưa giao được và vì sao]}"""
    ma, bai, loat = x.body.get('ma'), so_nguyen(x.body.get('bai'), 'Mã video'), x.body.get('loat') is True
    tv = tai_khoan.vao_du_an(x.user, ma) if isinstance(ma, str) else None
    if not tv:
        raise Loi('Bạn chưa có tên trong dự án này', 403)
    goi = {'nguoi': tv['nguoi_id'], 'bai': bai, 'loat': loat}
    with _khoa.setdefault(ma, threading.Lock()):  # hai người bấm cùng lúc không ra hai bộ phiếu
        kq = du_an.goi(ma, 'POST', '/noi-bo/media/can-phieu', goi)
        tk = {r[0]: (r[1], r[2]) for r in nen.db().execute("""SELECT v.nguoi_id,t.id,t.ten FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id JOIN tai_khoan t ON t.id=v.tai_khoan_id
            WHERE d.ma=? AND v.mo>0 AND v.nguoi_id IS NOT NULL AND t.hoat_dong=1""", (ma,))}
        nhom = {}
        for r in kq['ds']:
            nhom.setdefault((r['nguoi_id'], r['buoc']), []).append(r)
        xong, bo_qua = [], []
        for (nguoi, _), ds in nhom.items():
            if nguoi not in tk:
                bo_qua.append(f"{ds[0]['ten']}: người làm chưa có tài khoản")
                continue
            try:
                i = giao_viec.luu(Ctx(x.user, _phieu(kq, ds, ma) | {'ai': tk[nguoi][0]}, {}, b'', x.ip))['id']
            except Loi as e:
                bo_qua.append(f"{ds[0]['ten']}, {tk[nguoi][1]}: {e.msg}")
                continue
            xong += [{'bai_id': r['bai_id'], 'buoc': r['buoc'], 'nguoi_id': nguoi, 'viec_id': i} for r in ds]
        if xong:
            try:
                du_an.goi(ma, 'POST', '/noi-bo/media/da-phieu', goi | {'ds': xong})
            except Loi:
                raise Loi('Phiếu đã tạo nhưng dự án chưa ghi nhận. Xem ở Mục tiêu và giao việc trước khi bấm lại', 502) from None
    return {'so': len({r['viec_id'] for r in xong}), 'bo_qua': bo_qua}


def _phieu(kq, ds, ma):
    nay, mot = hom_nay(), len(ds) == 1
    ten = f"{ds[0]['ten']}: {ds[0]['bai'] if mot else str(len(ds)) + ' video, ' + kq['ten']}"
    mo = '\n'.join(f"Hạn {_ngay(r['den'])}: {r['bai']}" for r in ds)
    return {'ten': ten[:120], 'han': max(nay, max(r['den'] for r in ds)), 'xong_khi': f"Trên bảng Phòng Media, {'video đã' if mot else 'các video đều đã'} qua bước {ds[0]['ten'].lower()}"[:200],
            'mo_ta': f"Mở dự án {(du_an.theo_ma(ma) or {}).get('ten', ma)}, màn Phòng Media{', kênh ' + kq['kenh'] if kq['kenh'] else ''}.\n{mo}"[:2000], 'duyet': True}
