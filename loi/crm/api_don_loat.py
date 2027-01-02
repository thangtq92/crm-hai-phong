"""Xử lý nhiều đơn một lượt. Không có luật riêng: mỗi đơn đi qua đúng hàm của một đơn trong api_don, được thì ghi, không được thì bỏ qua kèm lý do.
api_don nạp tệp này ở cuối tệp của nó."""
import copy
import json

from . import don_chan, don_pos, rules
from .api_don import doi_trang_thai, lui, thu_tien
from .don_kho import _lay_don
from .core import Loi, Tep, chen, chuoi, doc_int, doc_ngay, hom_nay, nhat_ky, one, route, rows, sua, tien

TOI_DA = 500
TEN_VIEC = {'gui': 'Gửi đơn vị vận chuyển', 'giao': 'Đã giao', 'thu': 'Đã thu tiền', 'huy': 'Hủy đơn', 'xoa': 'Xóa đơn',
            'bo_huy': 'Hoàn tác hủy đơn', 'bo_xoa': 'Hoàn tác xóa đơn'}


def _con(x, **b):
    c = copy.copy(x)
    c.body = b
    return c


def _ids(v):
    if not isinstance(v, list) or not v:
        raise Loi('Chọn ít nhất một đơn')
    if len(v) > TOI_DA:
        raise Loi(f'Mỗi lượt tối đa {TOI_DA} đơn')
    return list(dict.fromkeys(doc_int(i, 'Mã đơn') for i in v))


# ---------- Từng việc với một đơn: x.body là phần chung của cả lượt ----------
def _gui(x, o, c, tu):
    b, oid = x.body, o['id']
    ma = chuoi((b.get('ma_vd') or {}).get(str(oid)), 60)
    if ma:
        trung = x.db.execute('SELECT id FROM orders WHERE ma_vd=? AND id<>?', (ma, oid)).fetchone()
        if trung:
            raise Loi(f"Mã vận đơn {ma} đã dùng cho đơn #{trung['id']}")
    if o['status'] != 'Đang giao':
        doi_trang_thai(_con(x, id=oid, status='Đang giao', tu_trang_thai=tu))
    elif not ma or ma == o['ma_vd']:  # đơn đang giao chỉ còn việc ghi thêm mã vận đơn
        raise Loi('Đơn đã gửi, chưa có mã vận đơn mới để ghi')
    d = {k: v for k, v in (('van_chuyen', chuoi(b.get('hang'), 60)), ('ma_vd', ma)) if v}
    sua(x.db, 'orders', oid, d)
    rules.ghi(x.db, c['id'], x.user['id'], 'don', f"Đơn #{oid}: gửi {d['van_chuyen']}" + (f', mã vận đơn {ma}' if ma else ''), 'Đang giao')


def _giao(x, o, c, tu):
    doi_trang_thai(_con(x, id=o['id'], status='Giao thành công', ngay=x.body['ngay'], tu_trang_thai=tu))


def _thu(x, o, c, tu):
    if o['paid_at']:
        raise Loi('Đã thu tiền từ trước')
    thu_tien(_con(x, id=o['id'], da_thu=True))


def _huy(x, o, c, tu):
    doi_trang_thai(_con(x, id=o['id'], status='Hủy đơn', reason=x.body['ly_do'], tu_trang_thai=tu))


def _bo_huy(x, o, c, tu):
    if o['status'] != 'Hủy đơn':
        raise Loi(f"Đơn đang \"{o['status']}\", không còn ở bước hủy")
    da_di = don_chan.da_di(x.db, o['id'])  # đọc trước, vì lui xóa giờ đi
    lui(_con(x, id=o['id'], ly_do='Hoàn tác hủy hàng loạt', tu_trang_thai='Hủy đơn'))
    if tu == 'Đang giao':
        y = _con(x, id=o['id'], status='Đang giao')
        y.da_gui = da_di  # hàng đã đi thật thì chỉ trả lại bước cũ, không hỏi gọi xác nhận nữa
        doi_trang_thai(y)


def _xoa(x, o, c, tu):
    """Xóa hẳn đơn tạo nhầm. Bản đầy đủ của đơn cất ở settings để hoàn tác được."""
    db, oid, uid = x.db, o['id'], x.user['id']
    if tu and tu != o['status']:
        raise Loi(f"Đơn đã được người khác chuyển sang \"{o['status']}\"")
    chan = ('Đơn đã kết thúc hoặc đã gửi hàng, chỉ hủy được' if o['status'] == 'Đang giao' else f"Đơn \"{o['status']}\" không xóa được") if o['status'] != 'Chờ giao' \
        else 'Đơn đã thu tiền, không xóa được' if o['paid_at'] \
        else 'Đơn đã có mã vận đơn, chỉ hủy được' if o['ma_vd'] \
        else 'Đơn đổi hàng hoặc đang có đơn đổi, không xóa được' if o['loai'] == 'Đổi' or db.execute('SELECT 1 FROM orders WHERE goc_id=?', (oid,)).fetchone() \
        else 'Đơn dùng phiếu duyệt giảm giá, chỉ hủy được' if o['duyet_boi'] and o['duyet_boi'] != o['created_by'] \
        else 'Đơn lấy từ nơi bán khác, chỉ hủy được' if o['nguon'] else ''
    if chan:
        raise Loi(chan)
    dong = rows(db.execute('SELECT * FROM don_dong WHERE order_id=? ORDER BY id', (oid,)))
    # Đi qua bước hủy để lịch chăm sóc, trạng thái khách và luật riêng của dự án được dọn đúng như hủy đơn
    doi_trang_thai(_con(x, id=oid, status='Hủy đơn', reason='Xóa đơn tạo nhầm'))
    luu = one(db.execute('SELECT * FROM orders WHERE id=?', (oid,)))
    truoc = one(db.execute("SELECT content FROM activities WHERE customer_id=? AND type='trang_thai' AND content LIKE ? ORDER BY id DESC LIMIT 1",
                           (c['id'], f'% → Đã chốt đơn: Đơn #{oid}')))
    c = rules.lay_khach(db, c['id'])
    if truoc and c['status'] == 'Hủy đơn' and not rules.tt_tu_don(db, c['id']):  # khách chưa từng hủy đơn thật
        rules.dat_tu_dong(db, c, truoc['content'].split(' → ')[0], uid, f'Xóa đơn #{oid}')
        db.execute("UPDATE tasks SET title='Gọi lại khách' WHERE customer_id=? AND status='cho' AND title LIKE 'Hỏi lý do hủy đơn%'", (c['id'],))
    db.execute('UPDATE tasks SET order_id=NULL WHERE order_id=?', (oid,))
    db.execute('DELETE FROM don_dong WHERE order_id=?', (oid,))
    db.execute('DELETE FROM orders WHERE id=?', (oid,))
    for k, v in ((f'don_xoa_{oid}', dict(don=luu, dong=dong)), ('don_so_xoa', max(oid, _so_xoa(db)))):
        db.execute('INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)', (k, json.dumps(v, ensure_ascii=False)))
    nhat_ky(db, uid, 'Xóa đơn', f"#{oid}, tạo {o['created'].replace('T', ' ')}, khách số {c['id']}, số đuôi {str(o['phone'] or '')[-3:]}. {o['hang']}. "
            f"{'Ưu đãi ' + tien(o['uu_dai']) + ', ' if o['uu_dai'] else ''}Giảm {tien(o['discount'])}, phí giao {tien(o['ship'])}, tổng {tien(o['total'])}, {o['pay']}", c['id'])


def _so_xoa(db):
    """Số đơn lớn nhất từng bị xóa: đơn mới đánh số sau số này để hai đơn khác nhau không trùng số."""
    r = db.execute("SELECT value FROM settings WHERE key='don_so_xoa'").fetchone()
    return int(json.loads(r[0])) if r else 0


def _bo_xoa(x, oid):
    db, k = x.db, f'don_xoa_{oid}'
    r = db.execute('SELECT value FROM settings WHERE key=?', (k,)).fetchone()
    if not r:
        raise Loi('Không còn bản lưu của đơn này')
    d = json.loads(r[0])
    rules.lay_khach(db, d['don']['customer_id'], x.user)
    if db.execute('SELECT 1 FROM orders WHERE id=? OR (ma_gui IS NOT NULL AND ma_gui=?)', (oid, d['don']['ma_gui'])).fetchone():
        raise Loi('Số đơn này đã được dùng cho đơn khác')
    chen(db, 'orders', d['don'])
    for s in d['dong']:
        chen(db, 'don_dong', {k_: v for k_, v in s.items() if k_ != 'id'})
    lui(_con(x, id=oid, ly_do='Hoàn tác xóa đơn'))
    db.execute('DELETE FROM settings WHERE key=?', (k,))
    return one(db.execute('SELECT * FROM orders WHERE id=?', (oid,)))


CHAN = {'gui': 'gui', 'thu': 'thu', 'huy': 'huy', 'xoa': 'xoa'}  # loại việc báo cho nguon.chan_sua, còn lại là 'khac'
LAM = {'gui': _gui, 'giao': _giao, 'thu': _thu, 'huy': _huy, 'xoa': _xoa, 'bo_huy': _bo_huy}
CAN = {'xoa': ('khach_xoa', 'Chỉ quản lý được xóa đơn'), 'bo_xoa': ('khach_xoa', 'Chỉ quản lý được khôi phục đơn đã xóa'),
       'bo_huy': ('don_lui', 'Chỉ quản lý được đưa đơn đã hủy trở lại')}


@route('POST', '/api/don/loat', quyen='don_tao')
def loat(x):
    """{viec, ids, xem, tu:{id: trạng thái người dùng đang thấy}, hang, ma_vd:{id: mã}, ngay, ly_do} -> {xong:[...], bo_qua:[{id, ten, vi}]}.
    xem=true: làm thử rồi bỏ hết, để báo trước đơn nào làm được."""
    b, db, viec = x.body, x.db, x.body.get('viec')
    if not isinstance(viec, str) or viec not in TEN_VIEC:
        raise Loi('Chọn việc cần làm')
    if viec in CAN and not x.co(CAN[viec][0]):
        raise Loi(CAN[viec][1], 403)
    ids, thu, tu = _ids(b.get('ids')), b.get('xem') is True, b.get('tu') if isinstance(b.get('tu'), dict) else {}
    chung = {**b, 'ngay': b.get('ngay') or hom_nay(), 'hang': chuoi(b.get('hang'), 60), 'ly_do': chuoi(b.get('ly_do'), 500),
             'ma_vd': b.get('ma_vd') if isinstance(b.get('ma_vd'), dict) else {}}
    if viec == 'giao':
        doc_ngay(chung['ngay'], 'Ngày khách nhận')
    if not thu and viec == 'gui' and not chung['hang']:
        raise Loi('Chọn đơn vị vận chuyển')
    if not thu and viec == 'huy' and not chung['ly_do']:
        raise Loi('Chọn lý do hủy đơn')
    if thu:  # làm thử chưa cần lý do, tên hãng
        chung['ly_do'], chung['hang'] = chung['ly_do'] or 'Xem trước', chung['hang'] or 'Xem trước'
    y, xong, bo = _con(x, **chung), [], []
    if not db.in_transaction:  # để RELEASE bên dưới không tự ghi hẳn khi cả lượt chưa xong
        db.execute('BEGIN')
    db.execute('SAVEPOINT ca_luot')
    for oid in ids:
        o = None
        db.execute('SAVEPOINT mot_don')
        try:
            if viec == 'bo_xoa':
                o = _bo_xoa(y, oid)
            else:
                o, c = _lay_don(_con(x, id=oid), CHAN.get(viec, 'khac'))
                if o['cu']:
                    raise Loi('Đơn cũ nhập từ tệp, không đổi được')
                LAM[viec](y, o, c, chuoi(tu.get(str(oid)), 40))
            xong.append({k: o[k] for k in ('id', 'receiver', 'phone', 'total', 'status', 'ma_vd')})
        except Loi as e:
            db.execute('ROLLBACK TO mot_don')
            bo.append(dict(id=oid, ten=o['receiver'] if o else '', vi=e.msg, **({'chan': 1} if isinstance(e, don_chan.Chan) and e.goi else {})))
        db.execute('RELEASE mot_don')
    if thu:
        db.execute('ROLLBACK TO ca_luot')
    db.execute('RELEASE ca_luot')
    if not thu and xong:
        nhat_ky(db, x.user['id'], 'Xử lý đơn hàng loạt', f"{TEN_VIEC[viec]} {len(xong)} đơn" + (f", {chung['hang']}" if viec == 'gui' else '')
                + (f": {chung['ly_do']}" if viec == 'huy' else '') + '. ' + ', '.join(f"#{o['id']}" for o in xong))
    kq = dict(xong=xong, bo_qua=bo)
    if thu and viec == 'gui':
        kq['hang'] = [r[0] for r in db.execute("SELECT van_chuyen FROM orders WHERE van_chuyen<>'' GROUP BY van_chuyen ORDER BY MAX(id) DESC LIMIT 12")]
    return kq


COT = (('id', 'Mã đơn'), ('receiver', 'Người nhận'), ('phone', 'Số điện thoại'), ('address', 'Địa chỉ'), ('hang', 'Hàng'), ('so_luong', 'Số món'),
       ('thu_ho', 'Thu hộ'), ('total', 'Tổng tiền'), ('pay', 'Thanh toán'), ('note', 'Ghi chú'), ('eta', 'Hẹn giao'), ('status', 'Trạng thái'),
       ('van_chuyen', 'Đơn vị vận chuyển'), ('ma_vd', 'Mã vận đơn'))


@route('GET', '/api/don/xuat', quyen='khach_xuat')
def xuat_giao(x):
    """Danh sách giao hàng (.xlsx) của các đơn đã chọn, đúng thứ tự trên màn để dán mã vận đơn trở lại một cột cũng khớp."""
    from .api_nhap import bang_xlsx
    ids = _ids([i for i in (x.q.get('ids') or '').split(',') if i])
    ds = rows(x.db.execute(f"""SELECT o.*, CASE WHEN o.pay='COD' AND o.paid_at='' THEN o.total ELSE 0 END thu_ho FROM json_each(?) i JOIN orders o ON o.id=i.value
        JOIN customers c ON c.id=o.customer_id{'' if x.co('xem_het') else ' WHERE c.owner_id=?'} ORDER BY i.key""",
                           [json.dumps(ids), *([] if x.co('xem_het') else [x.user['id']])]))
    if not ds:
        raise Loi('Không có đơn nào để xuất')
    don_pos.kem(x.db, ds)
    nhat_ky(x.db, x.user['id'], 'Xuất danh sách giao hàng', f'{len(ds)} đơn')
    return Tep(f'giao-hang-{hom_nay()}.xlsx', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
               bang_xlsx([[t for _, t in COT], *([d[k] for k, _ in COT] for d in ds)]))
