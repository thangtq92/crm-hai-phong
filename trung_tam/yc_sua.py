"""Thêm, sửa, xóa và đặt mức ưu tiên cho từng yêu cầu ngay trong thẻ Duyệt việc, không cần mở tài liệu Google.

Xóa mục tự thêm là xóa hẳn. Mục lấy từ tài liệu, sổ, đề xuất, việc CRM tự giao và việc giao nhân sự AI làm ở dự án, thì giữ lại dấu (ngăn 'xoa', không hiện ở đâu, câu chữ đã bỏ) để lần tổng hợp sau không lấy về lại, và nhánh làm việc tự giao đó vẫn bị chặn gộp (kd_tu_giao.chua_cho_len)."""
import secrets

from . import so_yeu_cau as S, yc_anh as A, yc_bao, yc_duyet as Y, yc_ls_ghi as G, yc_phien_mo, yc_tl_ghi as TL
from .nen import Loi, bay_gio, chuoi, ghi, nhat_ky, one, route, so_nguyen


TIEU = 120


def _hoi(v):
    t = chuoi(v.replace('\r', '') if isinstance(v, str) else '', Y.DAI + 1)
    if len(t) < 3 or len(t) > Y.DAI:
        raise Loi(f'Yêu cầu dài từ 3 tới {Y.DAI} ký tự')
    return t


_uu = Y.uu_dung


def _form(b, cu=False):
    """(câu đầy đủ, tiêu đề, loại). Chỉ có hoi: cách gọi cũ, tieu và loai trả None là giữ nguyên. cu: việc có từ trước, được để trống tiêu đề và loại."""
    if 'tieu' not in b:
        return _hoi(b.get('hoi')), None, None
    tieu, mo, loai = b['tieu'], b.get('mo', ''), b.get('loai')
    if not isinstance(tieu, str) or not isinstance(mo, str):
        raise Loi('Tiêu đề, mô tả chưa đúng')
    tieu, mo = chuoi(' '.join(tieu.split()), TIEU + 1), mo.strip()
    if len(tieu) > TIEU or len(tieu) < 3 and not (cu and not tieu):
        raise Loi(f'Tiêu đề dài từ 3 tới {TIEU} ký tự')
    return _hoi(Y.ghep(tieu, mo)), tieu, '' if cu and loai == '' else Y.loai_dung(loai)


def them_nhieu(uid, ds, tieu='', loai=''):
    """ds: [(câu, mức, ngăn, phần đầu của khóa)]. Vào cùng một lần ghi: đủ cả hoặc không có gì. Khóa luôn mở đầu 'tay' nên xóa là xóa hẳn."""
    if any(tt not in ('moi', 'hang') for _, _, tt, _ in ds):
        raise Loi('Ngăn chưa đúng')
    luc, ra = bay_gio(), []
    with ghi() as d:
        for hoi, uu, tt, dau in ds:
            khoa = ('tay:' if dau == 'tay' else dau + '#') + secrets.token_hex(12)
            i = d.execute('INSERT INTO yc_muc(khoa,nguon,hoi,tt,luc,doi,doi_boi,uu,tieu,loai) VALUES(?,?,?,?,?,?,?,?,?,?)', (khoa, 'tay', hoi, tt, luc, luc if tt == 'hang' else '', uid, uu, tieu, loai)).lastrowid
            G.ghi_doi(d, [{'id': i, 'khoa': khoa, 'nguon': 'tay', 'tt': G.THEM}], tt, uid, luc)
            nhat_ky(uid, 'Sổ yêu cầu', f'Thêm {Y.ma(i)}, mức {Y.UU[uu]}')
            ra.append({'id': i, 'ma': Y.ma(i)})
    return ra


def them(uid, hoi, uu, tt, dau='tay', tieu='', loai=''):
    return them_nhieu(uid, [(hoi, uu, tt, dau)], tieu, loai)[0]


def sua(uid, i, hoi, uu, tieu=None, loai=None):
    """Đổi chữ của việc đã giao đội thì việc đó về lại hàng chờ, vì lệnh đã gửi mang câu cũ."""
    with ghi() as d:
        r = one(d.execute("SELECT id,khoa,nguon,hoi,tt,tieu,loai FROM yc_muc WHERE id=? AND tt<>'xoa'", (i,)))
        if not r:
            raise Loi('Yêu cầu này không còn. Tải lại trang')
        if i in Y._da_xong() and r['tt'] in ('hang', 'gui'):
            raise Loi('Việc này đã xong, không sửa được. Hãy thêm yêu cầu mới')
        if hoi != r['hoi'] and (tl := d.execute("SELECT tt FROM yc_tro_ly WHERE khoa=? AND (tt<>'cho' OR da_gui<>'')", (r['khoa'],)).fetchone()):
            raise Loi(TL.CHUA_RO if tl[0] == 'cho' else 'Việc này đã mở ở dự án, sửa đề bài ở đó')
        tieu = (r['tieu'] if hoi.startswith(r['tieu']) else '') if tieu is None else tieu
        luc, doi, ve_hang = bay_gio(), hoi != r['hoi'], hoi != r['hoi'] and r['tt'] == 'gui'
        d.execute("UPDATE yc_muc SET hoi=?,uu=?,tieu=?,loai=?,sua=CASE WHEN ? THEN ? ELSE sua END,tt=CASE WHEN ? THEN 'hang' ELSE tt END,gui=CASE WHEN ? THEN '' ELSE gui END,phien=CASE WHEN ? THEN '' ELSE phien END,nhan=CASE WHEN ? THEN '' ELSE nhan END WHERE id=?", (hoi, uu, tieu, r['loai'] if loai is None else loai, doi, luc, ve_hang, ve_hang, ve_hang, ve_hang, i))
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
            if r['khoa'].startswith('tay:') and not r['khoa'].startswith(('tay:kd#', TL.DAU + '#')):
                d.execute('DELETE FROM yc_muc WHERE id=?', (r['id'],))
            else:
                d.execute("UPDATE yc_muc SET tt='xoa',hoi='',tieu='',ly='',gui='',phien='',doi=?,doi_boi=? WHERE id=?", (luc, uid, r['id']))
        G.ghi_doi(d, ds, 'xoa', uid, luc)
        A.bo_theo_muc(d, [r['khoa'] for r in ds])
        yc_phien_mo.bo_chu(ids)
        d.executemany('DELETE FROM yc_phieu WHERE id=?', [(r['id'],) for r in ds])
        nhat_ky(uid, 'Sổ yêu cầu', 'Xóa ' + ', '.join(Y.ma(r['id']) for r in ds))
    yc_bao.het_cho()
    return {'so': len(ds)}


@route('POST', '/tt/api/so-yeu-cau/muc', vai=('chu',))
def lam(x):
    """{viec:'them', tieu, mo, loai, uu, tt: moi|hang} -> {id, ma}; {viec:'sua', id, tieu, mo, loai, uu} -> {ve_hang}; {viec:'uu', ids, uu} -> {so}; {viec:'xoa', ids} -> {so}."""
    Y._quyen(x)
    b, uid = x.body, x.user['id']
    viec = b.get('viec')
    if viec == 'them':
        hoi, tieu, loai = _form(b)
        return them(uid, hoi, _uu(b.get('uu')), b.get('tt'), tieu=tieu or '', loai=loai or '')
    if viec == 'sua':
        hoi, tieu, loai = _form(b, True)
        return sua(uid, so_nguyen(b.get('id'), 'Yêu cầu'), hoi, _uu(b.get('uu')), tieu, loai)
    if viec == 'uu':
        return dat_uu(uid, Y.cac_ma(b.get('ids'), S.MOI_TOI_DA), _uu(b.get('uu')))
    if viec == 'xoa':
        return xoa(uid, Y.cac_ma(b.get('ids'), S.MOI_TOI_DA))
    raise Loi('Việc cần làm chưa đúng')
