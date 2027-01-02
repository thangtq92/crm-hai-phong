"""Đơn vị thuê ngoài của dự án Dịch vụ: ai làm mảng nào, tới bao giờ, đang giữ tài khoản gì, điểm từng tháng. API ở api_dv_luc.py.

Một bộ tiêu chí cho mọi đơn vị. Chưa đủ căn cứ thì để trống, không chấm đại; điểm chung chỉ tính trên phần đã chấm và ghi rõ chấm mấy tiêu chí.
Không nhận mật khẩu ở bất kỳ ô nào: chỉ ghi đang giữ tài khoản gì."""
import datetime as dt

from . import dich_vu as dv, dv_hs, dv_ht as ht, dv_mc as mc, dv_mkt as M  # noqa: F401 dv_hs khai bảng
from .core import Loi, bay_gio, chuoi, cong_ngay, doc_int, doc_ngay, hom_nay, ngay_vn, nhat_ky, one, rows

THUE_BOI = {'khach': 'Khách thuê', 'hp': 'Mình thuê'}
# khóa: (tên, trọng số, câu hỏi khi chấm). Trọng số cộng lại bằng 100, là đề xuất, sửa ở đây
TIEU_CHI = {'kq': ('Kết quả', 30, 'Đạt được bao nhiêu so với điều đã cam kết?'), 'chat': ('Chất lượng', 20, 'Bao nhiêu phần dùng được ngay lần đầu?'), 'hen': ('Đúng hẹn', 15, 'Đúng hạn không, đã trừ phần chậm do khách?'),
            'hieu': ('Hiểu việc', 15, 'Có chủ động và hiểu việc kinh doanh của khách không?'), 'phoi': ('Phối hợp', 10, 'Làm với các bên khác có trơn tru không?'), 'bach': ('Minh bạch', 10, 'Có đưa đủ số liệu, bàn giao cách làm không?')}
SAP = 60    # ngày: còn ngần này là phải bàn gia hạn hoặc nhận lại việc
THAP = 3    # điểm chung dưới mức này là thấp
CO_SO = 6   # số tháng gần nhất để xem xu hướng


def lay(db, id_):
    return M.lay(db, 'ag', id_)


# ---------- Ghi ----------
def luu(x, b):
    """{id, ten, mang, pham_vi, dau_moi, thue_boi, tu, den, giu_gi, lam_id, link, tt, ghi_chu, updated}"""
    db, uid, cu = x.db, x.user['id'], lay(x.db, b['id']) if b.get('id') else None
    M.khop_ban(cu, b, 'Đơn vị này')
    d = dict(ten=chuoi(b.get('ten'), 120), mang=chuoi(b.get('mang'), 40), pham_vi=chuoi(b.get('pham_vi'), 1000), dau_moi=chuoi(b.get('dau_moi'), 120), thue_boi=M.doc_chon(b.get('thue_boi') or 'khach', THUE_BOI, 'Ai thuê'),
             tu=doc_ngay(b.get('tu'), 'Ngày bắt đầu', False), den=doc_ngay(b.get('den'), 'Ngày hết hạn', False), giu_gi=chuoi(b.get('giu_gi'), 500), lam_id=M.doc_nguoi(db, b.get('lam_id'), 'Người theo dõi', (cu or {}).get('lam_id')),
             link=dv.doc_link(b.get('link')), tt=doc_int(1 if b.get('tt') in (None, '') else b['tt'], 'Trạng thái', 0, 1), ghi_chu=chuoi(b.get('ghi_chu'), 1000))
    if not d['ten']:
        raise Loi('Ghi tên đơn vị')
    if not d['mang']:
        raise Loi('Chọn mảng đơn vị này làm')
    if d['tu'] and d['den'] and d['den'] < d['tu']:
        raise Loi('Ngày hết hạn phải sau ngày bắt đầu')
    mc.cam_mat_khau(d['giu_gi'], d['ghi_chu'], d['pham_vi'], d['dau_moi'])
    if db.execute('SELECT 1 FROM dv_ag WHERE bo=0 AND id<>? AND bo_dau(ten)=bo_dau(?) AND mang=?', (cu['id'] if cu else 0, d['ten'], d['mang'])).fetchone():
        raise Loi(f"{d['ten']} đã có ở mảng {d['mang']}, mở ra sửa thay vì thêm mới")
    i = M.ghi(db, 'ag', cu, d, uid)
    doi = [t for k, t in (('tt', 'trạng thái'), ('den', 'ngày hết hạn'), ('giu_gi', 'tài khoản đang giữ'), ('pham_vi', 'phạm vi'), ('mang', 'mảng')) if cu and cu[k] != d[k]]
    if not cu or doi:
        M.nk(db, 'ag', i, uid, 'Thêm đơn vị' if not cu else f"Đổi {', '.join(doi)}")
        nhat_ky(db, uid, 'Sửa đơn vị thuê ngoài' if cu else 'Thêm đơn vị thuê ngoài', d['ten'])
    return i


def cham(x, b):
    """{id, ky: 2026-12, kq, chat, hen, hieu, phoi, bach, nx, luc}. Ô trống là chưa đủ căn cứ. Chấm lại tháng cũ thì ghi đè, lịch sử vẫn còn."""
    db, uid, a, ky = x.db, x.user['id'], lay(x.db, b.get('id')), b.get('ky')
    if len(chuoi(ky, 20)) != 7 or '-Q' in chuoi(ky):
        raise Loi('Chọn tháng để chấm')
    dau, cuoi = ht.khoang(ky)
    if dau > hom_nay():
        raise Loi('Tháng này chưa tới')
    if a['tu'] and cuoi < a['tu']:
        raise Loi(f"Đơn vị bắt đầu làm từ {ngay_vn(a['tu'])}, chưa có gì để chấm ở tháng này")
    d = {k: None if b.get(k) in (None, '', 0) else doc_int(b[k], t[0], 1, 5) for k, t in TIEU_CHI.items()} | dict(nx=chuoi(b.get('nx'), 1000))
    da = [k for k in TIEU_CHI if d[k]]
    if not da:
        raise Loi('Chấm ít nhất một tiêu chí')
    if any(d[k] <= 2 for k in da) and len(d['nx']) < 10:
        raise Loi('Có tiêu chí từ 2 điểm trở xuống: ghi việc cụ thể ở ô nhận xét')
    mc.cam_mat_khau(d['nx'])
    cu = one(db.execute('SELECT * FROM dv_ag_diem WHERE ag_id=? AND ky=?', (a['id'], ky)))
    if (cu['luc'] if cu else '') != chuoi(b.get('luc'), 30):
        raise Loi('Tháng này vừa được người khác chấm. Mở lại để xem', 409)
    db.execute(f"INSERT OR REPLACE INTO dv_ag_diem(ag_id,ky,{','.join(TIEU_CHI)},nx,boi,luc) VALUES(?,?,{','.join('?' * len(TIEU_CHI))},?,?,?)", (a['id'], ky, *(d[k] for k in TIEU_CHI), d['nx'], uid, bay_gio()))
    M.nk(db, 'ag', a['id'], uid, f"{'Chấm lại' if cu else 'Chấm'} {ht.ten_ky(ky).lower()}: {chung(d)['diem']}/5", d['nx'])
    return ky


def bo(x):
    a = M.bo(x, 'ag')
    M.go_kenh(x, 'ag_id', a['id'], 'Gỡ đơn vị thuê ngoài', a['ten'])


# ---------- Tính ----------
def chung(r):
    """Điểm chung theo trọng số của các tiêu chí đã chấm. {diem: 3.8, co: 4, tong: 6}"""
    co = [(r[k], t[1]) for k, t in TIEU_CHI.items() if r[k]]
    return {'diem': round(sum(d * n for d, n in co) / sum(n for _, n in co), 1) if co else None, 'co': len(co), 'tong': len(TIEU_CHI)}


def _dk():
    """Điều kiện lọc của danh sách, dùng chung cho đếm, lọc và điểm mù."""
    nay = hom_nay()
    thuoc = "EXISTS(SELECT 1 FROM dv_ag k WHERE k.bo=0 AND k.tt=1 AND k.id<>a.id AND k.mang=a.mang)"
    return {'thue': ('a.tt=1', []), 'han': ("a.tt=1 AND a.den<>'' AND a.den<=?", [cong_ngay(nay, SAP)]), 'trung': (f"a.tt=1 AND a.mang<>'' AND {thuoc}", []), 'giu': ("a.giu_gi<>''", []), 'dung': ('a.tt=0', []),
            'cham': ("a.tt=1 AND a.tu<? AND NOT EXISTS(SELECT 1 FROM dv_ag_diem d WHERE d.ag_id=a.id AND d.ky=?)", [nay[:7] + '-01', thang_truoc()])}


def thang_truoc():
    return ht.ma_ky('thang', cong_ngay(hom_nay()[:7] + '-01', -1))


def _nhac(a, trung, diem):
    """Điều phải để ý ở một đơn vị: [{muc, chu}], nặng trước."""
    nay, ra = hom_nay(), []
    con = (dt.date.fromisoformat(a['den']) - dt.date.fromisoformat(nay)).days if a['den'] else None
    if a['tt'] == 0 and a['giu_gi']:
        ra.append(('do', 'Đã dừng mà còn giữ tài khoản'))
    if a['tt'] == 1:
        if con is not None and con < 0:
            ra.append(('do', f'Hết hạn {-con} ngày'))
        elif con is not None and con <= SAP:
            ra.append(('do' if a['giu_gi'] else 'cam', f"Còn {con} ngày" + (', nhận lại tài khoản trước' if a['giu_gi'] else '')))
        elif con is None:
            ra.append(('cam', 'Chưa có ngày hết hạn'))
        if trung:
            ra.append(('cam', f"Cùng mảng với {', '.join(trung[:2])}"))
        if a['giu_gi'] and (con is None or con > SAP):
            ra.append(('cam', 'Đang giữ tài khoản'))
        if not a['pham_vi']:
            ra.append(('cam', 'Chưa ghi phạm vi'))
        thap = [d for d in diem[:2] if d['diem'] is not None and d['diem'] < THAP]
        if thap and thap[0] is diem[0]:
            ra.append(('do' if len(thap) == 2 else 'cam', 'Điểm thấp hai lần liền' if len(thap) == 2 else 'Điểm gần nhất thấp'))
    return [dict(muc=m, chu=c) for m, c in ra]


def _kem(db, ds):
    """Gắn điểm mấy tháng gần nhất, đơn vị cùng mảng, lời nhắc vào danh sách, mỗi thứ một câu truy vấn."""
    if not ds:
        return ds
    dau, ids = ','.join('?' * len(ds)), [a['id'] for a in ds]
    diem, mang = {}, {}
    for r in rows(db.execute(f'SELECT * FROM dv_ag_diem WHERE ag_id IN({dau}) ORDER BY ky DESC', ids)):
        diem.setdefault(r['ag_id'], []).append({k: r[k] for k in ('ky', *TIEU_CHI)} | chung(r))
    for r in db.execute("SELECT id,ten,mang FROM dv_ag WHERE bo=0 AND tt=1 AND mang<>'' ORDER BY ten LIMIT 500"):
        mang.setdefault(r[2], []).append((r[0], r[1]))
    for a in ds:
        a['diem'] = diem.get(a['id'], [])[:CO_SO]
        a['nhac'] = _nhac(a, [t for i, t in mang.get(a['mang'], []) if i != a['id']], a['diem'])
    return ds


# ---------- Đọc ----------
def ds(x):
    """?q= &loc=thue|han|trung|giu|cham|dung &trang= &moi_trang= : {ds, tong, trang, moi, so}"""
    db, dk, (moi, trang) = x.db, _dk(), M.trang(x.q, 20)
    so = one(db.execute(f"SELECT COUNT(*) tat_ca,{','.join(f'COALESCE(SUM({c}),0) {k}' for k, (c, _) in dk.items())} FROM dv_ag a WHERE a.bo=0", [v for _, a in dk.values() for v in a]))
    loc, a = dk.get(x.q.get('loc'), ('1', []))
    if tim := (x.q.get('q') or '')[:60]:
        loc, a = f"{loc} AND (instr(bo_dau(a.ten),bo_dau(?))>0 OR instr(bo_dau(a.mang||' '||a.pham_vi),bo_dau(?))>0)", [*a, tim, tim]
    tong = db.execute(f'SELECT COUNT(*) FROM dv_ag a WHERE a.bo=0 AND {loc}', a).fetchone()[0]
    d = rows(db.execute(f'SELECT a.id,a.ten,a.mang,a.pham_vi,a.thue_boi,a.tu,a.den,a.giu_gi,a.lam_id,a.tt FROM dv_ag a WHERE a.bo=0 AND {loc} ORDER BY a.tt DESC,a.mang,a.ten,a.id LIMIT ? OFFSET ?', (*a, moi, (trang - 1) * moi)))
    return {'ds': _kem(db, d), 'tong': tong, 'trang': trang, 'moi': moi, 'so': so, 'sua': x.co('nl_sua'), 'thang': thang_truoc()}


def mot(x):
    a = lay(x.db, x.q.get('id'))
    _kem(x.db, [a])
    kenh = rows(x.db.execute('SELECT id,ten,chu_tk FROM dv_kenh WHERE bo=0 AND ag_id=? ORDER BY ten LIMIT 20', (a['id'],)))
    cham_ = rows(x.db.execute(f"SELECT ky,{','.join(TIEU_CHI)},nx,boi,luc FROM dv_ag_diem WHERE ag_id=? ORDER BY ky DESC LIMIT 24", (a['id'],)))
    return a | {'kenh': kenh, 'cham': [r | chung(r) for r in cham_], 'tieu_chi': [dict(k=k, ten=t[0], nang=t[1], hoi=t[2]) for k, t in TIEU_CHI.items()], 'thang': thang_truoc(), 'sua': x.co('nl_sua'), 'lich_su': M.ds_nk(x.db, 'ag', a['id'])}


def diem_mu(db):
    ra, nay = [], hom_nay()
    r = one(db.execute("""SELECT COALESCE(SUM(tt=1 AND den<>'' AND den<:nay),0) het, COALESCE(SUM(tt=1 AND den>=:nay AND den<=:sap AND giu_gi<>''),0) sap, COALESCE(SUM(tt=0 AND giu_gi<>''),0) con, COALESCE(SUM(tt=1 AND den=''),0) khong
        FROM dv_ag WHERE bo=0""", dict(nay=nay, sap=cong_ngay(nay, SAP))))
    trung = [f'{m} ({n})' for m, n in db.execute("SELECT mang,COUNT(*) n FROM dv_ag WHERE bo=0 AND tt=1 AND mang<>'' GROUP BY mang HAVING n>1 ORDER BY n DESC LIMIT 5")]
    dk, a = _dk()['cham']
    chua = db.execute(f'SELECT COUNT(*) FROM dv_ag a WHERE a.bo=0 AND {dk}', a).fetchone()[0]
    for co, muc, chu, loc in ((r['con'], 'do', f"{r['con']} đơn vị đã dừng mà còn giữ tài khoản", 'dung'), (r['het'], 'do', f"{r['het']} đơn vị đã hết hạn nhưng vẫn ghi đang thuê", 'han'), (r['sap'], 'do', f"{r['sap']} đơn vị sắp hết hạn và đang giữ tài khoản: nhận lại trước", 'han'),
                              (trung, 'cam', f"Mảng có từ hai đơn vị cùng làm: {', '.join(trung)}", 'trung'), (chua, 'cam', f'{chua} đơn vị chưa chấm {ht.ten_ky(thang_truoc()).lower()}', 'cham'), (r['khong'], 'cam', f"{r['khong']} đơn vị chưa có ngày hết hạn", 'thue')):
        if co:
            ra.append(dict(muc=muc, chu=chu, duong=f'#nguon-luc?tab=ag&tt={loc}'))
    return ra
