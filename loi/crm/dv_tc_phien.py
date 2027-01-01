"""Khóa riêng cho phiên Claude Code, Cowork lấy việc của Trợ lý chuyên môn. Mặc định chưa có khóa nghĩa là cổng đóng.

Khóa chỉ mở một đường /api/dv/tc/tu-xa: đọc lệnh của các bước đang chờ ở cổng phien, và gửi kết quả của đúng bước đó. Không đọc hay sửa được gì khác.
CRM chỉ giữ dấu băm; tạo khóa mới thì khóa cũ hỏng ngay; khóa có hạn; tạo, bỏ phải gõ lại mật khẩu. Kết quả gửi về đi qua đúng phép đọc của các cổng khác và vẫn chờ người duyệt."""
import datetime as dt
import hashlib
import json
import re
import secrets
import time

from . import core, dv_ap_goi_y as GY, dv_tc as T, dv_tc_chay as R, dv_tc_cong as C, dv_tc_lenh as L, dv_tc_mo
from .chong_don import ChongDon
from .core import Loi, bay_gio, doc_int, nhat_ky, one, rows
from .nguon import can_mk, goi_lich

O, DAU, HAN = 'dv_tc_phien', 'hpa_', 90  # ô trong settings, chữ đầu của khóa, số ngày dùng
MOI_LAN = 10  # số bước trả về mỗi lần hỏi
THAN = 600_000  # byte một kết quả gửi về
_DANG = re.compile(r'Bearer (' + DAU + r'[\w-]{43})', re.A)
_chan, _ghi_dung = ChongDon(Loi), [0.0]
SAI = 'Khóa chưa đúng hoặc đã hết hạn'


# ---------- Khóa ----------
def doc(db):
    r = db.execute('SELECT value FROM settings WHERE key=?', (O,)).fetchone()
    return json.loads(r[0]) if r else {}


def con_han(k):
    return bool(k) and bay_gio() < k['het']


def khop(db, tho):
    """tho: nguyên dòng Authorization. So dấu băm bằng phép so không lộ thời gian; chưa có khóa thì vẫn so với một dấu giả."""
    m, k = _DANG.fullmatch(str(tho or '')), doc(db)
    dung = secrets.compare_digest(hashlib.sha256((m[1] if m else '').encode()).hexdigest(), k.get('bam') or '0' * 64)
    return dung and bool(m) and con_han(k)


def chan_sai(db, tho, ip):
    """Sai khóa 401, dò nhiều 429. server.py gọi trước khi đọc một gói lớn của người lạ."""
    if not C.kho_that(db) or not khop(db, tho):
        _chan.qua(ip, 'sai', [(60, 10, 'Sai khóa nhiều lần, chờ một phút rồi thử lại')])
        raise Loi(SAI, 401)


def kiem(x):
    """Đường mở cho máy gọi: đúng khóa mới đi tiếp, gọi dồn thì 429."""
    chan_sai(x.db, x.khoa, x.ip)
    _chan.qua(O, 'dung', [(60, 60, 'Gọi nhanh quá, chờ một phút rồi gọi tiếp')])
    if time.monotonic() - _ghi_dung[0] > 60 or not _ghi_dung[0]:  # ghi lần dùng gần nhất, mỗi phút nhiều nhất một lần
        _ghi_dung[0] = time.monotonic()
        lenh = "UPDATE settings SET value=json_set(value,'$.dung',?) WHERE key=?", (bay_gio(), O)
        x.db.cho_ghi.append(lenh) if isinstance(x.db, core.KetNoiDoc) else x.db.execute(*lenh)


def tinh_trang(db):
    """-> {co, tao, het, dung, noi, duoi}. noi: đã nối lịch chạy để tự gửi. Không bao giờ trả khóa hay dấu băm."""
    k = doc(db)
    return {'co': con_han(k), 'noi': bool(goi_lich.doc()), 'duoi': goi_lich.duoi(), **{c: k.get(c, '') for c in ('tao', 'het', 'dung')}}


def dat(x, b):
    """{viec: tao|bo, mat_khau} -> {khoa?, han?}; {viec: noi, dia_chi, khoa, mat_khau}, {viec: cat, mat_khau}: nối, bỏ lịch chạy để tự gửi. Khóa chỉ hiện một lần này. Sau Trung tâm thì Trung tâm kiểm mật khẩu và ký vào danh tính."""
    T.can_ql(x)
    if not C.kho_that(x.db):
        raise Loi(C.CHAN_MAU, 403)
    if b.get('viec') not in ('tao', 'bo', 'noi', 'cat'):
        raise Loi('Yêu cầu chưa đúng')
    can_mk(x)
    if b['viec'] == 'noi':
        goi_lich.luu(b.get('dia_chi'), b.get('khoa'))
        return nhat_ky(x.db, x.user['id'], 'Nối lịch chạy của Claude cho trợ lý')
    if b['viec'] == 'cat':
        goi_lich.bo()
        return nhat_ky(x.db, x.user['id'], 'Bỏ lịch chạy của Claude cho trợ lý')
    if b['viec'] == 'bo':
        x.db.execute('DELETE FROM settings WHERE key=?', (O,))
        return nhat_ky(x.db, x.user['id'], 'Bỏ khóa phiên trợ lý')
    khoa, het = DAU + secrets.token_urlsafe(32), (dt.datetime.now() + dt.timedelta(days=HAN)).isoformat(timespec='seconds')
    x.db.execute('INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)', (O, T.gon(dict(bam=hashlib.sha256(khoa.encode()).hexdigest(), tao=bay_gio(), het=het, dung=''))))
    nhat_ky(x.db, x.user['id'], 'Tạo khóa phiên trợ lý', f'Dùng {HAN} ngày')
    return dict(khoa=khoa, han=het)


# ---------- Việc cho phiên ----------
_CHO = "b.cong='phien' AND b.tt='cho' AND l.tt IN('cho_ai','dang') AND b.vong=l.vong"


def _dau(b, bs):
    """Dấu của bài mà bước này dựa vào. Bài đó bị làm lại thì dấu đổi, kết quả làm theo bài cũ không còn được nhận."""
    can = [c for c in bs if c['vong'] == b['vong'] and b['k'] != 'lam' and (c['k'] == 'lam' or b['k'] == 'chot' and c['k'] in L.KIEM)]
    return hashlib.sha256(json.dumps([[c['k'], c['md'], c['kiem']] for c in sorted(can, key=lambda c: c['id'])]).encode()).hexdigest()[:16]


def viec(x):
    """GET: {ds: [{id, de, buoc, dau, ten, lenh}]}, chỉ các bước cổng phien đã tới lượt, cũ trước. ?luot=<mã> chỉ lấy của một lượt. ?thu=1 chỉ thử khóa, không tính vào nhịp gọi."""
    if x.q.get('thu') == '1':
        chan_sai(x.db, x.khoa, x.ip)
        return {'ds': []}
    kiem(x)
    db, ra, che, mot = x.db, [], None, doc_int(x.q['luot'], 'Mã lượt') if x.q.get('luot') else None
    if mot and mot >= GY.GOC:
        return {'ds': GY.viec(db, mot)}
    luot = {r['id']: r for r in rows(db.execute(f'SELECT l.* FROM dv_tc_luot l WHERE l.id IN(SELECT b.luot_id FROM dv_tc_buoc b JOIN dv_tc_luot l ON l.id=b.luot_id WHERE {_CHO} AND (? IS NULL OR l.id=?)) ORDER BY l.id LIMIT 50', (mot, mot)))}
    bs = {}
    for b in rows(db.execute('SELECT b.* FROM dv_tc_buoc b JOIN dv_tc_luot l ON l.id=b.luot_id AND l.vong=b.vong WHERE l.id IN(SELECT value FROM json_each(?)) ORDER BY b.id', (json.dumps(list(luot)),))):
        bs.setdefault(b['luot_id'], []).append(b)
    for i, l in luot.items():
        for b in R.toi_luot(bs[i]):
            if b['cong'] == 'phien' and len(ra) < MOI_LAN:
                che = che or L.sach(db)
                try:
                    lenh = L.mot_khoi(L.soan(db, l, b['k'], R.vong_nay(db, l, bs[i])))
                except Loi:  # skill đã bỏ, bối cảnh quá dài: người gửi thấy lý do ở màn, không chặn việc khác
                    continue
                ra.append(dict(id=i, de=che(l['de']), buoc=b['id'], dau=_dau(b, bs[i]), ten=L.TEN[b['k']], lenh=lenh))
    if mot:
        lenh = dv_tc_mo.den(db, mot, bool(ra))
        db.cho_ghi.append(lenh) if isinstance(db, core.KetNoiDoc) else db.execute(*lenh)
    return {'ds': ra}


def nop(x, b):
    """POST {id, buoc, dau, ket_qua}: chỉ nhận cho đúng bước đang chờ ở cổng phien và đã tới lượt; mọi mã khác đều trả cùng một câu. Có `dau` thì phải khớp dấu lúc giao."""
    kiem(x)
    db, i, bid = x.db, doc_int(b.get('id'), 'Mã lượt'), doc_int(b.get('buoc'), 'Mã bước')
    if i >= GY.GOC:
        GY.nop(db, i, b)
        return {'ok': True}
    l = one(db.execute(f'SELECT l.* FROM dv_tc_luot l JOIN dv_tc_buoc b ON b.luot_id=l.id WHERE l.id=? AND b.id=? AND {_CHO}', (i, bid)))
    bs = R.cac_buoc(db, l) if l else []
    b_ = next((c for c in R.toi_luot(bs) if c['id'] == bid), None)
    if not b_ or b.get('dau') and b['dau'] != _dau(b_, bs):
        raise Loi('Không có bước này đang chờ', 404)
    R.nhan(db, b_, b.get('ket_qua'))
    nhat_ky(db, None, 'Phiên Claude Code gửi kết quả trợ lý', f"Lượt {i}, {L.TEN[b_['k']]}")
    db.execute(*dv_tc_mo.den(db, i, True))
    R.tiep(db, i, '')
    return {'ok': True}
