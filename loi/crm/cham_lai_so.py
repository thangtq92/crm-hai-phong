"""Cộng kết quả từng lần liên hệ theo nhóm chăm: khách, nói chuyện được, chốt, đơn, doanh thu. Màn Hiệu quả chăm lại và báo cáo Hiệu quả cùng dùng."""
from .cham_lai import DA_NOI
from .core import LY_DO, cong_ngay, rows
from .doanh_so import TINH, nhap


def _doc(db, tu, den, nhom=''):
    """Các lần liên hệ có đánh dấu trong kỳ (nhom: chỉ một nhóm), kèm đơn mà từng lần mang lại."""
    ds = rows(db.execute(f"""SELECT a.id,a.customer_id kh,COALESCE(a.user_id,0) nv,a.nhom,a.moc,a.dot,a.nghi,a.created luc,substr(a.created,1,10) ngay,
          {DA_NOI.replace('result', 'a.result')} noi, a.result LIKE '%: Từ chối liên hệ' tu_choi,
          COALESCE(NULLIF(TRIM(c.source),''),'Chưa rõ') nguon, TRIM(COALESCE(c.lost_reason,'')) ly_do, TRIM(COALESCE(c.concern,'')) ban_khoan
        FROM activities a JOIN customers c ON c.id=a.customer_id
        WHERE a.type='lien_he' AND a.nhom<>'' AND (?='' OR a.nhom=?) AND a.created>=? AND a.created<?""", (nhom, nhom, tu, cong_ngay(den, 1))))
    don = {}
    for o in db.execute(f"""SELECT o.cham_id,o.status,o.total,o.loai='Bán' ban,({TINH}) tinh FROM activities a JOIN orders o ON o.cham_id=a.id
        WHERE a.type='lien_he' AND a.created>=? AND a.created<? AND NOT {nhap()}""", (tu, cong_ngay(den, 1))):
        don.setdefault(o['cham_id'], []).append(o)
    for a in ds:
        a['don'] = don.get(a['id'], ())
        a['ly_do'] = a['ly_do'] or (a['ban_khoan'] if a['ban_khoan'] in LY_DO else 'Chưa ghi lý do')
    return ds


def _cong(ds):
    """Cộng một nhóm lần liên hệ. Mọi tỷ lệ tính theo khách, không theo số cuộc."""
    kh, noi, tc, chot = (set() for _ in range(4))
    r = dict(lan=len(ds), don=0, don_con=0, giao=0, dang_giao=0, doanh_thu=0)
    for a in ds:
        kh.add(a['kh'])
        if a['noi']:
            noi.add(a['kh'])
        if a['tu_choi']:
            tc.add(a['kh'])
        for o in a['don']:
            if not o['tinh']:  # đơn chờ xác nhận chưa là đơn ở mọi báo cáo, nhưng khách đó cũng không còn là chưa có đơn
                continue
            r['don'] += o['ban']
            if o['status'] in ('Hủy đơn', 'Hoàn hàng'):
                continue
            r['don_con'] += o['ban']
            if o['ban']:
                chot.add(a['kh'])
            if o['status'] == 'Giao thành công':
                r['giao'] += o['ban']
                r['doanh_thu'] += o['total']
            else:
                r['dang_giao'] += o['ban']
    return dict(khach=len(kh), noi=len(noi), tu_choi=len(tc), chot=len(chot), **r)


def _bang(ds, khoa, ten=None, thu_tu=None):
    """Chia theo khoa(a) rồi cộng từng phần. thu_tu: danh sách khóa luôn có mặt, đúng thứ tự."""
    kho = {k: [] for k in thu_tu or ()}
    for a in ds:
        kho.setdefault(khoa(a), []).append(a)
    kq = [dict(khoa=k, name=ten(k) if ten else k, **_cong(v)) for k, v in kho.items()]
    return kq if thu_tu else sorted(kq, key=lambda d: (-d['khach'], str(d['name'])))
