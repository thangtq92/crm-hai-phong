"""Nguồn lực của dự án Dịch vụ: khung kỹ năng dự án cần, đánh giá từng người hai bên, kỹ năng nào đang thiếu người. Đọc cho màn ở dv_luc_doc.py, đơn vị thuê ngoài ở dv_ag.py, API ở api_dv_luc.py.

Khung kỹ năng là danh sách việc dự án cần làm được, giữ trong settings khóa _dv_khung_nl. Phải có khung thì mới thấy được kỹ năng KHÔNG ai được đánh giá; chỉ nhìn các dòng đã chấm thì chỗ trống đó không hiện ra.
Đánh giá năng lực là chuyện nhạy cảm: chỉ người có quyền nguon-luc (kèm xem_het) đọc được, không nối vào lương, không đưa sang cổng đối tác.
Bên dịch vụ có lợi khi chấm người của khách thấp, nên mỗi điểm của người phía khách ghi được ai bên khách đã cùng xác nhận (xn), và chỗ chưa xác nhận bị nhắc ở Điểm mù."""
import json

from . import dv_hs, dv_mkt as M  # noqa: F401 dv_hs khai bảng
from .core import Loi, bay_gio, bo_dau, chen, chuoi, cong_ngay, doc_int, doc_ngay, hom_nay, nhat_ky, one, rows, sua

MUC = ('Chưa biết', 'Biết', 'Tự làm được', 'Làm tốt', 'Dạy được người khác')
HUONG = {'tu_lam': 'Tự kèm trong lúc làm', 'dao_tao': 'Đào tạo', 'tuyen': 'Tuyển thêm', 'thue': 'Thuê ngoài'}
# Có tay nghề mà không ra việc thì vướng ở đây, đừng chấm thành kém. Trống là do chưa biết làm
CHAN = {'gio': 'Không đủ giờ', 'quyen': 'Thiếu quyền, tài khoản', 'cong_cu': 'Thiếu công cụ', 'brief': 'Đề bài không rõ'}
BEN = {'dt': 'Đội của khách', 'u': 'Đội mình'}
MANG = ('Chiến lược', 'Nội dung', 'Thiết kế', 'Video', 'Quảng cáo', 'Website, SEO', 'Dữ liệu', 'Bán hàng', 'Sự kiện, PR', 'Quản lý dự án', 'AI')
# Khung mẫu bấm để lấy. Mức cần chỉ là gợi ý, sửa được trước khi lưu
KHUNG_MAU = [('Nghiên cứu khách hàng, thị trường', 'Chiến lược', 3), ('Định vị, thông điệp', 'Chiến lược', 3), ('Lập kế hoạch, chia ngân sách', 'Chiến lược', 3), ('Hiểu sản phẩm và nghề của khách', 'Nội dung', 3), ('Viết bài, biên tập', 'Nội dung', 3),
             ('Thiết kế hình ảnh', 'Thiết kế', 3), ('Quay, dựng video', 'Video', 2), ('Chạy quảng cáo', 'Quảng cáo', 3), ('SEO, quản trị website', 'Website, SEO', 2), ('Đo lường, đọc số liệu', 'Dữ liệu', 3),
             ('Theo dõi khách tiềm năng, phối hợp bán hàng', 'Bán hàng', 2), ('Tổ chức sự kiện, PR', 'Sự kiện, PR', 2), ('Điều phối dự án, làm việc với khách', 'Quản lý dự án', 3), ('Dùng AI trong công việc', 'AI', 2)]
KHOA = '_dv_khung_nl'
TU_LAM = 2      # từ mức này mới thay được cho người khác: chỉ một người như vậy là phụ thuộc một người
CU_NGAY = 180   # đánh giá cũ hơn ngần này ngày thì nhắc xem lại
LS = 'nl_'  # loại nhật ký của kỹ năng đã bỏ đánh giá, kèm u hoặc dt, gắn với người thay vì dòng đánh giá
TOI_DA = 40     # kỹ năng trong khung
CON_LAM = "((loai='u' AND ai IN(SELECT id FROM users WHERE active=1)) OR (loai='dt' AND ai IN(SELECT id FROM dv_dt WHERE bo=0)))"


# ---------- Khung kỹ năng ----------
def khung(db):
    """{luc, ds: [{ten, mang, can}]}. Chưa chọn khung thì ds rỗng."""
    r = db.execute('SELECT value FROM settings WHERE key=?', (KHOA,)).fetchone()
    return json.loads(r[0]) if r else {'luc': '', 'mau': 0, 'ds': []}


def ghi_khung(db, ds, mau=0):
    db.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (KHOA, json.dumps({'luc': bay_gio(), 'mau': mau, 'ds': ds}, ensure_ascii=False)))


def _doc_khung(vao):
    if not isinstance(vao, list) or not vao or len(vao) > TOI_DA or not all(isinstance(v, dict) for v in vao):
        raise Loi(f'Khung cần từ 1 tới {TOI_DA} kỹ năng')
    ds, co = [], set()
    for v in vao:
        d = dict(ten=chuoi(v.get('ten'), 80), mang=chuoi(v.get('mang'), 40), can=doc_int(v.get('can'), 'Mức dự án cần', 1, 4))
        if not d['ten']:
            raise Loi('Có dòng chưa ghi tên kỹ năng')
        if not d['mang']:
            raise Loi(f"{d['ten']}: chọn mảng")
        if bo_dau(d['ten']) in co:
            raise Loi(f"{d['ten']} có hai lần trong khung")
        co.add(bo_dau(d['ten']))
        ds.append(d)
    return ds


def luu_khung(x, b):
    """{luc, ds: [{ten, mang, can, cu?}]}. cu: tên cũ khi đổi tên, để điểm đã chấm đi theo tên mới. Bỏ một kỹ năng thì điểm cũ vẫn giữ, thêm lại đúng tên là hiện lại."""
    db, k = x.db, khung(x.db)
    if chuoi(b.get('luc'), 30) != k['luc']:
        raise Loi('Khung kỹ năng vừa được người khác sửa. Mở lại để xem bản mới', 409)
    ds = _doc_khung(b.get('ds'))
    cu_co = {v['ten'] for v in k['ds']}
    doi = [(d['ten'], c) for d, c in zip(ds, (chuoi(v.get('cu'), 80) for v in b['ds'])) if c in cu_co and c != d['ten']]
    giu = {d['ten'] for d in ds} & cu_co
    if any(moi in cu_co or cu in giu for moi, cu in doi):
        raise Loi('Tên mới đang là một kỹ năng khác trong khung. Lưu việc bỏ kỹ năng đó trước, rồi đổi tên')
    for moi, cu in doi:  # người đã có điểm ở tên mới từ khung cũ hơn thì giữ dòng đó, không đè
        db.execute('UPDATE OR IGNORE dv_nl SET ky_nang=? WHERE ky_nang=?', (moi, cu))
    ghi_khung(db, ds)
    nhat_ky(db, x.user['id'], 'Sửa khung kỹ năng', f'{len(ds)} kỹ năng')


# ---------- Đánh giá từng người ----------
def nguoi(db, loai, ai):
    """Người được đánh giá, còn làm trong dự án."""
    if not isinstance(loai, str) or loai not in BEN:
        raise Loi('Chọn đội của khách hoặc đội mình')
    i = doc_int(ai, 'Người được đánh giá')
    r = one(db.execute("SELECT id,name ten,'' chuc,role vai FROM users WHERE id=? AND active=1" if loai == 'u' else 'SELECT id,ten,chuc,vai FROM dv_dt WHERE id=? AND bo=0', (i,)))
    if not r:
        raise Loi('Người này không còn trong dự án', 404)
    return r


def _doc_dong(v, ten_co):
    """ten_co: {kỹ năng: mức dự án cần}. Không gửi mức cần cho người này thì lấy mức của khung."""
    if not isinstance(v, dict) or not isinstance(v.get('ky_nang'), str) or v['ky_nang'] not in ten_co:
        raise Loi('Kỹ năng này không còn trong khung. Mở lại để xem bản mới', 409)
    kn = v['ky_nang']
    if v.get('muc') in (None, ''):
        return kn, None
    d = dict(muc=doc_int(v['muc'], f'{kn}: mức hiện có', 0, 4), can=doc_int(ten_co[kn] if v.get('can') in (None, '') else v['can'], f'{kn}: mức cần', 0, 4), bang=chuoi(v.get('bang'), 1000),
             huong=M.doc_chon(v.get('huong') or '', ('', *HUONG), f'{kn}: hướng xử lý'), chan=M.doc_chon(v.get('chan') or '', ('', *CHAN), f'{kn}: vướng ở đâu'))
    if d['muc'] < d['can'] and len(d['bang']) < 5:
        raise Loi(f'{kn}: chấm dưới mức cần thì phải ghi bằng chứng, ví dụ bài nào, việc nào')
    if d['muc'] >= d['can']:
        d['huong'] = ''
    return kn, d


def luu(x, b):
    """{loai: dt|u, ai, ngay, xn, het, ds: [{ky_nang, muc, can, bang, huong, chan, updated}]}. muc trống là bỏ đánh giá, lịch sử chấm vẫn giữ. xn: người phía khách cùng xác nhận.
    het: đã xem lại cả bảng, ghi ngày mới cho mọi dòng gửi lên. Trả số dòng đổi."""
    db, uid, vao = x.db, x.user['id'], b.get('ds')
    ng, ngay = nguoi(db, b.get('loai'), b.get('ai')), doc_ngay(b.get('ngay') or hom_nay(), 'Ngày đánh giá')
    if ngay > hom_nay():
        raise Loi('Ngày đánh giá không được ở tương lai')
    if not isinstance(vao, list) or not vao or len(vao) > TOI_DA:
        raise Loi('Chưa có kỹ năng nào để lưu')
    ten_co, luc, n, xn = {k['ten']: k['can'] for k in khung(db)['ds']}, bay_gio(), 0, chuoi(b.get('xn'), 80) if b['loai'] == 'dt' else ''
    dong = [(*_doc_dong(v, ten_co), v.get('updated')) for v in vao]
    if len({kn for kn, _, _ in dong}) != len(dong):
        raise Loi('Một kỹ năng được gửi hai lần')
    co = {r['ky_nang']: r for r in rows(db.execute('SELECT * FROM dv_nl WHERE loai=? AND ai=?', (b['loai'], ng['id'])))}
    if qua := next((kn for kn, _, ban in dong if (co[kn]['updated'] if kn in co else '') != (ban or '')), ''):
        raise Loi(f'{qua}: vừa được người khác đánh giá. Mở lại để xem bản mới', 409)
    for kn, d, _ in dong:
        cu = co.get(kn)
        if not d:
            if cu:
                if cu['mau']:  # dữ liệu mẫu thì dọn hẳn
                    db.execute("DELETE FROM dv_nk WHERE loai='nl' AND doi_id=?", (cu['id'],))
                else:  # lịch sử chuyển sang gắn với người: dòng đánh giá mất đi, mã của nó có thể được dùng lại
                    db.execute("UPDATE dv_nk SET loai=?,doi_id=? WHERE loai='nl' AND doi_id=?", (LS + b['loai'], ng['id'], cu['id']))
                    M.nk(db, LS + b['loai'], ng['id'], uid, f"{kn}: bỏ đánh giá, trước đó mức {cu['muc']}")
                db.execute('DELETE FROM dv_nl WHERE id=?', (cu['id'],))
                n += 1
            continue
        khac = not cu or any(d[k] != cu[k] for k in d)
        if not khac and not (b.get('het') is True and (ngay, xn or cu['xn']) != (cu['ngay'], cu['xn'])):
            continue
        d |= dict(boi=uid, ngay=ngay, updated=luc, mau=0, xn=xn or ('' if khac else cu['xn']))  # đổi điểm thì lời xác nhận cũ không còn giá trị
        i = cu['id'] if cu else chen(db, 'dv_nl', d | dict(loai=b['loai'], ai=ng['id'], ky_nang=kn))
        if cu:
            sua(db, 'dv_nl', i, d)
        M.nk(db, 'nl', i, uid, f"{kn}: chấm lần đầu, mức {d['muc']}" if not cu else f"{kn}: mức {cu['muc']} thành {d['muc']}" if d['muc'] != cu['muc'] else f"{kn}: xem lại, vẫn mức {d['muc']}", d['bang'])
        n += 1
    if n:
        nhat_ky(db, uid, 'Đánh giá năng lực', f"{ng['ten']}, {n} kỹ năng")  # nhật ký chung không ghi điểm
    return n


# ---------- Tính ----------
def diem(db):
    """Mọi đánh giá của người còn làm trong dự án."""
    return rows(db.execute(f"SELECT id,loai,ai,ky_nang,muc,can,huong,chan,xn,bang<>'' co_bang,ngay,boi,updated FROM dv_nl WHERE {CON_LAM}"))


def thue(db):
    """{mảng bỏ dấu: [tên đơn vị]} của các đơn vị đang thuê."""
    return {m: [r['ten'] for r in ds] for m, ds in don_vi(db).items()}


def don_vi(db):
    """{mảng bỏ dấu: [{id, ten}]} của các đơn vị đang thuê và còn hạn."""
    ra = {}
    for r in rows(db.execute("SELECT id,ten,mang FROM dv_ag WHERE bo=0 AND tt=1 AND mang<>'' AND (den='' OR den>=?) ORDER BY ten LIMIT 300", (hom_nay(),))):
        ra.setdefault(bo_dau(r.pop('mang')), []).append(r)
    return ra


def xep(can, muc, co_thue):
    """Tình trạng một kỹ năng. chua: chưa ai được đánh giá, khác hẳn với trong: đã đánh giá mà không ai đạt."""
    if (max(muc) if muc else -1) < can:
        return 'thue' if co_thue else 'trong' if muc else 'chua'
    return 'mot' if sum(m >= TU_LAM for m in muc) == 1 and not co_thue else 'du'


def ca_du_an(db):
    """[{ten, mang, can, dt {so, cao, lam}, u {...}, thue [tên], tt, thieu, huong {hướng: số người}}] theo khung."""
    theo, ag, ra = {}, thue(db), []
    for r in diem(db):
        theo.setdefault(r['ky_nang'], []).append(r)

    def gom(m):
        return {'so': len(m), 'cao': max(m) if m else None, 'lam': sum(i >= TU_LAM for i in m)}
    for k in khung(db)['ds']:
        ds, h = theo.get(k['ten'], []), {}
        for r in ds:
            if r['muc'] < r['can'] and r['huong']:
                h[r['huong']] = h.get(r['huong'], 0) + 1
        t = ag.get(bo_dau(k['mang']), [])
        ra.append(k | {b: gom([r['muc'] for r in ds if r['loai'] == b]) for b in BEN} | {'thue': t, 'tt': xep(k['can'], [r['muc'] for r in ds], bool(t)), 'huong': h, 'thieu': sum(r['muc'] < r['can'] for r in ds)})
    return ra


def diem_mu(db):
    """[{muc, chu, duong}] cho Tổng quan. Không nêu tên người, không nêu điểm. Chỉ đưa cho người có quyền nguon-luc."""
    from . import dv_ag
    ds, ra = ca_du_an(db), []

    def noi(muc, chu, tab='da', tt=''):
        ra.append(dict(muc=muc, chu=chu, duong=f'#nguon-luc?tab={tab}' + (f'&tt={tt}' if tt else '')))
    if not ds:
        noi('cam', 'Chưa chọn khung kỹ năng dự án cần, nên chưa biết đang thiếu người ở đâu')
    for tt, muc, cau in (('trong', 'do', 'Không ai hai bên đạt mức cần'), ('mot', 'cam', 'Chỉ một người làm được, nghỉ là dừng'), ('chua', 'cam', 'Chưa đánh giá ai')):
        if a := [k['ten'] for k in ds if k['tt'] == tt]:
            noi(muc, f"{cau}: {', '.join(a[:3])}" + (f' và {len(a) - 3} kỹ năng khác' if len(a) > 3 else ''), tt=tt)
    r = one(db.execute(f"""SELECT COALESCE(SUM(muc<can AND huong=''),0) khong, COALESCE(SUM(ngay<?),0) cu, COALESCE(SUM(loai='dt' AND muc<can AND xn=''),0) xn, COALESCE(SUM(muc>=3 AND bang=''),0) bang
        FROM dv_nl WHERE {CON_LAM} AND ky_nang IN(SELECT value FROM json_each(?))""", (cong_ngay(hom_nay(), -CU_NGAY), json.dumps([k['ten'] for k in ds]))))  # kỹ năng đã bỏ khỏi khung thì thôi nhắc
    for so, cau, tab in ((r['khong'], 'chỗ dưới mức cần chưa chọn hướng xử lý', 'dt'), (r['xn'], 'điểm thấp của người phía khách chưa có ai bên khách cùng xác nhận', 'dt'), (r['bang'], 'điểm từ mức 3 mà chưa ghi bằng chứng', 'u'), (r['cu'], f'đánh giá đã quá {CU_NGAY} ngày, cần xem lại', 'dt')):
        if so:
            noi('cam', f'{so} {cau}', tab)
    return ra + dv_ag.diem_mu(db)
