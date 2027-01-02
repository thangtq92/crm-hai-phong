"""Cơ hội bán hàng: mở, sửa, đổi bước, trả lời tám câu hỏi, báo giá nhiều bản, nhờ marketing làm tài liệu.
Bước chỉ đổi qua doi_buoc(). Sang Báo giá, Đấu thầu, Thắng thì khách bên Khách mục tiêu tự lên giai đoạn tương ứng, để hai phòng nhìn cùng một số."""
import json
import re

import da.kd_chung as K
from crm import dv_abm as A, dv_mkt as M
from crm.core import Loi, bay_gio, chen, chuoi, doc_int, doc_ngay, hom_nay, ngay_vn, nhat_ky, one, sua
from crm.dich_vu import doc_link

CHU = {'thiet_bi': 200, 'noi': 200, 'noi_giao': 200, 'thanh_toan': 300, 'chung_chi': 300, 'doi_thu': 300, 'tiep': 500}
TEN = {'ten': 'Tên', 'thiet_bi': 'Thiết bị', 'tai': 'Tải trọng', 'khau_do': 'Khẩu độ', 'so_luong': 'Số lượng', 'noi': 'Nơi lắp đặt', 'kieu_mua': 'Cách mua', 'han_nop': 'Hạn nộp hồ sơ', 'chot_ngay': 'Ngày dự kiến chốt', 'gia_tri': 'Giá trị', 'tien_te': 'Loại tiền',
       'ty_gia': 'Tỷ giá', 'xac_suat': 'Khả năng thắng', 'incoterms': 'Incoterms', 'noi_giao': 'Nơi giao', 'thanh_toan': 'Thanh toán', 'chung_chi': 'Chứng chỉ', 'doi_thu': 'Đối thủ', 'ghi_chu': 'Ghi chú', 'tiep': 'Việc tiếp theo', 'tiep_ngay': 'Ngày của việc tiếp theo', 'lam_id': 'Người phụ trách'}
LEN = {K.BAO_GIA: A.BAO_GIA, K.THAU: 4, K.THANG: A.THANG}  # bước của cơ hội -> giai đoạn bên Khách mục tiêu
TOI_DA_BG = 30


def _ma_moi(db):
    n = max([int(m[1]) for r in db.execute('SELECT ma FROM vl_ch') if (m := re.fullmatch(r'CH-(\d{1,6})', r[0]))], default=0)
    return f'CH-{n + 1:03d}'


def _ghi_buoc(db, i, buoc, ngay, ly_do, uid):
    chen(db, 'vl_buoc', dict(ch_id=i, buoc=buoc, ngay=ngay, ly_do=ly_do, boi=uid, luc=bay_gio()))


def mo_moi(x, d):
    luc = bay_gio()
    i = chen(x.db, 'vl_ch', dict(ma=_ma_moi(x.db), buoc=0, buoc_ngay=hom_nay(), boi=x.user['id'], created=luc, updated=luc) | d)
    _ghi_buoc(x.db, i, 0, hom_nay(), '', x.user['id'])
    K.ghi_nk(x, 'vl_ch', i, 'Mở cơ hội')
    K.ghi_nk(x, 'abm', d['abm_id'], 'Kinh doanh mở cơ hội', d['ten'])
    nhat_ky(x.db, x.user['id'], 'Mở cơ hội bán hàng', d['ten'])
    return i


def _doc(x, b, g):
    """Ô không gửi thì giữ như g. Người không được xem tiền thì ba ô tiền cũng giữ nguyên."""
    lay = lambda k: b.get(k, g.get(k))  # noqa: E731
    d = {k: K.doc_dong(lay(k), n) for k, n in CHU.items()} | dict(ten=K.doc_dong(lay('ten'), 200), ghi_chu=chuoi(lay('ghi_chu'), 4000))
    if not d['ten']:
        raise Loi('Nhập tên cơ hội')
    d |= dict(tai=K.doc_so(lay('tai'), 'Tải trọng', 10**5), khau_do=K.doc_so(lay('khau_do'), 'Khẩu độ', 10**4), so_luong=doc_int(lay('so_luong'), 'Số lượng', 0, 10**5) or None,
              kieu_mua=K.doc_chon(lay('kieu_mua'), K.KIEU_MUA, 'Cách mua'), incoterms=K.doc_chon(lay('incoterms'), K.INCOTERMS, 'Incoterms'), **{k: doc_ngay(lay(k), TEN[k], False) for k in ('han_nop', 'chot_ngay', 'tiep_ngay')},
              xac_suat=None if lay('xac_suat') in (None, '') else doc_int(lay('xac_suat'), 'Khả năng thắng', 0, 100))
    if bool(d['tiep']) != bool(d['tiep_ngay']):
        raise Loi('Việc tiếp theo cần đủ cả nội dung và ngày')
    if x.co('kd_tien'):
        gt = K.doc_so(lay('gia_tri'), 'Giá trị', 10**13)
        d |= dict(gia_tri=None if gt is None else int(gt), tien_te=K.doc_tien_te(lay('tien_te')), ty_gia=K.doc_so(lay('ty_gia'), 'Tỷ giá', 10**6) or None)
        if d['tien_te'] == 'VND':
            d['ty_gia'] = None
    return d


def luu(x, b):
    """{id | abm_id, ..., updated} → mã. Người bán không tự chuyển cơ hội sang người khác."""
    K.can_ghi(x)
    db, cu = x.db, K.lay_sua(x, b['id']) if b.get('id') else None
    M.khop_ban(cu, b, 'Cơ hội này')
    d = _doc(x, b, cu or {})
    giu = cu['lam_id'] if cu else None
    d['lam_id'] = M.doc_nguoi(db, b.get('lam_id', giu if cu else x.user['id']), 'Người phụ trách', giu) if x.co('kd_ql') else giu if cu else x.user['id']
    if not cu:
        return mo_moi(x, d | dict(abm_id=K.lay_khach_sua(x, b.get('abm_id'))['id']))
    doi = {k: v for k, v in d.items() if v != cu[k]}
    if doi:
        sua(db, 'vl_ch', cu['id'], doi | dict(updated=bay_gio()))
        K.ghi_nk(x, 'vl_ch', cu['id'], 'Sửa', ', '.join('Giá trị' if k == 'ty_gia' else TEN[k] for k in doi))
    return cu['id']


def doi_buoc(x, b):
    """{id, buoc, ma_ly_do, ly_do, updated} → {buoc, len: khách bên marketing có lên giai đoạn không}."""
    h, moi = K.lay_sua(x, b.get('id')), doc_int(b.get('buoc'), 'Bước', 0, len(K.BUOC) - 1)
    M.khop_ban(h, b, 'Cơ hội này')
    ly, ma = chuoi(b.get('ly_do'), 1500), ''
    if moi == h['buoc']:
        raise Loi(f'Cơ hội đang ở bước {K.BUOC[moi]}')
    if h['buoc'] >= K.THANG and not x.co('kd_ql'):
        raise Loi('Cơ hội đã đóng. Nhờ quản lý kinh doanh mở lại', 403)
    if moi >= K.THANG or h['buoc'] >= K.THANG:
        if len(ly) < 5:
            raise Loi('Ghi rõ lý do, để cả hai phòng rút kinh nghiệm')
        if moi in (K.THANG, K.THUA):
            ma = M.doc_chon(b.get('ma_ly_do'), K.LY_DO, 'Lý do chính')
        if moi == K.THANG and h['gia_tri'] is None:
            raise Loi('Nhập giá trị chốt trước khi ghi là thắng')
    ngay = hom_nay()
    sua(x.db, 'vl_ch', h['id'], dict(buoc=moi, buoc_ngay=ngay, ma_ly_do=ma, ly_do=ly if moi >= K.THANG else '', dong_ngay=ngay if moi >= K.THANG else '', updated=bay_gio()))
    _ghi_buoc(x.db, h['id'], moi, ngay, ly, x.user['id'])
    K.ghi_nk(x, 'vl_ch', h['id'], f"Chuyển từ {K.BUOC[h['buoc']]} sang {K.BUOC[moi]}", ly)
    nhat_ky(x.db, x.user['id'], f'Cơ hội sang {K.BUOC[moi]}', h['ten'])
    return {'buoc': moi, 'len': moi in LEN and K.len_gd(x, h['abm_id'], LEN[moi], f"{h['ma']}, {h['ten']}: {ly or K.BUOC[moi]}"[:1000])}


def danh_gia(x, b):
    """{id, dg {vd, ns, ...: {m: 0..2, nd}}}. Mức 1, 2 phải ghi căn cứ, để không tự tin suông."""
    h, v, d = K.lay_sua(x, b.get('id')), b.get('dg'), {}
    M.khop_ban(h, b, 'Cơ hội này')
    if not isinstance(v, dict) or set(v) - set(K.HOI) or any(not isinstance(o, dict) for o in v.values()):
        raise Loi('Phần đánh giá không hợp lệ')
    for k, (ten, _) in K.HOI.items():
        o = v.get(k) or {}
        m, nd = doc_int(o.get('m') or 0, ten, 0, 2), chuoi(o.get('nd'), 1000)
        if m and len(nd) < 3:
            raise Loi(f'{ten}: ghi căn cứ, hoặc để là chưa rõ')
        if m or nd:
            d[k] = dict(m=m, nd=nd)
    sua(x.db, 'vl_ch', h['id'], dict(dg=json.dumps(d, ensure_ascii=False), updated=bay_gio()))
    K.ghi_nk(x, 'vl_ch', h['id'], f'Đánh giá cơ hội: {diem(d)}/{2 * len(K.HOI)}')
    return diem(d)


def diem(d):
    return sum(o['m'] for o in d.values())


def bo(x, b):
    h = K.lay_sua(x, b.get('id'))
    if not x.co('kd_ql'):
        raise Loi('Chỉ quản lý kinh doanh bỏ được cơ hội', 403)
    sua(x.db, 'vl_ch', h['id'], dict(bo=1, updated=bay_gio()))
    K.ghi_nk(x, 'vl_ch', h['id'], 'Bỏ cơ hội')
    K.ghi_nk(x, 'abm', h['abm_id'], 'Kinh doanh bỏ cơ hội', h['ten'])


# ---------- Báo giá ----------
def bao_gia(x, b):
    """{ch_id, gia, tien_te, ngay, hieu_luc, link, ghi_chu} → bản mới. Bản đã gửi không sửa đè, giá đổi thì lập bản sau."""
    h, db, uid, luc = K.lay_sua(x, b.get('ch_id')), x.db, x.user['id'], bay_gio()
    if not x.co('kd_tien'):
        raise Loi('Bạn chưa được mở quyền xem giá trị, báo giá', 403)
    if h['buoc'] >= K.THANG:
        raise Loi('Cơ hội đã đóng, không lập thêm báo giá', 409)
    gia = K.doc_so(b.get('gia'), 'Giá', 10**13)
    d = dict(ch_id=h['id'], gia=int(gia or 0), tien_te=K.doc_tien_te(b.get('tien_te')), ngay=doc_ngay(b.get('ngay') or hom_nay(), 'Ngày lập'), hieu_luc=doc_ngay(b.get('hieu_luc'), 'Hiệu lực tới', False), link=doc_link(b.get('link'), 'Link báo giá'), ghi_chu=chuoi(b.get('ghi_chu'), 1000))
    if not d['gia']:
        raise Loi('Nhập giá')
    if d['hieu_luc'] and d['hieu_luc'] < d['ngay']:
        raise Loi('Hiệu lực phải sau ngày lập')
    ban = (db.execute('SELECT MAX(ban) FROM vl_bg WHERE ch_id=?', (h['id'],)).fetchone()[0] or 0) + 1
    if ban > TOI_DA_BG:
        raise Loi(f'Mỗi cơ hội tối đa {TOI_DA_BG} bản báo giá')
    i = chen(db, 'vl_bg', d | dict(ban=ban, tt=1, boi=uid, created=luc, updated=luc))
    K.ghi_nk(x, 'vl_ch', h['id'], f'Lập báo giá bản {ban}, chờ duyệt')
    return i


def buoc_bg(x, b):
    """{id, viec: duyet|tra|gui, tra}. Không tự duyệt báo giá mình lập. Gửi khách thì giá trị cơ hội theo bản đó, cơ hội chưa tới bước Báo giá thì tự lên."""
    db, uid, luc, viec = x.db, x.user['id'], bay_gio(), b.get('viec')
    g = one(db.execute('SELECT * FROM vl_bg WHERE id=?', (doc_int(b.get('id'), 'Mã báo giá'),)))
    if not g or not x.co('kd_tien'):
        raise Loi('Không có báo giá này, hoặc bạn không được xem', 404)
    h = K.lay_ch(x, g['ch_id'])
    if viec in ('duyet', 'tra'):
        if not (x.co('kd_duyet') and x.co('ghi')):
            raise Loi('Bạn không có quyền duyệt báo giá', 403)
        if g['boi'] == uid:
            raise Loi('Không tự duyệt báo giá mình lập, nhờ người khác duyệt', 403)
        if g['tt'] != 1:
            raise Loi(f"Bản này đang là {K.BG[g['tt']].lower()}. Tải lại để xem", 409)
        tra = chuoi(b.get('tra'), 1000)
        if viec == 'tra' and len(tra) < 5:
            raise Loi('Ghi rõ cần sửa gì')
        sua(db, 'vl_bg', g['id'], dict(tt=2 if viec == 'duyet' else 4, duyet_id=uid, duyet_luc=luc, tra=tra if viec == 'tra' else '', updated=luc))
        K.ghi_nk(x, 'vl_ch', h['id'], f"{'Duyệt' if viec == 'duyet' else 'Trả lại'} báo giá bản {g['ban']}", tra if viec == 'tra' else '')
        return {'tt': 2 if viec == 'duyet' else 4}
    if viec != 'gui':
        raise Loi('Việc này không có')
    if not K.sua_ch(x, h):
        raise Loi('Chỉ người phụ trách cơ hội gửi được', 403)
    if g['tt'] != 2:
        raise Loi('Báo giá phải được duyệt rồi mới ghi là đã gửi khách', 409)
    if h['buoc'] >= K.THANG:
        raise Loi('Cơ hội đã đóng', 409)
    if g['hieu_luc'] and g['hieu_luc'] < hom_nay():
        raise Loi(f"Báo giá bản {g['ban']} đã hết hiệu lực từ ngày {ngay_vn(g['hieu_luc'])}. Lập bản mới với ngày hiệu lực mới rồi gửi", 409)
    sua(db, 'vl_bg', g['id'], dict(tt=3, gui_ngay=hom_nay(), updated=luc))
    sua(db, 'vl_ch', h['id'], dict(gia_tri=g['gia'], tien_te=g['tien_te'], **({} if g['tien_te'] == h['tien_te'] else {'ty_gia': None}), updated=luc))
    K.ghi_nk(x, 'vl_ch', h['id'], f"Đã gửi khách báo giá bản {g['ban']}")
    if h['buoc'] < K.BAO_GIA:
        doi_buoc(x, dict(id=h['id'], buoc=K.BAO_GIA, ly_do=f"Gửi báo giá bản {g['ban']}"))
    return {'tt': 3}


# ---------- Nhờ marketing làm tài liệu ----------
def yeu_cau(x, b):
    """{ch_id, loai, nd, han, lam_id} → mã. Không chọn người thì giao người giữ khách bên marketing."""
    h, luc = K.lay_sua(x, b.get('ch_id')), bay_gio()
    d = dict(ch_id=h['id'], loai=M.doc_chon(b.get('loai'), K.YC, 'Loại tài liệu'), nd=chuoi(b.get('nd'), 2000), han=doc_ngay(b.get('han'), 'Ngày cần', False), lam_id=M.doc_nguoi(x.db, b.get('lam_id') or h['mkt_id'], 'Người làm', h['mkt_id']))
    if len(d['nd']) < 5:
        raise Loi('Ghi rõ cần tài liệu gì, cho ai đọc')
    if d['han'] and d['han'] < hom_nay():
        raise Loi('Ngày cần không được ở quá khứ')
    i = chen(x.db, 'vl_yc', d | dict(boi=x.user['id'], created=luc, updated=luc))
    K.ghi_nk(x, 'vl_ch', h['id'], 'Nhờ marketing làm ' + K.YC[d['loai']].lower(), d['nd'][:300])
    return i


def lam_yc(x, r):
    """Người được giao, người giữ khách bên marketing, cấp quản lý."""
    return x.co('ghi') and (x.co('kd_ql') or A.la_ql(x) or x.user['id'] in (r['lam_id'], r['mkt_id']))


def buoc_yc(x, b):
    """{id, viec: lam|xong|bo, link, kq}. Xong phải có link hoặc vài chữ để kinh doanh biết lấy ở đâu."""
    r = one(x.db.execute('SELECT y.*,k.lam_id mkt_id,h.lam_id kd_id FROM vl_yc y JOIN vl_ch h ON h.id=y.ch_id AND h.bo=0 JOIN dv_abm k ON k.id=h.abm_id AND k.bo=0 WHERE y.id=? AND y.bo=0', (doc_int(b.get('id'), 'Mã yêu cầu'),)))
    if not r or not (K.thay_het(x) or x.user['id'] in (r['lam_id'], r['mkt_id'], r['kd_id'])):
        raise Loi('Không có yêu cầu này, hoặc bạn không được xem', 404)
    viec, luc = b.get('viec'), bay_gio()
    if viec not in ('lam', 'xong', 'bo'):
        raise Loi('Việc này không có')
    if not (lam_yc(x, r) if viec != 'bo' else x.co('ghi') and (x.co('kd_ql') or x.user['id'] in (r['boi'], r['kd_id']))):
        raise Loi('Phần này không giao cho bạn', 403)
    if r['tt'] == 2:
        raise Loi('Yêu cầu này đã xong', 409)
    if viec == 'xong':
        link, kq = doc_link(b.get('link')), chuoi(b.get('kq'), 1000)
        if not (link or len(kq) >= 5):
            raise Loi('Gắn link hoặc ghi vài chữ để kinh doanh biết lấy ở đâu')
        d, ten = dict(tt=2, link=link, kq=kq, xong_luc=luc), 'Marketing đã làm xong'
    else:
        d, ten = (dict(tt=1, lam_id=r['lam_id'] or x.user['id']), 'Marketing đang làm') if viec == 'lam' else (dict(bo=1), 'Bỏ yêu cầu')
    sua(x.db, 'vl_yc', r['id'], d | dict(updated=luc))
    K.ghi_nk(x, 'vl_ch', r['ch_id'], f"{ten}: {K.YC[r['loai']].lower()}", d.get('kq', ''))
    return {'tt': d.get('tt', r['tt'])}
