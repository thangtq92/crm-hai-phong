"""Phòng Media, kịch bản: bảng phân cảnh từng bản mở đầu (A, B, C...), chấm tự động, gửi duyệt, duyệt.
Kịch bản đã duyệt mà sửa thì quay về chờ duyệt, để thứ đem đi dựng luôn đúng là thứ đã duyệt."""
import json

from . import media_mau, media_nghe, media_soi, quyen
from . import media as M
from .core import Loi, bay_gio, chen, chuoi, doc_int, nhat_ky, one, rows, sua

NHAP, CHO, DUYET = range(3)
TT = ['Đang viết', 'Chờ duyệt', 'Đã duyệt']
BAN = 'ABCDE'
CANH_TOI_DA = 60
O_CHU = (('hinh', 1000), ('loi', 1500), ('chu', 500), ('am', 300), ('lieu', 300), ('meo', 300))


def doc_canh(ds, giay_cao=3600):
    """Kiểm bảng phân cảnh: [{tu, den, hinh, loi, chu, am, lieu, vai, vi_tri, meo}], theo thứ tự thời gian."""
    if not isinstance(ds, list) or len(ds) > CANH_TOI_DA:
        raise Loi(f'Kịch bản tối đa {CANH_TOI_DA} cảnh')
    ra, truoc = [], 0
    for i, c in enumerate(ds, 1):
        if not isinstance(c, dict):
            raise Loi('Bảng phân cảnh chưa đúng')
        gio = []
        for k in ('tu', 'den'):
            try:
                v = round(float(str(c.get(k) if c.get(k) not in (None, '') else 'x').replace(',', '.')), 1)
            except ValueError:
                raise Loi(f'Cảnh {i}: ghi giây bắt đầu và kết thúc bằng số') from None
            if not 0 <= v <= giay_cao:
                raise Loi(f'Cảnh {i}: giây phải từ 0 đến {giay_cao}')
            gio.append(v)
        if gio[1] <= gio[0]:
            raise Loi(f'Cảnh {i}: giây kết thúc phải lớn hơn giây bắt đầu')
        if gio[0] < truoc - .05:
            raise Loi(f'Cảnh {i} bắt đầu trước khi cảnh {i - 1} kết thúc')
        truoc = gio[1]
        ra.append(dict(tu=gio[0], den=gio[1], **{k: chuoi(c.get(k), dai) for k, dai in O_CHU}, vai=M.khoa_trong(c.get('vai'), media_soi.CHANG, 'Chặng'), vi_tri=c.get('vi_tri') if c.get('vi_tri') in ('tren', 'giua', 'duoi') else ''))
    return ra


def cham(db, b, canh):
    """Chấm một bảng phân cảnh theo đề bài b: câu cấm của dự án, vùng an toàn, tốc độ đọc, trùng lời với mẫu tham chiếu."""
    return media_soi.cham(canh, M.bai_dict(b), M.cau_cam(db), [m['loi'] for m in media_mau.cua_bai(db, b['id']) if m['loi'] and m['cua'] != 'minh'])


def cua(db, bai_id):
    ds = rows(db.execute('SELECT * FROM md_kb WHERE bai_id=? ORDER BY ban', (bai_id,)))
    for k in ds:
        k['canh'], k['loi'] = json.loads(k['canh']), json.loads(k['loi'])
    return ds


def lay(x, id_):
    """(kịch bản, video) người này được sửa."""
    k = one(x.db.execute('SELECT * FROM md_kb WHERE id=?', (doc_int(id_, 'Mã kịch bản'),)))
    if not k:
        raise Loi('Không có kịch bản này', 404)
    return k, M.lay_sua(x, k['bai_id'])


def _ghi(db, b, ban, canh, uid, cu=None, ten='', mo=''):
    kq = cham(db, b, canh)
    d = dict(ten=chuoi(ten, 120), mo=M.khoa_trong(mo, M.MO_DAU, 'Kiểu mở đầu'), canh=json.dumps(canh, ensure_ascii=False), diem=kq['diem'], dat=int(kq['dat']), loi=json.dumps(kq['loi'], ensure_ascii=False), updated=bay_gio())
    if cu:
        sua(db, 'md_kb', cu['id'], d | dict(v=cu['v'] + 1))
        return cu['id']
    return chen(db, 'md_kb', d | dict(bai_id=b['id'], ban=ban, boi=uid, created=bay_gio()))


def _ban_moi(db, bai_id):
    co = {r[0] for r in db.execute('SELECT ban FROM md_kb WHERE bai_id=?', (bai_id,))}
    con = [c for c in BAN if c not in co]
    if not con:
        raise Loi(f'Mỗi video tối đa {len(BAN)} bản kịch bản')
    return con[0]


def tao(x, b):
    """{id: mã video, kieu: 'khung' dựng khung theo dạng đã chọn | 'chep' chép từ bản tu để đổi mở đầu, tu}. Trả mã kịch bản."""
    v, db = M.lay_sua(x, b.get('id')), x.db
    if v['buoc'] >= M.LAM:
        raise Loi('Kịch bản của video này đã duyệt. Mở lại kịch bản rồi hãy thêm bản mới', 409)
    if v['buoc'] == M.DE:
        from . import media_bai
        v = media_bai.sang_kich_ban(db, v, x.user['id'])
    ban = _ban_moi(db, v['id'])
    if b.get('kieu') == 'chep':
        goc = one(db.execute('SELECT * FROM md_kb WHERE id=? AND bai_id=?', (doc_int(b.get('tu'), 'Mã kịch bản'), v['id'])))
        if not goc:
            raise Loi('Không thấy kịch bản gốc để chép', 404)
        canh = json.loads(goc['canh'])
        if canh:
            canh[0].update(hinh='', loi='', chu='')
    else:
        co = dien_san(v)
        canh = [dict(tu=k['tu'], den=k['den'], hinh='', loi=co.pop(k['vai'], ''), chu='', am='', lieu='', vai=k['vai'], vi_tri='', meo=chuoi(f"{k['viec']}. {k['meo']}", 300)) for k in media_nghe.khung(v['dang'], v['giay'], M.rieng())]
    i = _ghi(db, v, ban, canh, x.user['id'])
    M.nk(db, v['id'], x.user['id'], f'Thêm kịch bản {ban}')
    return i


def dien_san(v):
    """Lời nháp cho từng chặng, lấy đúng chữ trong đề bài, không thêm ý nào. Người viết sửa lại thành lời nói."""
    keu = {'tin_nhan': 'Nhắn tin để được tư vấn', 'don_hang': 'Bấm vào giỏ hàng hoặc nhắn tin để đặt', 'khach_dn': 'Để lại thông tin, đội tư vấn gọi lại', 'nhan_biet': 'Theo dõi trang để xem tiếp', 'huong_dan': 'Lưu video lại để làm theo'}
    return {k: c for k, c in (('mo', v['noi_dau']), ('giai_phap', v['thong_diep']), ('bang_chung', v['bang_chung']), ('keu_goi', keu.get(v['muc_tieu'], ''))) if c}


def tu_ket_qua(db, b, ds, uid):
    """Nhận các bản kịch bản AI viết, hoặc dán từ Claude về. ds: [{ten, canh}]. Bản đang trống thì điền vào, còn lại thêm bản mới. Trả số bản đã nhận."""
    trong_ = [k for k in cua(db, b['id']) if k['tt'] == NHAP and not any(c['loi'] or c['hinh'] or c['chu'] for c in k['canh'])]
    so = 0
    for k in ds[:len(BAN)]:
        canh = doc_canh(k['canh'])
        if trong_:
            cu = trong_.pop(0)
            _ghi(db, b, cu['ban'], canh, uid, cu, k.get('ten') or cu['ten'], cu['mo'])
        else:
            try:
                ban = _ban_moi(db, b['id'])
            except Loi:
                break  # đủ số bản rồi thì thôi, không bỏ mất phần đã nhận
            _ghi(db, b, ban, canh, uid, ten=k.get('ten') or '')
        so += 1
    return so


def luu(x, b):
    """{id, v, canh, ten, mo}. Trả {diem, dat, loi, v}. Bản đang chờ duyệt hoặc đã duyệt mà đổi nội dung thì quay về chờ duyệt."""
    k, v = lay(x, b.get('id'))
    M.khop_ban(k, b, 'Kịch bản')
    db, uid = x.db, x.user['id']
    if v['buoc'] >= M.XEM:
        raise Loi('Video đã dựng theo kịch bản này. Muốn đổi thì bấm Yêu cầu sửa ở phiên bản video, hoặc Nhân bản thành video mới', 409)
    canh = doc_canh(b.get('canh'))
    doi = canh != json.loads(k['canh'])
    _ghi(db, v, k['ban'], canh, uid, k, b.get('ten', k['ten']), b.get('mo', k['mo']))
    if doi and k['tt'] == DUYET:
        sua(db, 'md_kb', k['id'], dict(tt=CHO, duyet_boi=None, duyet_luc=''))
        db.execute(f"UPDATE md_lenh SET tt='huy',bao='Kịch bản đã sửa sau khi duyệt',updated=? WHERE kb_id=? AND tt IN({','.join('?' * len(M.DANG_CHAY))})", (bay_gio(), k['id'], *M.DANG_CHAY))
        M.dat(db, v, dict(buoc=M.DKB), uid, f"Sửa kịch bản {k['ban']} sau khi duyệt", 'Quay về chờ duyệt, lệnh làm video cũ đã hủy')
    m = one(db.execute('SELECT diem,dat,loi,v,tt FROM md_kb WHERE id=?', (k['id'],)))
    return {**m, 'loi': json.loads(m['loi'])}


def bo(x, b):
    k, v = lay(x, b.get('id'))
    if k['tt'] == DUYET or v['buoc'] >= M.LAM:
        raise Loi('Kịch bản đã duyệt thì không xóa', 409)
    if k['tt'] == CHO and v['buoc'] == M.DKB and sum(i['tt'] == CHO for i in cua(x.db, v['id'])) < 2:
        raise Loi('Đây là kịch bản cuối cùng đang chờ duyệt. Mở lại kịch bản rồi mới xóa', 409)  # xóa thì video kẹt ở cột chờ duyệt mà không còn gì để duyệt
    x.db.execute('DELETE FROM md_kb WHERE id=?', (k['id'],))
    M.nk(x.db, v['id'], x.user['id'], f"Xóa kịch bản {k['ban']}")


def tu_lam(x, boi, v):
    """Người này đang duyệt việc mình làm trong khi còn người khác duyệt được. Kịch bản và video dùng chung. boi: người làm ra bản này. v: video, người tạo và người đang giữ cũng là người làm.
    Quản lý dự án thì được. Mọi người duyệt đều là người làm thì chỉ người làm ra bản này không được, để không ai bị kẹt."""
    uid, lam = x.user['id'], {boi, v['boi'], v['giu_id']}
    if uid not in lam or x.user['role'] == 'quanly':
        return False
    duyet = quyen.nguoi_that(x.db, M.DUYET)
    return bool(duyet - lam) or uid == boi and bool(duyet - {uid})


def gui(x, b):
    """{id: mã video}: gửi mọi bản đang viết đi duyệt. Còn lỗi đỏ thì chặn."""
    v, db = M.lay_sua(x, b.get('id')), x.db
    if v['buoc'] not in (M.KB, M.DKB):
        raise Loi('Video đang không ở bước Kịch bản', 409)
    ds = [k for k in cua(db, v['id']) if k['tt'] == NHAP]
    if not ds:
        raise Loi('Chưa có kịch bản nào đang viết để gửi duyệt')
    for k in ds:
        if not any(c['loi'] or c['chu'] for c in k['canh']):
            raise Loi(f"Kịch bản {k['ban']} chưa có lời hoặc chữ nào")
        do = [e for e in k['loi'] if e['muc'] == 'do']
        if do:
            raise Loi(f"Kịch bản {k['ban']} còn {len(do)} lỗi phải sửa: {do[0]['chu']}")
    db.execute(f'UPDATE md_kb SET tt={CHO},tra=\'\',updated=? WHERE bai_id=? AND tt={NHAP}', (bay_gio(), v['id']))
    M.dat(db, v, dict(buoc=M.DKB, tra=''), x.user['id'], 'Gửi duyệt kịch bản', ', '.join(f"Bản {k['ban']}" for k in ds))


def duyet(x, b):
    """{id: mã kịch bản, dong_y, ly_do}. Người có quyền duyệt. Người viết, người tạo, người đang giữ video không tự duyệt, trừ Quản lý dự án hoặc khi không còn ai khác duyệt được."""
    k, v = lay(x, b.get('id'))
    db, uid = x.db, x.user['id']
    if v['buoc'] not in (M.DKB, M.LAM) or k['tt'] == NHAP:
        raise Loi('Kịch bản này chưa được gửi duyệt', 409)
    if b.get('dong_y'):
        if k['tt'] == DUYET:
            return
        if tu_lam(x, k['boi'], v):
            raise Loi('Người viết, người tạo và người đang giữ video không tự duyệt kịch bản của mình. Nhờ người duyệt khác', 403)
        kq = cham(db, v, json.loads(k['canh']))  # chấm lại lúc duyệt: câu cấm có thể vừa được thêm
        if not kq['dat']:
            do = next(e for e in kq['loi'] if e['muc'] == 'do')
            raise Loi(f"Kịch bản {k['ban']} còn lỗi phải sửa: {do['chu']}")
        sua(db, 'md_kb', k['id'], dict(tt=DUYET, duyet_boi=uid, duyet_luc=bay_gio(), tra='', diem=kq['diem'], loi=json.dumps(kq['loi'], ensure_ascii=False)))
        M.dat(db, v, dict(buoc=M.LAM, tra=''), uid, f"Duyệt kịch bản {k['ban']}")
        nhat_ky(db, uid, 'Duyệt kịch bản video', f"{v['ten']}, bản {k['ban']}")
        from . import media_noi
        return media_noi.sau_kich_ban(x, v, k['id'])
    ly_do = chuoi(b.get('ly_do'), 500)
    if len(ly_do) < 5:
        raise Loi('Ghi rõ cần sửa gì để người viết biết')
    if v['buoc'] == M.LAM:
        raise Loi('Video đang được làm theo kịch bản đã duyệt. Mở lại kịch bản nếu muốn sửa', 409)
    sua(db, 'md_kb', k['id'], dict(tt=NHAP, tra=ly_do, updated=bay_gio()))
    con = db.execute(f'SELECT 1 FROM md_kb WHERE bai_id=? AND tt={CHO}', (v['id'],)).fetchone()
    M.dat(db, v, dict(tra=ly_do, **({} if con else {'buoc': M.KB})), uid, f"Trả kịch bản {k['ban']}", ly_do)


def mo_lai(x, b):
    """{id: mã video}: đang làm mà cần sửa kịch bản. Lệnh đang chờ bị hủy, kịch bản về bước viết."""
    v, db = M.lay_sua(x, b.get('id')), x.db
    if v['buoc'] not in (M.DKB, M.LAM):
        raise Loi('Chỉ mở lại được kịch bản đang chờ duyệt hoặc vừa duyệt', 409)
    if v['buoc'] == M.LAM and not x.co(M.DUYET):
        raise Loi('Kịch bản đã duyệt, người duyệt mới mở lại được', 403)
    if db.execute("SELECT 1 FROM md_lenh WHERE bai_id=? AND tt='dang_lam' AND tu=0", (v['id'],)).fetchone():
        raise Loi('Trạm đang làm video này. Hủy lệnh đang làm trước rồi mở lại', 409)
    db.execute(f'UPDATE md_kb SET tt={NHAP},duyet_boi=NULL,duyet_luc=\'\' WHERE bai_id=?', (v['id'],))
    db.execute("UPDATE md_lenh SET tt='huy',updated=? WHERE bai_id=? AND (tt IN('cho_duyet_chi','cho_tram') OR tt='dang_lam' AND tu=1)", (bay_gio(), v['id']))
    M.dat(db, v, dict(buoc=M.KB), x.user['id'], 'Mở lại kịch bản')
