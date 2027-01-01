"""Lượt gửi bài sang WordPress: đưa lên, gỡ, kiểm lại. Luật và dấu duyệt ở dv_web.py, các lượt gọi mạng ở dv_web_gui.py.

Mỗi bài một lúc chỉ một lượt (cột chay). Ý định lưu xuống đĩa trước khi gọi mạng, lúc chờ mạng thì nhả khóa ghi."""
import datetime as dt
import json
import secrets
import time

from . import core, dv_bai as bai, dv_mkt as M, dv_web as V, dv_web_anh as A, dv_web_gui as G
from .core import Loi, bay_gio, hom_nay, nhat_ky
from .dv_web_gui import VIEC
from .nguon import wordpress as W

MAT_LUOT = 'Lượt này chạy quá lâu nên đã có lượt khác thay. Tải lại để xem kết quả'


def _nhan(db, i):
    """Giành lượt chạy của bài này và lưu luôn, để lúc nhả khóa ghi người khác thấy. -> mã riêng của lượt."""
    nay, luot = time.time(), secrets.token_hex(8)
    V.ghi(db, i, {})
    if not db.execute('UPDATE dv_web SET chay=?,luot=? WHERE bai_id=? AND chay<?', (nay + V.GIU, luot, i, nay)).rowcount:
        raise Loi('Bài đang được gửi lên website. Chờ ít giây rồi tải lại để xem', 409)
    db.commit()
    return luot


def _giu(db, i, luot):
    """Gia hạn lượt chạy. Lượt đã quá giờ và người khác giành mất thì báo, để lượt này dừng trước khi gửi hay ghi thêm."""
    if not db.execute('UPDATE dv_web SET chay=? WHERE bai_id=? AND luot=?', (time.time() + V.GIU, i, luot)).rowcount:
        raise Loi(MAT_LUOT, 409)


def _chay(x, i, luot, lam, tra=None):
    """Chạy lam() lúc đã nhả khóa ghi. Hỏng kiểu nào cũng trả lượt và ghi lại lý do trước khi báo lỗi. tra: các ô trả về như cũ khi chắc chắn website chưa làm; None là lượt chỉ đọc, hỏng thì bài vẫn như cũ."""
    loi, chi_hoi = dict(loi=V.DUNG, cho=time.time() + V.NGHI), tra is None
    try:
        with core.ngoai_khoa():
            kq = lam()
        loi = None
        return kq
    except W.ChuaRo as e:
        cau = f'{e}. Chưa rõ website đã nhận chưa. Chờ một phút rồi bấm Kiểm lại. CRM tìm đúng bài cũ, không tạo bài hai'
        loi = dict(loi=cau, cho=time.time() + V.NGHI)
        raise Loi(cau, 409) from None
    except Loi as e:
        loi = None if chi_hoi else dict(loi=e.msg) | tra
        raise
    finally:
        _giu(x.db, i, luot)  # mất lượt thì không ghi gì, trạng thái là của lượt sau
        V.ghi(x.db, i, dict(chay=0) | (dict(luc=bay_gio()) if loi or not chi_hoi else {}) | (loi or {}))
        x.db.commit()


def _xong(x, d, b, p, tt, nhac, them):
    """Ghi trạng thái thật. Bài đã hiện trên website thì chuyển sang Đã đăng qua đúng cửa dv_bai.buoc."""
    db, link = x.db, G.link_sach(d, p.get('link')) if p else ''
    V.ghi(db, b['id'], dict(tt=tt, link=link, trang=d['dia_chi'], wp_id=p['id'] if p else None, hen=(p.get('date_gmt') or '') if tt == 'hen' else '') | them)
    if tt == 'dang' and b['tt'] == bai.LICH:
        try:
            bai.buoc(x, dict(id=b['id'], viec='dang', link=link, dang_ngay=min(ngay_vn(p.get('date_gmt')), hom_nay()), nd='Đăng từ CRM lên website'))
        except Loi as e:  # bài đã lên thật, không được mất dấu chỉ vì bước sau vướng
            nhac.append(f'Website đã có bài nhưng chưa ghi Đã đăng ở CRM: {e.msg}')
    if tt == 'dang':  # bài đã ở website mới: hết dính website cũ
        if b['tt'] == bai.DANG and link and db.execute("UPDATE dv_web SET trang_cu='' WHERE bai_id=? AND trang_cu<>''", (b['id'],)).rowcount:
            core.sua(db, 'dv_bai', b['id'], dict(link=link))
        them_bao = dict(trang_cu='', hen_bao='')
    else:
        them_bao = {}
    V.ghi(db, b['id'], dict(nhac='. '.join(nhac)) | them_bao)
    return dict(tt=tt, link=link, nhac='. '.join(nhac))


def ngay_vn(gmt):
    try:
        return dt.datetime.fromisoformat(gmt).replace(tzinfo=dt.timezone.utc).astimezone(V.VN).date().isoformat()
    except (ValueError, TypeError):
        return hom_nay()


def dua(x, b):
    """{id, viec, ma_gui, van_gui?} -> {tt, link, nhac}."""
    viec, db = M.doc_chon(b.get('viec'), VIEC, 'Việc'), x.db
    d, (h, w) = V.can_noi(db), V.lay(x, b.get('id'))
    if V.noi_cu(w, d['dia_chi']):
        raise Loi(V.TRUOC_DAY, 409)
    if viec not in V.nut(h, w, x.user, d['dia_chi']):
        raise Loi('Chỉ bài đã duyệt mới đưa lên website được' if h['tt'] < bai.LICH else f'Bài đang ở trạng thái không {VIEC[viec][1][0].lower() + VIEC[viec][1][1:]} được, hoặc bạn không có quyền', 409 if h['tt'] < bai.LICH or x.co('hm_giao') else 403)
    hen = V.gio_hen(h) if viec == 'hen' else ''
    if viec != 'go':
        if not w['dau_duyet']:
            raise Loi('Bài này duyệt khi chưa có phần website. Mở lại, xem phần website rồi gửi duyệt lại', 409)
        if w['dau_duyet'] != V.dau(h, w):
            raise Loi('Nội dung đã đổi sau khi duyệt nên không đưa lên được. Mở lại rồi gửi duyệt lại', 409)
        if thieu := [c for c in V.cham(db, h, w, d['dia_chi'])['ds'] if c['muc'] == 'chan' and not c['dat']]:
            raise Loi('Chưa đưa lên được. ' + '. '.join(f"{c['ten']}: chưa đạt. {c['cach']}" for c in thieu), 409)
        if viec == 'hen' and hen < (dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=2)).strftime('%Y-%m-%dT%H:%M:%S'):
            raise Loi('Giờ hẹn đã qua, hoặc còn quá sát. Đổi ngày giờ, hoặc bấm Đăng ngay' if hen else 'Chọn ngày và giờ đăng trước khi hẹn', 409)
    if w['cho'] > time.time():
        raise Loi(f"Lượt trước chưa rõ kết quả. Chờ {int(w['cho'] - time.time()) + 1} giây nữa rồi bấm lại", 409)
    luot = _nhan(db, h['id'])
    w = V.o_web(db, h['id'])
    w['anh_web'] = A.tren_web(db, d['dia_chi'], [a['ma'] for a in w['anh']])
    cu = {k: w[k] for k in ('y_dinh', 'cm_gui', 'hen')}  # lượt trước còn dở thì lượt này hỏng cũng chưa làm rõ được gì: giữ ý định cũ
    gui_cm = viec != 'go' and bool(w['chuyen_muc'])
    V.ghi(db, h['id'], dict(y_dinh=f"{viec} {d['dia_chi']}", hen_lan=0, hen_toi=0, hen_bao='') | ({'hen': hen} if viec == 'hen' else {}) | ({'cm_gui': json.dumps(w['chuyen_muc'])} if gui_cm else {}))
    db.commit()  # xuống đĩa trước khi gọi mạng: máy tắt giữa chừng vẫn còn dấu

    def giu():
        with core.LOCK:
            _giu(core.db(), h['id'], luot)
            core.db().commit()

    def luu_ma(ma, cm, dau_w):
        with core.LOCK:
            c = core.db()
            _giu(c, h['id'], luot)
            V.ghi(c, h['id'], dict(wp_id=ma, trang=d['dia_chi'], tt=w['tt'] if w['wp_id'] else 'nhap', cm_goc=json.dumps(cm), dau_web=dau_w))
            c.commit()

    def lay_anh(ma):
        with core.LOCK:
            return A.tren_web(core.db(), d['dia_chi'], [ma]).get(ma, {})

    def ghi_anh(ma, o):
        with core.LOCK:
            c = core.db()
            _giu(c, h['id'], luot)
            A.ghi_media(c, d['dia_chi'], ma, o)
            c.commit()
    p, nhac = _chay(x, h['id'], luot, lambda: G.gui(d, h, w, viec, hen, luu_ma, b.get('van_gui') is True, (lay_anh, ghi_anh), giu), cu | dict(cm_gui=json.dumps(cu['cm_gui'])))
    tt, them = G.trang_thai(p) if p else 'go', dict(loi='', cho=0, y_dinh='')
    if viec == 'go':
        tt = 'go' if tt == 'nhap' else tt
        if p and G.sua_tay(p, h, w):  # gỡ cũng xóa ý định, nên phải nhớ là bài có chỗ sửa tay
            them['dau_web'] = w['dau_web'] or G.KHAC
    else:
        them['dau_web'] = G.dau_tho(p)
        if G.dai_dien(h, w) is not None:
            them['dd_gui'] = p.get('featured_media') or 0
        if not gui_cm and w['cm_goc']:  # đã trả bài về chuyên mục mặc định
            them['cm_gui'] = '[]'
    if tt != viec:
        them['loi'] = 'Website chưa làm đúng như yêu cầu. Xem lại quyền của tài khoản WordPress, hoặc đồng hồ của website'
    kq = _xong(x, d, h, p, tt, nhac, them)
    M.nk(db, 'bai', h['id'], x.user['id'], VIEC[viec][1], them['loi'] or kq['nhac'])
    nhat_ky(db, x.user['id'], VIEC[viec][1], h['ten'])
    return kq


def doc_lai(x, b):
    """{id} -> {tt, link, nhac}: hỏi website trạng thái thật, ví dụ bài hẹn giờ đã lên chưa, lệnh mất câu trả lời đã tới chưa."""
    db = x.db
    d, (h, w) = V.can_noi(db), V.lay(x, b.get('id'))
    if V.noi_cu(w, d['dia_chi']):
        raise Loi(V.TRUOC_DAY, 409)
    if not w['ma']:
        raise Loi('Bài này chưa đưa lên website', 409)
    luot = _nhan(db, h['id'])
    w = V.o_web(db, h['id'])
    w['anh_web'] = A.tren_web(db, d['dia_chi'], [a['ma'] for a in w['anh']])
    p, seo = _chay(x, h['id'], luot, lambda: G.xem_lai(d, h, w))
    y = w['y_dinh'].split(' ')[0]
    if y and w['cho'] > time.time() and not (p and G.khop(p, w, y, V.gio_hen(h))):  # lệnh cũ có thể vẫn đang chạy bên website
        V.ghi(db, h['id'], dict(nhac='Website chưa thấy thay đổi. Chờ một phút rồi bấm Kiểm lại lần nữa'))
        return dict(tt=w['tt'], link=w['link'], nhac='Website chưa thấy thay đổi. Chờ một phút rồi bấm Kiểm lại lần nữa')
    xong = dict(loi='', cho=0, y_dinh='')
    if not p:
        return _xong(x, d, h, None, 'go' if w['wp_id'] else '', ['Bài không còn trên website' if w['wp_id'] else 'Website chưa có bài này'], xong | dict(dau_web=''))
    tt, nhac = G.trang_thai(p), [seo] if seo else []
    if y and G.sua_tay(p, h, w):
        xong['dau_web'] = w['dau_web'] = w['dau_web'] or G.KHAC
    elif y and y != 'go' and G.dung_ban(p, w):  # bản trên website là do lượt dở vừa rồi đưa lên
        xong['dau_web'] = w['dau_web'] = G.dau_tho(p)
        if G.dai_dien(h, w) is not None:
            xong['dd_gui'] = w['dd_gui'] = p.get('featured_media') or 0
    if h['tt'] >= bai.LICH and w['dau_duyet'] and not G.dung_ban(p, w):
        nhac.append('Website đang giữ bản khác bản đã duyệt. Bấm đưa lên lại để cập nhật')
    elif w['dau_web'] and (G.dau_tho(p) not in ('', w['dau_web']) or G.dd_tay(p, h, w)):
        nhac.append('Bài đã bị sửa tay trong WordPress, khác bản đã duyệt')
    if tt == 'hen' and (p.get('date_gmt') or '9') < dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S'):
        nhac.append('Đã qua giờ hẹn mà WordPress chưa tự đăng. CRM còn tự kiểm lại thêm, cần gấp thì bấm Đăng ngay')
    if tt != w['tt']:  # website vừa đổi trạng thái: giờ trên màn là giờ CRM biết việc đó
        xong['luc'] = bay_gio()
    return _xong(x, d, h, p, 'go' if tt == 'nhap' and 'go' in (w['tt'], y) else tt, nhac, xong)
