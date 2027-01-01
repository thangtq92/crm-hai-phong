"""Trung tâm giao việc sang Trợ lý chuyên môn: POST, GET /noi-bo/dv/tro-ly và GET /noi-bo/dv/tro-ly/o. Khai ở loi/GIAO-KEO.md, mục Nội bộ.

Đường nội bộ không qua @route nên phải tự kiểm quyền người đứng tên (M.nguoi_goi). Trung tâm lo phần ai được giao, việc đã duyệt chưa; ở đây không tin điều đó, vẫn kiểm theo vai của người ấy trong dự án.
Chống trùng theo ma_gui ở bảng dv_tc_yc, giữ lâu dài vì việc có khi vài tuần mới được hỏi lại. Chỉ trả trạng thái, không trả nội dung bài."""
import hashlib
import json
import re

from . import dv_ap, dv_mkt as M, dv_tc as T, dv_tc_bang as B, dv_tc_chuoi as CH, dv_tc_lenh as L, dv_tc_luot as LU, dv_tc_mo, dv_tc_cong as C, media, media_bai
from .core import Loi, bay_gio, chen, one, rows

MA = re.compile(r'yc-\d{1,12}')
AP = {v[1]: k for k, v in dv_ap.LOAI.items()}  # mã skill thợ -> loại ấn phẩm: các vai này làm ra sản phẩm nên đi Xưởng ấn phẩm
VIDEO = {'media-truong', 'media-bien-kich', 'media-dao-dien', 'media-canh-ai', 'media-am-thanh', 'media-dung-phim', 'media-qc-video', 'mkt-video'}  # việc về một video cụ thể: kèm một đề bài nháp ở Phòng Media
QUYEN = ('lich-noi-dung', 'ghi')
HOI = 50  # số ma_gui tối đa một lần hỏi


def _ma(v):
    if not isinstance(v, str) or not MA.fullmatch(v):
        raise Loi('Mã gửi phải có dạng yc-<số>')
    return v


def _vai(db, skill):
    s = one(db.execute('SELECT * FROM dv_tc_skill WHERE ma=? AND bat=1', (T.doc_ma(skill, 'Mã vai'),)))
    if not s:
        raise Loi('Dự án chưa có vai này, hoặc đang tắt. Quản lý dự án vào Trợ lý chuyên môn, Kho bối cảnh, bấm Nhập gói', 404)
    return s


def _can(skill):
    return (*QUYEN, media.GHI) if skill in VIDEO else QUYEN


def _doc(b):
    """Kiểm dạng gói gửi sang -> (mã gửi, mã vai, đề bài, đầu vào, chạy chuỗi)."""
    ma, skill, de, o, chuoi = _ma(b.get('ma_gui')), T.doc_ma(b.get('skill'), 'Mã vai'), T.doc_dai(b.get('de'), 'Đề bài', 4000), b.get('o') or {}, b.get('chuoi', False)
    if not de:
        raise Loi('Thiếu đề bài')
    if not isinstance(o, dict) or not all(isinstance(v, str) for v in o.values()) or not isinstance(chuoi, bool):
        raise Loi('Dữ liệu gửi sang chưa đúng')
    return ma, skill, de, o, chuoi


def mo(db, b, q):
    """POST {nguoi_id: mã người trong dự án này, ma_gui: 'yc-<số>', skill, de, o: {ô: chữ}, chuoi} -> {id, loai: luot|ap|video, duong, cong, chuoi}.
    Gửi lại cùng ma_gui thì trả đúng bản ghi cũ; cùng mã mà khác người, khác nội dung thì 409. Gọi khi đang giữ khóa ghi nên hai lượt song song xếp hàng; khóa chính của dv_tc_yc chặn lần nữa."""
    ma, skill, de, o, chuoi = _doc(b)
    x = M.nguoi_goi(db, b.get('nguoi_id'), *_can(skill))  # trước khi tra bản cũ: người không đủ quyền thì không được biết mã đã mở hay chưa
    bam = hashlib.sha256(json.dumps([x.user['id'], skill, de, o, chuoi], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    if cu := one(db.execute('SELECT bam,kq FROM dv_tc_yc WHERE ma_gui=?', (ma,))):
        if cu['bam'] != bam:
            raise Loi('Mã này đã mở cho người khác hoặc với đề bài khác. Tạo yêu cầu mới, không sửa đề của việc đã giao', 409)
        return json.loads(cu['kq'])
    sk, chuoi = _vai(db, skill), bool(chuoi and B.cua(skill) and skill not in AP)  # vai không mở đầu chuỗi nào thì chạy một lượt, trả chuoi: 0
    dau = sk
    if chuoi:
        loai, bat, co, _ = CH.chuan_bi(db, skill, o)
        dau = co[B.CHUOI[loai]['buoc'][bat][0]]
    if t := [v['ten'] for v in CH.thieu(dau, o)]:
        raise Loi(f"Còn thiếu: {', '.join(t)}", thieu=t)
    d, cid, loai = dict(skill=skill, de=de, dau_vao=o, **_cong(db)), None, 'luot'
    if skill in AP:
        i, loai = dv_ap.dat(x, dict(loai=AP[skill], ten=de.splitlines()[0][:150], de=de, dau_vao=o))['luot_id'], 'ap'
    elif chuoi:
        r = CH.mo(x, d)
        i, cid = r['id'], r['chuoi']
    else:
        i = LU.tao(x, d)['id']
    if skill in VIDEO:
        loai = 'video'
        _de_bai(x, de, i)
    kq = dict(id=i, loai=loai, duong=_duong(i), cong=_ten_cong(db.execute('SELECT cong_lam FROM dv_tc_luot WHERE id=?', (i,)).fetchone()[0]), chuoi=cid or 0)
    chen(db, 'dv_tc_yc', dict(ma_gui=ma, bam=bam, luot_id=i, chuoi_id=cid, kq=T.gon(kq), luc=bay_gio()))
    return kq


def _cong(db):
    """Như màn chọn sẵn: khóa API trước; phiên Claude chỉ khi CRM tự mở phiên được, không thì để chép tay cho khỏi chờ mãi."""
    m = C.mac_dinh(db)
    return {'cong_' + k: v if v in C.API else 'chep' if dv_tc_mo.ly_do(db) else 'phien' for k, v in m.items()}


def _ten_cong(c):
    return 'api' if c in C.API else c


def _duong(i):
    return f'#tro-ly-cm?id={i}'


def _de_bai(x, de, lid):
    """Đề bài nháp ở Phòng Media. Chỉ có tên và lời giao; người làm điền tiếp, CRM không tự đoán khách, thông điệp, kênh."""
    i = media_bai.luu(x, dict(ten=de.splitlines()[0][:200]))
    chen(x.db, 'md_ngu_canh', dict(bai_id=i, nguon='tro_ly', ma=str(lid), ten='Lời giao việc', nd=de, boi=x.user['id'], luc=bay_gio()))
    media.nk(x.db, i, x.user['id'], 'Mở từ việc giao ở Trung tâm', f'Trợ lý chuyên môn, lượt {lid}')


# ---------- Hỏi trạng thái ----------
def trang_thai(db, b, q):
    """GET ?ma_gui=yc-1,yc-2 (tối đa 50) -> {ds: [{ma_gui, id, tt, buoc, tong_buoc, xong_buoc, ly, duong}]}. Mã chưa mở việc nào thì không có trong danh sách."""
    ma = [_ma(m) for m in dict.fromkeys(str(q.get('ma_gui') or '').split(',')) if m]
    if not ma or len(ma) > HOI:
        raise Loi(f'Gửi từ 1 tới {HOI} mã')
    ds = rows(db.execute("""SELECT y.ma_gui,y.chuoi_id,c.loai,c.dau,c.buoc,c.tt ctt,c.ly,l.id,l.tt,l.vong,COALESCE(s.ten,'') ten FROM dv_tc_yc y LEFT JOIN dv_tc_chuoi c ON c.id=y.chuoi_id
        JOIN dv_tc_luot l ON l.id=COALESCE(c.luot_id,y.luot_id) LEFT JOIN dv_tc_skill s ON s.id=l.skill_id WHERE y.ma_gui IN(SELECT value FROM json_each(?)) ORDER BY y.luc,y.ma_gui""", (json.dumps(ma),)))
    bs = {}
    for r in rows(db.execute('SELECT b.luot_id,b.k,b.cong,b.tt,b.loi,b.thu_luc FROM dv_tc_buoc b JOIN dv_tc_luot l ON l.id=b.luot_id AND l.vong=b.vong WHERE l.id IN(SELECT value FROM json_each(?)) ORDER BY b.id', (json.dumps([r['id'] for r in ds]),))):
        bs.setdefault(r['luot_id'], []).append(r)
    return {'ds': [_mot(r, bs.get(r['id'], [])) for r in ds]}


def _mot(r, bs):
    buoc = B.CHUOI[r['loai']]['buoc'] if r['chuoi_id'] else ()
    tt, ly = _tt(r, bs)
    qua = r['tt'] in ('dat', 'qua')
    return dict(ma_gui=r['ma_gui'], id=r['id'], tt=tt, buoc=buoc[r['buoc']][1] if buoc else r['ten'], tong_buoc=len(buoc) - r['dau'] if buoc else 1, xong_buoc=(r['buoc'] - r['dau'] if buoc else 0) + qua, ly=ly[:300], duong=_duong(r['id']))


def _tt(r, bs):
    hong = [b for b in bs if b['tt'] == 'hong']
    if r['chuoi_id'] and r['ctt'] == 'xong' and r['ly']:  # đã duyệt nhưng bài nháp chưa có
        return 'loi', r['ly']
    if r['chuoi_id'] and r['ctt'] == 'xong' or not r['chuoi_id'] and r['tt'] == 'dat':
        return 'dat', r['ly'] or ''
    if r['tt'] == 'huy' or r['ctt'] == 'dung' or r['tt'] in ('dat', 'qua'):  # dat, qua mà chuỗi chưa xong: đang kẹt giữa hai bước
        return 'dung', r['ly'] or 'Đã hủy'
    if r['tt'] == 'hong':
        cho = all(b['thu_luc'] for b in hong) and bool(hong)
        return 'lam' if cho else 'loi', next((b['loi'] for b in hong if cho or not b['thu_luc']), '')
    if r['tt'] == 'cho_duyet':
        return 'cho_duyet', r['ly'] or 'Chờ người duyệt'
    tay = r['tt'] == 'cho_ai' and next((b for b in bs if b['tt'] == 'cho' and b['k'] != 'may'), None)
    return ('chep', f"Chưa nối AI, chờ chép tay: {L.TEN[tay['k']]}") if tay and tay['cong'] == 'chep' else ('lam', '')


def o_can(db, b, q):
    """GET ?skill=&nguoi_id= -> {co, o: [{ma, ten, bat_buoc}]}. Vai Leader mở chuỗi: ô của bước đầu, rồi ô bắt buộc của các bước sau ghi là không bắt buộc, điền trước thì chuỗi khỏi dừng giữa chừng."""
    skill = T.doc_ma(q.get('skill'), 'Mã vai')
    M.nguoi_goi(db, q.get('nguoi_id'), *_can(skill))
    try:
        ds = [_vai(db, skill)]
        if skill in {c['truong'] for c in B.CHUOI.values()}:
            loai, bat, co, _ = CH.chuan_bi(db, skill, {})
            ds = [co[v[0]] for v in B.CHUOI[loai]['buoc'][bat:]]
    except Loi as e:
        if e.code != 404:
            raise
        return dict(co=False, o=[])
    return dict(co=True, o=[dict(ma=o['k'], ten=o['ten'], bat_buoc=o['bat_buoc']) for o in CH.o_chuoi(ds)])
