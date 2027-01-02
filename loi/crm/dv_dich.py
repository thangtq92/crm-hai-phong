"""Mục tiêu của dự án Dịch vụ: 3 năm, năm, quý, tháng nối thành cây. API ở api_dv_ho_so.py.

Mục tiêu con phải ngắn hơn và nằm trong kỳ của mục tiêu cha. Kỳ của mục tiêu 3 năm ghi năm cuối (2029 là 2027 đến 2029).
Đạt bao nhiêu = (số hiện tại - số đầu) / (số đích - số đầu), so với phần thời gian đã qua. Thiếu một trong ba số thì ghi chưa đo được, không coi là ổn. CRM không tự ghi đạt."""
import datetime as dt

from . import dv_ht as ht, dv_mc, dv_mkt as M
from .core import Loi, bo_dau, chuoi, cong_ngay, doc_int, doc_ngay, hom_nay, nhat_ky, rows

TAM = {'3nam': '3 năm', 'nam': 'Năm', 'quy': 'Quý', 'thang': 'Tháng'}  # thứ tự này là từ dài tới ngắn
BAC = {k: i for i, k in enumerate(TAM)}
DAI = ('3nam', 'nam')
TT = ['Đang làm', 'Đã đạt', 'Không đạt', 'Dừng']
TOI_DA = 300  # mục tiêu của một dự án
SOM = 10  # phần trăm thời gian đầu kỳ chưa đánh giá, số lúc này chưa nói lên gì
CU = 35  # ngày: quá lâu không cập nhật số thì nhắc
NHIEU = 5  # một kỳ quá 5 mục tiêu thì không còn là ưu tiên


def doc_ky(tam, v):
    if not isinstance(v, str) or not v:
        raise Loi('Chọn kỳ của mục tiêu')
    a, _ = ht.khoang(v)
    if not 2000 < int(a[:4]) < 2100 or ht.ma_ky('nam' if tam == '3nam' else tam, a) != v:
        raise Loi(f'Kỳ không khớp với mục tiêu {TAM[tam].lower()}')
    return v


def khoang(tam, ky):
    a, b = ht.khoang(ky)
    return (f'{int(ky) - 2}-01-01' if tam == '3nam' else a), b


def ten_ky(tam, ky):
    return f'{int(ky) - 2} đến {ky}' if tam == '3nam' else ht.ten_ky(ky)


def _trong(con, cha):
    """Mục tiêu con ngắn hơn và nằm trọn trong kỳ của cha."""
    (a, b), (c, d) = khoang(con['tam'], con['ky']), khoang(cha['tam'], cha['ky'])
    return BAC[con['tam']] > BAC[cha['tam']] and c <= a and b <= d


def duoc_so(x, r):
    return x.co('hs_sua') or x.co('ghi') and r['lam_id'] == x.user['id']


# ---------- Ghi ----------
def luu(x, b):
    db, cu = x.db, M.lay(x.db, 'dich', b['id']) if b.get('id') else None
    c = cu or dict(lam_id=None, cs_id=None, nay_so=None)
    M.khop_ban(cu, b, 'Mục tiêu này')
    tam = M.doc_chon(b.get('tam') or 'quy', TAM, 'Tầm')
    d = dict(tam=tam, ky=doc_ky(tam, b.get('ky')), cha_id=doc_int(b.get('cha_id'), 'Mục tiêu lớn hơn') or None, ten=dv_mc.doc_dai(b.get('ten'), 'Mục tiêu', 200), do_bang=dv_mc.doc_dai(b.get('do_bang'), 'Đo bằng gì', 300), don_vi=chuoi(b.get('don_vi'), 30), vi_sao=dv_mc.doc_dai(b.get('vi_sao'), 'Vì sao', 500),
             tu_so=M.so_thuc(b.get('tu_so'), 'Số đầu'), den_so=M.so_thuc(b.get('den_so'), 'Số đích'), nay_so=M.so_thuc(b.get('nay_so'), 'Số hiện tại'), cs_id=M.doc_gan(db, 'cs', b.get('cs_id'), c['cs_id']), lam_id=M.doc_nguoi(db, b.get('lam_id'), 'Người chịu trách nhiệm', c['lam_id']), tt=doc_int(b.get('tt'), 'Trạng thái', 0, 3))
    if not d['ten']:
        raise Loi('Nhập mục tiêu')
    if d['tu_so'] is not None and d['tu_so'] == d['den_so']:
        raise Loi('Số đầu và số đích phải khác nhau')
    if d['nay_so'] != c['nay_so']:
        d['nay_luc'] = hom_nay() if d['nay_so'] is not None else ''
    if d['cha_id']:
        cha = db.execute('SELECT tam,ky FROM dv_dich WHERE id=? AND bo=0', (d['cha_id'],)).fetchone()
        if not cha or cu and d['cha_id'] == cu['id']:
            raise Loi('Mục tiêu lớn hơn đã chọn không còn, chọn lại')
        if not _trong(d, cha):
            raise Loi('Mục tiêu lớn hơn phải có kỳ dài hơn và chứa trọn kỳ này')
    if cu and (d['tam'], d['ky']) != (cu['tam'], cu['ky']):
        for con in db.execute('SELECT ten,tam,ky FROM dv_dich WHERE bo=0 AND cha_id=?', (cu['id'],)):
            if not _trong(con, d):
                raise Loi(f'Mục tiêu con "{con["ten"]}" sẽ nằm ngoài kỳ mới. Đổi mục tiêu con trước')
    if not cu and db.execute('SELECT COUNT(*) FROM dv_dich WHERE bo=0').fetchone()[0] >= TOI_DA:
        raise Loi(f'Tối đa {TOI_DA} mục tiêu một dự án. Bỏ bớt mục tiêu cũ')
    i = M.ghi(db, 'dich', cu, dv_mc.thoi_chia(x, cu, d), x.user['id'])
    doi = f"Đổi đích từ {_so(cu['den_so'])} thành {_so(d['den_so'])}" if cu and cu['den_so'] != d['den_so'] else f"Chuyển sang {TT[d['tt']].lower()}" if cu and cu['tt'] != d['tt'] else 'Sửa'
    M.nk(db, 'dich', i, x.user['id'], doi if cu else 'Thêm')
    nhat_ky(db, x.user['id'], 'Sửa mục tiêu' if cu else 'Thêm mục tiêu', d['ten'])
    return i


def _so(n):
    return 'chưa có' if n is None else f'{n:,.2f}'.rstrip('0').rstrip('.').translate(str.maketrans(',.', '.,'))


def ghi_so(x, b):
    """{id, nay_so, nay_luc}: cập nhật số hiện tại. Người chịu trách nhiệm tự ghi được. Số cũ còn trong lịch sử."""
    r = M.lay(x.db, 'dich', b.get('id'))
    if not duoc_so(x, r):
        raise Loi('Chỉ người chịu trách nhiệm hoặc người sửa hồ sơ ghi được số', 403)
    so, luc = M.so_thuc(b.get('nay_so'), 'Số hiện tại'), doc_ngay(b.get('nay_luc'), 'Ngày có số', False) or hom_nay()
    if so is None:
        raise Loi('Nhập số hiện tại')
    if luc > hom_nay():
        raise Loi('Ngày có số không được ở tương lai')
    if (so, luc) != (r['nay_so'], r['nay_luc']):
        M.ghi(x.db, 'dich', r, dict(nay_so=so, nay_luc=luc), x.user['id'])
        M.nk(x.db, 'dich', r['id'], x.user['id'], 'Cập nhật số', f"{_so(r['nay_so'])} thành {_so(so)}{' ' + r['don_vi'] if r['don_vi'] else ''}, số ngày {luc[8:]}/{luc[5:7]}")


def bo(x):
    """Bỏ mục tiêu: mục tiêu con vẫn còn, về trạng thái chưa nối."""
    r = M.bo(x, 'dich')
    x.db.execute('UPDATE dv_dich SET cha_id=NULL WHERE cha_id=?', (r['id'],))


# ---------- Đọc ----------
def tinh(r, nay):
    """Gắn dat, qua (phần trăm), muc (la|cam|do|xam) và chữ kết luận."""
    (a, b), tu, den, so = khoang(r['tam'], r['ky']), r['tu_so'], r['den_so'], r['nay_so']
    n = lambda s: dt.date.fromisoformat(s).toordinal()  # noqa: E731
    r['ten_ky'], r['qua'] = ten_ky(r['tam'], r['ky']), 0 if nay < a else 100 if nay > b else round((n(nay) - n(a) + 1) / (n(b) - n(a) + 1) * 100)
    r['dat'] = None if None in (tu, den, so) or tu == den else max(0, round((so - tu) / (den - tu) * 100))
    du, r['het_ky'] = r['dat'] is not None and (so >= den if den > tu else so <= den), nay > b
    if r['dat'] is not None and not du:
        r['dat'] = min(r['dat'], 99)  # 99,5 phần trăm vẫn là chưa đủ, không làm tròn thành 100
    r['muc'], r['chu'] = (('la', 'Đã đạt') if r['tt'] == 1 else ('do', 'Không đạt') if r['tt'] == 2 else ('xam', 'Dừng') if r['tt'] == 3 else ('xam', 'Chưa đo được') if r['dat'] is None else ('la', 'Đủ số, chờ xác nhận đạt') if du
                          else ('xam', 'Chưa tới kỳ') if not r['qua'] else ('do', 'Hết kỳ, chưa đủ') if r['het_ky'] else ('xam', 'Mới bắt đầu') if r['qua'] < SOM else (m := M.muc_do(r['dat'] / r['qua']), {'la': 'Đúng tiến độ', 'cam': 'Hơi chậm', 'do': 'Chậm'}[m]))
    r['cu'] = r['tt'] == 0 and 0 < r['qua'] < 100 and so is not None and bool(r['nay_luc']) and r['nay_luc'] < cong_ngay(nay, -CU)
    return r


def _thu_tu(r):
    return BAC[r['tam']], r['ky'], r['id']


def cay(db):
    """Mọi mục tiêu theo thứ tự cây, mỗi dòng có bac (độ sâu), goc (mã gốc), noi (đã nối tới mục tiêu năm hoặc 3 năm)."""
    ds, nay = rows(db.execute("""SELECT d.id,d.tam,d.ky,d.cha_id,d.ten,d.do_bang,d.tu_so,d.den_so,d.nay_so,d.don_vi,d.nay_luc,d.vi_sao,d.cs_id,c.ten cs,d.lam_id,d.tt,d.chia,d.updated
        FROM dv_dich d LEFT JOIN dv_cs c ON c.id=d.cs_id AND c.bo=0 WHERE d.bo=0 LIMIT ?""", (TOI_DA + 100,))), hom_nay()
    theo, con, ra = {r['id']: r for r in ds}, {}, []
    for r in ds:
        con.setdefault(r['cha_id'] if r['cha_id'] in theo else None, []).append(r)

    def di(r, bac, goc, noi):
        r['bac'], r['goc'], r['noi'], r['cha'] = bac, goc, noi or r['tam'] in DAI, (theo.get(r['cha_id']) or {}).get('ten', '')
        r['con'] = len(con.get(r['id'], ()))
        ra.append(tinh(r, nay))
        for c in sorted(con.get(r['id'], ()), key=_thu_tu):
            di(c, bac + 1, goc, r['noi'])
    for r in sorted(con.get(None, ()), key=_thu_tu):
        di(r, 0, r['id'], False)
    return ra


LOC = {'dai': lambda r: r['tam'] in DAI, 'ngan': lambda r: r['tam'] not in DAI, 'cham': lambda r: r['tt'] == 0 and r['muc'] in ('cam', 'do'), 'roi': lambda r: r['tt'] == 0 and not r['noi'], 'chua': lambda r: r['tt'] == 0 and r['dat'] is None,
       # các nhóm của Chỗ dễ bỏ sót: lời nhắc đếm và danh sách mở ra cùng đọc từ đây nên luôn khớp nhau
       'tre': lambda r: r['tt'] == 0 and r['muc'] == 'do' and not r['het_ky'], 'het_ky': lambda r: r['tt'] == 0 and r['het_ky'], 'thieu_so': lambda r: r['tt'] == 0 and (r['tu_so'] is None or r['den_so'] is None), 'vo_chu': lambda r: r['tt'] == 0 and not r['lam_id'],
       'so_cu': lambda r: r['cu'], 'chua_buoc': lambda r: r['tt'] == 0 and r['tam'] in DAI and r['qua'] > 0 and not r['con']}


def ds(x):
    """Không lọc: cây, phân trang theo mục tiêu gốc. Có lọc: danh sách phẳng, kèm tên mục tiêu lớn hơn."""
    het, q = cay(x.db), x.q
    so = {k: sum(map(f, het)) for k, f in LOC.items()} | {'het': len(het), 'do_duoc': sum(r['dat'] is not None for r in het)}
    tim, tt = bo_dau(chuoi(q.get('q'), 80)), q.get('tt') or ''
    if tt:
        M.doc_chon(tt, LOC, 'Bộ lọc')
    moi, trang = M.trang(q)
    if tt or tim:
        d = [r for r in het if (not tt or LOC[tt](r)) and tim in bo_dau(r['ten'])]
        n, d = len(d), d[(trang - 1) * moi:trang * moi]
    else:
        goc = [r['id'] for r in het if not r['bac']]
        n, hien = len(goc), set(goc[(trang - 1) * moi:trang * moi])
        d = [r for r in het if r['goc'] in hien]
    for r in d:
        r['ghi_so'] = r['tt'] == 0 and duoc_so(x, r)
    return {'ds': d, 'tong': n, 'trang': trang, 'moi': moi, 'so': so, 'cay': not (tt or tim)}


def mot(x):
    i = doc_int(x.q.get('id'), 'Mã')
    het = cay(x.db)
    r = next((r for r in het if r['id'] == i), None)
    if not r:
        raise Loi('Không có mục tiêu này', 404)
    r['ghi_so'] = r['tt'] == 0 and duoc_so(x, r)
    return r | {'ds_con': [{k: c[k] for k in ('id', 'ten', 'tam', 'ten_ky', 'dat', 'muc', 'chu')} for c in het if c['cha_id'] == i], 'lich_su': M.ds_nk(x.db, 'dich', i)}


def cha_duoc(db):
    """Mục tiêu có thể làm cha, kèm ngày đầu cuối để màn lọc theo kỳ đang chọn."""
    return [dict(zip(('id', 'ten', 'tam', 'ky', 'tu', 'den'), (r['id'], r['ten'], r['tam'], r['ky'], *khoang(r['tam'], r['ky'])))) for r in rows(db.execute("SELECT id,ten,tam,ky FROM dv_dich WHERE bo=0 AND tam<>'thang' ORDER BY ky,id LIMIT ?", (TOI_DA,)))]


def ds_cs(db):
    return rows(db.execute('SELECT id,ten FROM dv_cs WHERE bo=0 ORDER BY ten,id LIMIT 200'))


# ---------- Điểm mù ----------
def diem_mu(db):
    ds_, ra, dem = [r for r in cay(db) if r['tt'] == 0], [], {}
    if not any(r['tam'] in DAI for r in ds_):
        ra.append(dict(muc='do' if ds_ else 'cam', chu='Chưa có mục tiêu năm hoặc 3 năm, việc hằng tháng không biết đang đi về đâu', duong='#ho-so-da?tab=dich'))
    for r in ds_:
        dem[r['tam'], r['ky']] = dem.get((r['tam'], r['ky']), 0) + 1
    for muc, loc, cau in (('cam', 'roi', 'chưa nối lên mục tiêu năm'), ('cam', 'thieu_so', 'không có số đầu hoặc số đích nên không đo được'), ('do', 'tre', 'đang chậm so với thời gian'), ('cam', 'vo_chu', 'không có người chịu trách nhiệm'),
                          ('cam', 'so_cu', f'quá {CU} ngày chưa cập nhật số'), ('cam', 'chua_buoc', 'dài hạn chưa có bước ngắn hạn nào'), ('do', 'het_ky', 'đã hết kỳ mà chưa ghi đạt hay không đạt')):
        co = [r for r in ds_ if LOC[loc](r)]
        if co:
            ra.append(dict(muc=muc, chu=f"{len(co)} mục tiêu {cau}: {', '.join(r['ten'] for r in co[:2])}" + (f' và {len(co) - 2} mục khác' if len(co) > 2 else ''), duong='#ho-so-da?tab=dich' + (f"&mo={co[0]['id']}" if len(co) == 1 else f'&tt={loc}')))
    for (tam, ky), n in dem.items():
        if n > NHIEU:
            ra.append(dict(muc='cam', chu=f'{ten_ky(tam, ky)} có {n} mục tiêu, nhiều quá thì không còn là ưu tiên', duong='#ho-so-da?tab=dich'))
    return ra
