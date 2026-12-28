"""Hồ sơ của một chỉ số trong dự án Dịch vụ: loại, công thức, nguồn số, bên giữ, điều khoản hợp đồng, có chia cho khách không, mục tiêu quý và năm. Tính theo kỳ ở dv_ky.py, API ở api_dv_ky.py.

Hồ sơ (dv_cs) khớp với chỉ số từng tháng (dv_kpi) bằng TÊN bỏ dấu, viết thường. Vì vậy đổi tên phải đổi ở mọi tháng cùng lúc, xem doi_ten.
Ba loại không trộn điểm với nhau: cam_ket là điều đã ký, muc_tieu là đích tự đặt, theo_doi chỉ để xem nên không chấm."""
from . import dv_ht, dv_mkt as M, dv_rr
from .core import Loi, bay_gio, bo_dau, chuoi, nhat_ky, one, rows

LOAI = {'cam_ket': 'Cam kết hợp đồng', 'muc_tieu': 'Mục tiêu tăng trưởng', 'theo_doi': 'Chỉ theo dõi'}
NHOM_DK = ('kpi', 'pham_vi', 'nghiem_thu')  # nhóm điều khoản gắn chỉ số vào được
NOI, SIET = 'Nới mục tiêu', 'Siết mục tiêu'
DAU_VD = 'Chỉ số chậm: '  # tên vấn đề mở từ một chỉ số, để lần sau biết là đã ghi rồi
HL = "k.bo=0 AND h.bo=0 AND h.tt=1 AND k.id NOT IN(SELECT thay_id FROM dv_dk WHERE bo=0 AND thay_id IS NOT NULL)"  # điều khoản còn hiệu lực


def ho_so(db):
    """{tên bỏ dấu: hồ sơ}. dk: tên điều khoản đang gắn; dk_con: điều khoản đó còn hiệu lực không."""
    ds = rows(db.execute(f"""SELECT c.id,c.ten,c.loai,c.cong_thuc,c.nguon,c.ben,c.dk_id,c.chia,c.updated,TRIM(COALESCE(k.so,'')||' '||COALESCE(k.ten,'')) dk,COALESCE({HL},0) dk_con
        FROM dv_cs c LEFT JOIN dv_dk k ON k.id=c.dk_id LEFT JOIN dv_hd h ON h.id=k.hd_id WHERE c.bo=0 ORDER BY c.id LIMIT 500"""))
    return {bo_dau(r['ten']): r for r in reversed(ds)}


def chi_theo_doi(db):
    return {bo_dau(r[0]) for r in db.execute("SELECT ten FROM dv_cs WHERE bo=0 AND loai='theo_doi'")}


def muc_ky(db, dau, cuoi):
    """{(mã hồ sơ, kỳ): mục tiêu} của các quý, năm có đầu mã nằm giữa hai năm."""
    return {(i, ky): m for i, ky, m in db.execute('SELECT m.cs_id,m.ky,m.muc FROM dv_cs_muc m JOIN dv_cs c ON c.id=m.cs_id AND c.bo=0 WHERE m.ky>=? AND m.ky<=?', (dau, cuoi + '-Q9'))}


def chon_dk(db):
    """Điều khoản đang hiệu lực gắn chỉ số vào được."""
    return rows(db.execute(f"SELECT k.id,TRIM(k.so||' '||k.ten) ten,h.ten hd FROM dv_dk k JOIN dv_hd h ON h.id=k.hd_id WHERE {HL} AND k.nhom IN({','.join('?' * len(NHOM_DK))}) ORDER BY k.nhom<>'kpi',h.id,k.thu_tu,k.id LIMIT 200", NHOM_DK))


def _tim(db, ten):
    return one(db.execute('SELECT * FROM dv_cs WHERE bo=0 AND bo_dau(ten)=? ORDER BY id LIMIT 1', (bo_dau(ten),)))


def _ten_that(db, ten):
    """Tên đang dùng ở tháng gần nhất. Chỉ số chưa có ở tháng nào thì chưa lập hồ sơ được."""
    r = db.execute('SELECT ten FROM dv_kpi WHERE bo=0 AND bo_dau(ten)=? ORDER BY thang DESC LIMIT 1', (bo_dau(chuoi(ten, 80)),)).fetchone()
    if not r:
        raise Loi('Không có chỉ số này, tải lại để xem bản mới', 404)
    return r[0]


# ---------- Ghi hồ sơ ----------
def luu(x, b):
    """{ten, loai, cong_thuc, nguon, ben, dk_id, chia, updated}. updated là bản đang xem, chuỗi trống là lúc mở chưa có hồ sơ."""
    db, ten = x.db, _ten_that(x.db, b.get('ten'))
    cu = _tim(db, ten)
    if cu and 'updated' in b and (b['updated'] or '') != cu['updated']:
        raise Loi('Hồ sơ chỉ số vừa được người khác sửa. Mở lại để xem bản mới', 409)
    giu = cu or {'dk_id': None, 'chia': 0}
    d = dict(ten=ten, loai=M.doc_chon(b.get('loai') or 'muc_tieu', LOAI, 'Loại chỉ số'), cong_thuc=chuoi(b.get('cong_thuc'), 500), nguon=chuoi(b.get('nguon'), 300), ben=M.doc_chon(b.get('ben') or 'hp', dv_ht.BEN, 'Bên giữ số'),
             dk_id=M.doc_gan(db, 'dk', b['dk_id'], giu['dk_id']) if 'dk_id' in b else giu['dk_id'], chia=int(b['chia'] in (1, True)) if 'chia' in b else giu['chia'])
    if d['loai'] != 'cam_ket':
        d['dk_id'] = None
    elif d['dk_id'] != giu['dk_id'] and not x.co('hop-dong'):
        raise Loi('Gắn điều khoản cần quyền xem Hợp đồng', 403)
    if d['chia'] != giu['chia'] and not x.co('dt_moi'):
        raise Loi('Chia cho khách cần quyền Quản lý người phía khách', 403)
    i = M.ghi(db, 'cs', cu, d, x.user['id'])
    if d['chia'] != giu['chia']:
        viec = 'Chia chỉ số cho khách xem' if d['chia'] else 'Thôi chia chỉ số cho khách'
        M.nk(db, 'cs', i, x.user['id'], viec)
        nhat_ky(db, x.user['id'], viec, ten)
    if not cu or any(d[k] != cu[k] for k in ('loai', 'cong_thuc', 'nguon', 'ben', 'dk_id')):
        M.nk(db, 'cs', i, x.user['id'], 'Sửa hồ sơ chỉ số' if cu else 'Lập hồ sơ chỉ số')
    return i


def so_viet(n):
    return 'trống' if n is None else f'{n:,.2f}'.rstrip('0').rstrip('.').replace(',', ' ').replace('.', ',').replace(' ', '.')


def ghi_doi_muc(db, loai, id_, uid, cu, moi, nguoc, dau=''):
    """Đổi mục tiêu thì để lại dấu: từ bao nhiêu thành bao nhiêu, dễ hơn hay khó hơn. Đặt lần đầu thì không tính là đổi."""
    if cu is None or cu == moi:
        return
    M.nk(db, loai, id_, uid, NOI if moi is None or (moi > cu) == bool(nguoc) else SIET, f'{dau}{so_viet(cu)} thành {so_viet(moi)}')


def dat_muc(x, b):
    """{ten, ky: quý hoặc năm, muc: số, trống là bỏ, cu: số đang thấy}: đặt mục tiêu quý, năm. Có cu mà khác số đang lưu thì báo đã có người đổi."""
    db, ten, ky = x.db, _ten_that(x.db, b.get('ten')), chuoi(b.get('ky'), 10)
    dv_ht.khoang(ky)
    if not ('-Q' in ky or len(ky) == 4):
        raise Loi('Mục tiêu tháng đặt ở kỳ Tháng. Ở đây chỉ đặt mục tiêu quý và năm')
    moi = M.so_thuc(b.get('muc'), 'Mục tiêu')
    if moi == 0:
        raise Loi('Mục tiêu phải lớn hơn 0. Chưa chốt thì để trống')
    cs = _tim(db, ten)
    r = cs and db.execute('SELECT muc FROM dv_cs_muc WHERE cs_id=? AND ky=?', (cs['id'], ky)).fetchone()
    cu = r[0] if r else None
    if 'cu' in b and M.so_thuc(b['cu'], 'Mục tiêu cũ') != cu and moi != cu:
        raise Loi('Mục tiêu vừa được người khác đổi. Mở lại để xem số mới', 409)
    if moi == cu:
        return
    i = cs['id'] if cs else M.ghi(db, 'cs', None, dict(ten=ten), x.user['id'])
    if moi is None:
        db.execute('DELETE FROM dv_cs_muc WHERE cs_id=? AND ky=?', (i, ky))
    else:
        db.execute('INSERT INTO dv_cs_muc(cs_id,ky,muc,boi,luc) VALUES(?,?,?,?,?) ON CONFLICT(cs_id,ky) DO UPDATE SET muc=excluded.muc,boi=excluded.boi,luc=excluded.luc', (i, ky, moi, x.user['id'], bay_gio()))
    nguoc = db.execute('SELECT nguoc FROM dv_kpi WHERE bo=0 AND bo_dau(ten)=? ORDER BY thang DESC LIMIT 1', (bo_dau(ten),)).fetchone()[0]
    ghi_doi_muc(db, 'cs', i, x.user['id'], cu, moi, nguoc, dv_ht.ten_ky(ky) + ': ')
    nhat_ky(db, x.user['id'], 'Đặt mục tiêu chỉ số', f'{ten}, {dv_ht.ten_ky(ky).lower()}: {so_viet(moi)}')


# ---------- Đổi tên ----------
def xem_ten(db, ten, moi):
    """Xem trước khi đổi tên: {thang: số tháng đang mang tên cũ, trung: [tháng có sẵn cả hai tên], gop: [tháng đang dùng tên mới], khac: hai bên khác cách tính hoặc đơn vị}."""
    a, b = bo_dau(ten), bo_dau(moi)
    co = {a: {}, b: {}}
    for t, th, cach, dv in db.execute('SELECT bo_dau(ten),thang,cach,don_vi FROM dv_kpi WHERE bo=0 AND bo_dau(ten) IN(?,?) ORDER BY thang', (a, b)):
        co[t][th] = (cach, bo_dau(dv))
    if a == b:
        return {'thang': len(co[a]), 'trung': [], 'gop': [], 'khac': False}
    return {'thang': len(co[a]), 'trung': sorted(set(co[a]) & set(co[b])), 'gop': sorted(co[b]), 'khac': bool(co[a] and co[b]) and len({*co[a].values(), *co[b].values()}) > 1}


def doi_ten(db, user, ten, moi, gop=False):
    """Đổi tên ở mọi tháng cùng lúc. Tên mới đang là một chỉ số khác thì chỉ gộp khi người dùng đã đồng ý (gop), và không tháng nào có cả hai."""
    ten, moi = chuoi(ten, 80), chuoi(moi, 80)
    if not moi:
        raise Loi('Nhập tên mới')
    s = xem_ten(db, ten, moi)
    if not s['thang']:
        raise Loi('Không có chỉ số này, tải lại để xem bản mới', 404)
    if s['trung']:
        raise Loi(f"{dv_ht.ten_ky(s['trung'][-1])} đã có sẵn chỉ số \"{moi}\". Chọn tên khác, hoặc bỏ bớt một chỉ số ở tháng đó")
    if s['gop'] and s['khac']:
        raise Loi(f'"{moi}" đang dùng cách tính hoặc đơn vị khác, gộp vào sẽ sai số. Chọn tên khác')
    if s['gop'] and not gop:
        raise Loi(f'"{moi}" đang là một chỉ số khác ở {len(s["gop"])} tháng. Gộp hai chỉ số làm một thì phải xác nhận', 409)
    a, b, luc = _tim(db, ten), _tim(db, moi) if bo_dau(ten) != bo_dau(moi) else None, bay_gio()
    db.execute('UPDATE dv_kpi SET ten=?,updated=? WHERE bo=0 AND bo_dau(ten)=?', (moi, luc, bo_dau(ten)))
    db.execute("UPDATE dv_rr SET ten=? WHERE bo=0 AND loai='vd' AND tt<2 AND ten=?", (DAU_VD + moi, DAU_VD + ten))
    if a and b:  # gộp hồ sơ: giữ hồ sơ của tên mới. Một bên chưa chia cho khách thì cả hai thôi chia, để không lộ số cũ
        db.execute('INSERT OR IGNORE INTO dv_cs_muc(cs_id,ky,muc,boi,luc) SELECT ?,ky,muc,boi,luc FROM dv_cs_muc WHERE cs_id=?', (b['id'], a['id']))
        db.execute('DELETE FROM dv_cs_muc WHERE cs_id=?', (a['id'],))
        db.execute('UPDATE dv_dich SET cs_id=? WHERE cs_id=?', (b['id'], a['id']))
        db.execute('UPDATE dv_cs SET bo=1,updated=? WHERE id=?', (luc, a['id']))
    giu = b or a
    if giu:
        db.execute('UPDATE dv_cs SET ten=?,chia=?,updated=? WHERE id=?', (moi, int(giu['chia'] and (not s['gop'] or bool(a and b and a['chia'] and b['chia']))), luc, giu['id']))
        M.nk(db, 'cs', giu['id'], user['id'], 'Gộp chỉ số' if s['gop'] else 'Đổi tên chỉ số', f'{ten} thành {moi}')
    nhat_ky(db, user['id'], 'Gộp chỉ số' if s['gop'] else 'Đổi tên chỉ số', f"{ten} thành {moi}, {s['thang']} tháng")
    return s['thang']


# ---------- Đọc kèm ----------
def doi_muc(db, loai, ids):
    """{mã: lần đổi mục tiêu gần nhất {viec, nd, luc, lan: đã đổi mấy lần}}"""
    kq = {}
    for r in rows(db.execute(f"SELECT doi_id,viec,nd,luc FROM dv_nk WHERE loai=? AND viec IN(?,?) AND doi_id IN({','.join('?' * len(ids))}) ORDER BY id DESC LIMIT 500", (loai, NOI, SIET, *ids))):
        i = r.pop('doi_id')
        if i in kq:
            kq[i]['lan'] += 1
        else:
            kq[i] = r | {'lan': 1}
    return kq


def van_de(x):
    """{tên chỉ số bỏ dấu: mã vấn đề đang mở}, chỉ gồm vấn đề người này được xem."""
    if not x.co('rui-ro'):
        return {}
    dk, a = dv_rr.pham_vi(x)
    return {bo_dau(t[len(DAU_VD):]): i for i, t in x.db.execute(f"SELECT r.id,r.ten FROM dv_rr r WHERE {dk} AND r.loai='vd' AND r.tt<2 AND substr(r.ten,1,?)=? ORDER BY r.id LIMIT 200", (*a, len(DAU_VD), DAU_VD))}


def kem(x, ds, loai='kpi'):
    """Thêm vào từng chỉ số phần hồ sơ mà người gọi được xem: ho_so, vd (mã vấn đề đang mở), doi_muc. ds phải có ten; loai 'kpi' thì theo mã chỉ số tháng, 'cs' thì theo mã hồ sơ.
    Không xem cả dự án thì không thấy điều khoản, việc chia cho khách và lần đổi mục tiêu."""
    hs, vd, het = ho_so(x.db), van_de(x), x.co('xem_het')
    ma = lambda k: k['id'] if loai == 'kpi' else (hs.get(bo_dau(k['ten'])) or {}).get('id', 0)  # noqa: E731
    doi = doi_muc(x.db, loai, [ma(k) for k in ds]) if het and ds else {}
    for k in ds:
        h = hs.get(bo_dau(k['ten']))
        k['vd'], k['doi_muc'] = vd.get(bo_dau(k['ten'])), doi.get(ma(k))
        k['ho_so'] = h and {c: h[c] for c in ('id', 'loai', 'cong_thuc', 'nguon', 'ben', 'updated', *(('chia',) if het else ()), *(('dk_id', 'dk', 'dk_con') if het and x.co('hop-dong') else ()))}
        k['loai'] = h['loai'] if h else 'muc_tieu'
    return ds
