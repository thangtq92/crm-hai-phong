"""Nguồn đơn bên ngoài (GIAO-KEO.md mục 6). Mỗi nguồn một tệp; phần dùng chung: khóa bí mật và chặn sửa đơn ở hai nơi."""
import json
import os
import threading

from .. import core, du_an, kho_khoa
from ..core import Loi

TEN = {'pancake': 'POS Cake'}
kiem_mk = None  # server.py đặt vào khi chạy riêng. Sau Trung tâm thì Trung tâm kiểm mật khẩu, bỏ nó khỏi gói rồi ký vào danh tính


def _tep():
    return os.path.join(os.path.dirname(core.DB_PATH), 'bi-mat.json')


def can_chu(x):
    """Đặt, đổi, bỏ khóa: chỉ Chủ hệ thống, theo cờ Trung tâm ký (chạy riêng thì quản lý là Chủ). Chủ dự án quyết ngày 31/12/2026."""
    if x.user.get('chu') is not True:
        raise Loi('Chỉ Chủ hệ thống đổi được khóa, ở màn Kết nối và khóa', 403)


def can_mk(x):
    """Trước khi lưu, bỏ khóa: đúng là Chủ và vừa gõ lại đúng mật khẩu. Máy đang mở sẵn mà người khác ngồi vào thì không đổi được khóa."""
    can_chu(x)
    if not (kiem_mk(x.ip, x.user['username'], x.body.get('mat_khau'), x.user['pw']) if kiem_mk else x.user.get('mk') is True):
        raise Loi('Mật khẩu của bạn chưa đúng')


def lay_khoa(nguon):
    return str(kho_khoa.doc(_tep()).get(nguon) or '')


def luu_khoa(nguon, khoa):
    """khoa rỗng = xóa. Chỉ nằm trong bi-mat.json cạnh tệp dữ liệu: không vào CSDL nên cũng không vào bản sao lưu."""
    def lam(d):
        d.pop(nguon, None)
        if khoa:
            d[nguon] = khoa
    try:
        kho_khoa.sua(_tep(), lam)
    except kho_khoa.DocHong:
        raise Loi('Máy chủ chưa đọc được tệp giữ khóa nên chưa lưu, để không mất khóa của các kết nối khác. Thử lại sau ít phút, vẫn vậy thì báo quản trị', 503) from None


def cau_hinh(db, nguon):
    r = db.execute('SELECT value FROM settings WHERE key=?', ('nguon_' + nguon,)).fetchone()
    return json.loads(r[0]) if r else {}


def ghi_cau_hinh(db, nguon, d):
    db.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',
               ('nguon_' + nguon, json.dumps(d, ensure_ascii=False)))


def dang_bat(db):
    """Nơi bán đang bật: {ma, ten}, hoặc None."""
    return next(({'ma': k, 'ten': TEN[k]} for k in TEN if cau_hinh(db, k).get('bat')), None)


def cho_giao_dien(db):
    d, m = dang_bat(db), _day()
    if d and m:
        d['day'] = m.bat(db)
    return {'don_ngoai': d, 'ten_nguon': TEN, 'cua_hang': [r[0] for r in db.execute("SELECT DISTINCT cua_hang FROM orders WHERE cua_hang<>'' ORDER BY 1 LIMIT 200")]}


# ---------- Đẩy đơn sang nơi bán (pk_day.py). Dự án không khai "day" thì mọi hàm dưới đây như không có ----------
def _day():
    """Mô đun đẩy đơn, None nếu dự án không cho phép."""
    if (du_an.D['ket_noi'].get('pancake') or {}).get('day') is not True:
        return None
    from . import pk_day  # muộn để khỏi vòng
    return pk_day


def day_bat(db):
    m = _day()
    return bool(m and m.bat(db))


def doi_bat(db):
    """Đơn đổi hàng có được lên ở CRM rồi đẩy sang nơi bán không. Mặc định tắt: quản lý bật riêng ở màn Đồng bộ POS."""
    return day_bat(db) and cau_hinh(db, _day().MA_CH).get('doi') is True


def _sinh(db, oid):
    """Đơn do CRM lên và đã xếp hàng sang nơi bán, kể cả khi chưa kịp sang."""
    return bool(_day() and db.execute('SELECT 1 FROM pos_day WHERE order_id=? AND sinh=1', (oid,)).fetchone())


def noi_chat(x, hid, oid):
    """Đơn lên từ một hội thoại Pancake: ghi lại để hội thoại hết nằm trong danh sách cần làm, và để đơn sang nơi bán vẫn mang đúng Page, quảng cáo."""
    if hid and 'chat' in du_an.D['ket_noi'] and x.co('tin-nhan'):
        from . import pk_chat
        pk_chat.noi_don(x, str(hid)[:120], oid)


def kich_ban(db):
    """Kịch bản của dự án, kèm câu chốt của đội mà quản lý đã duyệt (dự án có nối hội thoại)."""
    if 'chat' not in du_an.D['ket_noi']:
        return core.kich_ban()
    from .. import cau_chot
    return cau_chot.kem_kich_ban(db)


def giu_chat():
    """Số ngày CRM giữ nội dung hội thoại Page, None khi dự án không nối hội thoại. Xóa khách không xóa hội thoại: hết hạn này thì tự xóa."""
    if 'chat' not in du_an.D['ket_noi']:
        return None
    from . import pk_chat
    return pk_chat.GIU


def goc_chat(db, oid):
    if 'chat' not in du_an.D['ket_noi']:
        return {}
    from . import pk_chat
    return pk_chat.goc_don(db, oid)


def thuoc_pos(db, o):
    return o['nguon'] in TEN or _sinh(db, o['id'])


def tra_o_ngoai(db, o):
    """Đơn lên từ nơi bán: cách thanh toán do nơi đó ghi, lượt lấy về sau sẽ chép lại."""
    return o['nguon'] in TEN and not _sinh(db, o['id'])


def kiem_dong(db, dong):
    """Gọi trước khi tạo đơn: món nào nơi bán không nhận thì báo ngay."""
    if day_bat(db):
        _day().kiem_dong(db, dong)


def _len(db):
    """Mô đun combo, hãng, phí cho màn Lên đơn; None nếu đơn của dự án không lên từ CRM sang nơi bán."""
    if not day_bat(db):
        return None
    from . import pk_len
    return pk_len


def len_don(db, uid):
    """Phần của nơi bán cho màn Lên đơn: combo để sale chọn, hãng vận chuyển đang nối kèm bảng phí."""
    m = _len(db)
    if not m:
        return {}
    ds, bo = m.combo(db)
    hang = m.hang(db)
    from . import pk_di
    mac = pk_di.mac_dinh(db, uid, pk_di.ds_hang(db))['hang']
    return {'combo_pos': ds, 'combo_bo': bo, 'hang': hang, 'mac_hang': mac if any(h['id'] == mac for h in hang) else ''}


def tinh_combo(db, dong, ship, chon):
    """Ưu đãi của combo sale chọn, None nếu không chọn combo nào."""
    if not chon:
        return None
    m = _len(db)
    if not m:
        raise Loi('Dự án này chưa bán theo combo của nơi bán')
    return m.tinh(db, dong, ship, chon)


def ten_hang(db, k):
    """Tên hãng vận chuyển sale chọn lúc lên đơn."""
    m = _len(db) if k else None
    return m.ten_hang(db, k) if m else ''


def xep_day(db, o, uid, viec, truoc=None):
    """Xếp việc đẩy trong cùng giao dịch với việc sửa đơn. viec: tao | sua | huy. Đơn CRM có từ trước khi bật thì không tự đẩy.
    truoc = dòng hàng trước khi đổi món hay tiền (o là đơn trước khi đổi): nơi bán phải nhận cả món và tiền mới."""
    m = _day()
    if m and (m.bat(db) if viec == 'tao' else thuoc_pos(db, o) and (m.bat(db) or m.con_viec(db, o['id']))):
        m.xep(db, o['id'], uid, viec)
        if truoc is not None:
            m.doi_mon(db, o, truoc)
        danh_thuc_sau()


def xac_nhan(db, o, uid, tt):
    """Vừa ghi kết quả gọi tt: đã xác nhận thì báo sang nơi bán, nếu quản lý bật (pk_xn.py)."""
    if day_bat(db):
        from . import pk_xn
        pk_xn.xep(db, o, uid, tt)


_sap_goi = threading.Event()


def danh_thuc_sau():
    """Đánh thức vòng đẩy sau khi giao dịch đang mở lưu xong. Người đang ghi giữ core.LOCK tới lúc lưu xong, nên lấy được khóa là đã lưu."""
    def cho():
        with core.LOCK:
            _sap_goi.clear()
        _day().danh_thuc()
    if _day() and not _sap_goi.is_set():
        _sap_goi.set()
        threading.Thread(target=cho, daemon=True).start()


def kem(db, ds):
    """Gắn d['day'], d['di'], d['xn'] (tình trạng đẩy đơn, đi đơn, báo đã xác nhận) vào danh sách đơn."""
    m = _day()
    if m and ds:
        from . import pk_di, pk_xn
        m.kem(db, ds)
        pk_di.kem(db, ds)
        pk_xn.kem(db, ds)


def chan_tao(db, day=False):
    """Mỗi đơn chỉ lên ở một nơi, lên cả hai thì trùng. day=True: nơi gọi có xếp việc đẩy đơn đi (xep_day), nên bật đẩy thì được lên ở CRM."""
    d = dang_bat(db)
    if d and not (day and day_bat(db)):
        raise Loi(f"Đơn của dự án này lên ở {d['ten']}. CRM tự lấy về sau ít phút")


def chan_sua(db, o, viec='khac'):
    """Đơn thuộc nơi khác thì trạng thái, tiền do nơi đó quyết. Tắt kết nối rồi thì sửa được ở đây.
    viec: sua (người nhận, địa chỉ, ghi chú), huy, thu, bo_thu, gui (tự chọn hãng, mã vận đơn), xoa, khac."""
    sinh = _sinh(db, o['id'])
    if not sinh and o['nguon'] not in TEN:
        return
    ten = TEN.get(o['nguon'], TEN['pancake'])
    if viec == 'xoa' and sinh:
        raise Loi(f'Đơn này đã lên {ten} hoặc đang chờ sang, không xóa được. Khách không lấy nữa thì hủy đơn')
    if day_bat(db):
        if viec == 'xoa':
            raise Loi(f'Đơn này có ở {ten}, không xóa được. Khách không lấy nữa thì hủy đơn')
        if viec == 'gui':
            raise Loi(f'Đơn này gửi hàng qua {ten}. Bấm nút Đi đơn để chọn hãng, mã vận đơn tự về')
        if viec in ('sua', 'huy') and o['status'] == 'Chờ giao':  # đã ra lệnh gửi thì hãng cầm bản cũ, sửa ở CRM không tới được tờ vận đơn
            from . import pk_di
            vuong = pk_di.dang_di(db, o['id']) or o['ma_vd'] and f"Đơn đã có mã vận đơn {o['ma_vd']}. Muốn đổi thì hủy vận đơn ở {ten} trước"
            if vuong:
                raise Loi(vuong)
        if viec in ('sua', 'huy') and o['status'] == 'Chờ giao' or viec == 'thu' and o['pay'] == 'Chuyển khoản' or viec == 'bo_thu' and o['nguon'] not in TEN:
            return
        if viec in ('sua', 'huy'):
            raise Loi(f"Đơn đang \"{o['status']}\", chỉ sửa hoặc hủy được khi còn Chờ giao. Từ đây {ten} quyết, CRM tự cập nhật")
        if viec == 'bo_thu':  # bỏ ở CRM thì lượt lấy về sau lại ghi là đã thu
            raise Loi(f'Tiền đã thu của đơn này có ở {ten}. Sửa ở {ten}, CRM tự cập nhật')
        raise Loi(f"{'Tiền thu hộ' if viec == 'thu' else 'Bước giao hàng của đơn này'} do {ten} quyết, CRM tự cập nhật theo sau ít phút")
    if o['nguon'] in TEN:
        if cau_hinh(db, o['nguon']).get('bat'):
            raise Loi(f"Đơn này lấy từ {ten}. Hãy sửa ở {ten}, CRM tự cập nhật theo sau ít phút")
    elif (viec in ('gui', 'khac') or viec == 'thu' and o['pay'] != 'Chuyển khoản') and _day().con_viec(db, o['id']):  # giao tay bây giờ thì lúc bật lại đơn vẫn sang, thành gửi hai lần; thu COD bây giờ thì đơn sang vẫn đòi khách tiền lần nữa
        raise Loi(f'Đơn đang chờ sang {ten} mà chiều đẩy đang tắt. Bật lại, hoặc bỏ việc này ở màn Đồng bộ POS rồi làm tiếp')
