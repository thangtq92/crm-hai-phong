"""Tình trạng các khóa dự án đang giữ mà GET /noi-bo/ket-noi chưa nói tới, cho màn Kết nối và khóa ở Trung tâm: từng Page Pancake, AI của Trợ lý chuyên môn, website, lịch chạy Claude, khóa cấp cho phiên Claude.

Chỉ đọc số đã có sẵn, không gọi ra ngoài. Không trả khóa, dấu băm, địa chỉ website hay địa chỉ gọi lịch."""
from . import du_an
from .ket_noi_api import mot
from .nguon import cau_hinh, lay_khoa, nhip_api, pk_chat

LAY = ('ma', 'ten', 'viec', 'man', 'the', 'noi', 'luc', 'muc', 'chu', 'ct')


def _dong(k, co, **them):
    return {c: k[c] for c in LAY} | {'co': bool(co)} | them


def _theo_nhip(ma):
    """(lần trả lời được gần nhất, lý do nếu lượt mới nhất hỏng) theo bộ đếm lượt gọi."""
    n = nhip_api.xem(ma)
    return n['tot'], n['xau']['chu'] if n['xau'] and n['xau']['luc'] > n['tot'] else ''


def _bi_tu_choi(k):
    """Bên kia không nhận khóa thì CRM có gọi lại cũng vậy, phải đổi khóa."""
    return k | {'muc': 'nguy', 'chu': 'Bên kia không nhận khóa'} if k['ct'] == nhip_api.KHONG_NHAN else k


def _page(db):
    """Mỗi Page Pancake có một khóa riêng. Một Page hỏng thì các Page khác vẫn chạy. Tắt lấy tin mà còn cho trả lời khách thì khóa vẫn đang dùng (chi_gui)."""
    ch = cau_hinh(db, pk_chat.MA)
    bat, gui = bool(ch.get('bat')), pk_chat.cho_gui(ch)
    ra = []
    for p in db.execute('SELECT id,ten,bat,luc,loi,dung FROM chat_page ORDER BY ten LIMIT 200').fetchall():
        co = lay_khoa(f"{pk_chat.MA}:{p['id']}")
        lay = bat and p['bat']  # không lấy tin thì giờ lấy cũ, lỗi tạm cũ không còn nói gì về khóa; riêng bị Pancake từ chối khóa thì gửi cũng hỏng
        k = mot('chat', 'Tin nhắn Pancake', 'Lấy và gửi tin nhắn của một Page', 'tin-nhan', (lay or gui) and co, p['luc'] if lay else '', (p['loi'] or 'Page đã dừng') if p['dung'] else '', p['loi'] if lay else '', 15)
        if k['noi'] and not lay and not p['dung']:  # chỉ còn trả lời khách: nhìn vào lần gửi gần nhất
            k['luc'], k['ct'] = _theo_nhip(pk_chat.nhip_page(p['id']))
            k = _bi_tu_choi(k)
        ra.append(_dong(k, co, page=p['ten'] or p['id'], gui=gui, chi_gui=bool(co and gui and not lay)))
    return ra


def _ai(db):
    from . import dv_tc_cong as C
    ra = []
    for c in C.API:
        luc, loi = _theo_nhip(c)
        k = mot(c, C.TEN[c], 'Trợ lý chuyên môn', 'tro-ly-cm?tab=cong', not C.san(db, c), '', '', loi)
        ra.append(_dong(_bi_tu_choi(k) | {'luc': luc if k['noi'] else ''}, C.khoa(c)))  # AI chỉ chạy khi có người giao việc nên không xét trễ
    return ra


def _website(db):
    from . import dv_web
    co = bool(dv_web.noi(db))
    luc, loi = _theo_nhip('website')
    return _dong(_bi_tu_choi(mot('website', 'Website WordPress', 'Đăng bài, xem bài trên website', 'website', co, '', '', loi)) | {'luc': luc if co else ''}, co)


def _lich(db):
    """Theo bộ đếm riêng của lịch. Chưa rõ kết quả thì không tính là hỏng. Trước khi có bộ đếm thì lần chạy được lấy ở các lượt trợ lý."""
    from .nguon import goi_lich
    co = bool(goi_lich.doc())
    tot, loi = _theo_nhip(goi_lich.NHIP)
    tot = tot or db.execute("SELECT MAX(json_extract(mo,'$.luc')) FROM dv_tc_vong WHERE mo<>'' AND json_extract(mo,'$.tt') IN('duoc','nghi')").fetchone()[0] or ''
    k = mot('lich-tro-ly', 'Lịch chạy của Trợ lý', 'Tự gửi việc của Trợ lý chuyên môn sang Claude', 'tro-ly-cm?tab=cong', co, '', '', loi)
    return _dong(_bi_tu_choi(k) | {'luc': tot if co else ''}, co)


def _phien(db):
    """Khóa dự án cấp cho phiên Claude gọi vào, có hạn."""
    from . import dv_tc_phien
    t = dv_tc_phien.tinh_trang(db)
    return _dong(mot('phien-tro-ly', 'Khóa phiên trợ lý', 'Phiên Claude lấy việc và nộp bài của Trợ lý chuyên môn', 'tro-ly-cm?tab=cong', t['co'], t['dung']), t['co'], cap={c: t[c] for c in ('tao', 'het', 'dung')})


def xem(db):
    """-> [{ma, ten, viec, man, the, noi, luc, muc, chu, ct, co, page?, gui?, chi_gui?, cap?: {tao, het, dung}}]. cap: khóa cho máy khác gọi vào."""
    return (_page(db) if pk_chat.co() else []) + ([*_ai(db), _website(db), _lich(db), _phien(db)] if du_an.DV else [])
