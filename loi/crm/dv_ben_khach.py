"""Người phía khách (dv_dt) ở việc hai bên cùng làm: vai ở Bài mạng xã hội, Sản xuất nội dung (cột dt), và người cùng tham gia hạng mục (dv_ph loại dt).

Cột dt là JSON {vai: [mã dv_dt]}, vai trống thì không có khóa. Người mình vẫn ở các cột viet_id, lam_id... như cũ, nên một vai có thể có cả hai bên.
Chỉ để đội mình biết ai phía khách giữ phần nào: không mở thêm gì ở cổng đối tác (dv_cong.py không đọc các chỗ này)."""
import json

from .core import Loi, bay_gio, chen, doc_int, rows, sua

VAI_BAI = {'viet': 'Người viết', 'duyet': 'Người duyệt'}
TOI_DA = 10  # số người phía khách tối đa của một vai
DANG_MO = (('dv_bai', 'tt<5'), ('dv_sx', 'xong=0'))
CO = "EXISTS(SELECT 1 FROM json_each({c}) v,json_each(v.value) i WHERE i.value=?)"  # {c}: cột dt. Một tham số: mã người phía khách, ở bất kỳ vai nào
CUNG = "EXISTS(SELECT 1 FROM dv_ph k WHERE k.hm_id=h.id AND k.loai='dt' AND k.ai=?)"


def vai_sx(L):
    """{vai: tên} của một loại sản xuất, từ khai báo nguoi của loại đó."""
    return {k[:-3]: t for k, t in L['nguoi'].items()} | {'duyet': 'Người duyệt'}


def dang_dung(db, ids):
    """Tập mã còn dùng trong số ids."""
    return {r[0] for r in db.execute('SELECT id FROM dv_dt WHERE bo=0 AND id IN(SELECT value FROM json_each(?))', (json.dumps(list(ids)),))}


def _ds_ma(db, v, ten, giu=()):
    if not isinstance(v, list) or len(v) > TOI_DA:
        raise Loi(f'{ten} phía khách: chọn tối đa {TOI_DA} người')
    ds = [i for i in dict.fromkeys(doc_int(i, f'{ten} phía khách') for i in v) if i]
    if {i for i in ds if i not in giu} - dang_dung(db, ds):
        raise Loi(f'{ten} không còn trong danh sách phía khách, chọn người khác')
    return ds


def _can_quyen(user):
    from . import quyen
    if not quyen.co(user, 'dt_moi'):
        raise Loi('Giao việc cho người phía khách cần quyền Quản lý người phía khách', 403)


def doc(db, user, vai, v, cu='{}'):
    """{vai: [mã]} gửi lên → chữ JSON để ghi. Vai không gửi thì giữ nguyên. Người đang ghi mà đã bỏ thì không kiểm lại, để sửa chỗ khác không bị chặn."""
    giu = json.loads(cu or '{}')
    if v is None:
        return cu or '{}'
    if not isinstance(v, dict) or set(v) - set(vai):
        raise Loi('Vai của người phía khách không hợp lệ')
    moi = giu | {k: _ds_ma(db, ds, vai[k], giu.get(k, ())) for k, ds in v.items()}
    moi = {k: moi[k] for k in vai if moi.get(k)}
    if moi == giu:
        return cu or '{}'
    _can_quyen(user)
    return json.dumps(moi)


def hien(db, ds):
    """Đổi cột dt của từng dòng thành {vai: [{id, ten}]} cho màn. Một câu hỏi cho cả danh sách."""
    for r in ds:
        r['dt'] = json.loads(r['dt'])
    ma = {i for r in ds for v in r['dt'].values() for i in v}
    ten = dict(db.execute('SELECT id,ten FROM dv_dt WHERE id IN(SELECT value FROM json_each(?))', (json.dumps(list(ma)),)).fetchall()) if ma else {}
    for r in ds:
        r['dt'] = {k: [{'id': i, 'ten': ten[i]} for i in v if i in ten] for k, v in r['dt'].items()}
    return ds


def chon(x):
    """Người phía khách để chọn, để lọc. Người chỉ thấy phần mình thì không có danh sách này."""
    from . import dv_ht
    return [{k: r[k] for k in ('id', 'ten', 'chuc')} for r in dv_ht.ds_dt(x.db)] if x.co('xem_het') else []


def go(db, i, het=False):
    """Người phía khách i không còn: gỡ khỏi bài, mục sản xuất chưa xong. het: gỡ cả ở việc đã xong, dùng khi xóa hẳn dòng vì mã có thể được dùng lại."""
    db.execute('UPDATE dv_nh SET chu_ten=COALESCE((SELECT ten FROM dv_dt WHERE id=chu_dt),chu_ten),chu_dt=NULL WHERE chu_dt=?', (i,))  # chủ kênh lãnh đạo: giữ tên dạng chữ
    for bang, mo in DANG_MO:
        for r in rows(db.execute(f"SELECT id,dt FROM {bang} b WHERE {CO.format(c='b.dt')}{'' if het else f' AND b.{mo}'}", (i,))):
            con = {k: c for k, v in json.loads(r['dt']).items() if (c := [n for n in v if n != i])}
            sua(db, bang, r['id'], dict(dt=json.dumps(con), updated=bay_gio()))
    if het:
        db.execute('UPDATE dv_abm SET dt_id=NULL WHERE dt_id=?', (i,))


# ---------- Người phía khách cùng tham gia một hạng mục ----------
def cung(db, hm):
    return rows(db.execute("SELECT d.id,d.ten FROM dv_ph k JOIN dv_dt d ON d.id=k.ai WHERE k.hm_id=? AND k.loai='dt' ORDER BY d.ten,d.id", (hm,)))


def ghi_cung(db, user, hm, v):
    """Ghi lại danh sách người phía khách cùng tham gia. Trả True khi có đổi."""
    cu = {r['id'] for r in cung(db, hm)}
    moi = set(_ds_ma(db, v, 'Người tham gia', cu))
    if moi == cu:
        return False
    _can_quyen(user)
    db.execute("DELETE FROM dv_ph WHERE hm_id=? AND loai='dt'", (hm,))
    for i in sorted(moi):
        chen(db, 'dv_ph', dict(hm_id=hm, loai='dt', ai=i))
    return True


def cua_viec(db, ids):
    """{mã hạng mục: [mã người phía khách cùng tham gia]}."""
    kq = {}
    for h, i in db.execute("SELECT hm_id,ai FROM dv_ph WHERE loai='dt' AND hm_id IN(SELECT value FROM json_each(?)) ORDER BY ai", (json.dumps(list(ids)),)):
        kq.setdefault(h, []).append(i)
    return kq
