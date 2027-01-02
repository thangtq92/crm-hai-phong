"""Khách để lại thông tin ở landing page: nơi nhận (form), kiểm dữ liệu gửi vào, danh sách, trạng thái, người phụ trách. Chủ dự án yêu cầu 30/12/2026. Đường gọi: api_khach_web.py, nhan_khach.py.

Đường nhận POST /nhan/<mã form> mở cho người chưa đăng nhập: chỉ nhận từ trang đã khai, có trần số lần theo địa chỉ mạng và theo form, có ô bẫy máy gửi rác. Trả lời luôn như nhau, không cho biết khách đã có hay chưa.
Mã form nằm công khai trong trang web nên không phải khóa bí mật: chỉ gửi vào được, không đọc được gì.
Xem khách: Chủ hệ thống, và người được chọn ở từng form. Người khác không thấy màn. Nhật ký, chuông không ghi tên hay số của khách."""
import json
import re
import secrets
import threading
import time
from urllib.parse import urlsplit

from . import chan_don, chuyen_khach, cua_vao, du_an, nen, thong_bao
from .nen import Loi, bay_gio, chen, chuoi, ghi, lui_ngay, nhat_ky, one, rows, so_nguyen

VIEC = 'Khách từ landing'
TT = {'moi': 'Mới', 'goi': 'Đã liên hệ', 'hen': 'Đang trao đổi', 'chot': 'Đã chốt', 'thoi': 'Không phù hợp', 'rac': 'Nghi gửi rác'}
O_CHU = {'ten': 80, 'cong_ty': 120, 'nhu_cau': 1000, 'trang': 200, 'utm_source': 80, 'utm_medium': 80, 'utm_campaign': 120, 'utm_content': 120}
SO_FORM, SO_KHACH, SO_RAC, SO_TRANG = 30, 20_000, 2_000, 5  # khách, rác: tính riêng từng form, đầy một form không ảnh hưởng form khác
GOP_NGAY = 1  # cùng form, cùng số hoặc email trong chừng này ngày là một khách gửi lại, không thêm dòng
MOI_NOI, MOI_GIO = [(600, 10, 'Bạn gửi nhiều lần quá. Chờ ít phút rồi gửi lại')], 200  # lượt của một mạng trong 10 phút; lượt mỗi giờ của một form, quá thì vào ngăn Nghi gửi rác
SCHEMA = """
-- trang: JSON các địa chỉ được gửi, dạng https://ten.mien. nguoi: JSON id tài khoản được xem và nhận chuông
CREATE TABLE IF NOT EXISTS kw_form(id INTEGER PRIMARY KEY, ma TEXT NOT NULL UNIQUE, ten TEXT NOT NULL, du_an_id INTEGER, trang TEXT NOT NULL, nguoi TEXT NOT NULL, bat INTEGER NOT NULL DEFAULT 1, boi INTEGER NOT NULL, tao TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS kw_khach(id INTEGER PRIMARY KEY, form_id INTEGER NOT NULL REFERENCES kw_form(id), ten TEXT NOT NULL, sdt TEXT NOT NULL DEFAULT '', email TEXT NOT NULL DEFAULT '', cong_ty TEXT NOT NULL DEFAULT '', nhu_cau TEXT NOT NULL DEFAULT '',
  trang TEXT NOT NULL DEFAULT '', utm_source TEXT NOT NULL DEFAULT '', utm_medium TEXT NOT NULL DEFAULT '', utm_campaign TEXT NOT NULL DEFAULT '', utm_content TEXT NOT NULL DEFAULT '',
  dong_y INTEGER NOT NULL DEFAULT 0, lan INTEGER NOT NULL DEFAULT 1, tt TEXT NOT NULL DEFAULT 'moi', phu_trach INTEGER, ghi_chu TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL, cuoi TEXT NOT NULL, sua INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS kwk_form ON kw_khach(form_id, id);
CREATE INDEX IF NOT EXISTS kwk_ft ON kw_khach(form_id, tt);
CREATE INDEX IF NOT EXISTS kwk_sdt ON kw_khach(form_id, sdt) WHERE sdt<>'';
CREATE INDEX IF NOT EXISTS kwk_email ON kw_khach(form_id, email) WHERE email<>'';
"""
_chan, _khoa, _luot = chan_don._m.ChongDon(Loi), threading.Lock(), {}


def khoi_tao():
    nen.db().executescript(SCHEMA)
    chuyen_khach.khoi_tao()


# ---------- Quyền ----------
def form_cua(u):
    """Id các form người này được xem. Chủ hệ thống: mọi form."""
    ds = nen.db().execute('SELECT id,nguoi FROM kw_form').fetchall()
    return [r[0] for r in ds if u['vai_he_thong'] == 'chu' or u['id'] in json.loads(r[1])]


def man(u):
    return ['khach-web'] if u['vai_he_thong'] == 'chu' or form_cua(u) else []


def _can(x):
    ids = form_cua(x.user)
    if not ids and x.user['vai_he_thong'] != 'chu':
        raise Loi('Bạn chưa được chọn vào nơi nhận khách nào', 403)
    return ids


# ---------- Nhận từ trang ngoài ----------
def goc_trang(v):
    """'https://Trang.vn/abc' -> 'https://trang.vn'. Sai thì ''. Chỉ https, trừ máy đang thử."""
    try:
        u = urlsplit(chuoi(v, 300) if '://' in str(v) else 'https://' + chuoi(v, 300))
        ten, cong = (u.hostname or '').encode('idna').decode().lower(), u.port
    except (ValueError, UnicodeError):
        return ''
    if u.scheme != 'https' or u.username or not re.fullmatch(r'(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{1,30}', ten):
        return ''
    return f'https://{ten}' + (f':{cong}' if cong and cong != 443 else '')


def tim_form(ma, goc):
    """Form đang bật và nhận từ trang này. Không có thì None: nơi gọi trả cùng một câu, không nói sai chỗ nào."""
    r = one(nen.db().execute('SELECT * FROM kw_form WHERE ma=? AND bat=1', (ma,))) if re.fullmatch(r'[A-Za-z0-9_-]{22}', ma) else None
    return r if r and goc in json.loads(r['trang']) else None


def _so(v):
    """Số trong nước về 0xxxxxxxxx, số nước ngoài giữ dấu +. Sai thì ''."""
    s = chuoi(v, 40)
    if not re.fullmatch(r'\+?[0-9 ().-]{8,30}', s):
        return ''
    n = re.sub(r'\D', '', s)
    if s.startswith('+') and not n.startswith('84'):
        return '+' + n if 8 <= len(n) <= 15 else ''
    n = '0' + n[2:].removeprefix('0') if n.startswith('84') and len(n) >= 11 else n
    return n if re.fullmatch(r'0\d{9,10}', n) else ''


def nhan(f, b, ip):
    """Ghi một lượt gửi. b: dữ liệu từ trang ngoài, không tin gì trong đó. Không trả gì: người gửi chỉ biết đã nhận."""
    _chan.qua(cua_vao.mang(ip), 'kw', MOI_NOI)  # theo mạng: một nhà mạng IPv6 cho mỗi máy hàng tỷ địa chỉ
    if chuoi(b.get('website'), 10):  # ô bẫy, người thật không thấy ô này
        return
    d = {k: chuoi(b.get(k) if isinstance(b.get(k), str) else '', n) for k, n in O_CHU.items()}
    d['sdt'], email = _so(b.get('sdt')), chuoi(b.get('email'), 120).lower()
    d['email'] = email if re.fullmatch(r'[\w.+-]{1,64}@(?:[\w-]+\.)+[a-z]{2,20}', email, re.A) else ''
    d['trang'] = d['trang'].split('?')[0].split('#')[0]  # phần sau dấu hỏi có thể mang thông tin riêng của người xem
    if len(d['ten']) < 2:
        raise Loi('Ghi giúp họ tên')
    if b.get('sdt') and not d['sdt']:
        raise Loi('Số điện thoại chưa đúng, xem lại giúp')
    if not d['sdt'] and not d['email']:
        raise Loi('Để lại số điện thoại hoặc email để chúng tôi liên hệ')
    if b.get('dong_y') is not True:
        raise Loi('Tích ô đồng ý để chúng tôi được liên hệ lại')
    _ghi(f, d, _don(f['id']))
    if f['tu_chuyen']:
        chuyen_khach.tu_chuyen()


def _don(fid):
    """Form này đang bị gửi dồn: khách vẫn được giữ nhưng vào ngăn Nghi gửi rác, không báo chuông. Không từ chối, kẻo kẻ phá làm mất khách thật."""
    nay = time.monotonic()
    with _khoa:
        ds = [t for t in _luot.get(fid, ()) if t > nay - 3600][-MOI_GIO:]
        _luot[fid] = [*ds, nay]
        return len(ds) >= MOI_GIO


def _trung(c, fid, d):
    """Khách gửi lại: trùng số hoặc email, và không có thông tin liên hệ nào khác nhau. Số khác hay email khác là một dòng mới, để không bao giờ bỏ mất số khách vừa để lại. Khách đã chốt, không phù hợp mà gửi lại cũng là dòng mới."""
    moc, ra = lui_ngay(GOP_NGAY), []
    for o in ('sdt', 'email'):  # hai câu riêng để mỗi câu dùng đúng chỉ mục của nó
        if d[o]:
            ra += rows(c.execute(f"SELECT id,sdt,email,nhu_cau,tt,sua FROM kw_khach WHERE form_id=? AND {o}=? AND {o}<>'' AND luc>? AND tt NOT IN('chot','thoi') ORDER BY id DESC LIMIT 20", (fid, d[o], moc)))
    return next((r for r in ra if all(not r[o] or not d[o] or r[o] == d[o] for o in ('sdt', 'email'))), None)


def _ghi(f, d, don):
    nay = bay_gio()
    with ghi() as c:
        cu = _trung(c, f['id'], d)
        ve = bool(cu) and not don and cu['tt'] == 'rac' and not cu['sua']  # vào ngăn rác chỉ vì lúc đó form bị gửi dồn: nay hết dồn thì là khách mới. Người đã tự xếp vào rác thì để yên
        so = 0 if cu and not ve else c.execute("SELECT COUNT(*) FROM kw_khach WHERE form_id=? AND (tt='rac')=?", (f['id'], int(don))).fetchone()[0]
        if (ve or not cu and not don) and so >= SO_KHACH:
            raise Loi('Chưa nhận được, gọi trực tiếp cho chúng tôi giúp nhé', 503)
        if cu:
            moi = d['nhu_cau'] if d['nhu_cau'] and d['nhu_cau'] not in cu['nhu_cau'] else ''
            c.execute('UPDATE kw_khach SET lan=lan+1,luot=luot+?,cuoi=?,nhu_cau=?,sdt=?,email=?,tt=? WHERE id=?', (int(not don and bool(moi or d['sdt'] and not cu['sdt'])), nay, '\n'.join(filter(None, (cu['nhu_cau'], moi)))[:4000], cu['sdt'] or d['sdt'], cu['email'] or d['email'], 'moi' if ve else cu['tt'], cu['id']))
            if not ve:
                return
        elif don and so >= SO_RAC:
            c.execute("DELETE FROM kw_khach WHERE id=(SELECT MIN(id) FROM kw_khach WHERE form_id=? AND tt='rac')", (f['id'],))
            c.execute('UPDATE kw_form SET rac_bo=rac_bo+1 WHERE id=?', (f['id'],))
        i = cu['id'] if cu else chen(c, 'kw_khach', d | {'form_id': f['id'], 'dong_y': 1, 'luc': nay, 'cuoi': nay, 'tt': 'rac' if don else 'moi'})
    if don:
        thong_bao.bao('khach_web', thong_bao.vai('chu'), 'Một landing đang bị gửi dồn', f"{f['ten']}. Khách gửi lúc này nằm ở ngăn Nghi gửi rác, xem lại kẻo sót khách thật.", 'khach-web?tt=rac', 'Xem', VIEC, khoa=f"kw-don:{f['id']}:{nay[:13]}")
        if so + 1 >= SO_RAC * .8:
            thong_bao.bao('khach_web', {*nguoi_nhan(f), *thong_bao.vai('chu')}, 'Ngăn Nghi gửi rác sắp đầy' if so < SO_RAC else 'Ngăn Nghi gửi rác đã đầy', f"{f['ten']} có {min(so + 1, SO_RAC)} lượt trên {SO_RAC}. Đầy thì lượt cũ nhất bị bỏ. Xem và đưa khách thật về Mới.",
                          f"khach-web?tt=rac&form={f['id']}", 'Xem ngăn này', VIEC, khoa=f"kw-rac-day:{f['id']}:{nay[:10]}")
        return
    if so + 1 >= SO_KHACH * .8:
        thong_bao.bao('khach_web', thong_bao.vai('chu'), 'Nơi nhận khách sắp đầy', f"{f['ten']} đã giữ {so + 1} khách trên {SO_KHACH}. Đầy thì thôi nhận.", 'khach-web', 'Xem', VIEC, khoa=f"kw-day:{f['id']}:{nay[:10]}")
    thong_bao.bao('khach_web', nguoi_nhan(f), 'Có khách mới từ landing', f"{f['ten']}. Gọi sớm khi khách còn đang quan tâm.", f'khach-web?id={i}', 'Xem khách', VIEC, gop=f"kw:{f['id']}", nhieu='{n} khách mới từ landing', giu_nd=True)


def nguoi_nhan(f):
    return json.loads(f['nguoi']) or thong_bao.vai('chu')


# ---------- Danh sách, xử lý ----------
def _ten_nguoi(ids):
    return {r['id']: r['ten'] for r in rows(nen.db().execute('SELECT id,ten FROM tai_khoan WHERE id IN(SELECT value FROM json_each(?))', (json.dumps(sorted({i for i in ids if i})),)))}


def ds(x):
    """?tt=&form=&tim=&id=&trang=&moi= -> {ds, tong, trang, moi, dem: {tt: số}, ten, form: [{id, ten, rac_bo: số lượt nghi rác đã bỏ vì ngăn đầy}], nguoi: [{id, ten}], chu}."""
    ids, q = _can(x), x.q
    dk, a = ['k.form_id IN(SELECT value FROM json_each(?))'], [json.dumps(ids)]
    if q.get('form'):
        dk.append('k.form_id=?')
        a.append(so_nguyen(q['form']))
    if tim := chuoi(q.get('tim'), 60):
        dk.append(r"(k.ten LIKE ? ESCAPE '\' OR k.cong_ty LIKE ? ESCAPE '\' OR k.sdt LIKE ? ESCAPE '\' OR k.email LIKE ? ESCAPE '\')")
        a += ['%' + re.sub(r'([\\%_])', r'\\\1', tim) + '%'] * 4
    if q.get('id'):
        dk.append('k.id=?')
        a.append(so_nguyen(q['id']))
    w = ' AND '.join(dk)
    dem = dict.fromkeys(TT, 0) | dict(x.db.execute(f'SELECT k.tt,COUNT(*) FROM kw_khach k WHERE {w} GROUP BY k.tt', a).fetchall())
    tt = q.get('tt') if q.get('tt') in TT else ''
    if tt:
        w, a = w + ' AND k.tt=?', [*a, tt]
    trang, moi = min(max(int(q.get('trang') or 1) if str(q.get('trang') or 1).isdecimal() else 1, 1), 10_000), min(max(int(q.get('moi') or 20) if str(q.get('moi') or 20).isdecimal() else 20, 1), 100)
    kq = rows(x.db.execute(f"SELECT k.*,f.ten form,COALESCE(d.ma,'') ma_da,COALESCE(d.ten,'') ten_da FROM kw_khach k JOIN kw_form f ON f.id=k.form_id LEFT JOIN du_an d ON d.id=f.du_an_id WHERE {w} ORDER BY k.id DESC LIMIT ? OFFSET ?", (*a, moi, (trang - 1) * moi)))
    form = rows(x.db.execute('SELECT id,ten,nguoi,rac_bo FROM kw_form WHERE id IN(SELECT value FROM json_each(?)) ORDER BY id', (json.dumps(ids),)))
    duoc = {f['id']: json.loads(f['nguoi']) for f in form}
    ten = _ten_nguoi([*(k['phu_trach'] for k in kq), *(i for v in duoc.values() for i in v), x.user['id']])
    for k in kq:
        k.pop('ma_gui', None)
        k['chuyen'] = chuyen_khach.nut(k, k['ma_da'])
        k['phu_trach_ten'] = ten.get(k['phu_trach'], '')
        k['chon'] = [[i, ten[i]] for i in dict.fromkeys([*duoc[k['form_id']], k['phu_trach'], x.user['id']]) if i in ten]
    return {'ds': kq, 'tong': dem[tt] if tt else sum(dem.values()), 'trang': trang, 'moi': moi, 'dem': dem, 'ten': TT, 'form': [{'id': f['id'], 'ten': f['ten'], 'rac_bo': f['rac_bo']} for f in form], 'chu': x.la('chu'), 'nay': bay_gio()}


def luu(x):
    """{id, sua, tt?, phu_trach?, ghi_chu?} -> {sua}. sua: số lần sửa lúc mở, khác thì 409 để không đè lên người vừa sửa."""
    b, ids = x.body, _can(x)
    k = one(x.db.execute('SELECT k.*,f.nguoi FROM kw_khach k JOIN kw_form f ON f.id=k.form_id WHERE k.id=?', (so_nguyen(b.get('id')),)))
    if not k or k['form_id'] not in ids:
        raise Loi('Không có khách này, hoặc bạn không được xem', 404)
    if type(b.get('sua')) is not int or not 0 <= b['sua'] < 2**53:
        raise Loi('Tải lại trang rồi sửa')
    d = {}
    if 'tt' in b:
        if not isinstance(b['tt'], str) or b['tt'] not in TT:
            raise Loi('Chọn trạng thái')
        d['tt'] = b['tt']
    if 'ghi_chu' in b:
        d['ghi_chu'] = chuoi(b['ghi_chu'], 2000)
    if 'phu_trach' in b:
        i = so_nguyen(b['phu_trach'], 'Người phụ trách') if b['phu_trach'] else None
        if i and i not in (*json.loads(k['nguoi']), x.user['id'], k['phu_trach']):
            raise Loi('Chọn người đã được xem nơi nhận này')
        d['phu_trach'] = i
    if not d:
        raise Loi('Chưa có gì để lưu')
    with ghi() as c:
        if not c.execute(f"UPDATE kw_khach SET {','.join(f'{c_}=?' for c_ in d)},sua=sua+1 WHERE id=? AND sua=?", (*d.values(), k['id'], b['sua'])).rowcount:
            raise Loi('Có người vừa sửa khách này. Tải lại rồi sửa tiếp', 409)
        nhat_ky(x.user['id'], VIEC, f"Sửa khách số {k['id']}: {', '.join({'tt': 'trạng thái', 'ghi_chu': 'ghi chú', 'phu_trach': 'người phụ trách'}[t] for t in d)}")
    if d.get('phu_trach') and d['phu_trach'] not in (k['phu_trach'], x.user['id']):
        thong_bao.bao('khach_web', [d['phu_trach']], 'Bạn được giao khách từ landing', '', f"khach-web?id={k['id']}", 'Xem khách', VIEC)
    return {'sua': b['sua'] + 1}


def chuyen(x):
    """{id} -> {id, moi, ma, lan_nay}. Người được xem nơi nhận nào thì chuyển được khách của nơi đó."""
    ids, i = _can(x), so_nguyen(x.body.get('id'))
    if not x.db.execute('SELECT 1 FROM kw_khach WHERE id=? AND form_id IN(SELECT value FROM json_each(?))', (i, json.dumps(ids))).fetchone():
        raise Loi('Không có khách này, hoặc bạn không được xem', 404)
    return chuyen_khach.chuyen(i, x.user['id'])


def xoa(x):
    """{id} một khách, hoặc {rac: true, form?} cả ngăn Nghi gửi rác, của một form hoặc mọi form -> {so}. Chỉ Chủ hệ thống: khách yêu cầu xóa thông tin, hoặc dọn rác. Không lấy lại được."""
    b = x.body
    if b.get('rac') is True:
        dk, a = ("tt='rac' AND form_id=?", (so_nguyen(b['form']),)) if b.get('form') else ("tt='rac'", ())
    else:
        dk, a = 'id=?', (so_nguyen(b.get('id')),)
    with ghi() as c:
        so = c.execute(f'DELETE FROM kw_khach WHERE {dk}', a).rowcount
        if so:
            nhat_ky(x.user['id'], VIEC, f'Xóa {so} dòng nghi gửi rác' if b.get('rac') is True else f'Xóa khách số {a[0]}')
    if not so:
        raise Loi('Không còn khách này', 404)
    return {'so': so}


# ---------- Nơi nhận ----------
def cac_form(x):
    """-> {ds: [{id, ma, ten, du_an_id, trang, nguoi, bat, so, cuoi}], du_an: [[id, ten]], nguoi: [[id, ten]]}. Chỉ Chủ hệ thống."""
    r = rows(x.db.execute('SELECT f.*,(SELECT COUNT(*) FROM kw_khach k WHERE k.form_id=f.id) so,(SELECT MAX(cuoi) FROM kw_khach k WHERE k.form_id=f.id) cuoi FROM kw_form f ORDER BY f.id DESC'))
    return {'ds': [f | {'trang': json.loads(f['trang']), 'nguoi': json.loads(f['nguoi'])} for f in r], 'du_an': [[d['id'], d['ten']] for d in x.db.execute('SELECT id,ma,ten FROM du_an ORDER BY thu_tu,id')],
            'ban_hang': [d['id'] for d in x.db.execute('SELECT id,ma FROM du_an') if du_an.loai(d['ma']) != 'dich_vu'],
            'nguoi': [list(t) for t in x.db.execute('SELECT id,ten FROM tai_khoan WHERE hoat_dong=1 ORDER BY ten')]}


def luu_form(x):
    """{id?, ten, du_an_id?, trang: [địa chỉ], nguoi: [id], bat, tu_chuyen?} -> {id, ma}. Mã form sinh lúc tạo, không đổi khi sửa."""
    b = x.body
    ten, trang, nguoi = chuoi(b.get('ten'), 60), b.get('trang'), b.get('nguoi') or []
    if len(ten) < 2:
        raise Loi('Đặt tên cho nơi nhận')
    if not isinstance(trang, list) or not 1 <= len(trang) <= SO_TRANG or not all(isinstance(t, str) for t in trang):
        raise Loi(f'Ghi từ 1 đến {SO_TRANG} địa chỉ trang')
    goc = list(dict.fromkeys(goc_trang(t) for t in trang))
    if '' in goc:
        raise Loi('Địa chỉ trang chưa đúng. Ghi dạng https://tencongty.vn')
    if not isinstance(nguoi, list) or len(nguoi) > 50:
        raise Loi('Chọn tối đa 50 người')
    nguoi = sorted({so_nguyen(i, 'Người nhận') for i in nguoi})
    if len(_ten_nguoi(nguoi)) != len(nguoi):
        raise Loi('Có người không còn tài khoản, chọn lại')
    da = so_nguyen(b['du_an_id'], 'Dự án') if b.get('du_an_id') else None
    ma_da = one(x.db.execute('SELECT ma FROM du_an WHERE id=?', (da,))) if da else None
    if da and not ma_da:
        raise Loi('Không có dự án này')
    tu = b.get('tu_chuyen') is True and bool(ma_da) and du_an.loai(ma_da['ma']) != 'dich_vu'
    d = {'ten': ten, 'du_an_id': da, 'trang': json.dumps(goc), 'nguoi': json.dumps(nguoi), 'bat': int(b.get('bat') is not False), 'tu_chuyen': int(tu)}
    with ghi() as c:
        if b.get('id'):
            i = so_nguyen(b['id'])
            cu = one(c.execute('SELECT tu_chuyen,tu_luc FROM kw_form WHERE id=?', (i,)))
            d['tu_luc'] = cu['tu_luc'] if cu and cu['tu_chuyen'] and tu else bay_gio()  # chỉ khách gửi từ lúc bật mới tự sang
            if not c.execute(f"UPDATE kw_form SET {','.join(f'{k}=?' for k in d)} WHERE id=?", (*d.values(), i)).rowcount:
                raise Loi('Không có nơi nhận này', 404)
        else:
            if c.execute('SELECT COUNT(*) FROM kw_form').fetchone()[0] >= SO_FORM:
                raise Loi(f'Tối đa {SO_FORM} nơi nhận')
            i = chen(c, 'kw_form', d | {'tu_luc': bay_gio(), 'ma': secrets.token_urlsafe(16), 'boi': x.user['id'], 'tao': bay_gio()})
        nhat_ky(x.user['id'], VIEC, f"{'Sửa' if b.get('id') else 'Tạo'} nơi nhận {ten}{'' if d['bat'] else ', đang tạm dừng'}")
        return {'id': i, 'ma': c.execute('SELECT ma FROM kw_form WHERE id=?', (i,)).fetchone()[0]}
