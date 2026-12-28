"""Đọc tồn kho đã lấy từ POS Cake (pk_kho.py), dùng chung cho màn Tồn kho, Khách chờ hàng và tin báo. Chỉ đọc."""
import datetime as dt
import json

from .. import du_an
from ..core import bay_gio, rows
from . import cau_hinh, pancake as pc, pk_kho

CU_SAU = 60  # phút không cập nhật được thì coi là số cũ
SO = ('ban', 'no', 'that', 'cho', 'dat', 'giao', 've', 'loi')


def tinh_hinh(db):
    """Kết nối đang ra sao, số lấy lúc nào. co = đã có số của đúng cửa hàng đang nối."""
    ch, st = cau_hinh(db, pc.NGUON), cau_hinh(db, pk_kho.TT_LUU)
    dung_shop = bool(st) and st.get('shop') == ch.get('shop')
    luc, bat = st.get('luc', '') if dung_shop else '', bool(ch.get('bat'))
    cu = bool(luc) and (not bat or dt.datetime.fromisoformat(luc) < dt.datetime.fromisoformat(bay_gio()) - dt.timedelta(minutes=CU_SAU))
    return {'bat': bat, 'co': bool(luc), 'luc': luc, 'cu': cu, 'chua_nhap': bool(luc) and chua_nhap(db), 'loi': ch.get('dung') or ((ch.get('phan') or {}).get(pk_kho.MA) or {}).get('loi', '')}, st if dung_shop else {}


def chua_nhap(db):
    """Cửa hàng không quản kho ở POS Cake: có mẫu hàng mà mọi kho đều 0, không có gì đang đặt mua hay hoàn về. Số 0 đó là chưa nhập, không phải hết hàng."""
    r = db.execute('SELECT COUNT(*), COALESCE(SUM(an=0 AND (ban>0 OR that>0 OR dat>0 OR ve>0 OR giao>0)),0), COALESCE(SUM(an),0) FROM pos_ton').fetchone()
    return bool(r[0]) and not r[1] and not r[2]


def bien_the(db, kho=None, ma=None):
    """Tồn cộng theo biến thể. biet = có ít nhất một kho xem được số. Kho nào âm thì tính là nợ hàng, không trừ vào kho khác. ma: một mã hoặc nhiều mã CRM."""
    noi, dk, a = 'LEFT JOIN', '1=1', [pc.NGUON]
    if kho is not None:
        noi, a = 'JOIN', [kho, pc.NGUON]
    if ma is not None:
        dk = 'n.ma IN(SELECT value FROM json_each(?))'
        a.append(json.dumps([ma] if isinstance(ma, str) else sorted(ma)))
    ds = rows(db.execute(f"""SELECT b.*, COALESCE(n.ma,'') crm, COALESCE(SUM(t.an=0),0) biet, COALESCE(SUM(MAX(t.ban,0)),0) ban, COALESCE(-SUM(MIN(t.ban,0)),0) no,
        {','.join(f'COALESCE(SUM(t.{k}),0) {k}' for k in SO[2:])}, COALESCE(SUM(t.tb),0) tb, COALESCE(SUM(t.sap),0)>0 AND COALESCE(SUM(t.ban>0 AND t.sap=0),0)=0 sap
        FROM pos_bt b {noi} pos_ton t ON t.bt=b.id{' AND t.kho=?' if kho is not None else ''} LEFT JOIN sp_ngoai n ON n.nguon=? AND n.ma_ngoai=b.id WHERE {dk} GROUP BY b.id""", a))
    if ds and chua_nhap(db):
        for b in ds:
            b['biet'] = b['no'] = 0
    return ds


def theo_loai(db, ma):
    """{(mã CRM, màu, size): số bán được, None nếu khóa không xem được số} của các mã đang hỏi, màu và size viết giống màn Sản phẩm."""
    khai = {r['ma']: {k: json.loads(r[k] or '[]') for k in ('mau_sac', 'size')} for r in rows(db.execute('SELECT ma,mau_sac,size FROM san_pham WHERE ma IN(SELECT value FROM json_each(?))', (json.dumps(sorted(ma)),)))}
    luat, kq = du_an.luat(), {}
    for b in bien_the(db, ma=khai) if khai else ():
        if b['crm'] in khai and not b['ngung']:
            k = (b['crm'], *(luat.chuan_bien_the(loai, b[cot], khai[b['crm']][loai]) if b[cot] and loai in du_an.D['bien_the'] else '' for loai, cot in (('mau_sac', 'mau'), ('size', 'size'))))
            kq[k] = kq.get(k) if not b['biet'] else (kq.get(k) or 0) + b['ban']
    return kq
