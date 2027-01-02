"""Hồ sơ dự án Dịch vụ: gói sản phẩm dv_goi, kênh triển khai dv_kenh, điểm mù chung của hồ sơ. Mục tiêu ở dv_dich.py, Master Context ở dv_mc.py, API ở api_dv_ho_so.py.

Gói và kênh là của doanh nghiệp khách. Giá ghi ở gói là giá được phép nói ra, không phải giá vốn, giá sàn.
Tài khoản kênh phải đứng tên doanh nghiệp: hết hợp tác thì họ vẫn giữ được Page, dữ liệu, danh sách khách."""
from . import dich_vu, dv_chia_lai, dv_dich, dv_ht as ht, dv_mc, dv_mkt as M
from .core import Loi, bay_gio, bo_dau, chuoi, cong_ngay, doc_int, doc_ngay, hom_nay, nhat_ky, one, rows, sua
from .dv_hs import CHANG, MO_HINH

BAC = {'': 'Chưa xếp bậc', 'vao': 'Vào cửa', 'chinh': 'Chính', 'cao': 'Cao cấp'}
TT_GOI = ['Đang soạn', 'Đang bán', 'Ngừng bán']
CAN_GOI = [('cho_ai', 'bán cho ai'), ('van_de', 'giải quyết việc gì'), ('gom', 'gồm những gì'), ('ket_qua', 'khách nhận được gì'), ('bang_chung', 'bằng chứng')]  # thiếu một mục là chưa đủ để bán
NEN_GOI = [('khong_gom', 'không gồm gì'), ('gia', 'giá hoặc cách báo giá')]  # không bắt buộc, nhưng thiếu thì hay cãi nhau lúc giao
TT_KENH = ['Chuẩn bị', 'Đang chạy', 'Tạm dừng', 'Bỏ']
CHU_TK = {'': 'Chưa rõ', 'dn': 'Doanh nghiệp khách', 'hp': 'Bên mình', 'ag': 'Đơn vị thuê ngoài', 'cn': 'Một cá nhân', 'khong': 'Không cần tài khoản'}
TK_SAI = ('hp', 'ag', 'cn')  # đứng tên bên khác: khách mất quyền khi dừng hợp tác
DEM = 30  # số ngày nhìn lại khi đếm bài, chiến dịch của kênh
CO_BAI = ('web', 'fb', 'in', 'yt', 'tt', 'zalo', 'mail')  # kênh sống bằng bài đăng: đang chạy mà không có bài thì báo
LOAI = {'goi': 'gói', 'kenh': 'kênh', 'dich': 'mục tiêu'}


def _chu(b, *ds):
    return {k: dv_mc.doc_dai(b.get(k), ten, dai) for k, ten, dai in ds}


def _trung_ten(db, loai, ten, cu):
    if (not cu or bo_dau(ten) != bo_dau(cu['ten'])) and db.execute(f'SELECT 1 FROM {M.BANG[loai][0]} WHERE bo=0 AND bo_dau(ten)=?', (bo_dau(ten),)).fetchone():
        raise Loi(f'Đã có {LOAI[loai]} tên này')


def _ghi(x, loai, cu, d, ten_viec):
    i = M.ghi(x.db, loai, cu, dv_mc.thoi_chia(cu, d), x.user['id'])
    M.nk(x.db, loai, i, x.user['id'], ten_viec if cu else 'Thêm')
    nhat_ky(x.db, x.user['id'], f"{'Sửa' if cu else 'Thêm'} {LOAI[loai]}", d['ten'])
    return i


# ---------- Gói sản phẩm ----------
def luu_goi(x, b):
    cu = M.lay(x.db, 'goi', b['id']) if b.get('id') else None
    M.khop_ban(cu, b, 'Gói này')
    d = _chu(b, ('ten', 'Tên gói', 160), ('cho_ai', 'Bán cho ai', 500), ('van_de', 'Giải quyết việc gì', 1000), ('gom', 'Gồm những gì', 3000), ('khong_gom', 'Không gồm gì', 1000), ('ket_qua', 'Khách nhận được gì', 1000), ('bang_chung', 'Bằng chứng', 1000), ('gia', 'Giá', 200))
    d |= dict(mo_hinh=M.doc_chon(b.get('mo_hinh') or 'b2b', MO_HINH, 'Nhóm khách'), bac=M.doc_chon(b.get('bac') or '', BAC, 'Bậc'), link=dich_vu.doc_link(b.get('link')), tt=doc_int(b.get('tt'), 'Trạng thái', 0, 2))
    if not d['ten']:
        raise Loi('Nhập tên gói')
    dv_mc.cam_mat_khau(*(v for v in d.values() if isinstance(v, str)))
    _trung_ten(x.db, 'goi', d['ten'], cu)
    return _ghi(x, 'goi', cu, d, f"Sửa, {TT_GOI[d['tt']].lower()}" if cu and cu['tt'] != d['tt'] else 'Sửa')


def cham(ds):
    """Đủ để bán chưa: du/can và thiếu gì. nen: mục nên bổ sung."""
    for g in ds:
        g['thieu'] = [t for k, t in CAN_GOI if not g[k]]
        g['du'], g['can'], g['nen'] = len(CAN_GOI) - len(g['thieu']), len(CAN_GOI), [t for k, t in NEN_GOI if not g[k]]
    return ds


THIEU = '(' + ' OR '.join(f"{k}=''" for k, _ in CAN_GOI) + ')'


def ds_goi(x):
    q, dk, a = x.q, 'bo=0', []
    if t := chuoi(q.get('q'), 80):
        dk += ' AND (instr(bo_dau(ten),bo_dau(?))>0 OR instr(bo_dau(cho_ai),bo_dau(?))>0)'
        a += [t, t]
    if q.get('mo_hinh'):
        dk += " AND mo_hinh IN(?,'ca_hai')"
        a.append(M.doc_chon(q['mo_hinh'], MO_HINH, 'Nhóm khách'))
    so = one(x.db.execute(f'SELECT COUNT(*) het, COALESCE(SUM(tt=1),0) ban, COALESCE(SUM(tt=0),0) soan, COALESCE(SUM(tt=2),0) ngung, COALESCE(SUM(tt<2 AND {THIEU}),0) thieu FROM dv_goi WHERE {dk}', a))
    if (tt := q.get('tt') or '') == 'thieu':
        dk += f' AND tt<2 AND {THIEU}'
    elif tt:
        dk += ' AND tt=?'
        a.append(doc_int(tt, 'Trạng thái', 0, 2))
    moi, trang = M.trang(q)
    n = x.db.execute(f'SELECT COUNT(*) FROM dv_goi WHERE {dk}', a).fetchone()[0]
    d = rows(x.db.execute(f"SELECT id,ten,cho_ai,van_de,gom,khong_gom,ket_qua,bang_chung,gia,mo_hinh,bac,link,tt,chia,updated FROM dv_goi WHERE {dk} ORDER BY tt=2, CASE bac WHEN 'vao' THEN 0 WHEN 'chinh' THEN 1 WHEN 'cao' THEN 2 ELSE 3 END, thu_tu, id LIMIT ? OFFSET ?", (*a, moi, (trang - 1) * moi)))
    return {'ds': cham(d), 'tong': n, 'trang': trang, 'moi': moi, 'so': so}


def mot_goi(x):
    g = cham([M.lay(x.db, 'goi', x.q.get('id'))])[0]
    return {k: v for k, v in g.items() if k not in ('bo', 'mau')} | {'lich_su': M.ds_nk(x.db, 'goi', g['id'])}


# ---------- Kênh triển khai ----------
def luu_kenh(x, b):
    db, cu = x.db, M.lay(x.db, 'kenh', b['id']) if b.get('id') else None
    c = cu or dict(lam_id=None, dt_id=None, ag_id=None, danh_gia='')
    M.khop_ban(cu, b, 'Kênh này')
    d = _chu(b, ('ten', 'Tên kênh', 160), ('cho_ai', 'Tiếp cận ai', 500), ('vai_tro', 'Vai trò', 500), ('nhip', 'Nhịp', 200), ('do_bang', 'Đo bằng gì', 300), ('dung_khi', 'Dừng khi nào', 500), ('danh_gia', 'Đánh giá', 1000))
    d |= dict(kenh=M.doc_chon(b.get('kenh') or 'khac', M.KENH, 'Loại kênh'), mo_hinh=M.doc_chon(b.get('mo_hinh') or 'b2b', MO_HINH, 'Nhóm khách'), chang=M.doc_chon(b.get('chang') or 'biet', CHANG, 'Chặng'),
              ben=M.doc_chon(b.get('ben') or 'hp', ht.BEN, 'Bên giữ'), chu_tk=M.doc_chon(b.get('chu_tk') or '', CHU_TK, 'Tài khoản đứng tên'), tt=doc_int(b.get('tt'), 'Trạng thái', 0, 3), link=dich_vu.doc_link(b.get('link')),
              xet=doc_ngay(b.get('xet'), 'Ngày xét lại', False), ag_id=M.doc_gan(db, 'ag', b.get('ag_id'), c['ag_id']))
    d |= dict(lam_id=M.doc_nguoi(db, b.get('lam_id'), 'Người giữ', c['lam_id']), dt_id=None) if d['ben'] == 'hp' else dict(lam_id=None, dt_id=ht.doc_dt(db, b.get('dt_id'), 'Người giữ phía khách', c['dt_id']))
    if not x.co('xem_het'):  # đánh giá chỉ người xem cả dự án thấy, nên người khác sửa thì giữ nguyên chữ cũ
        d['danh_gia'] = c['danh_gia']
    if not d['ten']:
        raise Loi('Nhập tên kênh')
    dv_mc.cam_mat_khau(*(v for v in d.values() if isinstance(v, str)))
    _trung_ten(db, 'kenh', d['ten'], cu)
    return _ghi(x, 'kenh', cu, d, f"Chuyển sang {TT_KENH[d['tt']].lower()}" if cu and cu['tt'] != d['tt'] else 'Sửa')


# người, đơn vị đã bỏ thì coi như không ai giữ, kể cả kênh bỏ sót từ trước
GIU = '(k.lam_id IS NULL AND (k.dt_id IS NULL OR k.dt_id NOT IN(SELECT id FROM dv_dt WHERE bo=0)) AND (k.ag_id IS NULL OR k.ag_id NOT IN(SELECT id FROM dv_ag WHERE bo=0)))'
COT_KENH = 'k.id,k.ten,k.kenh,k.mo_hinh,k.chang,k.cho_ai,k.vai_tro,k.nhip,k.do_bang,k.ben,k.lam_id,d.id dt_id,d.ten dt,g.id ag_id,g.ten ag,k.chu_tk,k.link,k.tt,k.xet,k.dung_khi,k.danh_gia,k.chia,k.updated'
TU_KENH = 'FROM dv_kenh k LEFT JOIN dv_dt d ON d.id=k.dt_id AND d.bo=0 LEFT JOIN dv_ag g ON g.id=k.ag_id AND g.bo=0'


def _tk_sai():
    return f"k.chu_tk IN({','.join(repr(t) for t in TK_SAI)})"


def dem_kenh(db):
    """{mã loại kênh: [số bài đã đăng, số chiến dịch chạy]} trong DEM ngày qua. Đếm theo loại kênh: hai Page Facebook chung một số."""
    nay = hom_nay()
    tu, ra = cong_ngay(nay, 1 - DEM), {}
    for k, n in db.execute('SELECT kenh,COUNT(*) FROM dv_bai WHERE bo=0 AND tt=5 AND dang_ngay BETWEEN ? AND ? GROUP BY kenh', (tu, nay)):
        ra.setdefault(k, [0, 0])[0] = n
    for (ds,) in db.execute("SELECT kenh FROM dv_cd WHERE bo=0 AND tt>0 AND (tu='' OR tu<=?) AND (den='' OR den>=?) LIMIT 500", (nay, tu)):
        for k in set(filter(None, ds.split(','))):
            ra.setdefault(k, [0, 0])[1] += 1
    return ra


def them_kenh(x, ds):
    """Thêm cờ và số đếm. Số bài, chiến dịch cả dự án và lời đánh giá chỉ trả cho người xem cả dự án."""
    het, nay = x.co('xem_het'), hom_nay()
    so = dem_kenh(x.db) if het else {}
    for k in ds:
        n = so.get(k['kenh'], [0, 0])
        k['tk_sai'], k['qua_xet'] = k['chu_tk'] in TK_SAI, k['tt'] == 1 and bool(k['xet']) and k['xet'] < nay
        k['bai'], k['cd'] = (n[0] if k['kenh'] in CO_BAI else None, n[1]) if het and k['kenh'] != 'khac' else (None, None)
        if not het:
            k.pop('danh_gia')
    return ds


def ds_kenh(x):
    q, dk, a = x.q, 'k.bo=0', []
    if t := chuoi(q.get('q'), 80):
        dk += ' AND (instr(bo_dau(k.ten),bo_dau(?))>0 OR instr(bo_dau(k.cho_ai),bo_dau(?))>0)'
        a += [t, t]
    # lưới phễu luôn đủ mọi nhóm, mọi chặng; ô đếm theo đúng bộ lọc đang chọn
    luoi = rows(x.db.execute(f'SELECT k.id,k.ten,k.mo_hinh,k.chang,k.tt FROM dv_kenh k WHERE {dk} AND k.tt<2 ORDER BY k.tt DESC,k.id LIMIT 200', a))
    for cot, bang in (('mo_hinh', MO_HINH), ('chang', CHANG)):
        if q.get(cot):
            dk += f' AND k.{cot}=?' if cot == 'chang' else " AND k.mo_hinh IN(?,'ca_hai')"
            a.append(M.doc_chon(q[cot], bang, 'Bộ lọc'))
    so = one(x.db.execute(f'SELECT COUNT(*) het, COALESCE(SUM(k.tt=1),0) chay, COALESCE(SUM(k.tt=0),0) cb, COALESCE(SUM(k.tt<3 AND {_tk_sai()}),0) tk, COALESCE(SUM(k.tt<2 AND {GIU}),0) giu FROM dv_kenh k WHERE {dk}', a))
    tt = q.get('tt') or ''
    if tt in ('tk', 'giu'):
        dk += f' AND k.tt<3 AND {_tk_sai()}' if tt == 'tk' else f' AND k.tt<2 AND {GIU}'
    elif tt:
        dk += ' AND k.tt=?'
        a.append(doc_int(tt, 'Trạng thái', 0, 3))
    moi, trang = M.trang(q)
    n = x.db.execute(f'SELECT COUNT(*) FROM dv_kenh k WHERE {dk}', a).fetchone()[0]
    d = rows(x.db.execute(f"SELECT {COT_KENH} {TU_KENH} WHERE {dk} ORDER BY CASE k.tt WHEN 1 THEN 0 WHEN 0 THEN 1 ELSE k.tt END,k.id LIMIT ? OFFSET ?", (*a, moi, (trang - 1) * moi)))
    return {'ds': them_kenh(x, d), 'tong': n, 'trang': trang, 'moi': moi, 'so': so, 'luoi': luoi}


def mot_kenh(x):
    k = one(x.db.execute(f'SELECT {COT_KENH} {TU_KENH} WHERE k.id=? AND k.bo=0', (doc_int(x.q.get('id'), 'Mã'),)))
    if not k:
        raise Loi('Không có kênh này', 404)
    return them_kenh(x, [k])[0] | {'lich_su': M.ds_nk(x.db, 'kenh', k['id'])}


def ds_ag(db):
    return rows(db.execute('SELECT id,ten FROM dv_ag WHERE bo=0 ORDER BY ten,id LIMIT 200'))


# ---------- Chung ----------
def chia(x, b):
    """{loai, id, chia, pb}: bật, tắt cho khách thấy. Chỉ gọi từ đường có quyền dt_moi. Cổng đối tác chỉ hiện phần hồ sơ (dv_cong.ho_so), nên loại khác chỉ tắt được. Bật thì phải kèm pb, số bản đang mở."""
    loai, bat = b.get('loai'), int(b.get('chia') in (1, True))
    if loai == 'mc':
        k = dv_mc.doc_phan(b.get('id'))
        r = one(x.db.execute('SELECT id,nd,tt,chia,pb FROM dv_mc WHERE phan=?', (k,)))
        if not r or not r['nd']:
            raise Loi('Phần này còn trống, chưa có gì để chia')
        if bat:
            dv_chia_lai.khop(b.get('pb'), r['pb'])
        ten = dv_mc.KHOA[k][1]
    else:
        r = M.lay(x.db, M.doc_chon(loai, LOAI, 'Loại'), b.get('id'))
        ten = r['ten']
        if bat:
            raise Loi('Cổng đối tác mới hiện phần hồ sơ đã chốt. Gói, kênh, mục tiêu chưa có chỗ hiện nên chưa chia cho khách được')
    if r['chia'] != bat:
        sua(x.db, 'dv_mc' if loai == 'mc' else M.BANG[loai][0], r['id'], dict(chia=bat, updated=bay_gio()))
        M.nk(x.db, loai, r['id'], x.user['id'], 'Cho khách thấy' if bat else 'Thôi cho khách thấy')
        nhat_ky(x.db, x.user['id'], 'Chia hồ sơ cho khách' if bat else 'Thôi chia hồ sơ', ten)


def tab(db):
    """Số trên các tab."""
    return one(db.execute('SELECT (SELECT COUNT(*) FROM dv_mc WHERE tt=2) mc,(SELECT COUNT(*) FROM dv_goi WHERE bo=0) goi,(SELECT COUNT(*) FROM dv_kenh WHERE bo=0) kenh,(SELECT COUNT(*) FROM dv_dich WHERE bo=0) dich,(SELECT COUNT(*) FROM dv_tep WHERE loai=\'hs\' AND bo=0) tep')) | {'phan': len(dv_mc.PHAN)}


def mu_goi(db):
    ra = [dict(muc='do', chu=f"Gói \"{g['ten']}\" đang bán mà chưa có {', '.join(g['thieu'])}", duong=f"#ho-so-da?tab=goi&mo={g['id']}")
          for g in cham(rows(db.execute(f"SELECT id,ten,cho_ai,van_de,gom,khong_gom,ket_qua,bang_chung,gia FROM dv_goi WHERE bo=0 AND tt=1 AND {THIEU} ORDER BY id LIMIT 5")))]
    co = {r[0] for r in db.execute('SELECT DISTINCT mo_hinh FROM dv_goi WHERE bo=0 AND tt=1')}
    kenh = {r[0] for r in db.execute('SELECT DISTINCT mo_hinh FROM dv_kenh WHERE bo=0 AND tt=1')}
    if not co:
        ra.append(dict(muc='cam', chu='Chưa có gói nào đang bán, đội nội dung không biết mời khách mua gì', duong='#ho-so-da?tab=goi'))
    for m in ('b2b', 'b2c'):
        if m in co and not kenh & {m, 'ca_hai'}:
            ra.append(dict(muc='cam', chu=f'Có gói cho {MO_HINH[m]} mà chưa kênh nào đang chạy cho nhóm này', duong='#ho-so-da?tab=kenh'))
    return ra


def mu_kenh(db):
    ds, ra, nay, so = rows(db.execute('SELECT k.id,k.ten,k.kenh,k.mo_hinh,k.chang,k.chu_tk,k.tt,k.do_bang,k.xet,k.lam_id,d.id dt_id,g.id ag_id FROM dv_kenh k LEFT JOIN dv_dt d ON d.id=k.dt_id AND d.bo=0 LEFT JOIN dv_ag g ON g.id=k.ag_id AND g.bo=0 WHERE k.bo=0 AND k.tt<3 ORDER BY k.id LIMIT 200')), [], hom_nay(), dem_kenh(db)
    chay = [k for k in ds if k['tt'] == 1]
    for muc, co, cau, loc in (
            ('do', [k for k in ds if k['chu_tk'] in TK_SAI], 'có tài khoản không đứng tên doanh nghiệp', 'tk'),
            ('cam', [k for k in chay if not k['chu_tk']], 'đang chạy mà chưa rõ tài khoản đứng tên ai', '1'),
            ('cam', [k for k in chay if not (k['lam_id'] or k['dt_id'] or k['ag_id'])], 'đang chạy mà không ai giữ', 'giu'),
            ('cam', [k for k in chay if not k['do_bang']], 'đang chạy mà chưa có cách đo', '1'),
            ('cam', [k for k in chay if not k['xet']], 'đang chạy mà chưa hẹn ngày xét giữ hay dừng', '1'),
            ('cam', [k for k in chay if k['xet'] and k['xet'] < nay], 'đã quá ngày xét giữ hay dừng', '1'),
            ('cam', [k for k in chay if k['kenh'] in CO_BAI and not so.get(k['kenh'], [0])[0]], f'đang chạy mà {DEM} ngày qua không đăng bài nào', '1')):
        if co:
            ra.append(dict(muc=muc, chu=f"{len(co)} kênh {cau}: {', '.join(k['ten'] for k in co[:3])}" + (f' và {len(co) - 3} kênh khác' if len(co) > 3 else ''), duong='#ho-so-da?tab=kenh&' + (f"mo={co[0]['id']}" if len(co) == 1 else f'tt={loc}')))
    for m in ('b2b', 'b2c'):  # chỉ nhắc nhóm khách mà doanh nghiệp đang làm
        co = {k['chang'] for k in chay if k['mo_hinh'] in (m, 'ca_hai')}
        if co and (hut := [t for c, t in CHANG.items() if c not in co]):
            ra.append(dict(muc='cam', chu=f"{MO_HINH[m]}: chưa kênh nào lo chặng {', '.join(hut)}", duong='#ho-so-da?tab=kenh'))
    return ra


def diem_mu(db):
    """[{muc: do|cam, chu, duong}] của cả hồ sơ, việc đỏ lên trước."""
    return sorted(dv_mc.diem_mu(db) + mu_goi(db) + mu_kenh(db) + dv_dich.diem_mu(db), key=lambda m: m['muc'] != 'do')
