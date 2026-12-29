"""Thêm, sửa, xóa và đặt mức ưu tiên cho từng yêu cầu ngay trong thẻ Duyệt việc, không cần mở tài liệu Google.

Xóa mục tự thêm là xóa hẳn. Mục lấy từ tài liệu, sổ, đề xuất thì giữ lại dấu (ngăn 'xoa', không hiện ở đâu, câu chữ đã bỏ) để lần tổng hợp sau không lấy về lại."""
import secrets

from . import so_yeu_cau as S, yc_anh as A, yc_duyet as Y, yc_ls_ghi as G
from .nen import Loi, bay_gio, chuoi, ghi, nhat_ky, one, route, so_nguyen


def _hoi(v):
    t = chuoi(v.replace('\r', '') if isinstance(v, str) else '', Y.DAI + 1)
    if len(t) < 3 or len(t) > Y.DAI:
        raise Loi(f'Yêu cầu dài từ 3 tới {Y.DAI} ký tự')
    return t


def _uu(v):
    if type(v) is not int or v not in Y.UU:
        raise Loi('Mức ưu tiên chưa đúng')
    return v


def them_nhieu(uid, ds):
    """ds: [(câu, mức, ngăn, phần đầu của khóa)]. Vào cùng một lần ghi: đủ cả hoặc không có gì. Khóa luôn mở đầu 'tay' nên xóa là xóa hẳn."""
    if any(tt not in ('moi', 'hang') for _, _, tt, _ in ds):
        raise Loi('Ngăn chưa đúng')
    luc, ra = bay_gio(), []
    with ghi() as d:
        for hoi, uu, tt, dau in ds:
            khoa = ('tay:' if dau == 'tay' else dau + '#') + secrets.token_hex(12)
            i = d.execute('INSERT INTO yc_muc(khoa,nguon,hoi,tt,luc,doi,doi_boi,uu) VALUES(?,?,?,?,?,?,?,?)', (khoa, 'tay', hoi, tt, luc, luc if tt == 'hang' else '', uid, uu)).lastrowid
            G.ghi_doi(d, [{'id': i, 'khoa': khoa, 'nguon': 'tay', 'tt': G.THEM}], tt, uid, luc)
            nhat_ky(uid, 'Sổ yêu cầu', f'Thêm {Y.ma(i)}, mức {Y.UU[uu]}')
            ra.append({'id': i, 'ma': Y.ma(i)})
    return ra


def them(uid, hoi, uu, tt, dau='tay'):
    return them_nhieu(uid, [(hoi, uu, tt, dau)])[0]


def sua(uid, i, hoi, uu):
    """Đổi chữ của việc đã gửi Claude thì việc đó về lại hàng chờ, vì lệnh đã gửi mang câu cũ."""
    with ghi() as d:
        r = one(d.execute("SELECT id,khoa,nguon,hoi,tt FROM yc_muc WHERE id=? AND tt<>'xoa'", (i,)))
        if not r:
            raise Loi('Yêu cầu này không còn. Tải lại trang')
        if i in Y._da_xong() and r['tt'] in ('hang', 'gui'):
            raise Loi('Việc này đã xong, không sửa được. Hãy thêm yêu cầu mới')
        luc, doi, ve_hang = bay_gio(), hoi != r['hoi'], hoi != r['hoi'] and r['tt'] == 'gui'
        d.execute("UPDATE yc_muc SET hoi=?,uu=?,sua=CASE WHEN ? THEN ? ELSE sua END,tt=CASE WHEN ? THEN 'hang' ELSE tt END,gui=CASE WHEN ? THEN '' ELSE gui END WHERE id=?", (hoi, uu, doi, luc, ve_hang, ve_hang, i))
        if ve_hang:
            G.ghi_doi(d, [r], 'hang', uid, luc)
        nhat_ky(uid, 'Sổ yêu cầu', f'Sửa {Y.ma(i)}, mức {Y.UU[uu]}')
    return {'ve_hang': ve_hang}


def dat_uu(uid, ids, uu):
    with ghi() as d:
        ds = Y._cac_muc(d, ids)
        d.executemany('UPDATE yc_muc SET uu=? WHERE id=?', [(uu, r['id']) for r in ds])
        nhat_ky(uid, 'Sổ yêu cầu', f'Mức {Y.UU[uu]}: ' + ', '.join(Y.ma(r['id']) for r in ds))
    return {'so': len(ds)}


def xoa(uid, ids):
    with ghi() as d:
        ds, xong, luc = Y._cac_muc(d, ids), Y._da_xong(), bay_gio()
        if any(r['id'] in xong and r['tt'] in ('hang', 'gui') for r in ds):
            raise Loi('Có việc đã xong, giữ lại để đối chiếu')
        for r in ds:
            if r['khoa'].startswith('tay:'):
                d.execute('DELETE FROM yc_muc WHERE id=?', (r['id'],))
            else:
                d.execute("UPDATE yc_muc SET tt='xoa',hoi='',gui='',doi=?,doi_boi=? WHERE id=?", (luc, uid, r['id']))
        G.ghi_doi(d, ds, 'xoa', uid, luc)
        A.bo_theo_muc(d, [r['khoa'] for r in ds])
        nhat_ky(uid, 'Sổ yêu cầu', 'Xóa ' + ', '.join(Y.ma(r['id']) for r in ds))
    return {'so': len(ds)}


@route('POST', '/tt/api/so-yeu-cau/muc', vai=('chu',))
def lam(x):
    """{viec:'them', hoi, uu, tt: moi|hang} -> {id, ma}; {viec:'sua', id, hoi, uu} -> {ve_hang}; {viec:'uu', ids, uu} -> {so}; {viec:'xoa', ids} -> {so}."""
    Y._quyen(x)
    b, uid = x.body, x.user['id']
    viec = b.get('viec')
    if viec == 'them':
        return them(uid, _hoi(b.get('hoi')), _uu(b.get('uu')), b.get('tt'))
    if viec == 'sua':
        return sua(uid, so_nguyen(b.get('id'), 'Yêu cầu'), _hoi(b.get('hoi')), _uu(b.get('uu')))
    if viec == 'uu':
        return dat_uu(uid, Y.cac_ma(b.get('ids'), S.MOI_TOI_DA), _uu(b.get('uu')))
    if viec == 'xoa':
        return xoa(uid, Y.cac_ma(b.get('ids'), S.MOI_TOI_DA))
    raise Loi('Việc cần làm chưa đúng')
