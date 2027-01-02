"""Nút Tôi nhận, Không nhận ở tin giao việc của đội AI. Chỉ người được giao bấm được, kiểm ở máy chủ. Giao ở nv_ai_giao.py."""
from . import goi_thue, nv_ai_giao as GV, nv_ai_phu_trach as PT, thong_bao
from .nen import Loi, bay_gio, chuoi, ghi, one, route, rows, so_nguyen, sua

LY = 200  # chữ của lý do không nhận


def _cua(d, uid, i):
    """Việc này, khi đúng là của người bấm và còn làm được."""
    v = one(d.execute("SELECT * FROM ai_ca WHERE id=? AND doi<>'yc'", (i,)))
    if not v:
        raise Loi('Không thấy việc này', 404)
    if v['nguoi'] != uid:
        raise Loi('Việc này không giao cho bạn nên bạn không bấm nhận được', 403)
    if v['tt'] not in ('lam', 'soat'):
        raise Loi('Việc này đã khép, không cần nhận nữa', 409)
    if v['da'] and uid not in PT.ho_so(d).get(v['da'], {}):
        raise Loi('Bạn không còn vào được dự án của việc này', 403)
    return v


def tra_loi(uid, i, nhan, ly=''):
    """Ghi câu trả lời của người được giao. Trả (việc, các phòng có tin vừa đổi). Bấm lại thì giữ nguyên giờ cũ, không báo thêm."""
    with ghi() as d:
        v, luc = _cua(d, uid, i), bay_gio()
        if v['nhan']:
            if not nhan:
                raise Loi('Bạn đã nhận việc này rồi. Không làm được thì nhắn Chủ hệ thống đổi người', 409)
            return v, []
        if not nhan and v['ly']:
            return v, []
        b = GV.boi(d, v['phong'], [uid])._replace(mo=None)
        o = {'nhan': luc, 'ly': ''} if nhan else {'ly': ly, 'bao': luc}
        sua(d, 'ai_ca', i, o)
        phong = GV.dat_trang_thai(d, v, f'{b.ten[uid]} nhận lúc {GV.gio(luc, v["tu"])}.' if nhan else f'{b.ten[uid]} không nhận việc này. Chưa ai nhận.', 0 if nhan else 2)
        ai = [r[0] for p in phong for r in d.execute("SELECT tk_id FROM tc_tv WHERE phong_id=? AND ra=''", (p,))]
    GV.CHAT.danh_thuc(ai)
    if not nhan:
        thong_bao.bao('viec_cham', GV.nguoi_bao(), f'{b.ten[uid]} không nhận: {GV.cau(v, b)}', f'Lý do: {ly}', GV.CHON_NGUOI, 'Chọn người khác', 'Đội AI')
    return v | o, phong


@route('POST', '/tt/api/doi-ai/nhan')
def nhan(x):
    """{id, nhan: true | false, ly: lý do khi không nhận} -> {nhan: giờ nhận hoặc '', tin: [tin đã đổi mà người này xem được]}."""
    if goi_thue.LA_KHACH:
        raise Loi('Không có chức năng này', 404)
    i, dong_y, ly = so_nguyen(x.body.get('id'), 'Việc'), x.body.get('nhan'), x.body.get('ly')
    if not isinstance(dong_y, bool):
        raise Loi('Chưa rõ bạn nhận hay không nhận')
    ly = ' '.join(chuoi(ly, LY).split()) if isinstance(ly, str) else ''
    if not dong_y and len(ly) < 3:
        raise Loi('Ghi lý do ngắn để Chủ hệ thống chọn người khác')
    v, _ = tra_loi(x.user['id'], i, dong_y, ly)
    return {'nhan': v['nhan'], 'tin': tin_cua(x.user['id'], v)}


def tin_cua(uid, v):
    """Hai tin của việc này, chỉ tin ở phòng người này đang ở trong."""
    from . import nen, trao_doi as T
    return T.xep_tin(rows(nen.db().execute("SELECT t.* FROM tc_tin t JOIN tc_tv v ON v.phong_id=t.phong_id AND v.tk_id=? AND v.ra='' WHERE t.id IN(?,?)", (uid, v['tin'], v['tin_rieng']))), uid)
