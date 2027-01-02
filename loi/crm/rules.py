"""Quy tắc nghiệp vụ dùng chung. Mọi API đi qua đây, không tự viết lại quy tắc. Bước nào dự án khác nhau thì gọi luat.py.

Các nguyên tắc xuyên suốt:
- Trạng thái khách đã có đơn luôn suy từ đơn hàng (tt_tu_don), không đặt tay.
- Khách còn chăm được thì luôn có việc tiếp theo (giu_lich). Chỉ khi nhân viên tự hủy việc mới có thể trống lịch.
- Khách cũ nạp vào chưa ai chăm (trong_kho=1) thì không tự sinh việc. Có người liên hệ, lên đơn, thêm việc hoặc được giao thì ra kho (ra_kho).
- Đơn đổi (loai='Đổi') không tính là một lần mua.
"""
import json
import sqlite3

from . import ban_giao, cham_lai, du_an, mat_khach, quy_trinh, quyen
from .core import (KENH, KET_QUA, MOC_CSKH, MOC_FOLLOW, NGOAI_LE, PIPELINE, TU_DONG, KetNoiDoc, Loi, bay_gio, cai_dat, chen,
                   chuoi, cong_ngay, doc_gio, doc_ngay, ghi_chen, hom_nay, ngay_vn, one, rows, sua)
from .doanh_so import nhap

DUNG_HAN = ('Sai số', 'Không nhu cầu')  # dừng chăm, không cần việc tiếp theo
LIEN_HE = ('goi', 'follow', 'cskh', 'khac')  # việc phải liên hệ khách; còn lại là 'giao', 'su_co'
CAN_DON = {'Đang CSKH': 1, 'Đến kỳ Resale': 1, 'Khách mua lại': 2}  # số đơn đã giao tối thiểu để chọn tay
VIEC_RUNOUT = 'Hỏi lượng còn, tư vấn bổ sung'
VIEC_DE_SO = 'Gọi khách vừa để lại số'
VIEC_DOI = 'Hỏi thăm hàng vừa đổi'
TRE_LAU = 7  # việc liên hệ quá hẹn hơn số ngày này là trễ lâu
VIEC_DINH_KY = 'Hỏi thăm định kỳ, gợi ý mua lại'
CHUA_LICH = ("c.dnc=0 AND c.trong_kho=0 AND c.status NOT IN('Sai số','Không nhu cầu') AND NOT EXISTS("
             "SELECT 1 FROM tasks t WHERE t.customer_id=c.id AND t.status IN('cho','tam_dung'))")
CO_SU_CO = "EXISTS(SELECT 1 FROM incidents i WHERE i.customer_id=c.id AND i.status='Đang xử lý')"  # khách đang có sự cố chưa xử lý xong, trên customers c


# ---------- Đọc ----------
def lay_khach(db, cid, user=None):
    """Lấy khách, kiểm quyền: sale chỉ thấy khách của mình."""
    c = one(db.execute('SELECT * FROM customers WHERE id=?', (cid,)))
    if not c or (user and not quyen.co(user, 'xem_het') and c['owner_id'] != user['id'] and not ban_giao.duoc_mo(db, c['id'], user['id'])):
        raise Loi('Không tìm thấy khách, hoặc khách do người khác phụ trách', 404)
    return c


def dang_su_co(db, cid):
    return db.execute("SELECT 1 FROM incidents WHERE customer_id=? AND status='Đang xử lý'", (cid,)).fetchone() is not None


def con_viec(db, cid):
    return db.execute("SELECT 1 FROM tasks WHERE customer_id=? AND status IN('cho','tam_dung')", (cid,)).fetchone() is not None


def don_dang_di(db, cid):
    """Đơn chưa xong; có nhiều đơn thì ưu tiên đơn đang giao. Khách mới để lại số, chưa có món nào thì chưa phải đơn."""
    return one(db.execute(f"""SELECT id,status FROM orders WHERE customer_id=? AND status IN('Chờ giao','Đang giao') AND NOT {nhap('')}
        ORDER BY status='Đang giao' DESC, id DESC""", (cid,)))


def don_cuoi(db, cid):
    """Đơn khách nhận gần nhất: lịch CSKH chạy theo đơn này. Đơn đổi chỉ dùng khi không còn đơn bán nào đã giao."""
    return one(db.execute("""SELECT id,COALESCE(NULLIF(delivered,''),substr(created,1,10)) delivered FROM orders WHERE customer_id=? AND status='Giao thành công'
        ORDER BY loai='Đổi',2 DESC,id DESC""", (cid,)))


def so_don_da_giao(db, cid):
    """Số lần mua đã nhận: mấy đơn lên trong cùng một ngày là một lần, như khach_mua.py."""
    return db.execute("SELECT COUNT(DISTINCT substr(created,1,10)) n FROM orders WHERE customer_id=? AND status='Giao thành công' AND loai<>'Đổi'", (cid,)).fetchone()['n']


def _la_doi(db, oid):
    return db.execute('SELECT loai FROM orders WHERE id=?', (oid,)).fetchone()['loai'] == 'Đổi'


def tt_tu_don(db, cid, mot_don='Đang CSKH'):
    """Nơi duy nhất suy trạng thái khách từ đơn. None = không có đơn nào còn hiệu lực."""
    d = don_dang_di(db, cid)
    if d:
        return 'Đang giao hàng' if d['status'] == 'Đang giao' else 'Đã chốt đơn'
    n = so_don_da_giao(db, cid) or int(don_cuoi(db, cid) is not None)  # chỉ còn giữ hàng từ đơn đổi vẫn là khách đã mua
    if n < 2:
        return mot_don if n else None
    return 'Khách trung thành' if n >= cai_dat(db)['so_don_trung_thanh'] else 'Khách mua lại'


def tam_dung_ban(c):
    """Khách chưa được tư vấn mua theo luật riêng của dự án. None = bán bình thường."""
    return du_an.luat().tam_dung_ban(c)


def ly_do_chan_ban(db, c):
    """Danh sách lý do chưa được chốt đơn. Rỗng = được bán."""
    r = []
    if c['dnc']:
        r.append('Khách đã từ chối liên hệ')
    if dang_su_co(db, c['id']):
        r.append('Khách đang có sự cố kích ứng hoặc khiếu nại chưa xử lý xong')
    tam = tam_dung_ban(c)
    if tam:
        r.append(tam['ly_do'])
    return r + du_an.luat().chan_ban(db, c)


# ---------- Ghi ----------
def ghi(db, cid, uid, type_, content, result=''):
    return chen(db, 'activities', dict(customer_id=cid, user_id=uid, type=type_, content=content, result=result, created=bay_gio()))


def tao_viec(db, c, kind, title, due, milestone=None, order_id=None, incident_id=None, owner_id=None, gio=''):
    if kind in LIEN_HE and c['dnc']:
        return None
    if kind in LIEN_HE:
        ra_kho(db, c, None)
    tt = 'tam_dung' if kind in LIEN_HE and dang_su_co(db, c['id']) else 'cho'
    return chen(db, 'tasks', dict(customer_id=c['id'], owner_id=owner_id or c['owner_id'], kind=kind, milestone=milestone, title=title,
                                  due=due, gio=gio, order_id=order_id, incident_id=incident_id, status=tt, created=bay_gio()))


def ra_kho(db, c, uid):
    """Khách cũ bắt đầu được chăm: từ đây có lịch như khách thường. Gọi nhiều lần không sao."""
    if c.get('trong_kho', 1) and db.execute('UPDATE customers SET trong_kho=0 WHERE id=? AND trong_kho=1', (c['id'],)).rowcount:
        ghi(db, c['id'], uid, 'he_thong', 'Bắt đầu chăm lại khách cũ')
    c['trong_kho'] = 0


def huy_viec(db, cid, kinds, order_id=None):
    s = f"UPDATE tasks SET status='huy' WHERE customer_id=? AND status IN('cho','tam_dung') AND kind IN({','.join('?' * len(kinds))})"
    a = [cid, *kinds]
    if order_id:
        s += ' AND order_id=?'
        a.append(order_id)
    db.execute(s, a)


def giu_lich(db, c, ten, sau=0):
    """Khách còn chăm được mà hết việc thì tạo việc tiếp theo, để không ai bị bỏ quên."""
    if not c.get('trong_kho') and not c['dnc'] and c['status'] not in DUNG_HAN and not con_viec(db, c['id']):
        tao_viec(db, c, 'goi', ten, cong_ngay(hom_nay(), sau))


def _dat(db, c, moi, uid, ly_do=''):
    if moi and c['status'] != moi:
        ghi(db, c['id'], uid, 'trang_thai', f"{c['status']} → {moi}" + (f': {ly_do}' if ly_do else ''))
        sua(db, 'customers', c['id'], dict(status=moi, updated=bay_gio()))
        c['status'] = moi


def dat_tu_dong(db, c, moi, uid, ly_do=''):
    """Đổi trạng thái do đơn hàng; không đè lên 'Từ chối liên hệ' / 'Khiếu nại' đang mở (xong sự cố sẽ tính lại từ đơn)."""
    if not c['dnc'] and not dang_su_co(db, c['id']):
        _dat(db, c, moi, uid, ly_do)


# ---------- Lịch nhắc ----------
def _len_lich(db, c, kind, moc, goc, order_id=None, bo=()):
    """Tạo việc cho từng mốc. Mốc đã trôi qua: chỉ giữ mốc gần nhất và đưa về hôm nay, tránh gọi dồn."""
    nay = hom_nay()
    ds = [(m, cong_ngay(goc, m)) for m in sorted(moc)]
    qua, sau = [x for x in ds if x[1] < nay], [x for x in ds if x[1] >= nay]
    if qua and not any(d == nay for _, d in sau):
        sau.insert(0, (qua[-1][0], nay))
    for m, d in sau:
        if m not in bo:
            tao_viec(db, c, kind, moc[m], d, milestone=m, order_id=order_id)


def lich_follow(db, c):
    """Lịch MOC_FOLLOW tính từ lần tư vấn đầu. Đổi trạng thái qua lại không làm lịch chạy lại từ đầu."""
    if don_cuoi(db, c['id']) or don_dang_di(db, c['id']):
        return
    tam = tam_dung_ban(c)
    if tam:
        huy_viec(db, c['id'], ['goi', 'follow'])
        tao_viec(db, c, 'goi', tam['viec'], cong_ngay(hom_nay(), tam['sau']))
        return
    if db.execute("SELECT 1 FROM tasks WHERE customer_id=? AND kind='follow' AND status IN('cho','tam_dung')", (c['id'],)).fetchone():
        return
    goc = c['tu_van_dau']
    if not goc or cong_ngay(goc, max(MOC_FOLLOW)) < hom_nay():
        goc = hom_nay()
        sua(db, 'customers', c['id'], dict(tu_van_dau=goc))
        c['tu_van_dau'] = goc
    xong = {r['milestone'] for r in db.execute(
        "SELECT milestone FROM tasks WHERE customer_id=? AND kind='follow' AND status='xong' AND done_at>=?", (c['id'], goc))}
    huy_viec(db, c['id'], ['goi'])
    _len_lich(db, c, 'follow', MOC_FOLLOW, goc, bo=xong)


def lich_cskh(db, c, order_id, ngay_nhan):
    """Lịch MOC_CSKH của đơn nhận gần nhất. Mốc của đơn này đã làm thì không làm lại."""
    if c['status'] in DUNG_HAN or c.get('trong_kho'):
        return
    huy_viec(db, c['id'], ['cskh', 'follow', 'goi'])
    xong = {r['milestone'] for r in db.execute(
        "SELECT milestone FROM tasks WHERE order_id=? AND kind='cskh' AND status='xong'", (order_id,))}
    _len_lich(db, c, 'cskh', MOC_CSKH, ngay_nhan, order_id, xong)
    giu_lich(db, c, VIEC_DINH_KY, quy_trinh.dinh_ky())


def viec_runout(db, c, runout):
    """Hỏi lượng còn trước ngày dự kiến hết 7 ngày. runout rỗng = bỏ việc này."""
    db.execute("UPDATE tasks SET status='huy' WHERE customer_id=? AND kind='khac' AND title=? AND status IN('cho','tam_dung')",
               (c['id'], VIEC_RUNOUT))
    if runout and c['status'] not in DUNG_HAN:
        tao_viec(db, c, 'khac', VIEC_RUNOUT, max(hom_nay(), cong_ngay(runout, -7)))


def hen_ngay(db, c, ten, ngay, gio='', moc=None):
    """Khách hẹn ngày cụ thể: tôn trọng ngày đó, không gọi trước hẹn. Mốc CSKH tới hạn trước hẹn thì dời tới ngày hẹn, không mất.
    moc: mốc chăm vừa gọi mà không nghe máy, chưa làm được nên chính nó dời tới ngày hẹn, không thêm việc gọi."""
    huy_viec(db, c['id'], ['goi'])
    if moc:
        sua(db, 'tasks', moc['id'], dict(due=ngay, gio=gio))
    db.execute("UPDATE tasks SET status='huy' WHERE customer_id=? AND kind='follow' AND status IN('cho','tam_dung') AND due<=? AND id<>?", (c['id'], ngay, moc['id'] if moc else 0))
    if moc and moc['kind'] == 'follow':
        return
    cs = rows(db.execute("""SELECT id,milestone,title FROM tasks WHERE customer_id=? AND kind='cskh' AND status IN('cho','tam_dung') AND due<=?
        ORDER BY due,id""", (c['id'], ngay)))
    if not cs:
        return tao_viec(db, c, 'goi', ten, ngay, gio=gio)
    giu = cs[0] if cs[0]['milestone'] == 0 else cs[-1]  # chưa hướng dẫn dùng thì phải hướng dẫn trước
    for v in cs:
        sua(db, 'tasks', v['id'], dict(due=ngay, gio=gio) if v is giu else dict(status='huy'))


def xong_nhac_mua(db, c, uid, ket_qua):
    """Khách vừa được nhắn mời mua lại: việc nhắc mua lại đã tới hạn của chính khách đó coi như xong, để không ai nhắn lần nữa (YC-212).
    Chỉ đóng mốc mời mua lại, việc gợi ý mua lại định kỳ, việc hỏi lượng còn để bán thêm. Mốc chăm khác, việc hẹn giờ, giao hàng, sự cố, việc tự đặt tên giữ nguyên.
    Việc còn đúng hạn thì ghi cho uid, người đã nhắn. Việc đã quá hạn giữ nguyên người đang giữ, để phần trễ không chuyển sang người làm hộ. Trả số việc đã đóng."""
    ds = rows(db.execute("""SELECT id,kind,milestone FROM tasks WHERE customer_id=? AND status='cho' AND due<=? AND gio=''
        AND (kind='cskh' AND milestone IN(SELECT value FROM json_each(?)) OR title IN(?,?)) ORDER BY due DESC,id DESC""",
                         (c['id'], hom_nay(), json.dumps(quy_trinh.moc_mua_lai()), VIEC_DINH_KY, VIEC_RUNOUT)))
    moc = [v for v in ds if v['kind'] == 'cskh']
    cu = json.dumps([v['id'] for v in moc[1:]])  # mốc dồn: chỉ mốc mới nhất tính là xong, như quet()
    db.execute("UPDATE tasks SET status='huy', result='Gộp vào mốc sau' WHERE id IN(SELECT value FROM json_each(?))", (cu,))
    db.execute("UPDATE tasks SET status='xong', done_at=?, result=?, owner_id=CASE WHEN due<? THEN owner_id ELSE ? END WHERE id IN(SELECT value FROM json_each(?))",
               (bay_gio(), ket_qua, hom_nay(), uid, json.dumps([v['id'] for v in ds if v not in moc[1:]])))
    if ds:
        if moc and c['status'] == 'Đến kỳ Resale':
            dat_tu_dong(db, c, tt_tu_don(db, c['id']), uid)
        giu_lich(db, c, VIEC_DINH_KY, quy_trinh.dinh_ky())
    return len(ds)


def _viec_toi_han(db, cid):
    """Việc liên hệ đang tới hạn, dùng khi ghi kết quả từ hồ sơ mà không bấm vào việc cụ thể."""
    return one(db.execute("""SELECT * FROM tasks WHERE customer_id=? AND status='cho' AND kind IN('goi','follow','cskh') AND due<=?
        ORDER BY due DESC,id DESC LIMIT 1""", (cid, hom_nay())))


# ---------- Trạng thái ----------
def chan_lien_he(db, c, uid, ly_do='', mat='', mat_ghi='', nap=False):
    """Khách từ chối: dừng mọi lịch nhắc (trừ giao đơn đang đi và sự cố đang xử lý), nhớ số để không nhập lại.
    mat, mat_ghi: lý do mất khách đã chọn (mat_khach.py). nap=True: dữ liệu nạp từ ngoài, được phép chưa có lý do."""
    dong = mat_khach.dong(mat, mat_ghi, nap)
    huy_viec(db, c['id'], LIEN_HE)
    sua(db, 'customers', c['id'], dict(dnc=1, consent='Từ chối', **dong))
    db.execute('INSERT OR IGNORE INTO chan_so(phone,created) VALUES(?,?)', (c['phone'], bay_gio()))
    db.execute("UPDATE xin_giam SET status='huy' WHERE customer_id=? AND status='cho' AND don_id IS NULL", (c['id'],))
    c.update(dnc=1, **dong)
    _dat(db, c, 'Từ chối liên hệ', uid, mat_khach.chu(dong, ly_do))


def _mo_lai(db, c, uid, moi):
    """Khách quay lại sau khi đã dừng: trạng thái và lịch theo đơn nếu đã mua."""
    _dat(db, c, tt_tu_don(db, c['id']) or moi, uid)
    cu = don_cuoi(db, c['id'])
    if cu:
        lich_cskh(db, c, cu['id'], cu['delivered'])


def doi_trang_thai(db, c, moi, user, ly_do='', mat='', mat_ghi=''):
    """Đổi trạng thái bằng tay. Đóng khách thì phải có mat, như chan_lien_he."""
    cid, uid = c['id'], user['id']
    if moi not in PIPELINE + NGOAI_LE:
        raise Loi('Trạng thái không hợp lệ')
    if moi in TU_DONG:
        raise Loi(f'"{moi}" tự cập nhật từ đơn hàng hoặc phiếu sự cố, không chọn tay')
    if moi == 'Từ chối liên hệ':
        return None if c['dnc'] else chan_lien_he(db, c, uid, ly_do, mat, mat_ghi)
    dong = mat_khach.dong(mat, mat_ghi) if moi in mat_khach.DONG else None
    if dang_su_co(db, cid):
        raise Loi('Khách đang có sự cố chưa xử lý xong')
    dung = c['dnc'] or c['status'] in DUNG_HAN
    if c['dnc']:
        if not quyen.co(user, 'khach_mo_lai'):
            raise Loi('Khách đã từ chối liên hệ. Chỉ quản lý được mở lại', 403)
        if not ly_do:
            raise Loi('Cần ghi lý do mở lại liên hệ (ví dụ: khách chủ động nhắn lại)')
    if (not c['dnc'] or moi in DUNG_HAN) and don_dang_di(db, cid):
        raise Loi('Khách còn đơn chưa giao xong. Cập nhật đơn hàng, trạng thái sẽ tự đổi')
    n = so_don_da_giao(db, cid)
    can = {**CAN_DON, 'Khách trung thành': cai_dat(db)['so_don_trung_thanh']}.get(moi, 0)
    if n < can:
        raise Loi(f'"{moi}" chỉ dành cho khách đã nhận từ {can} đơn')
    if n and not can and not dung and moi != 'Sai số':
        raise Loi('Khách đã mua hàng, trạng thái đi theo đơn và lịch chăm sóc')
    if c['dnc']:
        sua(db, 'customers', cid, dict(dnc=0, consent='Chưa hỏi'))
        db.execute('DELETE FROM chan_so WHERE phone=?', (c['phone'],))
        c.update(dnc=0, consent='Chưa hỏi')
        ghi(db, cid, uid, 'he_thong', f'Mở lại liên hệ: {ly_do}')
    if moi in DUNG_HAN:
        huy_viec(db, cid, LIEN_HE)
        if dong and c['status'] == moi:  # đang đóng sẵn, chỉ ghi lại lý do: giữ ngày đóng cũ
            del dong['dong_luc']
        sua(db, 'customers', cid, dict(tu_van_dau='', **(dong or {})))
        return _dat(db, c, moi, uid, mat_khach.chu(dong, ly_do) if dong else ly_do)
    if dung:
        _mo_lai(db, c, uid, moi)
    else:
        _dat(db, c, moi, uid, ly_do)
    if moi in ('Đã tư vấn giải pháp', 'Đang Follow'):
        lich_follow(db, c)
    giu_lich(db, c, 'Gọi lại khách')


# ---------- Ghi kết quả liên hệ ----------
def _nho_may(db, c, t, uid):
    """Không nghe máy. Mỗi ngày chỉ đếm một lần nhỡ dù gọi mấy cuộc. Trả (tên việc, ngày) để hẹn lại, hoặc None."""
    da_dem = db.execute("""SELECT COUNT(*) n FROM activities WHERE customer_id=? AND type='lien_he' AND created>=? AND result LIKE '%: Không nghe máy'""",
                        (c['id'], hom_nay())).fetchone()['n'] > 1
    lan = max(c['miss_count'] + (0 if da_dem else 1), 1)
    sua(db, 'customers', c['id'], dict(miss_count=lan))
    if c['status'] in DUNG_HAN and tt_tu_don(db, c['id']):
        _mo_lai(db, c, uid, '')
    elif c['status'] in ('Data mới', 'Đã liên hệ', *DUNG_HAN):
        _dat(db, c, 'Không nghe máy', uid)
    con = lan < cai_dat(db)['so_lan_goi_nho']
    if t and t['kind'] in ('follow', 'cskh'):  # mốc chưa làm được thì dời, không tính là xong
        sua(db, 'tasks', t['id'], dict(status='cho', done_at=None, result='', due=cong_ngay(hom_nay(), 1 if con else 3)))
        return None
    if con:
        return f'Gọi lại lần {lan + 1}', cong_ngay(hom_nay(), 1)
    return 'Nhắn Zalo hoặc gọi thử lại', cong_ngay(hom_nay(), 7 if lan < 2 * cai_dat(db)['so_lan_goi_nho'] else 30)


def ghi_ket_qua(db, user, d):
    """Ghi một lần liên hệ. d: customer_id, task_id?, channel, result, note, next_due?, next_gio?, next_title?, status?, lost_reason?, lost_note?"""
    c = lay_khach(db, d.get('customer_id'), user)
    cid, uid = c['id'], user['id']
    if c['dnc']:
        raise Loi('Khách đã từ chối liên hệ, không ghi thêm cuộc gọi')
    kq, kenh, note = d.get('result'), d.get('channel') or 'Gọi điện', chuoi(d.get('note'))
    if kq not in KET_QUA or kenh not in KENH:
        raise Loi('Chọn kết quả liên hệ')
    hen, gio = doc_ngay(d.get('next_due'), 'Ngày hẹn', False), doc_gio(d.get('next_gio'))
    if hen and hen < hom_nay():
        raise Loi('Ngày hẹn phải từ hôm nay trở đi')
    if kq == 'Khách hẹn gọi lại' and not hen:
        raise Loi('Chọn ngày hẹn gọi lại')
    if kq in ('Sai số', 'Từ chối liên hệ', 'Không nhu cầu') and hen:
        raise Loi(f'Kết quả "{kq}" không đặt thêm lịch hẹn')
    if d.get('status') in DUNG_HAN and (hen or kq == 'Không nghe máy'):
        raise Loi(f'Trạng thái "{d["status"]}" là dừng chăm, không đi cùng lịch hẹn hoặc cuộc gọi nhỡ')
    su_co, dang_di = dang_su_co(db, cid), don_dang_di(db, cid)
    da_mua = bool(dang_di or so_don_da_giao(db, cid))
    if kq == 'Sai số' and (dang_di or su_co):
        raise Loi('Khách còn đơn hoặc sự cố chưa xong. Kiểm tra lại số điện thoại người nhận')
    ly_do, ly_ghi = chuoi(d.get('lost_reason'), 100), d.get('lost_note')
    if ly_do or kq == 'Từ chối liên hệ' or kq == 'Không nhu cầu' and not da_mua:
        ly_do = mat_khach.doc(ly_do)

    if d.get('task_id'):
        t = one(db.execute("SELECT * FROM tasks WHERE id=? AND customer_id=? AND status='cho'", (d['task_id'], cid)))
        if not t:
            raise Loi('Việc này đã được xử lý hoặc đã hủy', 409)
        if t['kind'] not in LIEN_HE:
            raise Loi('Việc này hoàn tất từ đơn hàng hoặc phiếu sự cố')
    else:
        t = _viec_toi_han(db, cid)
    ra_kho(db, c, uid)
    if t:
        sua(db, 'tasks', t['id'], dict(status='xong', done_at=bay_gio(), result=kq))
    aid = ghi(db, cid, uid, 'lien_he', (f"[{t['title']}] " if t else '') + note + (f' (Lý do: {ly_do})' if ly_do else ''), f'{kenh}: {kq}')
    cham_lai.danh_dau(db, aid, t)
    sua(db, 'customers', cid, dict(updated=bay_gio(), **({'lost_reason': ly_do} if ly_do else {})))

    if kq == 'Từ chối liên hệ':
        return chan_lien_he(db, c, uid, note, ly_do, ly_ghi)
    if kq == 'Sai số' or (kq == 'Không nhu cầu' and not da_mua and not su_co):
        return doi_trang_thai(db, c, kq, user, note, ly_do, ly_ghi)
    viec_sau, sau = None, 0
    if kq == 'Không nghe máy':
        viec_sau = _nho_may(db, c, t, uid)  # có hẹn hay không thì vẫn là một cuộc nhỡ
    elif kq != 'Đã gửi tin nhắn':
        sua(db, 'customers', cid, dict(miss_count=0))
        if c['status'] in DUNG_HAN:
            _mo_lai(db, c, uid, 'Đã liên hệ')
        elif c['status'] in ('Data mới', 'Không nghe máy'):
            _dat(db, c, 'Đã liên hệ', uid)
    if t and t['kind'] == 'cskh' and kq != 'Không nghe máy':
        if t['milestone'] in quy_trinh.moc_mua_lai() and c['status'] == 'Đến kỳ Resale' or c['status'] == 'Giao hàng thành công':
            dat_tu_dong(db, c, tt_tu_don(db, cid), uid)
    if t and t['kind'] == 'follow' and c['status'] == 'Đã tư vấn giải pháp':
        _dat(db, c, 'Đang Follow', uid)
    if d.get('status') and d['status'] != c['status'] and not su_co:
        doi_trang_thai(db, c, d['status'], user, '', ly_do, ly_ghi)

    if hen:
        if c['status'] in DUNG_HAN:  # có hẹn nghĩa là chăm tiếp
            _mo_lai(db, c, uid, 'Đã liên hệ')
        hen_ngay(db, c, chuoi(d.get('next_title'), 200) or 'Gọi lại theo hẹn', hen, gio, t if kq == 'Không nghe máy' and t and t['kind'] in ('follow', 'cskh') else None)
    elif viec_sau:
        huy_viec(db, cid, ['goi'])
        if not db.execute("SELECT 1 FROM tasks WHERE customer_id=? AND status IN('cho','tam_dung') AND kind IN('follow','cskh') AND due<=?",
                          (cid, viec_sau[1])).fetchone():
            tao_viec(db, c, 'goi', *viec_sau)
    if t and t['kind'] == 'cskh':
        ten, sau = VIEC_DINH_KY, quy_trinh.dinh_ky()
    elif t and t['kind'] == 'follow':
        ten, sau = 'Hỏi thăm lại', quy_trinh.hoi_lai()
    elif kq == 'Đã gửi tin nhắn':
        ten, sau = 'Xem khách trả lời tin nhắn chưa', 2
    elif so_don_da_giao(db, cid):
        ten, sau = VIEC_DINH_KY, quy_trinh.dinh_ky()
    else:
        ten, sau = 'Quyết định bước tiếp với khách', 3
    giu_lich(db, c, ten, sau)


# ---------- Khách ----------
def khoi_tao_khach(db, c, uid, ngay=None):
    """Gọi sau khi thêm khách mới: ghi lịch sử và tạo việc gọi đầu."""
    ghi(db, c['id'], uid, 'he_thong', 'Thêm khách mới')
    tao_viec(db, c, 'goi', 'Gọi lần đầu', ngay or hom_nay())


def giao_khach(db, c, owner_id, uid):
    ten = db.execute('SELECT name FROM users WHERE id=? AND active=1', (owner_id,)).fetchone()
    if not ten:
        raise Loi('Chọn nhân viên phụ trách')
    if c['owner_id'] == owner_id and not c.get('trong_kho'):
        return
    sua(db, 'customers', c['id'], dict(owner_id=owner_id, updated=bay_gio()))
    db.execute("UPDATE tasks SET owner_id=? WHERE customer_id=? AND status IN('cho','tam_dung') AND kind<>'su_co'", (owner_id, c['id']))
    ghi(db, c['id'], uid, 'he_thong', f"Giao cho {ten['name']}")
    c['owner_id'] = owner_id
    if c.get('trong_kho'):
        ra_kho(db, c, uid)
        giu_lich(db, c, 'Gọi lại khách cũ')


def can_nguoi_nhan(db, giao):
    """Người nhận bàn giao phải có thật và đang hoạt động. Gọi trước khi khóa, vì người nghỉ không giữ khách nào thì giao_khach không được gọi tới."""
    if giao and not db.execute('SELECT 1 FROM users WHERE id=? AND active=1', (giao,)).fetchone():
        raise Loi('Người nhận bàn giao không có hoặc đã khóa. Chọn người khác')


def nguoi_thay(db):
    """{người đã khóa: người đang làm nhận thay, None nếu không có ai}. Người nhận cũng đã khóa thì đi tiếp tới người nhận của họ. users.nhan_thay ghi lúc khóa, xóa lúc mở lại."""
    u = {r[0]: (r[1], r[2]) for r in db.execute('SELECT id,active,nhan_thay FROM users')}
    kq = {}
    for i in (i for i, (dang, _) in u.items() if not dang):
        di, qua = i, set()
        while di in u and not u[di][0] and di not in qua:
            qua.add(di)
            di = u[di][1]
        kq[i] = di if di in u and u[di][0] else None
    return kq


def chuyen_viec(db, cu, moi):
    """Người cu nghỉ: việc còn dở ở khách của người khác, sự cố đang xử lý và hội thoại Page đang giữ sang người moi. Khách thì giao_khach lo. Việc đã xong giữ tên người làm."""
    db.execute("UPDATE tasks SET owner_id=? WHERE owner_id=? AND status IN('cho','tam_dung')", (moi, cu))
    db.execute("UPDATE incidents SET assignee_id=? WHERE assignee_id=? AND status='Đang xử lý'", (moi, cu))
    if 'chat' in du_an.D['ket_noi']:
        from .nguon import pk_chat
        db.execute('UPDATE chat_hoi SET nhan=? WHERE COALESCE(nhan,uid)=?', (moi, cu))
        pk_chat.doi()


def doi_tam_dung(db, c, truoc, uid):
    """Gọi sau khi sửa hồ sơ, truoc = tam_dung_ban(c) lúc chưa sửa. Chuyển sang tạm dừng bán thì dừng lịch bán, hết thì nối lịch follow."""
    nay = tam_dung_ban(c)
    if bool(nay) == bool(truoc):
        return
    ghi(db, c['id'], uid, 'he_thong', nay['bat'] if nay else truoc['tat'])
    # Xét theo việc đang có, vì trạng thái có thể đang là 'Khiếu nại' hoặc vừa được đổi tay
    dang_ban = c['status'] in ('Đã tư vấn giải pháp', 'Đang Follow')
    if nay:
        if dang_ban or db.execute("SELECT 1 FROM tasks WHERE customer_id=? AND kind='follow' AND status IN('cho','tam_dung')", (c['id'],)).fetchone():
            lich_follow(db, c)
        return
    cho_kham = db.execute("UPDATE tasks SET status='huy' WHERE customer_id=? AND title=? AND status IN('cho','tam_dung')", (c['id'], truoc['viec'])).rowcount
    if dang_ban or (cho_kham and dang_su_co(db, c['id'])):
        lich_follow(db, c)
    giu_lich(db, c, 'Gọi lại khách')


# ---------- Đơn hàng ----------
def chot_don(db, c, uid, oid, eta, task_id=None):
    """Sau khi ghi đơn mới (bán hoặc đổi): việc đang làm tính là xong, dừng follow, theo dõi giao hàng. Đơn đổi: tăng don_dong.tra trước khi gọi."""
    ten = 'Đổi hàng' if _la_doi(db, oid) else 'Chốt đơn'
    ra_kho(db, c, uid)
    t = task_id and one(db.execute("SELECT * FROM tasks WHERE id=? AND customer_id=? AND status='cho' AND kind IN('goi','follow','cskh','khac')",
                                   (task_id, c['id']))) or _viec_toi_han(db, c['id'])
    if t:
        sua(db, 'tasks', t['id'], dict(status='xong', done_at=bay_gio(), result=ten))
    nhom = cham_lai.xep_lan(db, c['id'], bay_gio(), t, bo_don=oid)[0] if t else ''
    if t:
        sua(db, 'tasks', t['id'], dict(nhom=nhom))
    # Hôm nay đã ghi nói chuyện thì không ghi thêm, trừ khi lần đó không thuộc nhóm chăm nào (lúc có sự cố, đơn đang đi)
    if not db.execute("""SELECT 1 FROM activities WHERE customer_id=? AND type='lien_he' AND created>=? AND result LIKE '%: Đã nói chuyện'
        AND (?='' OR nhom<>'')""", (c['id'], hom_nay(), nhom)).fetchone():
        aid = ghi(db, c['id'], uid, 'lien_he', (f"[{t['title']}] " if t else '') + f'{ten} #{oid}', 'Gọi điện: Đã nói chuyện')
        if t:  # không có việc tới hạn là khách tự đặt, không tính là một lần chăm
            cham_lai.danh_dau(db, aid, t, oid)
    cham_lai.gan_don(db, oid)
    huy_viec(db, c['id'], ['goi', 'follow'])
    sua(db, 'customers', c['id'], dict(miss_count=0, tu_van_dau=''))
    dat_tu_dong(db, c, tt_tu_don(db, c['id']), uid, f'Đơn #{oid}')
    tao_viec(db, c, 'giao', f'Cập nhật giao hàng đơn #{oid}', eta, order_id=oid)
    du_an.luat().sau_don(db, c['id'])


def de_so(db, c, uid, oid):
    """Khách vừa để lại số mà chưa mua (đơn oid chưa có món): phải có người gọi trong hôm nay. Đang có việc gọi tới hạn thì không thêm việc nữa."""
    bo_giao(db, c, uid, oid)
    if c['dnc']:
        return
    ra_kho(db, c, uid)
    if c['status'] in DUNG_HAN:
        _mo_lai(db, c, uid, 'Data mới')
    if not db.execute(f"SELECT 1 FROM tasks WHERE customer_id=? AND status IN('cho','tam_dung') AND kind IN({','.join('?' * len(LIEN_HE))}) AND due<=?", (c['id'], *LIEN_HE, hom_nay())).fetchone():
        tao_viec(db, c, 'goi', VIEC_DE_SO, hom_nay())


def bo_giao(db, c, uid, oid):
    """Đơn oid chưa có món: không có gì để giao, khách chưa phải là đã chốt."""
    huy_viec(db, c['id'], ['giao'], oid)
    if c['status'] == 'Đã chốt đơn':
        dat_tu_dong(db, c, tt_tu_don(db, c['id']) or 'Data mới', uid, f'Đơn #{oid} chưa có sản phẩm')


def hoan_giao(db, oid):
    """Khách đã xác nhận đơn: việc cập nhật giao hàng tới hạn coi như xong phần hôm nay, mai mới hiện lại nếu đơn vẫn chưa giao. Việc hẹn xa hơn thì giữ nguyên."""
    db.execute("UPDATE tasks SET due=? WHERE order_id=? AND kind='giao' AND status='cho' AND due<=?", (cong_ngay(hom_nay(), 1), oid, hom_nay()))


def giao_thanh_cong(db, c, order_id, ngay_nhan, uid):
    """Sau khi đơn đã được đặt 'Giao thành công'."""
    db.execute("UPDATE tasks SET status='xong', done_at=?, result='Giao thành công' WHERE order_id=? AND kind='giao' AND status IN('cho','tam_dung')",
               (bay_gio(), order_id))
    du_an.luat().sau_don(db, c['id'])
    if _la_doi(db, order_id):  # lịch CSKH vẫn chạy theo đơn mua, chỉ hỏi thêm món vừa đổi
        dat_tu_dong(db, c, tt_tu_don(db, c['id']), uid, f'Đơn #{order_id}')
        if c['status'] not in DUNG_HAN and not c.get('trong_kho'):
            tao_viec(db, c, 'khac', VIEC_DOI, max(hom_nay(), cong_ngay(ngay_nhan, 2)), order_id=order_id)
        return giu_lich(db, c, VIEC_DINH_KY, quy_trinh.dinh_ky())
    dat_tu_dong(db, c, tt_tu_don(db, c['id'], 'Giao hàng thành công'), uid, f'Đơn #{order_id}')
    if don_cuoi(db, c['id'])['id'] == order_id:  # nhập bù đơn cũ thì không đè lịch của đơn mới hơn
        sua(db, 'customers', c['id'], dict(remaining='', runout=''))
        viec_runout(db, c, '')
        lich_cskh(db, c, order_id, ngay_nhan)
    giu_lich(db, c, VIEC_DINH_KY, quy_trinh.dinh_ky())


def huy_hoan(db, c, order_id, tt, uid, ly_do):
    """Sau khi đơn đã đặt 'Hủy đơn'/'Hoàn hàng'. Khách còn đơn khác thì tiếp tục theo đơn đó."""
    cham_lai.gan_lai(db, c['id'])
    du_an.luat().sau_don(db, c['id'])
    huy_viec(db, c['id'], ['giao', 'cskh', 'khac'], order_id)
    dat_tu_dong(db, c, tt_tu_don(db, c['id']) or tt, uid, ly_do)
    cu = don_cuoi(db, c['id'])
    if cu and not _la_doi(db, order_id) and not db.execute("SELECT 1 FROM tasks WHERE customer_id=? AND kind='cskh' AND status IN('cho','tam_dung')", (c['id'],)).fetchone():
        lich_cskh(db, c, cu['id'], cu['delivered'])
    giu_lich(db, c, f'Hỏi lý do {tt.lower()}, hẹn bước tiếp')


def lui_don(db, c, o, ve, uid, ly_do):
    """Quản lý sửa bước đơn bấm nhầm: đơn o đã được đặt về trạng thái 'ánh xạ trước đó' (ve)."""
    cham_lai.gan_lai(db, c['id'])
    du_an.luat().sau_don(db, c['id'])
    huy_viec(db, c['id'], ['giao', 'cskh', 'khac'], o['id'])
    huy_viec(db, c['id'], ['goi', 'follow'])  # đơn sống lại thì dừng lịch bán, như lúc chốt đơn
    sua(db, 'customers', c['id'], dict(tu_van_dau=''))
    if not c.get('trong_kho'):
        tao_viec(db, c, 'giao', f"Cập nhật giao hàng đơn #{o['id']}", max(o['eta'], hom_nay()), order_id=o['id'])
    dat_tu_dong(db, c, tt_tu_don(db, c['id']), uid, f"Sửa đơn #{o['id']} về {ve}: {ly_do}")


# ---------- Sự cố ----------
def xong_su_co(db, c, truoc, uid, iid):
    """Trả trạng thái theo đơn hiện tại, mở lại lịch: mốc trôi qua lúc tạm dừng chỉ giữ mốc gần nhất mỗi loại, đưa về hôm nay."""
    cid, nay = c['id'], hom_nay()
    if c['dnc']:
        return huy_viec(db, cid, LIEN_HE)
    cuoi = one(db.execute('SELECT status FROM orders WHERE customer_id=? ORDER BY id DESC LIMIT 1', (cid,)))
    if truoc in PIPELINE[:5] + ['Không nghe máy', *DUNG_HAN] and not tt_tu_don(db, cid):
        moi = truoc
    else:
        moi = tt_tu_don(db, cid, truoc if truoc in ('Đến kỳ Resale', 'Giao hàng thành công') else 'Đang CSKH') \
            or (cuoi['status'] if cuoi else 'Đã liên hệ')
    _dat(db, c, moi, uid, f'Xong sự cố #{iid}')
    for k in LIEN_HE:
        qua = rows(db.execute("SELECT id FROM tasks WHERE customer_id=? AND status='tam_dung' AND kind=? AND due<? ORDER BY due,id", (cid, k, nay)))
        if k in ('follow', 'cskh'):
            for v in qua[:-1]:
                sua(db, 'tasks', v['id'], dict(status='huy'))
            qua = qua[-1:]
        for v in qua:
            sua(db, 'tasks', v['id'], dict(due=nay))
    db.execute("UPDATE tasks SET status=? WHERE customer_id=? AND status='tam_dung'", ('huy' if moi in DUNG_HAN else 'cho', cid))
    giu_lich(db, c, 'Hỏi thăm sau sự cố')


# Mốc chăm đã có mốc sau cũng tới hạn: quet() sẽ gộp vào mốc sau. Chỗ nào đếm mà không gọi quet() thì trừ ra. Tham số: hôm nay, hai lần
MOC_GOP = """status='cho' AND kind IN('follow','cskh') AND due<=?
            AND EXISTS(SELECT 1 FROM tasks b WHERE b.customer_id=tasks.customer_id AND b.kind=tasks.kind AND b.status='cho' AND b.due<=?
              AND (b.due>tasks.due OR (b.due=tasks.due AND b.id>tasks.id)))"""


def quet(db):
    """Chạy khi mở danh sách việc: gộp mốc quá hạn bị dồn, chuyển khách tới mốc mời mua lại sang 'Đến kỳ Resale'. Đang có người lưu lâu thì để lượt sau."""
    if not isinstance(db, KetNoiDoc):
        return _quet(db)
    try:
        _quet(db)
    except sqlite3.OperationalError as e:
        if 'readonly' not in str(e) or not db.nguoi_mo:  # lượt tính sẵn chạy ngầm không tự ghi: để người mở màn
            raise
        db.chua_gop = not ghi_chen(db, _quet)


def bo_doi(db):
    """(điều kiện trên tasks t, tham số) bỏ mốc dồn mà quet() chưa kịp gộp, để số và danh sách bằng lúc đã gộp. Gộp rồi thì không thêm gì."""
    return ([f't.id NOT IN(SELECT id FROM tasks WHERE {MOC_GOP})'], [hom_nay()] * 2) if getattr(db, 'chua_gop', False) else ([], [])


def _quet(db):
    nay = hom_nay()
    # Tìm trước, có mới ghi: lượt đọc bình thường không phải chờ người đang ghi
    if db.execute("""SELECT 1 FROM tasks WHERE status='cho' AND kind IN('follow','cskh') AND due<=?
            GROUP BY customer_id,kind HAVING COUNT(*)>1 LIMIT 1""", (nay,)).fetchone():
        db.execute(f"UPDATE tasks SET status='huy', result='Gộp vào mốc sau' WHERE {MOC_GOP}", (nay, nay))
    # Đơn chưa có món mà lại có việc theo dõi giao hàng (bản cũ tạo, hoặc món vừa bị bỏ hết): đổi thành việc gọi
    for v in db.execute(f"""SELECT t.customer_id,o.id FROM tasks t JOIN orders o ON o.id=t.order_id WHERE t.kind='giao' AND t.status IN('cho','tam_dung') AND {nhap()}""").fetchall():
        de_so(db, lay_khach(db, v['customer_id']), None, v['id'])
    moc = quy_trinh.moc_mua_lai()
    ds = db.execute(f"""SELECT c.*,MAX(t.milestone) moc_toi FROM tasks t JOIN customers c ON t.customer_id=c.id
      WHERE t.status='cho' AND t.due<=? AND t.kind='cskh' AND t.milestone IN({','.join('?' * len(moc))}) AND c.dnc=0
      AND c.status IN('Giao hàng thành công','Đang CSKH','Khách mua lại','Khách trung thành') GROUP BY c.id""", (nay, *moc)).fetchall()
    for c in ds:
        dat_tu_dong(db, dict(c), 'Đến kỳ Resale', None, f"Tới mốc {c['moc_toi']} ngày")


def mo_ta_doi(cu, moi, ten):
    """'Khu vực: Hà Nội → Huế; ...' cho nhật ký. ten: {cột: tên hiển thị}."""
    def g(k, v):
        return (ngay_vn(v) if k in ('eta', 'runout', 'delivered') and v else str(v)) if v not in ('', None) else '(trống)'
    return '; '.join(f"{ten.get(k, k)}: {g(k, cu.get(k))} → {g(k, v)}" for k, v in moi.items())
