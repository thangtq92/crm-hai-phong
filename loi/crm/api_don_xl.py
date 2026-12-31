"""API gọi xác nhận đơn, và đánh dấu nợ hàng, thẻ, nguồn đơn. Ghi trong CRM nên đơn lấy từ nơi bán cũng đánh dấu được; riêng "Đã xác nhận" thì báo sang nơi bán khi quản lý bật (nguon/pk_xn.py)."""
import json

from . import don_chan, don_xl, nguon, rules
from .core import Loi, chuoi, doc_int, doc_ngay, ngay_vn, nhat_ky, one, route, rows
from .don_xl import GOI, KENH, THE


def _don(x, oid):
    """Cùng phạm vi người xem với sửa đơn, nhưng không chặn đơn của nơi bán."""
    o = one(x.db.execute('SELECT * FROM orders WHERE id=?', (doc_int(oid, 'Mã đơn'),)))
    if not o:
        raise Loi('Không tìm thấy đơn hàng', 404)
    return o, rules.lay_khach(x.db, o['customer_id'], x.user)


@route('GET', '/api/don/goi', quyen='don')
def lich_su(x):
    o, _ = _don(x, x.q.get('id'))
    ds = rows(x.db.execute('SELECT g.id, g.tt, g.ghi, g.luc, u.name boi FROM don_goi g LEFT JOIN users u ON u.id=g.user_id WHERE g.order_id=? ORDER BY g.id DESC', (o['id'],)))
    return {'ds': [{**r, 'boi': r['boi'] or '', 'ten': GOI[r['tt']]} for r in ds]}


@route('POST', '/api/don/goi', quyen='don_tao')
def goi(x):
    o, c = _don(x, x.body.get('id'))
    tt, chu = x.body.get('tt'), chuoi(x.body.get('ghi'), 500)
    if not isinstance(tt, str) or tt not in GOI:
        raise Loi('Chọn kết quả cuộc gọi')
    lan = don_xl.ghi_goi(x.db, o['id'], tt, chu, x.user['id'])
    dau = f'gọi xác nhận lần {lan}' if tt != 'chua' else 'đặt lại tình trạng gọi'
    rules.ghi(x.db, c['id'], x.user['id'], 'don', f"Đơn #{o['id']}: {dau}, {GOI[tt].lower()}" + (f'. {chu}' if chu else ''), o['status'])
    if tt == 'da_xac_nhan':
        don_chan.tha(x.db, o['id'])
        rules.hoan_giao(x.db, o['id'])
    nguon.xac_nhan(x.db, o, x.user['id'], tt)
    nguon.kem(x.db, [o])
    don_xl.kem(x.db, [o])
    don_chan.kem(x.db, [o])
    return {'ok': True, 'goi': o['goi'], **{k: o[k] for k in ('rui_ro_gui', 'xn') if k in o}}


@route('POST', '/api/don/danh_dau', quyen='don_tao')
def danh_dau(x):
    """Chỉ đổi trường có gửi. the: danh sách mã thẻ của CRM; thẻ đến từ nơi bán thì sửa ở nơi bán. kenh='' là trả về nguồn máy đọc được."""
    b, db = x.body, x.db
    o, c = _don(x, b.get('id'))
    cu, d, chu = don_xl.phan_loai(db, ['o.id=?'], [o['id']])[o['id']], {}, []
    if 'the' in b:
        if not isinstance(b['the'], list) or any(not isinstance(m, str) or m not in THE for m in b['the']):
            raise Loi('Thẻ đơn không hợp lệ')
        d['the'] = json.dumps([m for m in THE if m in b['the'] and m not in cu['the_pos']])
        chu.append('thẻ: ' + (', '.join(THE[m] for m in THE if m in b['the'] or m in cu['the_pos']) or 'bỏ hết'))
    if 'kenh' in b:
        if not isinstance(b['kenh'], str) or b['kenh'] and b['kenh'] not in KENH:
            raise Loi('Nguồn đơn không hợp lệ')
        d['kenh'] = b['kenh']
        chu.append('nguồn đơn: ' + (KENH[b['kenh']] if b['kenh'] else 'theo dữ liệu đơn'))
    no = cu['no']
    if 'no_hang' in b:
        if b['no_hang'] not in (0, 1):
            raise Loi('Đánh dấu nợ hàng không hợp lệ')
        no = bool(b['no_hang'])
        if no and o['status'] != 'Chờ giao':
            raise Loi(f"Đơn đang \"{o['status']}\", chỉ đơn Chờ giao mới đánh dấu nợ hàng được")
        if no != cu['no']:  # không đổi gì thì để máy tiếp tục theo bước ở nơi bán
            d['no_hang'] = int(no)
            if not no:
                d.update(no_ghi='', no_hen='')
            chu.append('nợ hàng, chưa có hàng đi ngay' if no else 'hết nợ hàng')
    if ('no_ghi' in b or 'no_hen' in b) and no:
        if 'no_ghi' in b:
            d['no_ghi'] = chuoi(b['no_ghi'], 300)
            chu.append(f"ghi chú nợ hàng: {d['no_ghi'] or 'bỏ trống'}")
        if 'no_hen' in b:
            d['no_hen'] = doc_ngay(b['no_hen'], 'Ngày hẹn có hàng', False) or ''
            chu.append('hẹn có hàng ' + (ngay_vn(d['no_hen']) if d['no_hen'] else 'bỏ trống'))
    if d:
        truoc = cu['xl'] or {}
        if any(truoc.get(k) != v for k, v in d.items()):
            don_xl.ghi(db, o['id'], **d)
            mo_ta = '; '.join(chu)
            rules.ghi(db, c['id'], x.user['id'], 'don', f"Đơn #{o['id']}: {mo_ta}", o['status'])
            nhat_ky(db, x.user['id'], 'Đánh dấu đơn', f"#{o['id']}: {mo_ta}", c['id'])
    don_xl.kem(db, [o])
    return {'ok': True, **{k: o[k] for k in ('kenh', 'kenh_ten', 'kenh_tay', 'the', 'no_hang')}}
