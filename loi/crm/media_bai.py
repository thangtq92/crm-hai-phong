"""Phòng Media, đề bài: mỗi video một đề bài, đi qua các bước ở media.BUOC. Bảng Sản xuất, chi tiết một video, gợi ý cách làm, ngữ cảnh."""
import json

from . import du_an, media_ke, media_mau, media_nghe
from . import media as M
from .core import Loi, bay_gio, bo_dau, chen, chuoi, dk_tim, doc_int, doc_ngay, hom_nay, one, rows, sua

SO_THE = 20  # thẻ mỗi cột lần đầu mở
CHU = {'san_pham': ('Sản phẩm hoặc gói', 200), 'khach': ('Khách là ai', 500), 'noi_dau': ('Nỗi đau', 500), 'thong_diep': ('Thông điệp', 500), 'bang_chung': ('Bằng chứng', 1000)}
CAN_CO = ('san_pham', 'muc_tieu', 'khach', 'noi_dau', 'thong_diep', 'kenh')  # đủ các mục này thì mới viết kịch bản
KHOA = ('kenh', 'kho', 'giay', 'noi_dau', 'thong_diep')  # khóa lại khi kịch bản đã duyệt
TEN = {'san_pham': 'sản phẩm', 'muc_tieu': 'mục tiêu', 'khach': 'khách là ai', 'noi_dau': 'nỗi đau', 'thong_diep': 'thông điệp', 'kenh': 'kênh'}


# ---------- Ghi đề bài ----------
def doc(db, b, cu=None):
    """Đọc và kiểm đề bài. Ô không gửi thì giữ nguyên, để bỏ dở giữa chừng vẫn lưu được nháp."""
    g, rieng = cu or {}, M.rieng()
    d = {k: chuoi(b[k], dai) for k, (_, dai) in CHU.items() if k in b}
    if 'ten' in b:
        d['ten'] = chuoi(b['ten'], 200)
    for k, ds, ten in (('muc_tieu', media_nghe.MUC_TIEU, 'Mục tiêu'), ('kenh', media_nghe.KENH, 'Kênh'), ('nganh', media_nghe.NGANH, 'Ngành'),
                       ('dang', {**media_nghe.DANG, **(rieng.get('dang') or {})}, 'Dạng video'), ('skill', {**media_nghe.SKILL, **(rieng.get('skill') or {})}, 'Cách làm')):
        if k in b:
            d[k] = M.khoa_trong(b[k], ds, ten)
    if 'kho' in b:
        d['kho'] = M.khoa_trong(b['kho'], {'9:16': 1, '4:5': 1, '1:1': 1, '16:9': 1}, 'Khổ video')
    if 'giay' in b:
        d['giay'] = doc_int(b['giay'], 'Thời lượng (giây)', 0, 3600)
    if 'so_ban' in b:
        d['so_ban'] = doc_int(b['so_ban'] or 1, 'Số bản mở đầu', 1, 5)
    if 'han' in b:
        d['han'] = doc_ngay(b['han'], 'Hạn đăng', False)
        if d['han'] and d['han'] < hom_nay() and d['han'] != g.get('han'):
            raise Loi('Hạn đăng đã qua. Chọn ngày từ hôm nay trở đi')
    if 'tran_chi' in b:
        d['tran_chi'] = M.so_dem(b['tran_chi'], 'Trần chi phí', 10**9)
    if 'nguyen_lieu' in b:
        co, ds = dict(media_nghe.NGUYEN_LIEU), b['nguyen_lieu'] if isinstance(b['nguyen_lieu'], list) else []
        d['nguyen_lieu'] = json.dumps([k for k in co if k in ds])
    if 'giu_id' in b:
        d['giu_id'] = M.nguoi(db, b['giu_id'], g.get('giu_id'))
    kenh, kho = d.get('kenh', g.get('kenh', '')), d.get('kho', g.get('kho', ''))
    if kenh and not kho:
        d['kho'] = media_nghe.KENH[kenh]['kho'][0]
    return d


def luu(x, b):
    """{id? v? các ô đề bài, mau:[mã mẫu], tiep: sang bước Kịch bản}. Trả mã video."""
    db, uid, cu = x.db, x.user['id'], M.lay_sua(x, b['id']) if b.get('id') else None
    if cu:
        M.khop_ban(cu, b)
    d = doc(db, b, cu)
    if cu and cu['buoc'] >= M.LAM and any(d.get(k, cu[k]) != cu[k] for k in KHOA):
        raise Loi('Kịch bản đã duyệt theo đề bài này nên không đổi kênh, khổ, thời lượng, nỗi đau, thông điệp. Mở lại kịch bản trước, hoặc Nhân bản thành video mới', 409)
    if not d.get('ten', (cu or {}).get('ten')):
        d['ten'] = chuoi(d.get('thong_diep') or d.get('san_pham') or 'Video chưa đặt tên', 120)
    if cu:
        b2 = M.dat(db, cu, d, uid, 'Sửa đề bài')
    else:
        luc = bay_gio()
        i = chen(db, 'md_bai', dict(boi=uid, created=luc, updated=luc, buoc_luc=luc, giu_id=d.pop('giu_id', None) or uid, **d))
        b2 = one(db.execute('SELECT * FROM md_bai WHERE id=?', (i,)))
        M.nk(db, i, uid, 'Tạo video')
    if 'mau' in b:
        gan_mau(db, b2['id'], b['mau'])
    if b2['han'] and (not cu or b2['han'] != cu['han'] or b2['dang'] != cu['dang']):
        media_ke.lap(db, b2)
    if b.get('tiep'):
        sang_kich_ban(db, b2, uid)
    return b2['id']


def thieu(b):
    return [TEN[k] for k in CAN_CO if not b[k]] + ([] if b['giay'] else ['thời lượng'])


def sang_kich_ban(db, b, uid):
    if b['buoc'] != M.DE:
        return b
    co = thieu(b)
    if co:
        raise Loi(f"Đề bài còn thiếu {', '.join(co)}")
    if not b['dang']:
        raise Loi('Chọn dạng video trước khi viết kịch bản')
    return M.dat(db, b, dict(buoc=M.KB), uid, 'Xong đề bài, viết kịch bản')


def gan_mau(db, bai_id, ds):
    ids = sorted({doc_int(i, 'Mã mẫu') for i in ds}) if isinstance(ds, list) else []
    if len(ids) > 5:
        raise Loi('Mỗi video tham chiếu tối đa 5 mẫu')
    co = rows(db.execute(f"SELECT id,bia FROM md_mau WHERE bo=0 AND id IN({','.join('?' * len(ids))})", ids)) if ids else []
    if len(co) != len(ids):
        raise Loi('Có mẫu không còn trong kho. Tải lại trang rồi chọn lại')
    db.execute('DELETE FROM md_bai_mau WHERE bai_id=?', (bai_id,))
    db.executemany('INSERT INTO md_bai_mau(bai_id,mau_id) VALUES(?,?)', [(bai_id, i) for i in ids])


def giao(x, b):
    """{id, giu_id}: đổi người đang giữ video."""
    cu = M.lay_sua(x, b.get('id'))
    n = M.nguoi(x.db, b.get('giu_id'), cu['giu_id'])
    ten = x.db.execute('SELECT name FROM users WHERE id=?', (n,)).fetchone() if n else None
    M.dat(x.db, cu, dict(giu_id=n), x.user['id'], 'Giao người giữ', ten[0] if ten else 'Chưa giao')


def bo(x, id_):
    """Bỏ video khỏi bảng. Lệnh đang chờ thì hủy theo, trạm không lấy nữa."""
    b = M.lay_sua(x, id_)
    if not x.co(M.DUYET) and b['boi'] != x.user['id']:
        raise Loi('Chỉ người tạo hoặc người duyệt bỏ được video này', 403)
    x.db.execute(f"UPDATE md_lenh SET tt='huy',updated=? WHERE bai_id=? AND tt IN({','.join('?' * len(M.DANG_CHAY))})", (bay_gio(), b['id'], *M.DANG_CHAY))
    M.dat(x.db, b, dict(bo=1), x.user['id'], 'Bỏ video')
    return b


# ---------- Bảng Sản xuất ----------
_THE = """SELECT b.id,b.ten,b.kenh,b.kho,b.giay,b.han,b.buoc,b.buoc_luc,b.giu_id,b.boi,b.dang,b.tra,b.loat_id,b.loat_so,b.mau,b.v,
  COALESCE(NULLIF(b.bia,''),(SELECT m.bia FROM md_bai_mau t JOIN md_mau m ON m.id=t.mau_id AND m.bo=0 AND m.bia<>'' WHERE t.bai_id=b.id LIMIT 1),'') bia,
  (SELECT l.tt||'|'||l.phan_tram||'|'||l.viec FROM md_lenh l WHERE l.bai_id=b.id ORDER BY l.id DESC LIMIT 1) lenh,
  (SELECT COUNT(*) FROM md_kq k WHERE k.bai_id=b.id) phien,(SELECT k.lich_id IS NOT NULL FROM md_kq k WHERE k.bai_id=b.id ORDER BY k.phien DESC LIMIT 1) lich,
  (SELECT MIN(u.den) FROM md_buoc u WHERE u.bai_id=b.id AND u.xong='') den FROM md_bai b"""


def loc(x):
    dk, a = M.pham_vi(x)
    dk = [dk]
    if x.q.get('q'):
        s, t = dk_tim(x.q['q'], ['b.ten', 'b.san_pham'], [])
        if any(c.isdigit() for c in x.q['q']):  # dk_tim coi chữ toàn số là số điện thoại; ở đây chỉ tìm theo chữ
            s, t = '(instr(bo_dau(b.ten),?)>0 OR instr(bo_dau(b.san_pham),?)>0)', [bo_dau(chuoi(x.q['q'], 100))] * 2
        dk.append(s)
        a += t
    if x.q.get('nguoi'):
        dk.append('b.giu_id=?')
        a.append(doc_int(x.q['nguoi'], 'Người giữ'))
    if x.q.get('kenh') in media_nghe.KENH:
        dk.append('b.kenh=?')
        a.append(x.q['kenh'])
    if x.q.get('loat'):
        dk.append('b.loat_id=?')
        a.append(doc_int(x.q['loat'], 'Loạt video'))
    if x.q.get('can') in CAN:
        dk.append(CAN[x.q['can']])
        a += [hom_nay()] if '?' in CAN[x.q['can']] else []
    return ' AND '.join(dk), a


CAN = {  # hàng ô lọc trên đầu bảng: chỗ nào đang kẹt
    'tre': f"b.buoc<{M.DANG} AND EXISTS(SELECT 1 FROM md_buoc u WHERE u.bai_id=b.id AND u.xong='' AND u.den<?)",
    'duyet': f'b.buoc IN({M.DKB},{M.XEM})',
    'chi': "EXISTS(SELECT 1 FROM md_lenh l WHERE l.bai_id=b.id AND l.tt='cho_duyet_chi')",
    'tram': "EXISTS(SELECT 1 FROM md_lenh l WHERE l.bai_id=b.id AND l.tt IN('cho_tram','dang_lam'))"}


def _the(ds):
    nay = hom_nay()
    for t in ds:
        tt = (t.pop('lenh') or '||').split('|')
        t['lenh'] = dict(tt=tt[0], phan_tram=int(tt[1] or 0), viec=tt[2]) if tt[0] else None
        t['tre'] = bool(t['buoc'] < M.DANG and t['den'] and t['den'] < nay)
    return ds


def bang(x):
    """Các cột theo bước, mỗi cột kèm số thẻ và số trễ. ?cot=&tu= để lấy thêm một cột. Cột cuối là bước Đăng và đo; video đã có số nằm ở tab Kết quả."""
    dk, a = loc(x)
    if x.q.get('cot') not in (None, ''):
        c, tu = doc_int(x.q['cot'], 'Cột', 0, M.XONG), doc_int(x.q.get('tu') or 0, 'Vị trí')
        return {'ds': _the(rows(x.db.execute(f"{_THE} WHERE {dk} AND b.buoc=? ORDER BY b.han='',b.han,b.id LIMIT ? OFFSET ?", [*a, c, SO_THE, tu])))}
    so = {r[0]: r[1] for r in x.db.execute(f'SELECT b.buoc,COUNT(*) FROM md_bai b WHERE {dk} GROUP BY 1', a)}
    chon = f'SELECT id FROM (SELECT b.id,ROW_NUMBER() OVER(PARTITION BY b.buoc ORDER BY b.han=\'\',b.han,b.id) stt FROM md_bai b WHERE {dk} AND b.buoc<{M.XONG}) WHERE stt<=?'  # chọn thẻ trước, lấy phần kèm sau
    ds = _the(rows(x.db.execute(f"{_THE} WHERE b.id IN({chon}) ORDER BY b.han='',b.han,b.id", [*a, SO_THE])))
    dk0, a0 = M.pham_vi(x)
    o = one(x.db.execute(f"SELECT {','.join(f'COALESCE(SUM({d}),0) {k}' for k, d in CAN.items())},COUNT(*) tong FROM md_bai b WHERE {dk0} AND b.buoc<{M.XONG}", [hom_nay(), *a0]))
    return dict(cot=[dict(buoc=i, khoa=k, ten=t, so=so.get(i, 0), ds=[c for c in ds if c['buoc'] == i]) for i, (k, t) in enumerate(M.BUOC[:M.XONG])], o=o, co_so=so.get(M.XONG, 0), so_the=SO_THE)


def dong(x):
    """Dòng thời gian: video có kế hoạch, kèm từng bước. Phân trang."""
    dk, a = loc(x)
    moi, trang, tu = M.trang(x, 20, 50)
    dk += f" AND b.han<>'' AND b.buoc<{M.XONG}"
    tong = x.db.execute(f'SELECT COUNT(*) FROM md_bai b WHERE {dk}', a).fetchone()[0]
    ds = _the(rows(x.db.execute(f'{_THE} WHERE {dk} ORDER BY b.han,b.id LIMIT ? OFFSET ?', [*a, moi, tu])))
    kem = media_ke.cua(x.db, [d['id'] for d in ds])
    for d in ds:
        d['ke'] = kem.get(d['id'], [])
    return dict(ds=ds, tong=tong, trang=trang, moi=moi)


# ---------- Gợi ý, ngữ cảnh ----------
def goi_y(x, b):
    """Xếp hạng cách làm cho đề bài b (đã lưu hoặc đang nhập dở)."""
    from . import media_kq
    return media_nghe.goi_y(M.bai_dict(b), M.rieng(), media_kq.lich_su(x.db))


def ngu_canh(db, bai_id):
    return rows(db.execute('SELECT id,nguon,ma,ten,nd,luc FROM md_ngu_canh WHERE bai_id=? ORDER BY id', (bai_id,)))


def them_ngu_canh(db, bai_id, nguon, ds, uid):
    """ds: [{ma, ten, nd}]. Thay trọn phần của nguồn này, các nguồn khác giữ nguyên."""
    if len(ds) > 30:
        raise Loi('Chọn tối đa 30 mục ngữ cảnh cho một video')
    db.execute('DELETE FROM md_ngu_canh WHERE bai_id=? AND nguon=?', (bai_id, nguon))
    db.executemany('INSERT OR IGNORE INTO md_ngu_canh(bai_id,nguon,ma,ten,nd,boi,luc) VALUES(?,?,?,?,?,?,?)',
                   [(bai_id, nguon, chuoi(m.get('ma'), 60), chuoi(m.get('ten'), 200), chuoi(m.get('nd'), 1000), uid, bay_gio()) for m in ds if chuoi(m.get('ten'), 200)])


def nhan_ban(x, id_):
    """Video mới cùng đề bài, mẫu tham chiếu và ngữ cảnh. Kịch bản, kết quả thì làm lại từ đầu."""
    b = M.lay(x, id_)
    if not x.co(M.GHI, M.DUYET):
        raise Loi('Bạn chưa có quyền thêm video', 403)
    db, uid, luc = x.db, x.user['id'], bay_gio()
    giu = {k: b[k] for k in (*CHU, 'muc_tieu', 'kenh', 'kho', 'giay', 'so_ban', 'tran_chi', 'nguyen_lieu', 'nganh', 'dang', 'skill')}
    i = chen(db, 'md_bai', dict(giu, ten=chuoi(b['ten'], 180) + ' (bản mới)', boi=uid, giu_id=uid, created=luc, updated=luc, buoc_luc=luc))
    db.execute('INSERT INTO md_bai_mau(bai_id,mau_id) SELECT ?,mau_id FROM md_bai_mau WHERE bai_id=?', (i, b['id']))
    db.execute('INSERT INTO md_ngu_canh(bai_id,nguon,ma,ten,nd,boi,luc) SELECT ?,nguon,ma,ten,nd,?,? FROM md_ngu_canh WHERE bai_id=?', (i, uid, luc, b['id']))
    M.nk(db, i, uid, 'Nhân bản từ', b['ten'])
    return i


def chi_tiet(x, id_):
    """Mọi thứ của một video cho ngăn kéo."""
    from . import media_kb, media_kq, media_viec
    b, db = M.lay(x, id_), x.db
    i, sua_ = b['id'], M.duoc_sua(x, b)
    return dict(bai={**M.bai_dict(b), 'thieu': thieu(b)}, mau=[{k: m[k] for k in ('id', 'ten', 'cua', 'doi_thu', 'bia', 'giay', 'so_canh', 'link')} for m in media_mau.cua_bai(db, i)], ngu_canh=ngu_canh(db, i),
                kb=media_kb.cua(db, i), ke=media_ke.cua(db, [i]).get(i, []), lenh=media_viec.cua(db, i), kq=media_kq.cua(db, i), cach_dung=media_viec.cach_dung(b), sua=sua_, duyet=x.co(M.DUYET), co_tram=db.execute("SELECT 1 FROM md_tram WHERE thu_hoi='' LIMIT 1").fetchone() is not None,
                loat_tong=db.execute('SELECT COUNT(*) FROM md_bai WHERE loat_id=? AND bo=0', (b['loat_id'],)).fetchone()[0] if b['loat_id'] else 0,
                nk=rows(db.execute('SELECT user_id,viec,nd,luc FROM md_nk WHERE bai_id=? ORDER BY id DESC LIMIT 40', (i,))), dv=du_an.DV)
