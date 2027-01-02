"""Lịch nội dung của dự án Dịch vụ: một bài cho một kênh. API ở api_dv_bai.py.

Bài đi: 0 ý tưởng, 1 đang viết, 2 thiết kế (ba bước này đổi qua lại tự do) -> 3 chờ duyệt -> 4 đã lên lịch -> 5 đã đăng.
Trạng thái chỉ đổi qua buoc(). Bài đang chờ duyệt hoặc đã duyệt thì khóa nội dung: muốn sửa phải rút về hoặc mở lại, để thứ đăng lên đúng là thứ đã duyệt."""
import json

from . import dv_ben_khach as bk, dv_mkt as M, dv_nh as nh
from . import marketing, quyen
from .core import Loi, bay_gio, chuoi, cong_ngay, doc_gio, doc_int, doc_ngay, hom_nay, nhat_ky, one, rows, sua

TT = ['Ý tưởng', 'Đang viết', 'Thiết kế', 'Chờ duyệt', 'Đã lên lịch', 'Đã đăng']
Y, VIET, THIET, CHO, LICH, DANG = range(6)
NHAC = 2  # còn từng này ngày tới hạn đăng mà chưa duyệt thì nhắc
KHOA = {'ten': 'tên bài', 'kenh': 'kênh', 'nd': 'nội dung', 'thiet_ke': 'link thiết kế'}  # khóa khi đã gửi duyệt
BUOC = {'gui': 'Gửi duyệt', 'duyet': 'Duyệt bài', 'tra': 'Trả sửa', 'rut': 'Rút về để sửa', 'dang': 'Đã đăng', 'mo_lai': 'Mở lại để sửa'}


def pham_vi(x):
    if x.co('xem_het'):
        return 'b.bo=0', []
    return 'b.bo=0 AND (b.viet_id=? OR b.duyet_id=? OR b.boi=?)', [x.user['id']] * 3


def lay(x, id_):
    dk, a = pham_vi(x)
    r = one(x.db.execute(f'SELECT b.* FROM dv_bai b WHERE b.id=? AND {dk}', (doc_int(id_, 'Mã bài'), *a)))
    if not r:
        raise Loi('Không có bài này, hoặc bạn không được xem', 404)
    return r


def nguoi_duyet(db):
    """Người thật duyệt được bài. Tài khoản mẫu, tài khoản khóa không tính."""
    return quyen.nguoi_that(db, 'hm_duyet')


def tu_lam(b, uid, duyet):
    """Người này đang duyệt việc mình làm trong khi còn người khác duyệt được. Người làm là người viết và những người trong cột soan.
    Mọi người duyệt đều là người làm thì chỉ người đụng vào sau cùng không duyệt được, để bài không bị kẹt."""
    soan = json.loads(b['soan'])
    lam = {b['viet_id'], *soan}
    return uid in lam and (bool(duyet - lam) or uid == (soan[-1] if soan else b['viet_id']) and bool(duyet - {uid}))


def them_soan(soan, *ai):
    """Cột soan thêm người, người đụng vào sau cùng đứng cuối."""
    ds = json.loads(soan)
    for i in ai:
        ds = [j for j in ds if j != i] + [i]
    return json.dumps(ds)


def _soan(cu, d, uid):
    """Cột soan sau lần lưu này. Người soạn là ai đổi chữ, thiết kế, tên của bài đã có nội dung, hoặc đổi tên người viết. Người viết cũ của bài đã có nội dung vẫn là người soạn."""
    if not cu:
        return json.dumps([uid] if d['nd'] or d['thiet_ke'] else [])
    co, doi_viet = bool(cu['nd'] or cu['thiet_ke']), bool(cu['viet_id']) and d['viet_id'] != cu['viet_id']
    doi = doi_viet or any(d[k] != cu[k] for k in ('nd', 'thiet_ke')) or co and d['ten'] != cu['ten']
    return them_soan(cu['soan'], *([cu['viet_id']] if doi_viet and co and cu['viet_id'] not in json.loads(cu['soan']) else []), *([uid] if doi else []))


def khoa_duyet(b, x, duyet):
    """Vì sao bài đang chờ duyệt mà người này không có nút Duyệt, '' là có nút hoặc bài chưa gửi duyệt."""
    if b['tt'] != CHO or 'duyet' in duoc_lam(b, x.user, duyet):
        return ''
    if not x.co('hm_duyet') or not x.co('ghi'):
        return 'Bài đang chờ người có quyền duyệt'
    return f"Bạn {'là người viết bài này' if b['viet_id'] == x.user['id'] else 'đã sửa nội dung hoặc đổi người viết của bài này'} nên không tự duyệt được. Nhờ người duyệt khác"


def duoc_lam(b, user, duyet):
    """Nút người này bấm được. duyet: tập người duyệt được. Người làm không tự duyệt, trừ khi dự án không còn ai khác duyệt được."""
    co, ds = (lambda k: quyen.co(user, k)), []
    if not co('ghi'):
        return ds
    minh, ql = user['id'] in (b['viet_id'], b['boi'] if not b['viet_id'] else None), co('hm_giao')
    if b['tt'] <= THIET and (minh or ql):
        ds += ['chuyen', 'gui']
    if b['tt'] == CHO:
        if co('hm_duyet') and not tu_lam(b, user['id'], duyet):
            ds += ['duyet', 'tra']
        if minh or ql:
            ds.append('rut')
    if b['tt'] == LICH and (minh or ql):
        ds.append('dang')
    if b['tt'] >= LICH and (ql or co('hm_duyet')):
        ds.append('mo_lai')
    if minh or ql:
        ds += ['sua', 'nhan']
    if ql or minh and b['tt'] <= THIET:
        ds.append('bo')
    return ds


def luu(x, b, may=False):
    """may: CRM tự dựng bài từ việc đã có người duyệt, x chỉ là người bấm nên không tính là người soạn."""
    from . import dich_vu, dv_web
    cu = lay(x, b['id']) if b.get('id') else None
    if cu and 'sua' not in duoc_lam(cu, x.user, set()):
        raise Loi('Bạn chỉ sửa được bài của mình', 403)
    M.khop_ban(cu, b, 'Bài')
    db, g = x.db, cu or {}
    d = dict(ten=chuoi(b.get('ten'), 200), kenh=M.doc_chon(b.get('kenh'), M.KENH, 'Kênh'), nd=chuoi(b.get('nd'), 20000), thiet_ke=dich_vu.doc_link(b.get('thiet_ke'), 'Link thiết kế'), ghi_chu=chuoi(b.get('ghi_chu'), 2000),
             cd_id=M.doc_gan(db, 'cd', b.get('cd_id'), g.get('cd_id')), hm_id=M.doc_gan(db, 'hm', b.get('hm_id'), g.get('hm_id')), viet_id=M.doc_nguoi(db, b.get('viet_id'), 'Người viết', g.get('viet_id')),
             duyet_id=M.doc_nguoi(db, b.get('duyet_id'), 'Người duyệt', g.get('duyet_id')), ngay=doc_ngay(b.get('ngay'), 'Ngày đăng', False), gio=doc_gio(b.get('gio')), dt=bk.doc(db, x.user, bk.VAI_BAI, b.get('dt'), g.get('dt') or '{}'))
    d |= nh.gan(x, b, d['kenh'], g)
    if not d['ten']:
        raise Loi('Nhập tên bài')
    if not x.co('xem_het'):  # người chỉ thấy phần mình thì bài luôn đứng tên mình, không gắn vào thứ mình không thấy
        d['dt'] = g.get('dt') or '{}'
        d['viet_id'] = g.get('viet_id') or (None if 'viet' in json.loads(d['dt']) else x.user['id'])
        d['duyet_id'] = g.get('duyet_id')
        for k in ('cd_id', 'hm_id'):
            if d[k] and d[k] != g.get(k) and not _thay(x, k, d[k]):
                raise Loi('Bạn không được gắn bài vào mục này', 403)
    if d['duyet_id'] and d['duyet_id'] == d['viet_id']:
        raise Loi('Người duyệt phải khác người viết')
    if d['duyet_id'] and d['duyet_id'] != g.get('duyet_id') and d['duyet_id'] not in dich_vu.nguoi_duyet(db):
        raise Loi('Người được chọn chưa có quyền duyệt')
    if cu and cu['tt'] == CHO and cu['viet_id'] == x.user['id'] != d['viet_id']:  # đổi tên người viết rồi tự duyệt
        raise Loi('Bài đang chờ duyệt thì bạn không tự rút tên mình ra được. Rút bài về rồi hãy đổi người viết')
    if cu and cu['tt'] >= CHO:
        doi = [t for k, t in KHOA.items() if d[k] != cu[k]]
        if doi:
            raise Loi(f"Bài {'đang chờ duyệt' if cu['tt'] == CHO else 'đã duyệt'} nên không đổi {', '.join(doi)}. {'Rút về' if cu['tt'] == CHO else 'Mở lại'} rồi hãy sửa", 409)
        if cu['tt'] == LICH and not d['ngay']:
            raise Loi('Bài đã lên lịch thì phải có ngày đăng')
    if cu and d['kenh'] != cu['kenh']:
        dv_web.chan(db, cu, 'kenh')
    d['soan'] = '[]' if may else _soan(cu, d, x.user['id'])
    i = M.ghi(db, 'bai', cu, d | ({} if cu else {'tt': VIET if d['nd'] else Y}), x.user['id'])
    M.nk(db, 'bai', i, x.user['id'], 'Sửa bài' if cu else 'Tạo bài', f"Đổi ngày đăng thành {d['ngay'][8:]}/{d['ngay'][5:7]}" if cu and d['ngay'] and d['ngay'] != cu['ngay'] else '')
    return i


def _thay(x, k, i):
    if k == 'hm_id':
        return x.db.execute('SELECT 1 FROM dv_hm WHERE id=? AND bo=0 AND (lam_id=? OR duyet_id=? OR boi=?)', (i, *[x.user['id']] * 3)).fetchone()
    from . import dv_cd
    dk, a = dv_cd.pham_vi(x)
    return x.db.execute(f'SELECT 1 FROM dv_cd c WHERE c.id=? AND {dk}', (i, *a)).fetchone()


def buoc(x, b):
    """{id, viec, ...}: nơi duy nhất đổi trạng thái bài."""
    from . import dich_vu, dv_web
    h, viec, db, uid = lay(x, b.get('id')), b.get('viec'), x.db, x.user['id']
    if viec != 'chuyen' and viec not in BUOC:
        raise Loi('Thao tác không hợp lệ')
    duyet = nguoi_duyet(db)
    if viec not in duoc_lam(h, x.user, duyet):
        if viec == 'duyet' and h['tt'] == CHO and x.co('hm_duyet') and tu_lam(h, uid, duyet) or viec == 'duyet' and h['tt'] == CHO and h['viet_id'] == uid:
            raise Loi('Người viết không tự duyệt bài của mình. Người đã sửa nội dung hoặc đổi tên người viết cũng vậy. Nhờ người duyệt khác', 403)
        raise Loi(f'Bài đang ở bước "{TT[h["tt"]]}", hoặc bạn không có quyền làm bước này', 409)
    nd, ten = chuoi(b.get('nd'), 2000), BUOC.get(viec, '')
    d = {}
    if viec == 'chuyen':
        toi = doc_int(b.get('toi'), 'Bước', Y, THIET)
        if toi == h['tt']:
            return toi
        d, ten = dict(tt=toi), f'Chuyển sang {TT[toi]}'
    elif viec == 'gui':
        if not (h['nd'] or h['thiet_ke']):
            raise Loi('Bài chưa có nội dung hoặc link thiết kế để người duyệt xem')
        if not h['viet_id'] and 'viet' not in json.loads(h['dt']):
            raise Loi('Chọn người viết trước khi gửi duyệt')
        d = dict(tt=CHO, gui_luc=bay_gio(), tra='')
    elif viec == 'duyet':
        ngay, gio = doc_ngay(b.get('ngay') or h['ngay'], 'Ngày đăng', False), doc_gio(b.get('gio') or h['gio'])
        if not ngay:
            raise Loi('Chọn ngày đăng để lên lịch')
        if h['kenh'] == 'web' and b.get('dau') != dv_web.dau(h, dv_web.o_web(db, h['id'])):  # duyệt bài web là chốt bản sẽ đăng, nên phải đúng bản người duyệt đã đọc
            raise Loi('Bài không còn đúng như bản bạn đang xem. Mở lại bài, đọc bản mới rồi hãy duyệt', 409)
        d = dict(tt=LICH, ngay=ngay, gio=gio, tra='', duyet_id=h['duyet_id'] or (uid if uid != h['viet_id'] else None))
    elif viec == 'dang':
        link, ngay = dich_vu.doc_link(b.get('link'), 'Link bài đã đăng'), doc_ngay(b.get('dang_ngay') or hom_nay(), 'Ngày đăng thật')
        if ngay > hom_nay():
            raise Loi('Ngày đăng thật không được ở tương lai')
        if not (link or nd):
            raise Loi('Dán link bài đã đăng, hoặc ghi đã đăng ở đâu')
        d = dict(tt=DANG, link=link, dang_ngay=ngay)
    else:
        if viec != 'rut' and len(nd) < 5:
            raise Loi('Ghi rõ lý do để người viết biết phải sửa gì')
        d = dict(tt=VIET, dang_ngay='', **({} if viec == 'rut' else {'tra': nd}))
    if h['kenh'] == 'web' and viec in ('duyet', 'tra', 'rut', 'dang', 'mo_lai'):
        dv_web.chan(db, h, viec)
        if viec != 'dang':
            dv_web.duyet(db, h, viec == 'duyet')
    sua(db, 'dv_bai', h['id'], d | dict(updated=bay_gio()))
    M.nk(db, 'bai', h['id'], uid, ten, nd)
    if viec != 'chuyen':
        nhat_ky(db, uid, ten, h['ten'])
    return d['tt']


def nhan_ban(x, b):
    """{id, kenh: [..], ngay?}: chép bài sang kênh khác, bản mới ở bước Đang viết để sửa cho hợp kênh. Kênh đã có bản chép thì bỏ qua, nên bấm lại không sinh trùng."""
    from . import dv_web_chu  # ảnh thuộc riêng bài web nên không theo sang kênh khác
    h, kenh = lay(x, b.get('id')), b.get('kenh')
    if 'nhan' not in duoc_lam(h, x.user, set()):
        raise Loi('Bạn chỉ chép được bài của mình', 403)
    if not isinstance(kenh, list) or not kenh or any(not isinstance(k, str) or k not in M.KENH for k in kenh):
        raise Loi('Chọn kênh muốn chép sang')
    goc = h['goc_id'] or h['id']
    co = {r[0] for r in x.db.execute('SELECT kenh FROM dv_bai WHERE bo=0 AND (id=? OR goc_id=?)', (goc, goc))}
    ngay, so = doc_ngay(b.get('ngay') or h['ngay'], 'Ngày đăng', False), 0
    for k in dict.fromkeys(kenh):
        if k in co:
            continue
        i = M.ghi(x.db, 'bai', None, dict(ten=h['ten'], kenh=k, nd=dv_web_chu.rut_anh(h['nd']), thiet_ke=h['thiet_ke'], ghi_chu=h['ghi_chu'], cd_id=h['cd_id'], hm_id=h['hm_id'], viet_id=h['viet_id'], duyet_id=h['duyet_id'], ngay=ngay, gio=h['gio'], tt=VIET, goc_id=goc, dt=h['dt'], soan=h['soan']), x.user['id'])
        M.nk(x.db, 'bai', i, x.user['id'], 'Chép từ kênh khác', M.KENH[h['kenh']])
        so += 1
    if not so:
        raise Loi('Các kênh đã chọn đều có bài này rồi')
    return so


def trang_thai(x, ds):
    """Thêm nut, khoa_duyet (vì sao không có nút Duyệt), tre (đáng lẽ đã đăng), gap (sắp tới ngày đăng mà chưa duyệt)."""
    duyet, nay = nguoi_duyet(x.db), hom_nay()
    han = cong_ngay(nay, NHAC)
    for b in ds:
        b['nut'] = duoc_lam(b, x.user, duyet)
        b['khoa_duyet'] = khoa_duyet(b, x, duyet)
        del b['soan']  # chỉ để máy chủ xét nút
        b['tre'] = b['tt'] < DANG and bool(b['ngay']) and b['ngay'] < nay
        b['gap'] = b['tt'] < LICH and bool(b['ngay']) and nay <= b['ngay'] <= han
    return bk.hien(x.db, ds)


def cau_cam(db, *chu):
    return soi_cam([r[0] for r in db.execute("SELECT ten FROM dv_tri WHERE bo=0 AND loai='cam' LIMIT 1000")], *chu)


def soi_cam(cam, *chu):
    """Câu cấm nào có trong các đoạn chữ này. cam: danh sách đã đọc, để soi nhiều bài mà chỉ hỏi CSDL một lần."""
    chu = '\n'.join(chu)
    gon = marketing._gon(chu)
    cam = [c for c in cam if all(t in gon for t in marketing._gon(c).split())]  # lọc nhanh: câu có chữ không hề xuất hiện trong bài thì khỏi soi kỹ
    dinh = set(marketing.soi(chu, cam, gia=False))
    return [c for c in cam if f'Câu cấm "{c}"' in dinh]


def can_nhac(db):
    """(bài sắp đăng chưa duyệt, bài tới ngày mà chưa ghi đã đăng) cho chuông báo."""
    nay = hom_nay()
    r = rows(db.execute("SELECT id,viet_id,ngay,tt FROM dv_bai WHERE bo=0 AND tt<5 AND ngay<>'' AND ngay<=? AND ngay>=?", (cong_ngay(nay, NHAC), cong_ngay(nay, -30))))
    return [b for b in r if b['tt'] < LICH], [b for b in r if b['tt'] == LICH and b['ngay'] < nay]
