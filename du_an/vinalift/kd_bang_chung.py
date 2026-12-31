"""Sổ bằng chứng: chứng chỉ, dự án đã làm, biên bản thử. Trả lời ba câu trước khi gửi khách: còn hạn không, có chứng từ không, có được nêu tên không.
Mới ghi thì là Cần chốt. Chỉ quản lý kinh doanh cho dùng, và phải đủ điều kiện. Sửa nội dung sau khi cho dùng thì về lại Cần chốt. Số liệu chữ (con số nào được nói) vẫn ở Kho tri thức."""
import da.kd_chung as K
from crm import dv_mkt as M
from crm.core import Loi, bay_gio, chen, chuoi, cong_ngay, doc_int, doc_ngay, hom_nay, nhat_ky, one, rows, sua
from crm.dich_vu import doc_link

LOAI = {'chung_chi': 'Chứng chỉ', 'du_an': 'Dự án đã làm', 'bien_ban': 'Biên bản thử, nghiệm thu'}
QUYEN = {'chua': 'Chưa hỏi khách', 'an': 'Chỉ nói ẩn danh', 'duoc': 'Khách đồng ý nêu tên'}
TT = ['Cần chốt', 'Dùng nội bộ', 'Được công khai']
CAN, NOI_BO, CONG_KHAI = range(3)
SAP_HET = 60  # ngày: chứng chỉ còn chừng này thì nhắc gia hạn
COT = 'id,loai,ten,nd,ma_so,noi_cap,het_han,link,quyen,giu_id,han,tt,duyet_id,duyet_luc,boi,updated'


def thieu(r):
    """Những gì còn thiếu để được công khai."""
    nay = hom_nay()
    ra = [] if r['link'] else ['Chưa có link chứng từ']
    if r['loai'] == 'chung_chi':
        ra += ['Chưa ghi số chứng chỉ'] * (not r['ma_so']) + (['Chưa ghi ngày hết hạn'] if not r['het_han'] else ['Đã hết hạn'] if r['het_han'] < nay else [])
    if r['loai'] == 'du_an' and r['quyen'] == 'chua':
        ra.append('Chưa hỏi khách có được nêu tên không')
    return ra


def _sua_duoc(x, r):
    return x.co('ghi') and (x.co('kd_ql') or x.user['id'] in (r['boi'], r['giu_id']))


def _gan(x, r):
    nay = hom_nay()
    r['thieu'] = thieu(r)
    r['het'] = bool(r['het_han']) and r['het_han'] < nay
    r['sap'] = bool(r['het_han']) and nay <= r['het_han'] <= cong_ngay(nay, SAP_HET)
    r['qua'] = r['tt'] == CAN and bool(r['han']) and r['han'] < nay
    r['sua'] = _sua_duoc(x, r)
    # chứng chỉ hết hạn thì không còn được dùng, dù trước đó đã cho công khai
    r['nut'] = [i for i in (CONG_KHAI, NOI_BO, CAN) if i != r['tt'] and not (i == CONG_KHAI and r['thieu'])] if K.la_ql(x) else []
    return r


def _o():
    nay = hom_nay()
    return {'het': ('1', []), 'can': (f'tt={CAN}', []), 'dung': (f"tt={CONG_KHAI} AND (het_han='' OR het_han>=?)", [nay]), 'han': ("het_han<>'' AND het_han<=?", [cong_ngay(nay, SAP_HET)]), 'ten': ("loai='du_an' AND quyen='chua'", [])}


def ds(x):
    """?loai= &loc=het|can|dung|han|ten &q= &trang= &moi_trang= → {ds, so, tong, trang, moi}. Ai mở được màn Kinh doanh đều xem được, để không gửi nhầm chứng chỉ hết hạn."""
    dk, a, o, loc = 'bo=0', [], _o(), x.q.get('loc') or 'het'
    if loc not in o:
        raise Loi('Ô lọc không hợp lệ')
    if v := x.q.get('loai'):
        dk, a = dk + ' AND loai=?', [M.doc_chon(v, LOAI, 'Loại')]
    if t := chuoi(x.q.get('q'), 80):
        dk, a = dk + ' AND (instr(bo_dau(ten),bo_dau(?))>0 OR instr(bo_dau(nd),bo_dau(?))>0 OR instr(bo_dau(ma_so),bo_dau(?))>0)', a + [t] * 3
    so = one(x.db.execute(f"SELECT {','.join(f'COALESCE(SUM({c}),0) {k}' for k, (c, _) in o.items())} FROM vl_bc WHERE {dk}", [t for _, p in o.values() for t in p] + a))
    moi, trang = M.trang(x.q)
    r = rows(x.db.execute(f"SELECT {COT} FROM vl_bc WHERE {dk} AND {o[loc][0]} ORDER BY tt,CASE WHEN het_han<>'' THEN het_han WHEN han<>'' THEN han ELSE '9999' END,id DESC LIMIT ? OFFSET ?", (*a, *o[loc][1], moi, (trang - 1) * moi)))
    return {'ds': [_gan(x, i) for i in r], 'so': so, 'tong': so[loc], 'trang': trang, 'moi': moi}


def _lay(x, id_):
    r = one(x.db.execute('SELECT * FROM vl_bc WHERE id=? AND bo=0', (doc_int(id_, 'Mã bằng chứng'),)))
    if not r:
        raise Loi('Không còn bằng chứng này', 404)
    return r


def luu(x, b):
    """{id?, loai, ten, nd, ma_so, noi_cap, het_han, link, quyen, giu_id, han, updated} → mã."""
    K.can_ghi(x)
    db, uid, luc = x.db, x.user['id'], bay_gio()
    cu = _lay(x, b['id']) if b.get('id') else None
    if cu and not _sua_duoc(x, cu):
        raise Loi('Chỉ người ghi, người giữ hoặc quản lý kinh doanh sửa được', 403)
    M.khop_ban(cu, b, 'Bằng chứng này')
    lay = lambda k: b.get(k, (cu or {}).get(k))  # noqa: E731
    loai = cu['loai'] if cu else M.doc_chon(b.get('loai'), LOAI, 'Loại')
    d = dict(ten=K.doc_dong(lay('ten'), 200), nd=chuoi(lay('nd'), 2000), ma_so=K.doc_dong(lay('ma_so'), 80), noi_cap=K.doc_dong(lay('noi_cap'), 160), het_han=doc_ngay(lay('het_han'), 'Ngày hết hạn', False), link=doc_link(lay('link'), 'Link chứng từ'),
             quyen=M.doc_chon(lay('quyen') or 'chua', QUYEN, 'Quyền nêu tên') if loai == 'du_an' else '', giu_id=M.doc_nguoi(db, lay('giu_id'), 'Người giữ', (cu or {}).get('giu_id')), han=doc_ngay(lay('han'), 'Hạn chốt', False))
    if not d['ten']:
        raise Loi('Nhập tên')
    if not cu:
        i = chen(db, 'vl_bc', d | dict(loai=loai, tt=CAN, boi=uid, created=luc, updated=luc))
        K.ghi_nk(x, 'vl_bc', i, 'Thêm bằng chứng')
        nhat_ky(db, uid, 'Thêm bằng chứng', d['ten'])
        return i
    doi = {k: v for k, v in d.items() if v != cu[k]}
    if doi:
        ve = cu['tt'] != CAN and set(doi) - {'giu_id', 'han'}  # đổi người giữ, hạn thì không phải duyệt lại
        sua(db, 'vl_bc', cu['id'], doi | (dict(tt=CAN, duyet_id=None, duyet_luc='') if ve else {}) | dict(updated=luc))
        K.ghi_nk(x, 'vl_bc', cu['id'], 'Sửa, về lại Cần chốt' if ve else 'Sửa')
    return cu['id']


def dat(x, b):
    """{id, tt: 0..2, updated}: quản lý kinh doanh cho dùng nội bộ, cho công khai, hoặc thu lại."""
    if not K.la_ql(x):
        raise Loi('Chỉ quản lý kinh doanh cho dùng được', 403)
    r, tt = _lay(x, b.get('id')), doc_int(b.get('tt'), 'Tình trạng', 0, len(TT) - 1)
    M.khop_ban(r, b, 'Bằng chứng này')
    if tt == CONG_KHAI and (t := thieu(r)):
        raise Loi('Chưa công khai được. ' + '. '.join(t))
    luc = bay_gio()
    sua(x.db, 'vl_bc', r['id'], dict(tt=tt, duyet_id=x.user['id'] if tt else None, duyet_luc=luc if tt else '', updated=luc))
    K.ghi_nk(x, 'vl_bc', r['id'], 'Chuyển sang ' + TT[tt])
    nhat_ky(x.db, x.user['id'], f'Bằng chứng: {TT[tt]}', r['ten'])
    return {'tt': tt}


def bo(x, b):
    r = _lay(x, b.get('id'))
    if not (x.co('ghi') and (x.co('kd_ql') or r['boi'] == x.user['id'] and r['tt'] == CAN)):
        raise Loi('Bằng chứng đã cho dùng thì chỉ quản lý kinh doanh bỏ được', 403)
    sua(x.db, 'vl_bc', r['id'], dict(bo=1, updated=bay_gio()))
    K.ghi_nk(x, 'vl_bc', r['id'], 'Bỏ bằng chứng')


def viec(x):
    """Việc của người giữ: chốt trước hạn, gia hạn chứng chỉ. Chưa có người giữ thì nhắc quản lý kinh doanh."""
    nay, ra = hom_nay(), []
    toi = 'bo=0 AND (giu_id=? OR ? AND (giu_id IS NULL OR giu_id NOT IN(SELECT id FROM users WHERE active=1)))'
    for r in rows(x.db.execute(f"SELECT id,ten,loai,het_han,han,tt FROM vl_bc WHERE {toi} AND (het_han<>'' AND het_han<=? OR tt={CAN} AND han<>'' AND han<=?)", (x.user['id'], K.la_ql(x), cong_ngay(nay, SAP_HET), cong_ngay(nay, 7)))):
        if r['het_han'] and r['het_han'] <= cong_ngay(nay, SAP_HET):
            ra.append(dict(loai='Gia hạn chứng chỉ' if r['loai'] == 'chung_chi' else 'Bằng chứng hết hạn', m='do' if r['het_han'] < nay else 'cam', ten=r['ten'], nd='Đã hết hạn, đừng gửi khách' if r['het_han'] < nay else 'Sắp hết hạn', ngay=r['het_han'], bc=1))
        else:
            ra.append(dict(loai='Chốt bằng chứng', m='do' if r['han'] < nay else 'cam', ten=r['ten'], nd=LOAI[r['loai']], ngay=r['han'], bc=1))
    return ra
