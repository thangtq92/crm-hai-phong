"""API chấm điểm cuộc gọi theo 10 tiêu chí của sổ tay."""
import json

from . import bai_luyen
from .diem import CHUA_DU, TOI_DA, xep_loai
from .core import Loi, bay_gio, chen, chuoi, doc_int, doc_ngay, hom_nay, ngay_vn, nhat_ky, one, route, rows, sua

# Điểm tối đa từng tiêu chí, theo sổ tay của dự án (kich_ban.json, mục cham_diem); thiếu thì theo khung chung
XEP_LOAI = ('Xuất sắc', 'Tốt', 'Đạt', 'Chưa đạt', 'Không đạt', CHUA_DU)
VI_PHAM = ('Chưa xác nhận', 'Có', 'Không')


def _theo_tieu_chi(v, ten):
    if v is None:
        return {}
    if not isinstance(v, dict) or any(k not in map(str, range(len(TOI_DA))) for k in v):
        raise Loi(f'{ten} chưa đúng')
    return v


def _doc_diem(v):
    """Ô trống (null hoặc '') là chưa chấm nên bỏ qua; 0 là đã chấm 0 điểm."""
    kq = {}
    for k, d in _theo_tieu_chi(v, 'Điểm').items():
        if d is None or (isinstance(d, str) and not d.strip()):
            continue
        ten = f'Điểm tiêu chí {int(k) + 1}'
        if isinstance(d, (bool, float)):
            raise Loi(f'{ten} phải là số nguyên')
        kq[k] = doc_int(d, ten, 0, TOI_DA[int(k)])
    return kq


def _lay(db, id_):
    s = one(db.execute('SELECT * FROM scores WHERE id=?', (doc_int(id_, 'Mã phiếu'),)))
    if not s:
        raise Loi('Không tìm thấy phiếu chấm', 404)
    return s


def _tb(ds):
    """Điểm trung bình từng người, ds mới nhất trước và chỉ gồm phiếu đã xếp loại. tc = % điểm đạt của từng tiêu chí."""
    nhom, tb = {}, []
    for s in ds:
        nhom.setdefault((s['user_id'], s['user_name']), []).append(s)
    for (u, ten), d in nhom.items():
        ty = _ty_le(d)
        tb.append(dict(user_id=u, name=ten, so=len(d), diem_tb=round(sum(p['total'] for p in d) / len(d), 1),
                       vi_pham=sum(p['violation'] == 'Có' for p in d), yeu=ty.index(min(ty)), yeu_ty_le=round(min(ty) * 100),
                       tien_bo=d[0]['total'] - d[-1]['total'] if len(d) > 1 else None, tc=[round(t * 100, 1) for t in ty]))
    return sorted(tb, key=lambda t: (t['vi_pham'] > 0, -t['diem_tb'], t['name'] or ''))


def _ty_le(d):
    return [sum(p['points'][str(i)] for p in d) / (m * len(d)) for i, m in enumerate(TOI_DA)]


def _den_kem(ds):
    """Mã phiếu đã đến ngày kèm lại: mỗi người lấy phiếu mới nhất có hẹn; chấm thêm phiếu từ ngày hẹn trở đi thì hết nhắc."""
    hen, nay = {}, hom_nay()
    for s in ds:
        if s['ngay_kem'] and s['active'] and s['id'] > hen.get(s['user_id'], {'id': 0})['id']:
            hen[s['user_id']] = s
    for s in ds:
        h = hen.get(s['user_id'])
        if h and s['id'] > h['id'] and s['created'][:10] >= h['ngay_kem']:
            del hen[s['user_id']]
    return [s['id'] for s in sorted(hen.values(), key=lambda s: s['ngay_kem']) if s['ngay_kem'] <= nay]


def _doc_phieu(db, ids):
    """Phiếu đầy đủ, đúng thứ tự ids."""
    kho = {}
    for s in rows(db.execute(f"""SELECT s.*, u.name user_name, r.name reviewer_name FROM scores s LEFT JOIN users u ON u.id=s.user_id
            LEFT JOIN users r ON r.id=s.reviewer_id WHERE s.id IN({','.join('?' * len(ids))})""", ids)):
        s['points'], s['comments'] = json.loads(s['points'] or '{}'), json.loads(s['comments'] or '{}')
        kho[s['id']] = s
    return [kho[i] for i in ids]


@route('GET', '/api/diem', quyen='cham-diem')
def ds_diem(x):
    """Lọc user_id, tu, den. Có `trang` thì chia trang và trả thêm phần tổng hợp cho màn Chấm điểm:
    tb luôn là cả đội trong kỳ; chung, theo_thang theo người đang lọc; thang, kem không theo kỳ.
    loai: một xếp loại, chỉ lọc danh sách và tong; xep_loai {xếp loại: số phiếu} luôn đủ trong kỳ.
    moi_ngoai: phiếu của mình chưa xem mà nằm ngoài khoảng ngày đang lọc {so, tu, den}."""
    ca_doi, uid = x.co('diem_cham', 'xem_het'), None
    dk, a = '', []
    if not ca_doi:
        dk, a = ' WHERE s.user_id=? AND s.rank<>?', [x.user['id'], CHUA_DU]  # phiếu đang chấm dở thì chưa cho người bị chấm xem
    elif x.q.get('user_id'):
        uid = doc_int(x.q['user_id'], 'Nhân viên')
    tu, den = doc_ngay(x.q.get('tu'), 'Từ ngày', False), doc_ngay(x.q.get('den'), 'Đến ngày', False)
    het = rows(x.db.execute(f"""SELECT s.id,s.user_id,s.call_date,s.points,s.violation,s.total,s.rank,s.created,s.ngay_kem,s.seen_at,u.name user_name,u.active
        FROM scores s LEFT JOIN users u ON u.id=s.user_id{dk} ORDER BY s.call_date DESC,s.id DESC""", a))
    cua = [s for s in het if uid is None or s['user_id'] == uid]
    trong_ky = lambda ds: [s for s in ds if (not tu or s['call_date'] >= tu) and (not den or s['call_date'] <= den)]
    loc = trong_ky(cua)
    trang = doc_int(x.q.get('trang'), 'Trang') if x.q.get('trang') else 0
    theo_loai = {}
    for s in loc:
        theo_loai[s['rank']] = theo_loai.get(s['rank'], 0) + 1
    loai = x.q.get('loai') or ''
    if loai not in ('', *XEP_LOAI):
        raise Loi('Xếp loại không hợp lệ')
    hien = [s for s in loc if s['rank'] == loai] if loai else loc
    xep = [s for s in (trong_ky(het) if trang else loc) if s['rank'] != CHUA_DU]
    for s in xep:
        s['points'] = json.loads(s['points'])
    moi = min(max(doc_int(x.q.get('moi_trang') or 20, 'Số dòng'), 1), 100) if trang else 300
    trang = max(1, min(trang, -(-len(hien) // moi)))
    ids = [s['id'] for s in hien[(trang - 1) * moi:trang * moi]]
    kq = {'ds': _doc_phieu(x.db, ids), 'tong': len(hien), 'tb': _tb(xep)}
    if x.q.get('trang'):
        d = [s for s in xep if uid is None or s['user_id'] == uid]
        thang = {}
        for s in cua:
            if s['rank'] != CHUA_DU:
                thang.setdefault(s['call_date'][:7], []).append(s['total'])
        kq.update(trang=trang, xep_loai=theo_loai, chung=dict(so=len(d), do_dang=len(loc) - len(d), vi_pham=sum(s['violation'] == 'Có' for s in d),
                                          diem_tb=round(sum(s['total'] for s in d) / len(d), 1) if d else None,
                                          tc=[round(t * 100, 1) for t in _ty_le(d)] if d else []),
                  theo_thang=[dict(thang=k, so=len(v), diem_tb=round(sum(v) / len(v), 1)) for k, v in sorted(thang.items())][-12:],
                  thang=sorted({s['call_date'][:7] for s in het}, reverse=True), kem=_doc_phieu(x.db, _den_kem(cua)))
    if x.q.get('trang') and not ca_doi:
        trong = {s['id'] for s in loc}
        ngoai = [s['call_date'] for s in het if not s['seen_at'] and s['id'] not in trong]
        kq['moi_ngoai'] = dict(so=len(ngoai), tu=min(ngoai), den=max(ngoai)) if ngoai else None
    if not ca_doi and ids:
        x.db.execute(f"UPDATE scores SET seen_at=? WHERE seen_at='' AND id IN({','.join('?' * len(ids))})", [bay_gio(), *ids])
    return kq


@route('GET', '/api/diem/bai_luyen', quyen='cham-diem')
def bai_luyen_tuan(x):
    """Bài luyện tuần này. Cùng phạm vi với phiếu chấm: người thường chỉ thấy của mình, user_id gửi lên bị bỏ qua."""
    trang, moi = doc_int(x.q.get('trang') or 1, 'Trang', 1, 10**6), doc_int(x.q.get('moi_trang') or 10, 'Số dòng', 1, 100)
    ca_doi = x.co('diem_cham', 'xem_het')
    uid = x.user['id'] if not ca_doi else doc_int(x.q['user_id'], 'Nhân viên') if x.q.get('user_id') else None
    return {**bai_luyen.tuan_nay(x.db, uid, trang, moi), 'ca_doi': ca_doi}


def _ghi_lai(x, viec, s, diem):
    """Dấu vết khi sửa, xóa phiếu: phiếu của ai, ngày gọi nào, điểm cũ."""
    ten = x.db.execute('SELECT name FROM users WHERE id=?', (s['user_id'],)).fetchone()
    nhat_ky(x.db, x.user['id'], viec, f"Phiếu {s['id']} của {ten[0] if ten else 'người đã xóa'}, ngày gọi {ngay_vn(s['call_date'])}: {diem}")


@route('POST', '/api/diem/luu', quyen='diem_cham')
def luu_diem(x):
    b = x.body
    cu = _lay(x.db, b['id']) if b.get('id') else None
    # Khi sửa, trường không gửi lên thì giữ như cũ
    b = {**(cu and {**cu, 'points': json.loads(cu['points']), 'comments': json.loads(cu['comments'])} or {}), **b}
    if not b.get('user_id'):
        raise Loi('Chọn nhân viên được chấm')
    nv = one(x.db.execute('SELECT id,active FROM users WHERE id=?', (doc_int(b['user_id'], 'Nhân viên'),)))
    doi_nv = not cu or not nv or cu['user_id'] != nv['id']
    if not nv or (doi_nv and not nv['active']):
        raise Loi('Chọn nhân viên được chấm')
    ngay = doc_ngay(b.get('call_date'), 'Ngày gọi')
    if ngay > hom_nay():
        raise Loi('Ngày gọi không được sau hôm nay')
    vi_pham = b.get('violation') or VI_PHAM[0]
    if vi_pham not in VI_PHAM:
        raise Loi('Chọn có hoặc không có vi phạm')
    diem = _doc_diem(b.get('points'))
    nhan_xet = {k: chuoi(v, 1000) for k, v in _theo_tieu_chi(b.get('comments'), 'Nhận xét').items() if chuoi(v)}
    tong, loai = xep_loai(diem, vi_pham)
    d = dict(user_id=nv['id'], call_code=chuoi(b.get('call_code'), 100), call_date=ngay,
             points=json.dumps(diem), comments=json.dumps(nhan_xet, ensure_ascii=False), violation=vi_pham,
             total=tong, rank=loai, strength=chuoi(b.get('strength')), improve=chuoi(b.get('improve')),
             commitment=chuoi(b.get('commitment')), ngay_kem=doc_ngay(b.get('ngay_kem'), 'Ngày kèm lại', False), seen_at='')
    if cu:
        sua(x.db, 'scores', cu['id'], d)
        _ghi_lai(x, 'Sửa phiếu điểm', cu, f"{cu['total']} sang {tong} điểm, {cu['rank']} sang {loai}")
        id_ = cu['id']
    else:
        id_ = chen(x.db, 'scores', {**d, 'reviewer_id': x.user['id'], 'created': bay_gio()})
    return {'id': id_, 'total': tong, 'rank': loai}


@route('POST', '/api/diem/xoa', quyen='diem_cham')
def xoa_diem(x):
    s = _lay(x.db, x.body.get('id'))
    x.db.execute('DELETE FROM scores WHERE id=?', (s['id'],))
    _ghi_lai(x, 'Xóa phiếu điểm', s, f"{s['total']} điểm, {s['rank']}")
    return {'ok': True}
