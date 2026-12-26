"""API sự cố: kích ứng, khiếu nại sản phẩm."""
from . import rules
from .core import Loi, bay_gio, chen, chuoi, doc_int, doc_ngay, hom_nay, one, route, rows, sua
from .quyen import MAN_KHACH

MO, XONG = 'Đang xử lý', 'Đã xử lý'
MUC = ['Nhẹ', 'Vừa', 'Nặng']
VIEC_DUNG = "kind IN('goi','follow','cskh','khac')"


@route('GET', '/api/su_co', quyen=MAN_KHACH)
def ds_su_co(x):
    dk, a = ['1=1'], []
    if not x.co('xem_het'):
        dk.append('c.owner_id=?')
        a.append(x.user['id'])
    if x.q.get('tt'):
        dk.append('i.status=?')
        a.append(x.q['tt'])
    trang, moi = doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), doc_int(x.q.get('moi_trang') or 50, 'Số dòng', 1, 200)
    dk = ' AND '.join(dk)
    tong = x.db.execute(f'SELECT COUNT(*) FROM incidents i JOIN customers c ON c.id=i.customer_id WHERE {dk}', a).fetchone()[0]
    return {'tong': tong, 'ds': rows(x.db.execute(f"""SELECT i.*, c.name, c.phone, u.name user_name, g.name assignee_name
        FROM incidents i JOIN customers c ON c.id=i.customer_id
        LEFT JOIN users u ON u.id=i.user_id LEFT JOIN users g ON g.id=i.assignee_id
        WHERE {dk}
        ORDER BY i.status<>'{MO}',
          CASE WHEN i.status='{MO}' THEN CASE i.severity WHEN 'Nặng' THEN 0 WHEN 'Vừa' THEN 1 ELSE 2 END ELSE 3 END,
          i.created DESC, i.id DESC LIMIT ? OFFSET ?""", (*a, moi, (trang - 1) * moi)))}


@route('POST', '/api/su_co/tao', quyen=MAN_KHACH)
def tao(x):
    db, b = x.db, x.body
    c = rules.lay_khach(db, doc_int(b.get('customer_id'), 'Mã khách'), x.user)
    if rules.dang_su_co(db, c['id']):
        raise Loi('Khách đang có một sự cố chưa xử lý xong')
    sp, mo_ta, muc = chuoi(b.get('product'), 200), chuoi(b.get('description')), b.get('severity')
    if not sp:
        raise Loi('Nhập sản phẩm gặp sự cố')
    xay_ra = doc_ngay(b.get('occurred'), 'Ngày xảy ra')
    if xay_ra > hom_nay():
        raise Loi('Ngày xảy ra không được sau hôm nay')
    if muc not in MUC:
        raise Loi('Chọn mức độ')
    if not mo_ta:
        raise Loi('Mô tả tình trạng của khách')
    ql = one(db.execute("SELECT id,name FROM users WHERE role='quanly' AND active=1 ORDER BY mau, pw IS NULL, id LIMIT 1"))
    if not ql:
        raise Loi('Chưa có quản lý nào để nhận sự cố')
    iid = chen(db, 'incidents', dict(customer_id=c['id'], user_id=x.user['id'], assignee_id=ql['id'], product=sp,
                                     lot=chuoi(b.get('lot'), 100), occurred=xay_ra, severity=muc, description=mo_ta,
                                     status=MO, prev_status=c['status'], created=bay_gio()))
    db.execute(f"UPDATE tasks SET status='tam_dung' WHERE customer_id=? AND status='cho' AND {VIEC_DUNG}", (c['id'],))
    rules.ghi(db, c['id'], x.user['id'], 'su_co', f'Báo sự cố #{iid} ({sp}): {mo_ta}', f"{muc}, chuyển {ql['name']}")
    if not c['dnc']:
        # dat_tu_dong bỏ qua khi sự cố đang mở, nên đặt thẳng
        rules._dat(db, c, 'Khiếu nại', x.user['id'], f'Sự cố #{iid}')
    rules.tao_viec(db, c, 'su_co', f'Xử lý sự cố #{iid}: {sp}', hom_nay(), incident_id=iid, owner_id=ql['id'])
    return {'id': iid}


@route('POST', '/api/su_co/xong', quyen='su_co_xong')
def xong(x):
    db, uid = x.db, x.user['id']
    s = one(db.execute('SELECT * FROM incidents WHERE id=?', (doc_int(x.body.get('id'), 'Mã sự cố'),)))
    if not s:
        raise Loi('Không tìm thấy sự cố', 404)
    if s['status'] != MO:
        raise Loi('Sự cố này đã xử lý xong')
    kq = chuoi(x.body.get('resolution'))
    if not kq:
        raise Loi('Ghi cách đã xử lý')
    c = rules.lay_khach(db, s['customer_id'], x.user)
    nay = bay_gio()
    sua(db, 'incidents', s['id'], dict(status=XONG, resolution=kq, resolved_at=nay))
    db.execute("UPDATE tasks SET status='xong', done_at=?, result=? WHERE incident_id=? AND kind='su_co' AND status IN('cho','tam_dung')",
               (nay, XONG, s['id']))
    rules.ghi(db, c['id'], uid, 'su_co', f"Xử lý xong sự cố #{s['id']}: {kq}", XONG)
    rules.xong_su_co(db, c, s['prev_status'], uid, s['id'])
    return {'ok': True}
