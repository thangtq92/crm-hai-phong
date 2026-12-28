"""Phòng Media, làm cả loạt: từ một đề bài đã đủ ý lập nhiều video, mỗi video một ý, một ngày đăng, đủ các bước tính lùi (media_lo).
Và phiếu giao việc: dự án chỉ cho biết bước nào cần phiếu, phiếu nằm ở kho giao việc chung của Trung tâm (trung_tam/media_phieu.py)."""
from . import core, media_bai, media_ke, media_lo, media_nghe
from . import media as M
from .core import Loi, bay_gio, chen, chuoi, doc_int, doc_ngay, hom_nay, one, rows

NHIEU_NHAT = 30  # video một loạt
GIU = (*media_bai.CHU, 'muc_tieu', 'kenh', 'kho', 'giay', 'so_ban', 'tran_chi', 'nguyen_lieu', 'nganh', 'dang', 'skill')

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS md_phieu(bai_id INTEGER NOT NULL, buoc TEXT NOT NULL, nguoi_id INTEGER NOT NULL, viec_id INTEGER NOT NULL, luc TEXT NOT NULL, PRIMARY KEY(bai_id, buoc)) WITHOUT ROWID;
CREATE TRIGGER IF NOT EXISTS md_xoa_nguoi_phieu AFTER DELETE ON users BEGIN DELETE FROM md_phieu WHERE nguoi_id=OLD.id; END;
"""


def _doc(x, b):
    """(video gốc, số video, nhịp, hạn, ý từng video) đã kiểm."""
    v = M.lay_sua(x, b.get('id'))
    if v['loat_id']:
        raise Loi('Video này đã thuộc một loạt', 409)
    if v['buoc'] > M.KB:
        raise Loi('Chỉ lập loạt từ video còn ở bước Đề bài hoặc Kịch bản. Nhân bản video này rồi lập loạt', 409)
    if thieu := media_bai.thieu(v):
        raise Loi(f"Đề bài còn thiếu {', '.join(thieu)}")
    if not v['dang']:
        raise Loi('Chọn dạng video trước khi lập loạt')
    y = [d for d in (chuoi(t, 300) for t in str(b.get('y') or '')[:20000].split('\n')) if d]
    so, nhip = doc_int(b.get('so_ban') or len(y), 'Số video', 2, NHIEU_NHAT), doc_int(b.get('nhip') or media_ke.NHIP, 'Số video mỗi tuần', 1, 14)
    if len(y) > so:
        raise Loi(f'Có {len(y)} ý mà loạt chỉ {so} video. Bớt ý hoặc tăng số video')
    han = doc_ngay(b.get('han'), 'Ngày đăng video cuối')
    if not hom_nay() <= han <= core.cong_ngay(hom_nay(), 366):
        raise Loi('Ngày đăng video cuối phải từ hôm nay tới một năm nữa')
    return v, so, nhip, han, y


def thu(x, b):
    """Xem trước khi lập: có kịp không, từng video đăng ngày nào. Không ghi gì."""
    v, so, nhip, han, _ = _doc(x, b)
    ds = media_lo.lap(han, so, nhip, v['dang'], hom_nay())
    return {**media_lo.tom_tat(ds, han, hom_nay()), 'ngay': [s['dang_ngay'] for s in ds if s['buoc'] == 'dang'], 'dau': min(s['tu'] for s in ds)}


def tao(x, b):
    """{id, so_ban, nhip, han, y: mỗi dòng một ý, nguoi: {vai: mã người}} -> {loat, so}. Video gốc thành video 1 của loạt."""
    v, so, nhip, han, y = _doc(x, b)
    db, uid, luc = x.db, x.user['id'], bay_gio()
    ng = b.get('nguoi') if isinstance(b.get('nguoi'), dict) else {}
    nguoi = {vai: M.nguoi(db, ng.get(vai)) for vai in media_lo.VAI}
    lich = {}
    for s in media_lo.lap(han, so, nhip, v['dang'], hom_nay()):
        lich.setdefault(s['ban'], []).append(s)
    chung = {k: v[k] for k in GIU}
    for n in range(1, so + 1):
        rieng = dict(han=lich[n][-1]['dang_ngay'], loat_id=v['id'], loat_so=n, **({'thong_diep': y[n - 1]} if n <= len(y) else {}))
        if n == 1:
            M.dat(db, v, rieng, uid, f'Lập loạt {so} video')
            i = v['id']
        else:
            i = chen(db, 'md_bai', {**chung, **rieng, 'ten': chuoi(y[n - 1], 120) if n <= len(y) else f"{chuoi(v['ten'], 180)}, video {n}", 'buoc': M.KB, 'boi': uid, 'giu_id': nguoi['viet'] or v['giu_id'] or uid, 'created': luc, 'updated': luc, 'buoc_luc': luc})
            db.execute('INSERT INTO md_bai_mau(bai_id,mau_id) SELECT ?,mau_id FROM md_bai_mau WHERE bai_id=?', (i, v['id']))
            db.execute('INSERT INTO md_ngu_canh(bai_id,nguon,ma,ten,nd,boi,luc) SELECT ?,nguon,ma,ten,nd,?,? FROM md_ngu_canh WHERE bai_id=?', (i, uid, luc, v['id']))
            M.nk(db, i, uid, 'Tạo trong loạt', f'Video {n} trên {so}')
        media_ke.ghi(db, i, lich[n], nguoi)
    goc = one(db.execute('SELECT * FROM md_bai WHERE id=?', (v['id'],)))
    media_bai.sang_kich_ban(db, goc, uid)
    for i, buoc in db.execute('SELECT id,buoc FROM md_bai WHERE loat_id=?', (v['id'],)).fetchall():
        M.danh_dau(db, i, buoc)
    return {'loat': v['id'], 'so': so}


# ---------- Phiếu giao việc ----------
def can_phieu(x, b):
    """Các bước đã có người làm, chưa xong, chưa có phiếu: của một video, hoặc của cả loạt (loat: true). Trung tâm gom rồi tạo phiếu."""
    v = M.lay_sua(x, b.get('bai'))
    thay, ts = M.pham_vi(x)
    dk, a = ('b.loat_id=?', v['loat_id']) if b.get('loat') and v['loat_id'] else ('b.id=?', v['id'])
    ds = rows(x.db.execute(f"""SELECT u.bai_id,u.buoc,u.ten,u.den,u.nguoi_id,b.ten bai,b.loat_so FROM md_buoc u JOIN md_bai b ON b.id=u.bai_id
        LEFT JOIN md_phieu p ON p.bai_id=u.bai_id AND p.buoc=u.buoc AND p.nguoi_id=u.nguoi_id WHERE {dk} AND {thay} AND u.xong='' AND u.nguoi_id IS NOT NULL AND p.viec_id IS NULL ORDER BY u.thu_tu,b.loat_so,b.id""", (a, *ts)))
    return {'ten': v['ten'], 'kenh': (media_nghe.KENH.get(v['kenh']) or {}).get('ten', ''), 'ds': ds}


def da_phieu(x, b):
    """{bai, loat, ds: [{bai_id, buoc, nguoi_id, viec_id}]}: Trung tâm đã tạo xong phiếu, ghi lại để không tạo lần nữa."""
    cho = {(r['bai_id'], r['buoc'], r['nguoi_id']) for r in can_phieu(x, b)['ds']}
    ds = [(doc_int(r.get('bai_id'), 'Mã video'), str(r.get('buoc')), doc_int(r.get('nguoi_id'), 'Mã người'), doc_int(r.get('viec_id'), 'Mã phiếu')) for r in b.get('ds') or [] if isinstance(r, dict)]
    ds = [r for r in ds if r[:3] in cho]
    x.db.executemany('INSERT OR REPLACE INTO md_phieu(bai_id,buoc,nguoi_id,viec_id,luc) VALUES(?,?,?,?,?)', [(*r, bay_gio()) for r in ds])
    for i in {r[0] for r in ds}:
        M.nk(x.db, i, x.user['id'], 'Tạo phiếu giao việc', f'{sum(r[0] == i for r in ds)} bước')
    return {'so': len(ds)}
