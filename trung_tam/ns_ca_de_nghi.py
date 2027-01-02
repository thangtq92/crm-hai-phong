"""Nhân sự: người sửa giờ làm hay phút trễ cho phép của chính ca mình đang làm thì thành đề nghị, Chủ hệ thống duyệt mới áp dụng. Chủ dự án duyệt ngày 02/01/2027. Hợp đồng: NHAN-SU.md
Chủ hệ thống tự sửa thì áp dụng ngay, nhật ký ghi rõ. Tên ca, người làm ca không nằm trong đề nghị. ns_cham_cong.py gọi vào đây lúc lưu ca."""
import json

from . import nen, ns_nghi_khoa, thong_bao
from . import ns_don_tu as DT, ns_nen as N
from .nen import Loi, one, route, rows

THU = ('', 'Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ nhật')
SCHEMA = """
-- cu, moi: JSON {lich, muon_cho} lúc gửi và sau khi đổi. tt: cho | duyet | tu_choi | rut | thay (gửi lại bản khác) | huy (ca đã xóa). Mỗi ca một đề nghị chờ
CREATE TABLE IF NOT EXISTS ca_de_nghi(id INTEGER PRIMARY KEY, ca_id INTEGER NOT NULL, ten TEXT NOT NULL, cu TEXT NOT NULL, moi TEXT NOT NULL, boi INTEGER NOT NULL, luc TEXT NOT NULL,
  tt TEXT NOT NULL DEFAULT 'cho', xu_boi INTEGER, xu_luc TEXT NOT NULL DEFAULT '', ly_do TEXT NOT NULL DEFAULT '');
CREATE UNIQUE INDEX IF NOT EXISTS cdn_mot ON ca_de_nghi(ca_id) WHERE tt='cho';
"""
XEM_TOI_DA = 50  # mỗi ca nhiều nhất một đề nghị chờ nên danh sách không dài hơn số ca


def khoi_tao():
    N.db().executescript(SCHEMA)


def _luc():
    return N.gio().isoformat(timespec='seconds')


def _chu(o):
    return json.dumps(o, ensure_ascii=False, sort_keys=True)


# ---------- Luật ----------
def tu_duyet(u):
    """'' khi người này không duyệt được; 'mot_minh' khi là Chủ hệ thống duy nhất đang hoạt động; 'con_khac' khi còn Chủ khác. Cùng cách đếm với duyệt bài, video ở dự án."""
    if u['vai_he_thong'] != 'chu':
        return ''
    return 'con_khac' if ns_nghi_khoa.chu_khac(u['id']) else 'mot_minh'


def ca_minh(u, ca, id_):
    """Ca id_ có phải ca người này đang làm không. Hồ sơ chưa chọn ca thì là ca mặc định."""
    n = N.cua(u)
    return bool(n) and not n['nghi_viec'] and (n['ca_id'] if n['ca_id'] in ca else min(ca)) == id_


def gui(d, u, id_, cu, moi):
    """Ghi đề nghị, gọi trong N.ghi(). Gửi lại đúng nội dung đang chờ thì không tạo bản thứ hai. Trả mã đề nghị mới, None nếu không có gì mới."""
    r = one(d.execute("SELECT id,moi,cu FROM ca_de_nghi WHERE ca_id=? AND tt='cho'", (id_,)))
    a, b = _chu({k: cu[k] for k in ('lich', 'muon_cho')}), _chu(moi)
    if r and (r['cu'], r['moi']) == (a, b):
        return None
    if r:
        nen.sua(d, 'ca_de_nghi', r['id'], {'tt': 'thay', 'xu_boi': u['id'], 'xu_luc': _luc()})
    return nen.chen(d, 'ca_de_nghi', {'ca_id': id_, 'ten': cu['ten'], 'cu': a, 'moi': b, 'boi': u['id'], 'luc': _luc()})


def huy(d, ca_id):
    """Ca bị xóa thì đề nghị đang chờ của ca đó hết hiệu lực. Gọi trong N.ghi()."""
    d.execute("UPDATE ca_de_nghi SET tt='huy',xu_luc=? WHERE ca_id=? AND tt='cho'", (_luc(), ca_id))


def bao_gui(u, ten, doi):
    """Gọi sau khi ra khỏi ghi()."""
    nen.nhat_ky(u['id'], 'Đề nghị đổi giờ ca', f'{ten}: {doi}. Ca của chính người gửi, chờ Chủ hệ thống duyệt')
    thong_bao.bao('don_cho', [i for i in thong_bao.vai('chu') if i != u['id']], 'Có đề nghị đổi giờ ca chờ bạn duyệt', f"{u['ten']} xin đổi ca {ten}, là ca của chính mình: {doi}.", 'don-tu?tab=duyet', 'Xem đề nghị', 'Nhân sự')


def ap_dung(d, id_, o):
    """Lưu giờ ca rồi tính lại đơn nghỉ của người làm ca đó. o: {lich, muon_cho}. Gọi trong N.ghi(), trả danh sách cho DT.bao_tinh_lai()."""
    nen.sua(d, 'ca', id_, {'lich': json.dumps(o['lich']), 'muon_cho': o['muon_cho']})
    ca = N.lich_ca()
    return DT.tinh_lai_ca(d, {n['id'] for n in rows(d.execute('SELECT id,ca_id FROM nhan_vien')) if (n['ca_id'] if n['ca_id'] in ca else min(ca)) == id_})


def _gio(l):
    return 'nghỉ' if not l else f"{l['vao']} tới {l['ra']}" + (f", trưa {l['nghi_tu']} tới {l['nghi_den']}" if l.get('nghi_tu') else '') + ('' if l['cong'] == 1 else ', nửa công')


def _ten_thu(ds):
    """[1, 2, 3, 4, 5] -> 'Thứ Hai tới Thứ Sáu'."""
    return f'{THU[ds[0]]} tới {THU[ds[-1]]}' if len(ds) > 2 and ds[-1] - ds[0] == len(ds) - 1 else ', '.join(THU[i] for i in ds)


def khac(cu, moi):
    """Từng chỗ khác nhau giữa hai bản {lich, muon_cho}: [{ten, cu, moi}]. Các thứ đổi giống nhau thì gộp một dòng."""
    gom = {}
    for i in range(1, 8):
        a, b = _gio(cu['lich'].get(str(i))), _gio(moi['lich'].get(str(i)))
        if a != b:
            gom.setdefault((a, b), []).append(i)
    kq = [{'ten': _ten_thu(t), 'cu': a, 'moi': b} for (a, b), t in gom.items()]
    return kq + ([{'ten': 'Trễ cho phép', 'cu': f"{cu['muon_cho']} phút", 'moi': f"{moi['muon_cho']} phút"}] if cu['muon_cho'] != moi['muon_cho'] else [])


def chu_khac(cu, moi):
    return '; '.join(f"{i['ten']} {i['cu']} thành {i['moi']}" for i in khac(cu, moi))


# ---------- Xem và duyệt ----------
def dem(u):
    return N.db().execute("SELECT COUNT(*) FROM ca_de_nghi WHERE tt='cho'").fetchone()[0] if u['vai_he_thong'] == 'chu' else 0


DT.CHO_THEM.append(dem)


def _ds(u):
    """Chủ hệ thống thấy mọi đề nghị chờ, Quản trị nhân sự thấy để biết ca nào đang chờ. lech: ca đã đổi sau lúc gửi nên không duyệt được nữa."""
    ds = rows(N.db().execute("SELECT * FROM ca_de_nghi WHERE tt='cho' ORDER BY id LIMIT ?", (XEM_TOI_DA,)))
    ca, ids = N.lich_ca(), sorted({r['boi'] for r in ds})
    ten = {r['id']: r['ten'] for r in nen.db().execute(f"SELECT id,ten FROM tai_khoan WHERE id IN({','.join('?' * len(ids))})", ids)} if ids else {}
    so = {}
    for r in N.db().execute('SELECT ca_id,COUNT(*) n FROM nhan_vien WHERE nghi_viec=0 GROUP BY ca_id') if ds else ():
        i = r['ca_id'] if r['ca_id'] in ca else min(ca)
        so[i] = so.get(i, 0) + r['n']
    return [{'id': r['id'], 'ca_id': r['ca_id'], 'ten': ca[r['ca_id']]['ten'] if r['ca_id'] in ca else r['ten'], 'boi': ten.get(r['boi'], ''), 'luc': r['luc'], 'khac': khac(json.loads(r['cu']), json.loads(r['moi'])),
             'nguoi': so.get(r['ca_id'], 0), 'lech': _lech(ca, r), 'duyet_duoc': u['vai_he_thong'] == 'chu', 'rut_duoc': r['boi'] == u['id']} for r in ds]


def _lech(ca, r):
    c = ca.get(r['ca_id'])
    return not c or _chu({'lich': c['lich'], 'muon_cho': c['muon_cho']}) != r['cu']


def _xu(u, id_, viec, ly_do):
    """Trả (đề nghị, đơn nghỉ đã tính lại)."""
    with N.ghi() as d:
        r = one(d.execute('SELECT * FROM ca_de_nghi WHERE id=?', (id_,)))
        if not r:
            raise Loi('Không tìm thấy đề nghị này', 404)
        if viec == 'rut' and r['boi'] != u['id']:
            raise Loi('Chỉ người gửi rút được đề nghị này', 403)
        if r['tt'] != 'cho':
            raise Loi('Đề nghị này đã có người xử lý. Tải lại trang để xem', 409)
        if viec == 'duyet' and _lech(N.lich_ca(), r):
            raise Loi('Ca đã đổi sau lúc gửi đề nghị. Từ chối đề nghị này rồi nhờ người gửi sửa lại theo giờ hiện tại', 409)
        lai = ap_dung(d, r['ca_id'], json.loads(r['moi'])) if viec == 'duyet' else []
        nen.sua(d, 'ca_de_nghi', id_, {'tt': viec, 'xu_boi': u['id'], 'xu_luc': _luc(), 'ly_do': ly_do})
    return r, lai


@route('GET', '/tt/api/ns/cong/ca-de-nghi')
def xem_de_nghi(x):
    N.can_hr(x)
    return {'ds': _ds(x.user)}


@route('POST', '/tt/api/ns/cong/ca-de-nghi')
def xu_de_nghi(x):
    """{id, viec: duyet | tu_choi | rut, ly_do}. Chỉ Chủ hệ thống duyệt, từ chối; người gửi rút được."""
    N.can_hr(x)
    viec, ly_do = x.body.get('viec'), nen.chuoi(x.body.get('ly_do'), 300)
    if viec not in ('duyet', 'tu_choi', 'rut'):
        raise Loi('Chọn duyệt, từ chối hoặc rút')
    if viec != 'rut' and not x.la('chu'):
        raise Loi('Chỉ Chủ hệ thống duyệt được đề nghị đổi giờ ca', 403)
    if viec == 'tu_choi' and not ly_do:
        raise Loi('Ghi lý do từ chối để người gửi biết')
    r, lai = _xu(x.user, nen.so_nguyen(x.body.get('id'), 'Đề nghị'), viec, ly_do)
    doi = chu_khac(json.loads(r['cu']), json.loads(r['moi']))
    them = DT.bao_tinh_lai(x, lai)
    if viec == 'duyet':
        N.doi_cong()
    minh = ' Người gửi nay là Chủ hệ thống, tự duyệt' + (' vì không còn ai khác duyệt được' if tu_duyet(x.user) == 'mot_minh' else '') if viec == 'duyet' and r['boi'] == x.user['id'] else ''
    nen.nhat_ky(x.user['id'], {'duyet': 'Duyệt đổi giờ ca', 'tu_choi': 'Từ chối đổi giờ ca', 'rut': 'Rút đề nghị đổi giờ ca'}[viec], f"{r['ten']}: {doi}" + (f'; {them}' if them else '') + (f'. Lý do: {ly_do}' if ly_do else '') + ('.' + minh if minh else ''))
    if r['boi'] != x.user['id']:
        thong_bao.bao('don_kq', [r['boi']], f"Đề nghị đổi giờ ca {r['ten']} {'đã được duyệt' if viec == 'duyet' else 'bị từ chối'}", doi + '.' + (f' Lời nhắn: {ly_do}' if ly_do else ''), 'cham-cong', 'Xem ca làm', 'Nhân sự')
    DT._het_viec()
