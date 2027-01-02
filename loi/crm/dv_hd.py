"""Hợp đồng của dự án Dịch vụ: hợp đồng khung, phụ lục, thỏa thuận bảo mật, biên bản; điều khoản; đợt thanh toán. Tệp này ghi và soi chỗ sót, dv_hd_ky.py tính từng kỳ, dv_hd_doc.py đọc cho màn. API ở api_dv_hd.py.

Hợp đồng đã qua bước nháp thì sửa con số, ngày, nội dung phải có lý do: đổi thật thì thêm phụ lục, sửa tại chỗ chỉ dành cho gõ sai.
Tiền (dv_hd.tien, dv_dot) chỉ đọc, ghi được khi có hd_tien. Lịch sử của hợp đồng không ghi con số tiền, vì người không có hd_tien cũng đọc được."""
from . import dich_vu, dv_chia_lai, dv_cong, dv_ht as H, dv_mkt as M, dv_hd_ky as K, dv_thu, dv_vuot
from .core import Loi, bay_gio, bo_dau_cau, chuoi, cong_ngay, doc_int, doc_ngay, hom_nay, ngay_vn, nhat_ky, one, rows
from .dv_hd_ky import BEN, HET, HIEU_LUC, LOAI, NHAP, NHOM, TT

GIA_HAN = 60                # còn chừng này ngày là hết hợp đồng thì nhắc gia hạn, dù số ngày báo trước là bao nhiêu
MUC_NHAC = (7, 30, 60, 90)  # còn chừng này ngày tới hạn báo trước thì nhắc, càng gần càng gấp
TOI_DA = 500                # hợp đồng trong một dự án, điều khoản trong một hợp đồng
DA_RA = 'Đã rà điều khoản bị ảnh hưởng'
NEN_CO = ('nghiem_thu', 'thanh_toan', 'cham_dut')  # nhóm mà hợp đồng nào cũng nên có, thiếu thì dễ tranh cãi
CU_HD = {'so': 'Số hợp đồng', 'ky': 'Ngày ký', 'tu': 'Bắt đầu', 'den': 'Ngày hết', 'bao_truoc': 'Báo trước', 'tien': 'Giá trị'}
CU_DK = {'nd': 'Nội dung', 'ben': 'Bên làm', 'chu_ky': 'Chu kỳ', 'han': 'Hạn', 'sl': 'Khối lượng', 'don_vi': 'Đơn vị'}
TEN_BEN = {'hp': 'hp', 'ben minh': 'hp', 'minh': 'hp', 'ben b': 'hp', 'b': 'hp', 'hai phong': 'hp', 'cong ty': 'hp', 'khach': 'khach', 'khach hang': 'khach', 'ben a': 'khach', 'a': 'khach', bo_dau_cau(dich_vu.TEN_KHACH): 'khach', 'hai': 'hai', 'hai ben': 'hai', 'ca hai': 'hai', 'ca hai ben': 'hai', '2 ben': 'hai'}
TEN_CK = {'': '', 'mot lan': '', '1 lan': '', **{t: k for k, ten in (('tuan', 'tuan'), ('thang', 'thang'), ('quy', 'quy'), ('nam', 'nam')) for t in (ten, 'hang ' + ten, 'moi ' + ten)}}


# ---------- Hợp đồng ----------
def _doi(cu, d, nhan):
    """Các thay đổi đè lên giá trị cũ đã có. Điền chỗ trống thì không tính."""
    return [k for k in nhan if k in d and d[k] != cu[k] and cu[k] not in (None, '')]


def _chu(k, v):
    if v in (None, ''):
        return 'bỏ trống' if k != 'chu_ky' else H.CHU_KY[''].lower()
    return ngay_vn(v) if k in ('ky', 'tu', 'den', 'han') else BEN[v] if k == 'ben' else H.CHU_KY[v].lower() if k == 'chu_ky' else K.gon(v) if k == 'sl' else f'{v} ngày' if k == 'bao_truoc' else str(v)


def _ly_do(tt, cu, d, nhan, b):
    """Câu ghi lịch sử cho lần sửa. Hợp đồng đã ký thì bắt buộc có lý do."""
    doi = _doi(cu, d, nhan)
    ly_do = chuoi(b.get('ly_do'), 300)
    if doi and tt != NHAP and len(ly_do) < 5:
        raise Loi(f'Hợp đồng đã qua bước nháp, đang đổi: {", ".join(nhan[k].lower() for k in doi)}. Gõ sai thì ghi lý do sửa, hai bên thỏa thuận lại thì thêm phụ lục')
    return '. '.join([f'{nhan[k]}: đã đổi' if k in ('tien', 'nd') else f'{nhan[k]}: {_chu(k, cu[k])} thành {_chu(k, d[k])}' for k in doi] + [ly_do] * bool(ly_do))


def _thoi_chia(db, loai, cu, d):
    """Đang chia mà đổi chỗ khách thấy thì về nội bộ, người có dt_moi đọc lại rồi chia lại. Áp cho mọi người sửa. Đổi chỗ khách không thấy thì giữ chia.
    Trả (có về nội bộ không, tên việc ghi vào lịch sử). Số đổi lúc khách chưa xem được tiền có tên riêng, để nêu lại khi bật cho xem tiền."""
    doi = {k for k in dv_cong.KHACH_THAY[loai] if k in d and d[k] != cu[k]} if cu['chia'] else set()
    if doi & set(dv_cong.khach_thay(db, loai, cu)):
        d['chia'] = 0
        return True, 'Sửa'
    return False, 'Sửa' if not cu['chia'] else dv_chia_lai.SUA_SO if doi else dv_chia_lai.SUA_TRONG


def luu(x, b):
    db, cu = x.db, M.lay(x.db, 'hd', b['id']) if b.get('id') else None
    M.khop_ban(cu, b, 'Hợp đồng')
    d = dict(so=chuoi(b.get('so'), 60), ten=chuoi(b.get('ten'), 200), ky=doc_ngay(b.get('ky'), 'Ngày ký', False), tu=doc_ngay(b.get('tu'), 'Ngày bắt đầu', False), den=doc_ngay(b.get('den'), 'Ngày hết', False), bao_truoc=doc_int(30 if b.get('bao_truoc') in (None, '') else b['bao_truoc'], 'Số ngày báo trước', 0, 365),
             link=dich_vu.doc_link(b.get('link'), 'Link bản hợp đồng'), ghi_chu=chuoi(b.get('ghi_chu'), 4000), lam_id=M.doc_nguoi(db, b.get('lam_id'), 'Người theo dõi', cu and cu['lam_id']))
    if x.co('hd_tien') and 'tien' in b:
        d['tien'] = M.doc_tien(b['tien'], 'Giá trị')
    if not d['ten']:
        raise Loi('Nhập tên hợp đồng')
    if d['tu'] and d['den'] and d['tu'] > d['den']:
        raise Loi('Ngày hết phải sau ngày bắt đầu')
    if cu:
        ly_do, (thoi, viec) = _ly_do(cu['tt'], cu, d, CU_HD, b), _thoi_chia(db, 'hd', cu, d)
        i = M.ghi(db, 'hd', cu, d, x.user['id'])
        M.nk(db, 'hd', i, x.user['id'], viec, ly_do)
        if thoi:
            dv_chia_lai.tu_ve(x, 'hd', i)
    else:
        if db.execute('SELECT COUNT(*) FROM dv_hd WHERE bo=0').fetchone()[0] >= TOI_DA:
            raise Loi(f'Tối đa {TOI_DA} hợp đồng')
        loai = M.doc_chon(b.get('loai') or 'hd', LOAI, 'Loại')
        cha = M.lay(db, 'hd', b['cha_id']) if b.get('cha_id') and loai != 'hd' else None
        if cha and (cha['loai'] != 'hd' or cha['tt'] == HET):
            raise Loi('Chọn một hợp đồng còn hiệu lực làm hợp đồng gốc' if cha['loai'] == 'hd' else 'Phụ lục phải gắn vào hợp đồng, không gắn vào phụ lục khác')
        if loai == 'pl' and not cha:
            raise Loi('Chọn hợp đồng mà phụ lục này bổ sung')
        i = M.ghi(db, 'hd', None, d | dict(loai=loai, cha_id=cha and cha['id']), x.user['id'])
        M.nk(db, 'hd', i, x.user['id'], 'Thêm ' + LOAI[loai].lower())
        if cha:
            M.nk(db, 'hd', cha['id'], x.user['id'], f'Thêm {LOAI[loai].lower()}', d['ten'])
    nhat_ky(db, x.user['id'], 'Sửa hợp đồng' if cu else 'Thêm hợp đồng', d['ten'])
    return i


def _khop_kem(con, kem):
    """Người bấm chỉ đồng ý với những phụ lục đã nêu tên. Có phụ lục vừa thêm, vừa mở lại hay vừa dừng thì phải xem lại danh sách."""
    if kem is not None and not (isinstance(kem, list) and len(kem) <= TOI_DA and all(type(i) is int for i in kem)):
        raise Loi('Danh sách phụ lục chưa đúng. Mở lại hợp đồng rồi chuyển', 409)
    if {c['id'] for c in con} != set(kem or ()):
        ten = ', '.join(c['ten'] for c in con[:5]) + (f' và {len(con) - 5} phụ lục khác' if len(con) > 5 else '')
        dau = 'Danh sách phụ lục vừa đổi. ' if kem else ''
        raise Loi(dau + (f'Còn {len(con)} phụ lục chưa dừng theo: {ten}. Mở lại hợp đồng, xem đủ tên rồi xác nhận chuyển cùng' if con else 'Không còn phụ lục nào phải chuyển cùng. Mở lại hợp đồng rồi chuyển'), 409)


def doi_tt(x, b):
    """{id, tt, ly_do, updated, kem}. Gốc rời Hiệu lực mà còn phụ lục chưa dừng thì phải gửi kem: [mã các phụ lục đã nêu cho người bấm]; lệch với danh sách lúc này thì 409, không chuyển gì."""
    h, tt, ly_do = M.lay(x.db, 'hd', b.get('id')), doc_int(b.get('tt'), 'Trạng thái', 0, HET), chuoi(b.get('ly_do'), 500)
    M.khop_ban(h, b, 'Hợp đồng')
    if tt == h['tt']:
        return
    if tt == HIEU_LUC and h['loai'] == 'pl' and M.lay(x.db, 'hd', h['cha_id'])['tt'] != HIEU_LUC:
        raise Loi('Hợp đồng gốc chưa hiệu lực, chuyển hợp đồng gốc trước')
    if tt == NHAP and x.db.execute('SELECT 1 FROM dv_dk_ky k JOIN dv_dk d ON d.id=k.dk_id WHERE d.hd_id=? LIMIT 1', (h['id'],)).fetchone():
        raise Loi('Đã có số từng kỳ, không đưa về nháp được')
    con = K.phu_luc_theo(x.db, h, tt)
    _khop_kem(con, b.get('kem'))
    if con and tt == NHAP and x.db.execute('SELECT 1 FROM dv_dk_ky k JOIN dv_dk d ON d.id=k.dk_id JOIN dv_hd h ON h.id=d.hd_id WHERE h.cha_id=? AND h.bo=0 LIMIT 1', (h['id'],)).fetchone():
        raise Loi('Phụ lục đã có số từng kỳ, không đưa về nháp được')
    if (h['tt'], tt) != (NHAP, HIEU_LUC) and len(ly_do) < 5:
        raise Loi('Ghi lý do, ví dụ biên bản thanh lý số mấy')
    M.ghi(x.db, 'hd', h, dict(tt=tt), x.user['id'])
    M.nk(x.db, 'hd', h['id'], x.user['id'], f'Chuyển sang {TT[tt].lower()}', ly_do)
    for c in con:  # mỗi hợp đồng chỉ có vài phụ lục
        M.ghi(x.db, 'hd', c, dict(tt=tt), x.user['id'])
        M.nk(x.db, 'hd', c['id'], x.user['id'], f'Chuyển sang {TT[tt].lower()}', f'Theo hợp đồng gốc. {ly_do}')
    nhat_ky(x.db, x.user['id'], f'Hợp đồng chuyển sang {TT[tt].lower()}', h['ten'] + (f', kèm {len(con)} phụ lục' if con else ''))


def bo(x, b):
    h = M.lay(x.db, 'hd', b.get('id'))
    r = one(x.db.execute('SELECT (SELECT COUNT(*) FROM dv_hd WHERE cha_id=? AND bo=0) con,(SELECT COUNT(*) FROM dv_dk d JOIN dv_dk_ky k ON k.dk_id=d.id WHERE d.hd_id=? AND d.bo=0) ky,(SELECT COUNT(*) FROM dv_dk d JOIN dv_hm m ON m.dk_id=d.id AND m.bo=0 WHERE d.hd_id=? AND d.bo=0) hm,(SELECT COUNT(*) FROM dv_dot WHERE hd_id=? AND bo=0) dot', (h['id'],) * 4))
    if r['con']:
        raise Loi(f"Còn {r['con']} phụ lục, biên bản gắn vào. Bỏ các mục đó trước")
    if r['ky'] or r['hm'] or r['dot']:
        raise Loi('Hợp đồng đã có số từng kỳ, hạng mục hoặc đợt thanh toán gắn vào nên không bỏ được. Không dùng nữa thì chuyển sang Hết hạn, thanh lý')
    M.bo(x, 'hd')


def da_ra(x, b):
    """Người dùng xác nhận đã rà xong điều khoản cũ bị phụ lục này ảnh hưởng."""
    h = M.lay(x.db, 'hd', b.get('id'))
    if h['loai'] != 'pl':
        raise Loi('Chỉ phụ lục mới cần rà điều khoản cũ')
    M.nk(x.db, 'hd', h['id'], x.user['id'], DA_RA, chuoi(b.get('nd'), 500))


def chia(x, b):
    """{loai: hd|dk, id, chia, dau_ban}: cho khách thấy ở cổng đối tác hay không. Chỉ người có dt_moi. Bật hợp đồng thì phải xem được giá trị (hd_tien), vì cổng có thể cho khách thấy số đó. Bật thì phải kèm dau_ban của bản đang mở, gỡ thì không cần."""
    loai = M.doc_chon(b.get('loai'), ('hd', 'dk'), 'Loại')
    r, c = M.lay(x.db, loai, b.get('id')), 1 if b.get('chia') is True else 0
    if c and loai == 'hd' and not x.co('hd_tien'):
        raise Loi('Bạn chưa được xem giá trị hợp đồng nên không chia cho khách được. Nhờ người xem được giá trị chia', 403)
    if c:
        dv_chia_lai.khop(b.get('dau_ban'), dv_chia_lai.dau_ban(x.db, loai, r['id']))
    if c != r['chia']:
        M.ghi(x.db, loai, r, dict(chia=c), x.user['id'])
        M.nk(x.db, loai, r['id'], x.user['id'], 'Cho khách xem' if c else 'Thôi cho khách xem')
        nhat_ky(x.db, x.user['id'], 'Cho khách xem' if c else 'Thôi cho khách xem', r['ten'])


# ---------- Điều khoản ----------
def _hd_mo(db, id_):
    h = M.lay(db, 'hd', id_)
    if h['tt'] == HET:
        raise Loi('Hợp đồng đã hết hạn, thanh lý nên không thêm, sửa điều khoản được')
    return h


def _thay(db, h, v, cu):
    """Điều khoản cũ mà điều khoản này thay. Chỉ phụ lục mới thay được, và mỗi điều khoản chỉ bị thay một lần."""
    i = doc_int(v, 'Điều khoản được thay') or None
    if not i or cu and i == cu['thay_id']:
        return i
    g = one(db.execute('SELECT d.id,d.ten,d.hd_id,COALESCE(h.cha_id,h.id) goc FROM dv_dk d JOIN dv_hd h ON h.id=d.hd_id AND h.bo=0 WHERE d.id=? AND d.bo=0', (i,)))
    if not g or h['loai'] != 'pl' or g['hd_id'] == h['id'] or g['goc'] != h['cha_id']:
        raise Loi('Chỉ phụ lục mới thay được điều khoản cũ của cùng hợp đồng')
    kia = one(db.execute('SELECT ten FROM dv_dk WHERE thay_id=? AND bo=0 AND id<>?', (i, cu['id'] if cu else 0)))
    if kia:
        raise Loi(f'"{g["ten"]}" đã được "{kia["ten"]}" thay rồi. Thay tiếp thì chọn bản mới đó')
    if cu and db.execute('WITH RECURSIVE c(i) AS (SELECT ? UNION SELECT d.thay_id FROM dv_dk d JOIN c ON d.id=c.i WHERE d.thay_id IS NOT NULL) SELECT 1 FROM c WHERE i=?', (i, cu['id'])).fetchone():
        raise Loi('Hai điều khoản đang thay lẫn nhau, chọn lại')
    return i


def luu_dk(x, b):
    db, cu = x.db, M.lay(x.db, 'dk', b['id']) if b.get('id') else None
    M.khop_ban(cu, b, 'Điều khoản')
    h = _hd_mo(db, cu['hd_id'] if cu else b.get('hd_id'))
    d = dict(so=chuoi(b.get('so'), 30), ten=chuoi(b.get('ten'), 200), nd=chuoi(b.get('nd'), 6000), nhom=M.doc_chon(b.get('nhom') or 'khac', NHOM, 'Nhóm điều khoản'), ben=M.doc_chon(b.get('ben') or 'hp', BEN, 'Bên làm'), chu_ky=M.doc_chon(b.get('chu_ky') or '', H.CHU_KY, 'Chu kỳ'),
             sl=M.so_thuc(b.get('sl'), 'Khối lượng'), don_vi=chuoi(b.get('don_vi'), 30), lam_id=M.doc_nguoi(db, b.get('lam_id'), 'Người giữ phía mình', cu and cu['lam_id']), dt_id=H.doc_dt(db, b.get('dt_id'), 'Người giữ phía khách', cu and cu['dt_id']), thay_id=_thay(db, h, b.get('thay_id'), cu))
    d['han'] = '' if d['chu_ky'] else doc_ngay(b.get('han'), 'Hạn', False)  # việc lặp theo kỳ thì hạn là cuối kỳ
    if not d['ten']:
        raise Loi('Nhập tên điều khoản')
    if cu:
        if d['chu_ky'] != cu['chu_ky'] and db.execute('SELECT 1 FROM dv_dk_ky WHERE dk_id=?', (cu['id'],)).fetchone():
            raise Loi('Điều khoản đã có số từng kỳ nên không đổi chu kỳ được. Thêm phụ lục có điều khoản thay thế')
        ly_do, (thoi, viec) = _ly_do(h['tt'], cu, d, CU_DK, b), _thoi_chia(db, 'dk', cu, d)
    else:
        n = one(db.execute('SELECT COUNT(*) so,COALESCE(MAX(thu_tu),0) cuoi FROM dv_dk WHERE hd_id=? AND bo=0', (h['id'],)))
        if n['so'] >= TOI_DA:
            raise Loi(f'Tối đa {TOI_DA} điều khoản một hợp đồng')
        d, ly_do, thoi, viec = d | dict(hd_id=h['id'], thu_tu=n['cuoi'] + 1), '', False, 'Thêm điều khoản'
    i = M.ghi(db, 'dk', cu, d, x.user['id'])
    M.nk(db, 'dk', i, x.user['id'], viec, ly_do)
    if thoi:
        dv_chia_lai.tu_ve(x, 'dk', i)
    if d['thay_id'] and not (cu and cu['thay_id'] == d['thay_id']):
        M.nk(db, 'dk', d['thay_id'], x.user['id'], 'Có bản thay ở phụ lục', h['ten'])
    nhat_ky(db, x.user['id'], 'Sửa điều khoản' if cu else 'Thêm điều khoản', d['ten'])
    return i


def bo_dk(x, b):
    r = M.lay(x.db, 'dk', b.get('id'))
    if x.db.execute('SELECT 1 FROM dv_dk_ky WHERE dk_id=? UNION ALL SELECT 1 FROM dv_hm WHERE dk_id=? AND bo=0 LIMIT 1', (r['id'],) * 2).fetchone():
        raise Loi('Điều khoản đã có số từng kỳ hoặc hạng mục gắn vào nên không bỏ được. Thôi áp dụng thì thêm phụ lục có điều khoản thay thế')
    if x.db.execute('SELECT 1 FROM dv_dk WHERE thay_id=? AND bo=0', (r['id'],)).fetchone():
        raise Loi('Đang có điều khoản mới thay điều khoản này, giữ lại để còn đối chiếu')
    M.bo(x, 'dk')


def tach(db, h, chu, nhom):
    """Đọc phần dán: mỗi dòng "số | tên | bên | chu kỳ | khối lượng | đơn vị", nhận cả bảng chép từ Excel. Trả [{dong, so, ten, ben, chu_ky, sl, don_vi, loi, co}], co là điều khoản đã có trong hợp đồng."""
    co, ra = {(r[0].lower(), r[1].lower()) for r in db.execute('SELECT so,ten FROM dv_dk WHERE hd_id=? AND bo=0', (h['id'],))}, []
    for n, dong in enumerate(chuoi(chu, 60000).splitlines(), 1):
        o = [c.strip() for c in dong.split('\t' if '\t' in dong else '|')]
        if not any(o) or not ra and bo_dau_cau(' '.join(o[:2])) in ('so ten', 'so ten dieu khoan', 'stt ten'):
            continue
        so, ten, ben, ck, sl, dv, *_ = o + [''] * 6
        r = dict(dong=n, so=so[:30], ten=ten[:200], ben=TEN_BEN.get(bo_dau_cau(ben), 'hp' if not ben else None), chu_ky=TEN_CK.get(bo_dau_cau(ck)), sl=None, don_vi=dv[:30], nhom=nhom, loi='', co=(so.lower(), ten.lower()) in co)
        try:
            r['sl'] = M.so_thuc(sl, 'Khối lượng')
        except Loi as e:
            r['loi'] = e.msg
        r['loi'] = 'Chưa có tên điều khoản. Các ô cách nhau bằng dấu |' if not ten else f'Không hiểu bên "{ben[:30]}", ghi mình, khách hoặc hai bên' if not r['ben'] else f'Không hiểu chu kỳ "{ck[:30]}", ghi tuần, tháng, quý, năm hoặc để trống' if r['chu_ky'] is None else r['loi']
        co.add((so.lower(), ten.lower()))
        ra.append(r)
    return ra


def loat(x, b):
    """{hd_id, chu, nhom, thu}: thu=true chỉ đọc thử để xem trước, không ghi."""
    h, nhom = _hd_mo(x.db, b.get('hd_id')), M.doc_chon(b.get('nhom') or 'pham_vi', NHOM, 'Nhóm điều khoản')
    ds = tach(x.db, h, b.get('chu'), nhom)
    if not ds or len(ds) > 100:
        raise Loi('Dán ít nhất một dòng điều khoản' if not ds else 'Mỗi lần dán tối đa 100 dòng')
    moi, sai = [r for r in ds if not r['co'] and not r['loi']], [r for r in ds if r['loi']]
    if b.get('thu') is True:
        return {'ds': ds, 'moi': len(moi), 'sai': len(sai)}
    if sai:
        raise Loi(f"Dòng {sai[0]['dong']}: {sai[0]['loi']}")
    if not moi:
        raise Loi('Các điều khoản này đã có trong hợp đồng')
    n = one(x.db.execute('SELECT COUNT(*) so,COALESCE(MAX(thu_tu),0) cuoi FROM dv_dk WHERE hd_id=? AND bo=0', (h['id'],)))
    if n['so'] + len(moi) > TOI_DA:
        raise Loi(f'Tối đa {TOI_DA} điều khoản một hợp đồng')
    luc = bay_gio()
    x.db.executemany('INSERT INTO dv_dk(hd_id,so,ten,nhom,ben,chu_ky,sl,don_vi,thu_tu,boi,created,updated) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)', [(h['id'], r['so'], r['ten'], nhom, r['ben'], r['chu_ky'], r['sl'], r['don_vi'], n['cuoi'] + i, x.user['id'], luc, luc) for i, r in enumerate(moi, 1)])
    M.nk(x.db, 'hd', h['id'], x.user['id'], f'Thêm {len(moi)} điều khoản')
    nhat_ky(x.db, x.user['id'], f'Thêm {len(moi)} điều khoản', h['ten'])
    return {'so': len(moi), 'bo_qua': len(ds) - len(moi)}


# ---------- Đợt thanh toán: chỉ theo dõi, CRM không chuyển tiền ----------
def luu_dot(x, b):
    cu = M.lay(x.db, 'dot', b['id']) if b.get('id') else None
    M.khop_ban(cu, b, 'Đợt thanh toán')
    d = dict(ten=chuoi(b.get('ten'), 160), tien=M.doc_tien(b.get('tien'), 'Số tiền'), han=doc_ngay(b.get('han'), 'Hạn thanh toán', False), can=chuoi(b.get('can'), 1000))
    if not d['ten']:
        raise Loi('Nhập tên đợt thanh toán')
    if cu and cu['xong'] and (d['tien'], d['han']) != (cu['tien'], cu['han']):
        raise Loi('Đợt này đã ghi thanh toán. Bỏ ghi thanh toán trước rồi mới sửa số tiền, hạn')
    if not cu:
        h = M.lay(x.db, 'hd', b.get('hd_id'))
        if h['loai'] not in ('hd', 'pl'):
            raise Loi('Đợt thanh toán gắn vào hợp đồng hoặc phụ lục')
        d['hd_id'] = h['id']
    i = M.ghi(x.db, 'dot', cu, d, x.user['id'])
    M.nk(x.db, 'dot', i, x.user['id'], 'Sửa' if cu else 'Thêm đợt thanh toán')
    return i


def xong_dot(x, b):
    """{id, ngay, updated}: ngay để trống là bỏ ghi thanh toán."""
    r, ngay = M.lay(x.db, 'dot', b.get('id')), doc_ngay(b.get('ngay'), 'Ngày thanh toán', False)
    M.khop_ban(r, b, 'Đợt thanh toán')
    if ngay > hom_nay():
        raise Loi('Ngày thanh toán không được ở tương lai')
    if ngay != r['xong']:
        M.ghi(x.db, 'dot', r, dict(xong=ngay), x.user['id'])
        M.nk(x.db, 'dot', r['id'], x.user['id'], f'Đã thanh toán ngày {ngay_vn(ngay)}' if ngay else 'Bỏ ghi thanh toán')
        nhat_ky(x.db, x.user['id'], 'Ghi đã thanh toán' if ngay else 'Bỏ ghi thanh toán', r['ten'])


# ---------- Cho phần khác gọi ----------
def con_ngay(h, nay=None):
    """(ngày còn lại tới hạn phải báo, tới ngày hết, mức nhắc 7|30|60|90 hoặc None). Đếm từ ngày hết trừ số ngày báo trước, vì qua hạn báo là mất quyền dừng hoặc thương lượng lại."""
    if h['tt'] not in (HIEU_LUC, K.DUNG) or not h['den'] or K.lac_goc(h):
        return None, None, None
    het = (K._d(h['den']) - K._d(nay or hom_nay())).days
    con = het - h['bao_truoc']
    return con, het, None if h['loai'] == 'bb' else next((m for m in MUC_NHAC if con <= m), None)  # biên bản không gia hạn


def dang_chay(db):
    """Hợp đồng, phụ lục, thỏa thuận chưa thanh lý, kể cả bản nháp."""
    return rows(db.execute('SELECT h.id,h.loai,h.cha_id,h.so,h.ten,h.ky,h.tu,h.den,h.bao_truoc,h.tt,h.link,h.lam_id,h.tien,c.den cha_den,c.tt cha_tt FROM dv_hd h LEFT JOIN dv_hd c ON c.id=h.cha_id WHERE h.bo=0 AND h.tt<3 ORDER BY h.id LIMIT 500'))


def chon(db):
    """Điều khoản phạm vi đang hiệu lực, để gắn vào hạng mục, yêu cầu: [{id, ten, so, hd}]"""
    return [dict(id=d['id'], ten=d['ten'], so=d['so'], hd=d['hd_so'] or d['hd_ten']) for d in K.nap(db)[0] if d['hl'] and d['nhom'] == 'pham_vi']


def can_nhac(db):
    """Cho chuông. han: hợp đồng tới hạn báo trước [{id, ten, con, het, muc, lam_id}]; ky: cam kết sắp hết kỳ hoặc sắp tới hạn mà chưa đủ, và kỳ đã qua chưa ghi [{id, ten, lam_id, chu}]; dot: đợt thanh toán cần báo, xem dv_thu.can_nhac; vuot: việc vượt phạm vi chưa ai quyết [mã]. Không kèm số tiền."""
    han, nay, tinh = [], hom_nay(), K.tat(db)  # tính cam kết từng kỳ là phần nặng nhất, tính một lần rồi dùng chung
    for h in dang_chay(db):
        con, het, muc = con_ngay(h, nay)
        if muc:
            han.append(dict(id=h['id'], ten=h['ten'], con=con, het=het, muc=muc, lam_id=h['lam_id']))
    ky = [dict(id=d['id'], ten=d['ten'], lam_id=d['lam_id'], chu=f"{d['chua_ghi']} kỳ đã qua chưa ghi" if d['chua_ghi'] else 'Sắp hết kỳ mà chưa đủ' if d['chu_ky'] else 'Sắp tới hạn') for d in tinh[0] if d['sap'] or d['chua_ghi']]
    return {'han': han, 'ky': ky, 'dot': dv_thu.can_nhac(db, nay), 'vuot': dv_vuot.can_nhac(db, tinh)}


def diem_mu(db, tien=False):
    """[{muc: do|cam, chu, duong}] nặng trước. tien=x.co('hd_tien') thì soi thêm đợt thanh toán. Luật ở dv_hd_soi.py."""
    from . import dv_hd_soi  # nạp ở đây vì tệp soi gọi ngược lại hàm của tệp này
    return dv_hd_soi.diem_mu(db, tien)
