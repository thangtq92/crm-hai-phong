"""Trợ lý Văn phòng, phần chung: ai đang được bật, ai đang trong ca, việc nào cần để ý. Chạy bằng luật, không gọi AI.
Trợ lý chỉ nhắc và tổng hợp: không giao việc, không sửa việc, không đổi dữ liệu. Ba phần dùng chung tệp này: tro_ly_nhac.py (nhắc giữa chiều), tro_ly_bao_cao.py (báo cáo cuối ngày, ô Trợ lý), tro_ly_hoi.py (hỏi cách dùng).
Người ngoài danh sách bật thì không nhận tin, không thấy ô Trợ lý, không gọi được API."""
import json

from . import nen, viec_chat, viec_phan_hoi
from . import ns_nen as N
from .nen import Loi, ghi, nhat_ky, route, rows

# cty: bật cho cả công ty. du_an: {mã: bật riêng}, dự án không ghi thì theo cty. thu: tài khoản dùng thử, luôn được bật
MAC_DINH = {'cty': False, 'du_an': {}, 'thu': []}
THU_TOI_DA = 20


# ---------- Bật, tắt ----------
def cai():
    r = nen.db().execute("SELECT gia_tri FROM rieng WHERE khoa='tro_ly'").fetchone()
    return MAC_DINH | (json.loads(r[0]) if r else {})


def _du_an():
    return rows(nen.db().execute('SELECT id,ma,ten FROM du_an WHERE bat=1 ORDER BY thu_tu,id'))


def duoc_bat(ids):
    """Trong các tài khoản này, những ai đang được bật. Người ở nhiều dự án: một dự án bật là đủ. Người không ở dự án nào thì theo cả công ty."""
    ids = {i for i in ids if i}
    if not ids:
        return set()
    c, o = cai(), ','.join('?' * len(ids))
    mo = {r[0] for r in nen.db().execute(f'SELECT id FROM tai_khoan WHERE hoat_dong=1 AND id IN({o})', [*ids])}
    o_da = {}
    for tk, ma in nen.db().execute(f'SELECT v.tai_khoan_id,d.ma FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id WHERE v.mo=1 AND d.bat=1 AND v.tai_khoan_id IN({o})', [*ids]):
        o_da.setdefault(tk, []).append(ma)
    return {i for i in mo if i in c['thu'] or (any(c['du_an'].get(m, c['cty']) for m in o_da[i]) if i in o_da else c['cty'])}


def du_an_bat(ma, uid):
    """Báo cáo của dự án này có gửi cho người này không: dự án đang bật, hoặc người đó là người dùng thử."""
    c = cai()
    return uid in c['thu'] or bool(c['du_an'].get(ma, c['cty']))


def la_bat(uid):
    return uid in duoc_bat([uid])


def can_bat(x):
    """Gọi đầu mỗi API của Trợ lý."""
    if not la_bat(x.user['id']):
        raise Loi('Trợ lý chưa bật cho tài khoản của bạn', 403)


# ---------- Trong ca ----------
def ca_nay(ids, luc=None):
    """{tài khoản: {'co': hôm nay có ca phải làm, 'da_toi': ca đã bắt đầu, 'dang': đang trong ca, không tạm dừng, chưa kết thúc}}.
    Đã trừ ngày lễ, nghỉ trưa, đơn nghỉ và làm ngoài văn phòng được duyệt. Người chưa có hồ sơ nhân viên tính theo ca đầu tiên."""
    luc, ids = luc or N.gio(), [i for i in ids if i]
    d, ca = N.db(), N.lich_ca()
    if not ids or not ca:
        return {}
    hom, p, o = luc.date().isoformat(), luc.hour * 60 + luc.minute, ','.join('?' * len(ids))
    nv = {n['tai_khoan_id']: n for n in rows(d.execute(f'SELECT * FROM nhan_vien WHERE tai_khoan_id IN({o})', ids))}
    don, cham = {}, {}
    for r in rows(d.execute("SELECT * FROM don WHERE trang_thai='duyet' AND tu<=? AND den>=?", (hom, hom))):
        don.setdefault(r['nv_id'], []).append(r)
    for r in d.execute("SELECT nv_id,loai,MAX(luc) luc FROM cham WHERE ngay=? AND bo=0 GROUP BY 1,2", (hom,)):
        cham.setdefault(r['nv_id'], {})[r['loai']] = r['luc']
    dung = {r[0] for r in d.execute("SELECT nv_id FROM tam_dung WHERE ngay=? AND den=''", (hom,))}
    le = {r[0] for r in d.execute('SELECT ngay FROM ngay_le WHERE ngay=?', (hom,))}
    kq = {}
    for i in ids:
        n = nv.get(i)
        buoi = viec_phan_hoi._buoi(n, hom, ca, don.get(n['id'], []) if n else [], le)
        c = cham.get(n['id'], {}) if n else {}
        ket_thuc = c.get('ra', '') >= c.get('vao', '~')
        kq[i] = {'co': bool(buoi), 'da_toi': bool(buoi) and buoi[0][0] <= p, 'dang': any(a <= p < b for a, b in buoi) and not ket_thuc and not (n and n['id'] in dung)}
    return kq


# ---------- Việc cần để ý ----------
LOAI_VIEC = (('tre', 'trễ hạn'), ('nhan', 'chưa bấm nhận'), ('nay', 'hạn hôm nay chưa cập nhật'), ('kq', 'đã báo xong nhưng thiếu kết quả hoặc link'))
KQ_NGAN = 15  # lời ghi kết quả ngắn hơn ngần này, lại không có ảnh, link, thì coi là thiếu


def viec_can(ids, nay=None):
    """{tài khoản: {'tre': [mã phiếu], 'nhan': [], 'nay': [], 'kq': []}} của người phụ trách chính, chỉ những ai có việc. Mỗi phiếu nằm ở đúng một nhóm, nhóm trước được ưu tiên. Người làm đã bình luận thêm sau lần gửi duyệt gần nhất thì không còn tính là thiếu kết quả."""
    nay, ids = nay or N.nay(), [i for i in ids if i]
    if not ids:
        return {}
    o = ','.join('?' * len(ids))
    kq = {}
    for v in nen.db().execute(f"""SELECT v.id,v.ai,v.tt,v.han,
        EXISTS(SELECT 1 FROM giao_viec_buoc b WHERE b.viec_id=v.id AND b.ai=v.ai AND b.luc>=:nay) OR EXISTS(SELECT 1 FROM giao_viec_muc m WHERE m.viec_id=v.id AND m.boi=v.ai AND m.xong>=:nay)
          OR EXISTS(SELECT 1 FROM giao_viec_tep t WHERE t.viec_id=v.id AND t.ai=v.ai AND t.luc>=:nay) da_lam,
        (SELECT b.nd FROM giao_viec_buoc b WHERE b.viec_id=v.id AND b.viec IN('gui','xong') ORDER BY b.id DESC LIMIT 1) loi,
        EXISTS(SELECT 1 FROM giao_viec_tep t WHERE t.viec_id=v.id AND t.buoc_id IS NOT NULL) co_tep,
        v.tt=2 AND EXISTS(SELECT 1 FROM giao_viec_buoc b WHERE b.viec_id=v.id AND b.ai=v.ai AND b.viec='loi'
          AND b.id>(SELECT MAX(g.id) FROM giao_viec_buoc g WHERE g.viec_id=v.id AND g.viec IN('gui','xong'))) viet_them
        FROM giao_viec v WHERE v.bo=0 AND v.tt<3 AND v.ai IN({o}) ORDER BY v.han,v.id LIMIT 5000""".replace(':nay', '?'), (nay, nay, nay, *ids)):
        if v['tt'] == 2:
            loi = v['loi'] or ''
            k = 'kq' if not v['co_tep'] and not v['viet_them'] and len(loi) < KQ_NGAN and 'http' not in loi else ''
        else:
            k = 'tre' if v['han'] < nay else 'nhan' if v['tt'] == 0 else 'nay' if v['han'] == nay and not v['da_lam'] else ''
        if k:
            kq.setdefault(v['ai'], {t: [] for t, _ in LOAI_VIEC})[k].append(v['id'])
    return kq


def chat_can(ids, luc=None):
    """{tài khoản: {'tre': n, 'nay': n}}: việc giao trong chat còn mở, đã quá giờ hạn hoặc tới hạn trong hôm nay. Chỉ có số, không bao giờ kèm lời việc."""
    luc, ids = luc or N.gio(), [i for i in ids if i]
    if not ids:
        return {}
    gio, hom = luc.strftime('%Y-%m-%dT%H:%M'), luc.date().isoformat()
    return {r[0]: {'tre': r[1], 'nay': r[2]} for r in nen.db().execute(f"""SELECT w.tk_id,SUM(w.han<?),SUM(w.han>=?) {viec_chat._TU} WHERE w.xong='' AND w.han<>'' AND w.han<=? AND w.tk_id IN({','.join('?' * len(ids))}) GROUP BY 1""", (gio, gio, hom + 'T99', *ids))}


# ---------- Cài đặt, chỉ Chủ hệ thống ----------
@route('GET', '/tt/api/tro-ly/cai', vai=('chu',))
def xem_cai(x):
    c = cai()
    return {'cty': c['cty'], 'du_an': [{'ma': d['ma'], 'ten': d['ten'], 'bat': c['du_an'].get(d['ma'], c['cty'])} for d in _du_an()], 'thu': c['thu'],
            'nguoi': rows(x.db.execute('SELECT id,ten,anh,gioi FROM tai_khoan WHERE hoat_dong=1 ORDER BY ten'))}


@route('POST', '/tt/api/tro-ly/cai', vai=('chu',))
def dat_cai(x):
    """Mỗi lần một việc: {cty: bool} đặt cả công ty và mọi dự án; {ma, bat: bool} riêng một dự án; {thu: [id]} người dùng thử."""
    b, c = x.body, cai()
    if isinstance(b.get('cty'), bool):
        c |= {'cty': b['cty'], 'du_an': {}}
        chu = f"{'Bật' if b['cty'] else 'Tắt'} cho cả công ty"
    elif 'ma' in b:
        d = next((d for d in _du_an() if d['ma'] == b['ma']), None)
        if not d or not isinstance(b.get('bat'), bool):
            raise Loi('Chọn dự án cần bật hoặc tắt')
        c['du_an'] = {**c['du_an'], d['ma']: b['bat']}
        chu = f"{'Bật' if b['bat'] else 'Tắt'} cho dự án {d['ten']}"
    else:
        v = b.get('thu')
        if not isinstance(v, list) or len(v) > THU_TOI_DA or any(type(i) is not int for i in v):
            raise Loi(f'Chọn tối đa {THU_TOI_DA} người dùng thử')
        co = {r['id']: r['ten'] for r in x.db.execute('SELECT id,ten FROM tai_khoan WHERE hoat_dong=1')}
        if set(v) - set(co):
            raise Loi('Có tài khoản không còn hoạt động')
        c['thu'] = sorted(set(v))
        chu = 'Người dùng thử: ' + (', '.join(co[i] for i in c['thu']) or 'không ai')
    with ghi() as d:
        d.execute("INSERT OR REPLACE INTO rieng VALUES('tro_ly',?)", (json.dumps(c),))
    nhat_ky(x.user['id'], 'Trợ lý Văn phòng', chu)
    return xem_cai(x)
