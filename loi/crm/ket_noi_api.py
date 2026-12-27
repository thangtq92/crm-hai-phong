"""Tình trạng từng kết nối của dự án với hệ thống khác, cho màn Sức khỏe hệ thống ở Trung tâm (GET /noi-bo/ket-noi, GIAO-KEO.md mục 5).

Chỉ đọc số đã có sẵn trong CSDL và bộ đếm nguon/nhip_api.py, không gọi ra ngoài, không trả khóa, link hay thông tin khách.
Dự án có kết nối riêng thì thêm một hàm (db) -> dict | None vào KHAI, dùng mot() để dựng kết quả."""
import datetime as dt

from . import don_pos, google_sheet
from .core import bay_gio
from .nguon import ai_chat, cau_hinh, lay_khoa, nhip_api, pancake as pc, pk_chat, pk_day

KHAI = []


def cu(luc, phut):
    """Lần đồng bộ này đã quá số phút cho phép."""
    return bool(luc) and luc < (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds')


def mot(ma, ten, viec, man, noi, luc='', dung='', loi='', cho_phep=60, dong=(), the=''):
    """dung: kết nối đã tự dừng, phải có người sửa. loi: lượt gần nhất hỏng, CRM tự thử lại. cho_phep: phút không đồng bộ thì coi là trễ."""
    if not noi:
        muc, chu = 'tat', 'Chưa nối'
    elif dung:
        muc, chu = 'nguy', 'Đã dừng, cần nối lại'
    elif cu(luc, max(1440, cho_phep * 4)):
        muc, chu = 'nguy', 'Lâu chưa đồng bộ'
    elif loi:
        muc, chu = 'canh', 'Lượt gần nhất hỏng'
    elif cu(luc, cho_phep):
        muc, chu = 'canh', 'Đồng bộ trễ'
    else:
        muc, chu = 'tot', ''
    return dict(ma=ma, ten=ten, viec=viec, man=man, the=the, noi=bool(noi), luc=luc if noi else '', muc=muc, chu=chu, ct=(dung or loi)[:200] if noi else '', dong=[list(d) for d in dong] if noi else [], goi=nhip_api.xem(ma))


def _pos(db):
    if not don_pos.co():
        return None
    ch = cau_hinh(db, pc.NGUON)
    luc = db.execute("SELECT MAX(xong) FROM nguon_chay WHERE nguon=? AND xong<>'' AND loi=''", (pc.NGUON,)).fetchone()[0]
    cuoi = db.execute("SELECT loi FROM nguon_chay WHERE nguon=? AND xong<>'' ORDER BY id DESC LIMIT 1", (pc.NGUON,)).fetchone()
    dong = []
    if pk_day.bat(db):
        cho, hong = db.execute("SELECT COALESCE(SUM(tt='cho'),0), COALESCE(SUM(tt='loi'),0) FROM pos_day").fetchone()
        dong = [('Đơn chờ đẩy sang POS', cho), ('Đơn đẩy chưa được', hong)]
    day = cau_hinh(db, pk_day.MA_CH)
    return mot('pancake', 'POS Cake', 'Lấy đơn, sản phẩm, tồn kho', 'dong-bo', ch.get('bat') and lay_khoa(pc.NGUON), luc or '', ch.get('dung') or (day.get('dung') if day.get('bat') else '') or '', cuoi['loi'] if cuoi else '', 60, dong, 'ket-noi')


def _chat(db):
    if not pk_chat.co():
        return None
    ds = db.execute('SELECT luc,loi,dung FROM chat_page WHERE bat=1').fetchall()
    hong = [r for r in ds if r['dung']]
    # Một Page hỏng thì các Page khác vẫn chạy: chỉ coi là dừng khi hỏng hết
    dung = hong[0]['loi'] if hong and len(hong) == len(ds) else ''
    loi = '' if dung else next((r['loi'] for r in ds if r['loi']), '')
    return mot('chat', 'Tin nhắn Pancake', 'Lấy và gửi tin nhắn Facebook', 'tin-nhan', cau_hinh(db, pk_chat.MA).get('bat') and ds, max((r['luc'] for r in ds), default=''), dung, loi, 15,
               [('Page đang chạy', f'{len(ds) - len(hong)}/{len(ds)}')])


def _ai(db):
    if not pk_chat.co():
        return None
    c = ai_chat.cai(db)
    r = db.execute('SELECT lan,usd FROM chat_ai_ngay WHERE ngay=?', (bay_gio()[:10],)).fetchone()
    # AI chỉ chạy khi có khách nhắn, nên không lấy thời gian để xét trễ
    kq = mot('claude', 'Claude AI', 'Đọc tin nhắn, soạn đơn nháp', 'tin-nhan', (c['bat'] or c['dung']) and ai_chat.khoa(), '', c['dung'], '', 60, [('Đã đọc hôm nay', f"{r['lan'] if r else 0}/{c['tran_lan']} lượt"), ('Tiền hôm nay', f"{r['usd'] if r else 0:.2f} USD".replace('.', ','))])
    return {**kq, 'luc': kq['goi']['tot'] if kq['noi'] else ''}


def _sheet(db):
    ds = [k for loai in google_sheet.NGUON if (k := google_sheet._doc(loai)).get('link')]
    lich = [k for k in ds if k.get('bat')]
    luc = max((k.get('kiem_luc') or '' for k in ds), default='')
    kq = mot('sheet', 'Google Sheet', 'Tự lấy số từ bảng tính', 'ket-noi', ds, luc, '', next((k['loi'] for k in ds if k.get('loi')), ''), 120 if any(k['bat'] == 'gio' for k in lich) else 1500, [('Bảng đang nối', len(ds)), ('Bảng tự lấy theo lịch', len(lich))])
    if ds and not lich and not kq['ct']:  # nối để bấm tay thì để lâu không phải là lỗi
        kq.update(muc='tot', chu='')
    return kq


def tinh_trang(db):
    return [k for f in (_pos, *KHAI, _chat, _ai, _sheet) if (k := f(db))]
