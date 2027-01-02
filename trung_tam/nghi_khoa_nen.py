"""Vòng nền của ns_nghi_khoa.py: khóa hẳn tài khoản người đã hết ngày làm, báo Chủ hệ thống và Quản trị nhân sự một lần, nhắc khách họ đang giữ.
Gọi dự án nằm ngoài mọi khóa ghi. Hỏng giữa chừng thì lượt sau làm tiếp, chuông không báo hai lần."""
import datetime as dt

from . import nen, thong_bao
from . import ns_ho_so as HS, ns_nen as N, ns_nghi_khoa as K
from . import tai_khoan as T


def _tk(ids):
    return {r['id']: dict(r) for r in nen.db().execute(f"SELECT id,ten,vai_he_thong,hoat_dong FROM tai_khoan WHERE id IN({','.join('?' * len(ids))})", ids)} if ids else {}


def _nhan():
    return thong_bao.vai('chu', 'nhan_su')


def _nap_cu():
    """Người ghi nghỉ từ trước: chưa qua ngày cuối thì đặt lịch như thường; đã qua thì báo Chủ hệ thống danh sách trước, khóa sau CHO_CU giờ."""
    ds = K.chua_dat()
    tk, nay = _tk([n['tai_khoan_id'] for n in ds]), N.nay()
    sap = [n for n in ds if n['ngay_nghi'] >= nay]
    qua = [n for n in ds if n['ngay_nghi'] < nay and tk.get(n['tai_khoan_id'], {}).get('hoat_dong')]
    tu = ''
    if qua:
        han = N.gio() + dt.timedelta(hours=K.CHO_CU)
        ten = ', '.join(f"{n['ten']} (ngày cuối {HS._vn(n['ngay_nghi'])})" for n in qua[:30]) + (f' và {len(qua) - 30} người khác' if len(qua) > 30 else '')
        if thong_bao.bao('cong_ty', thong_bao.vai('chu'), f'{len(qua)} người đã nghỉ việc còn tài khoản đang mở', f"{ten}. CRM tự khóa từ {han.strftime('%H:%M %d/%m/%Y')}. Ai còn làm thì vào hồ sơ bấm Ghi đi làm lại trước giờ đó.",
                         'nhan-vien', 'Xem hồ sơ', 'Nhân sự', muc='lam'):
            tu = han.isoformat(timespec='seconds')  # chưa báo được ai thì chưa đặt giờ khóa
            nen.nhat_ky(None, 'Báo trước khi tự khóa tài khoản', f"{len(qua)} người đã nghỉ việc từ trước, khóa từ {han.strftime('%H:%M %d/%m/%Y')}")
    with N.ghi() as d:
        for n in sap:
            K.dat(d, n['id'], n['ngay_nghi'], None)
        for n in qua if tu else ():
            K.dat(d, n['id'], n['ngay_nghi'], None, tu=tu)


def _khoa(k, t):
    """Khóa một tài khoản. Trả False nếu hồ sơ vừa được ghi đi làm lại."""
    vs = [v for v in T.cho_trong(t['id']) if v['mo'] == 1]
    khach = list(T.kho.map(T._con_khach, vs))
    with nen.ghi() as d:  # mất quyền vào mọi nơi trước, dự án có trả lời hay không
        if t['id'] not in K.het_han([t['id']]):
            return None
        nen.sua(d, 'tai_khoan', t['id'], {'hoat_dong': 0})
        d.execute('DELETE FROM phien WHERE tai_khoan_id=?', (t['id'],))
        nen.nhat_ky(None, 'Tự khóa tài khoản', f"{t['ten']}: đã nghỉ việc, ngày cuối {HS._vn(k['ngay'])}")
    for v in vs:
        T._dat(v, {'active': 0})
    return khach


def _mot(k, t):
    if t and t['hoat_dong'] and (k['giu'] or t['vai_he_thong'] == 'chu' and not K.chu_khac(t['id'])):
        if not k['bao']:
            vi = 'Người ghi nghỉ việc không phải Chủ hệ thống nên CRM không tự khóa' if k['giu'] else 'Đây là Chủ hệ thống duy nhất nên CRM không khóa'
            thong_bao.bao('cong_ty', thong_bao.vai('chu'), f"{t['ten']} đã hết ngày làm, tài khoản vẫn mở", f'{vi}. Cần khóa thì Chủ hệ thống khác vào Tài khoản và bấm Khóa.', f"nhan-su?id={t['id']}", 'Mở Tài khoản', 'Tài khoản', khoa=f"nghi-giu:{k['nv_id']}:{k['ngay']}", muc='lam')
            K.danh_dau(k['nv_id'], k['ngay'], 'bao')
        return
    khach, vua = [], bool(t and t['hoat_dong'])
    if vua:
        khach = _khoa(k, t)
        if khach is None:
            return
    elif t:  # đã khóa tay từ trước, hoặc lượt trước dừng giữa chừng: chỉ nhắc nếu còn khách
        khach = list(T.kho.map(T._con_khach, [v for v in T.cho_trong(t['id']) if v['mo'] == 1]))
    con, chua = [f"{i['so_khach']} khách ở {i['ten']}" for i in khach if i['so_khach']], [i['ten'] for i in khach if i['loi']]
    if t and (vua or con or chua):
        nd = (f"Còn {', '.join(con)}. Chia lại để khách có người chăm." if con else '') + (f" Chưa đếm được khách ở {', '.join(chua)} vì dự án đang tắt." if chua else '')
        thong_bao.bao('cong_ty', _nhan(), f"{t['ten']} đã nghỉ việc, tài khoản {'vừa tự khóa' if vua else 'đang khóa'}", f"Ngày làm cuối {HS._vn(k['ngay'])}. {nd or 'Không còn khách nào đứng tên.'}", f"nhan-su?id={t['id']}", 'Mở Tài khoản', 'Tài khoản', khoa=f"nghi-khoa:{k['nv_id']}:{k['ngay']}", muc='lam')
    if not con and not chua:
        N.db().execute("UPDATE viec_nv SET xong_luc=? WHERE nv_id=? AND nhom='nghi' AND ten=? AND xong_luc=''", (K.luc(), k['nv_id'], HS.V_KHOA))
    K.danh_dau(k['nv_id'], k['ngay'], 'xong')


def soi():
    _nap_cu()
    ds = K.toi_luc()
    tk = _tk([k['tai_khoan_id'] for k in ds])
    for k in ds:
        _mot(k, tk.get(k['tai_khoan_id']))
