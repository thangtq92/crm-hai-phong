"""Nghiên cứu thị trường: thẻ ghi điều rút ra và link tài liệu, không lưu tệp."""
import json

from . import marketing as mk
from .core import Loi, bay_gio, bo_dau, chen, chuoi, doc_int, doc_ngay, hom_nay, nhat_ky, one, route, rows, sua

MAN = 'mkt-nghien-cuu'
LOAI = ['Khách hàng', 'Đối thủ', 'Xu hướng', 'Sản phẩm', 'Kênh KOC']


@route('GET', '/api/mkt/nghien_cuu', quyen=MAN)
def ds(x):
    q, dk, a = x.q, ['1=1'], []
    if q.get('q'):
        t = bo_dau(chuoi(q['q'], 100))
        dk.append("instr(bo_dau(n.tieu_de||' '||n.y||' '||n.ap_dung),?)>0")
        a.append(t)
    if q.get('nguoi'):
        dk.append('n.nguoi=?')
        a.append(doc_int(q['nguoi'], 'Người làm'))
    dem = {r[0]: r[1] for r in x.db.execute(f"SELECT n.loai,COUNT(*) FROM mkt_nghien_cuu n WHERE {' AND '.join(dk)} GROUP BY 1", a)}
    if q.get('loai') in LOAI:
        dk.append('n.loai=?')
        a.append(q['loai'])
    moi, trang, dk = doc_int(q.get('moi') or 10, 'Số dòng', 1, 100), doc_int(q.get('trang') or 1, 'Trang', 1, 10**6), ' AND '.join(dk)
    tong = x.db.execute(f'SELECT COUNT(*) FROM mkt_nghien_cuu n WHERE {dk}', a).fetchone()[0]
    ds_ = rows(x.db.execute(f'SELECT n.* FROM mkt_nghien_cuu n WHERE {dk} ORDER BY n.ghim DESC,n.ngay DESC,n.id DESC LIMIT ? OFFSET ?', [*a, moi, (trang - 1) * moi]))
    for d in ds_:
        d['y'] = json.loads(d['y'])
    return dict(ds=ds_, tong=tong, trang=trang, moi=moi, dem=dem, loai=LOAI)


@route('POST', '/api/mkt/nghien_cuu/luu', quyen=MAN)
def luu(x):
    b = x.body
    y = [s for t in (b.get('y') if isinstance(b.get('y'), list) else []) if (s := chuoi(t, 500))]
    d = dict(loai=chuoi(b.get('loai'), 30), tieu_de=chuoi(b.get('tieu_de'), 200), link=mk.link(b.get('link'), 'Link tài liệu'), y=json.dumps(y, ensure_ascii=False),
             ap_dung=chuoi(b.get('ap_dung'), 500), ngay=doc_ngay(b.get('ngay'), bat_buoc=False) or hom_nay(), nguoi=doc_int(b.get('nguoi'), 'Người làm') or x.user['id'])
    if d['loai'] not in LOAI:
        raise Loi('Chọn loại nghiên cứu')
    if not d['tieu_de']:
        raise Loi('Nhập tiêu đề')
    if not 1 <= len(y) <= 3:
        raise Loi('Ghi từ 1 đến 3 ý chính')
    if not x.db.execute('SELECT 1 FROM users WHERE id=?', (d['nguoi'],)).fetchone():
        raise Loi('Không tìm thấy nhân viên')
    if b.get('id'):
        i = _co(x.db, b['id'])['id']
        sua(x.db, 'mkt_nghien_cuu', i, d)
        return {'id': i}
    return {'id': chen(x.db, 'mkt_nghien_cuu', {**d, 'created': bay_gio()})}


def _co(db, id_):
    r = one(db.execute('SELECT * FROM mkt_nghien_cuu WHERE id=?', (doc_int(id_, 'Mã'),)))
    if not r:
        raise Loi('Không tìm thấy thẻ này', 404)
    return r


@route('POST', '/api/mkt/nghien_cuu/ghim', quyen=MAN)
def ghim(x):
    r = _co(x.db, x.body.get('id'))
    sua(x.db, 'mkt_nghien_cuu', r['id'], {'ghim': 0 if r['ghim'] else 1})
    return {'ghim': not r['ghim']}


@route('POST', '/api/mkt/nghien_cuu/xoa', quyen=MAN)
def xoa(x):
    r = _co(x.db, x.body.get('id'))
    x.db.execute('DELETE FROM mkt_nghien_cuu WHERE id=?', (r['id'],))
    nhat_ky(x.db, x.user['id'], 'Xóa thẻ nghiên cứu', r['tieu_de'])
    return {}
