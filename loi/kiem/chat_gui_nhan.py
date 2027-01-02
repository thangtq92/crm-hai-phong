"""Tin nhắn khách: ai nhận hội thoại trong lúc tin đang gửi thì giữ nguyên, khóa người thì hội thoại sang người nhận, lượt AI mất kết nối vẫn tính vào trần."""
import contextlib
import sys

from .chat import _mo, can_gio_vn
from .chat_gia import KHOA_AI, KHOA_TK, ChatGia
from .pos_gia_ghi import GiaGhi, cho, noi_day


def kiem(t):
    can_gio_vn()
    pos, g = GiaGhi(), ChatGia()
    noi_day(t, pos)
    _mo(t, pos, g)
    t.ok('nối được Page', t.ql.post('chat/cai/tai_khoan', khoa=KHOA_TK, chon=['p1'])[0] == 200)
    for h in ('h-a', 'h-b', 'h-c', 'h-d'):
        g.noi(h, 'Khách Thử', (-5, 'k', 'Mẫu này giá sao'))
    g.noi('h-uid', 'Khách Thử', (-5, 'k', 'Mẫu này giá sao'), giao='nv-1')
    t.ok('bật được', t.ql.post('chat/cai/bat', bat=True, ngay=2)[0] == 200)
    t.ok('có hội thoại để thử', cho(lambda: t.sql('SELECT COUNT(*) FROM chat_hoi WHERE can_tai=0')[0][0] == 5, 25), t.sql('SELECT id,can_tai FROM chat_hoi'))
    _tim_theo_quyen(t)
    _ghep_nguoi(t)
    _nhan_luc_gui(t, g)
    _khoa_nguoi(t)
    _khoa_roi_khach_moi(t, g)
    _ai_mat_ket_noi(t, g)
    _ai_chua_gui(t)
    _nghi_dan(t)


def _tim_theo_quyen(t):
    """600 hội thoại mới hơn của người khác cùng khớp chữ tìm: sale vẫn phải thấy đúng một hội thoại của mình. Lọc Page, loại cũng vậy."""
    cot = [r[1] for r in t.sql('PRAGMA table_info(chat_hoi)')]
    lay = lambda doi: ','.join(doi.get(c, c) for c in cot)  # noqa: E731
    chung = {'trich': "'cần váy lụa đỏ'", 'uid': 'NULL', 'don_id': 'NULL'}
    t.sql(f"""WITH RECURSIVE s(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM s WHERE n<600) INSERT INTO chat_hoi({','.join(cot)})
        SELECT {lay({**chung, 'id': "'tim-'||n", 'nhan': '?', 'page_id': "'p9'"})} FROM chat_hoi, s WHERE id='h-a'""", t.id2)
    t.sql(f"INSERT INTO chat_hoi({','.join(cot)}) SELECT {lay({**chung, 'id': chr(39) + 'tim-cua-toi' + chr(39), 'nhan': '?', 'khach_luc': 'strftime(' + chr(39) + '%Y-%m-%dT%H:%M:%S' + chr(39) + ',khach_luc,' + chr(39) + '-1 day' + chr(39) + ')'})} FROM chat_hoi WHERE id='h-a'", t.id1)
    tim = lambda m, **k: (lambda d: (d['tong'], [h['id'] for h in d['ds']]))(m.get('chat', q='váy lụa', loc='het', **k)[1])  # noqa: E731
    t.ok('600 hội thoại của người khác cùng khớp: sale tìm ra đúng 1 của mình', tim(t.s1) == (1, ['tim-cua-toi']), tim(t.s1))
    t.ok('lọc Page rồi mới cắt: quản lý vẫn thấy hội thoại cũ hơn ở Page khác', tim(t.ql, page='p1') == (1, ['tim-cua-toi']), tim(t.ql, page='p1'))
    a, b = tim(t.s2, moi_trang=100), tim(t.s2, moi_trang=100, trang=2)
    t.ok('người có nhiều: cắt 500, phân trang không trùng, không lẫn của người khác', (a[0], len(a[1]), len(b[1])) == (500, 100, 100) and not set(a[1]) & set(b[1]) and 'tim-cua-toi' not in a[1] + b[1], (a[0], len(a[1]), len(b[1])))
    t.ok('chữ không có ở đâu thì ra trống', t.s1.get('chat', q='không có chữ này', loc='het')[1]['tong'] == 0)
    t.sql("DELETE FROM chat_hoi WHERE id LIKE 'tim-%'")


def _ghep_nguoi(t):
    """Ghép người Pancake với nhân viên đổi người nhận hội thoại, nên phải biết ai đã ghép ai."""
    import json
    cau = lambda: t.sql('SELECT user_id,chi_tiet FROM nhat_ky ORDER BY id DESC LIMIT 1')[0]  # noqa: E731
    so = lambda: t.sql('SELECT COUNT(*) FROM nhat_ky')[0][0]  # noqa: E731
    k, nv = next(iter(json.loads(t.sql("SELECT value FROM settings WHERE key LIKE '%chat_nv'")[0][0]).items()))
    for uid, can in ((t.id2, ('Ghép', 'sale2')), (0, ('Bỏ ghép',))):
        truoc = so()
        st = t.ql.post('chat/cai/nv', id=k, uid=uid)[0]
        t.ok(f'{can[0]} người Pancake: nhật ký có người làm, người được ghép', st == 200 and so() == truoc + 1 and cau()[0] != t.id1 and nv['ten'] in cau()[1] and all(c in cau()[1] for c in can), (st, so() - truoc, cau()))
    truoc = so()
    t.ok('sale không ghép được, không thêm dòng nào', t.s1.post('chat/cai/nv', id=k, uid=t.id1)[0] == 403 and so() == truoc)
    t.ql.post('chat/cai/nv', id=k, uid=nv['uid'] or 0)  # trả lại như cũ cho các phép sau


def _nhan_luc_gui(t, g):
    """Trong lúc chờ Pancake nhận tin, người khác bấm Nhận. Gửi xong không được trả hội thoại về chủ cũ hay về trống."""
    goc, chen = g.nhan, {}

    def nhan(p, q, than):
        if p.endswith('/messages') and chen:
            chen.pop('lam')()
        return goc(p, q, than)
    g.nhan = nhan
    ai = lambda h: t.sql('SELECT nhan FROM chat_hoi WHERE id=?', h)[0][0]
    try:
        chen['lam'] = lambda: t.ok('sale2 nhận được trong lúc sale1 đang gửi', t.s2.post('chat/nhan', id='h-a')[0] == 200)
        st, d = t.s1.post('chat/gui', id='h-a', chu='Dạ em chào chị')
        t.ok('sale2 nhận trong lúc sale1 gửi: vẫn là của sale2', st == 200 and ai('h-a') == t.id2, (st, d, ai('h-a')))
        chen['lam'] = lambda: t.s1.post('chat/nhan', id='h-b')
        t.ql.post('chat/gui', id='h-b', chu='Quản lý trả lời giúp')
        t.ok('sale1 nhận trong lúc quản lý gửi: không bị xóa người nhận', ai('h-b') == t.id1, ai('h-b'))
    finally:
        g.nhan = goc
    t.s1.post('chat/gui', id='h-c', chu='Dạ còn hàng ạ')
    t.ok('khách chưa ai nhận thì người trả lời đầu tiên là người nhận', ai('h-c') == t.id1, ai('h-c'))
    t.ql.post('chat/gui', id='h-d', chu='Quản lý trả lời')
    t.ok('quản lý trả lời không tự thành người nhận', ai('h-d') is None, ai('h-d'))


def _khoa_nguoi(t):
    """Khóa sale1, giao cho sale2: hội thoại sale1 đang nhận phải hiện ra ở sale2."""
    thay = lambda: {x['id'] for x in t.s2.get('chat', loc='het', moi_trang=100)[1]['ds']}
    t.ok('trước khi khóa: sale2 không thấy hội thoại của sale1', not thay() & {'h-b', 'h-c', 'h-uid'}, thay())
    st, d = t.ql.post('nhan_vien/luu', id=t.id1, name='sale1', username='sale1', role='sale', active=0, giao_cho=t.id2)
    t.ok('khóa xong thì người nhận thấy đủ hội thoại', st == 200 and thay() >= {'h-a', 'h-b', 'h-c', 'h-uid'}, (st, d, thay()))
    t.ok('hội thoại chưa ai nhận vẫn để trống', t.sql("SELECT nhan FROM chat_hoi WHERE id='h-d'")[0][0] is None)


def _khoa_roi_khach_moi(t, g):
    """Pancake vẫn gắn hội thoại mới cho người đã nghỉ: CRM đưa sang người nhận bàn giao, người nhận cũng nghỉ thì đi tiếp, không có ai thì để trống cho quản lý chia."""
    def moi(h):
        g.noi(h, 'Khách Mới', (-1, 'k', 'Còn size M không'), giao='nv-1')
        cho(lambda: t.sql('SELECT 1 FROM chat_hoi WHERE id=? AND can_tai=0', h), 25)
        return t.sql('SELECT uid, nhan FROM chat_hoi WHERE id=?', h)
    t.ok('có ghép người để thử', t.sql("SELECT uid FROM chat_hoi WHERE id='h-uid'") == [(t.id1,)] and t.sql('SELECT active FROM users WHERE id=?', t.id1) == [(0,)])
    t.ok('hội thoại mới về người nhận bàn giao', moi('h-moi1') == [(t.id2, None)], t.sql("SELECT uid,nhan FROM chat_hoi WHERE id='h-moi1'"))
    st, d = t.ql.post('nhan_vien/luu', id=t.id2, active=0)
    t.ok('người nhận cũng nghỉ, không giao ai: hội thoại mới để trống', st == 200 and moi('h-moi2') == [(None, None)], (st, d, t.sql("SELECT uid,nhan FROM chat_hoi WHERE id='h-moi2'")))
    t.ok('quản lý lọc Chưa giao thấy hội thoại đó', 'h-moi2' in {h['id'] for h in t.ql.get('chat', nguoi='chua', loc='het', moi_trang=100)[1]['ds']})
    for i in (t.id1, t.id2):
        t.ql.post('nhan_vien/luu', id=i, active=1)
    t.ok('mở khóa lại thì hội thoại mới về đúng người cũ', moi('h-moi3') == [(t.id1, None)], t.sql("SELECT uid,nhan FROM chat_hoi WHERE id='h-moi3'"))


def _ai_chua_gui(t):
    """Không nối được tới Claude thì chưa gửi gì: báo lỗi, không trừ lượt. Nối được, gửi xong rồi đứt thì mới trừ."""
    import urllib.error
    from crm.nguon import ai_chat as ai
    giu = ai._mo

    def thu(loi):
        class Hong:
            def open(self, *a, **k):
                raise loi
        ai._mo = Hong()
        try:
            ai.hoi('k', next(iter(ai.MODEL)), {'messages': []})
        except ai.LoiAI as e:
            return e.tam, e.mat
        finally:
            ai._mo = giu
    chua = [thu(urllib.error.URLError(e)) for e in (ConnectionRefusedError(), OSError(-2, 'không tìm thấy máy'), TimeoutError())]
    t.ok('từ chối nối, sai tên máy, nối quá lâu: thử lại sau, không trừ lượt', chua == [(True, False)] * 3, chua)
    roi = [thu(e) for e in (ConnectionResetError(), TimeoutError())]
    t.ok('gửi xong mới đứt: vẫn trừ lượt', roi == [(True, True)] * 2, roi)


def _ai_mat_ket_noi(t, g):
    """Claude đã nhận lệnh rồi đứt giữa chừng: có thể vẫn bị tính tiền nên phải cộng một lượt hỏng."""
    t.sql("UPDATE chat_hoi SET dau='[]'")  # vòng nền không thấy ai đáng đọc, mọi lượt đếm được là do bài này bấm
    t.ok('lưu khóa AI', (r := t.ql.post('chat/cai/ai', khoa=KHOA_AI, bat=True))[0] == 200, r)
    dem = lambda: (t.sql('SELECT lan,loi,usd FROM chat_ai_ngay') or [(0, 0, 0)])[0]
    truoc = dem()
    g.tra_ai = lambda chu: sys.exit()  # luồng của máy giả thôi luôn, không trả lời
    for _ in range(3):
        st, d = t.ql.post('chat/doc_ai', id='h-a')
        t.ok('đứt kết nối thì báo', st == 400 and 'Không kết nối' in d['loi'], d)
    g.tra_ai = None
    sau = dem()
    t.ok('ba lượt đứt giữa chừng cộng ba lượt hỏng, không bịa số tiền', (sau[0] - truoc[0], sau[1] - truoc[1], sau[2]) == (3, 3, truoc[2]), (truoc, sau))
    g.hong_ai = (529, {'error': {'message': 'Overloaded'}})
    t.ql.post('chat/doc_ai', id='h-a')
    g.hong_ai = None
    t.ok('Claude báo bận, không nhận việc thì không tính lượt', dem() == sau, dem())


def _nghi_dan(t):
    """Hỏng liên tiếp thì thử lại thưa dần; được một lượt thì về nhịp thường. Kiểm thẳng hàm, không gọi ra ngoài."""
    from crm import core
    from crm.nguon import ai_chat as ai
    giu = {(m, k): getattr(m, k) for m, k in ((core, 'doc'), (ai, 'cai'), (ai, 'cau_hinh'), (ai, 'can_doc'), (ai, 'con_luot'), (ai, 'doc_hoi_thoai'))}

    def hong(hid):
        raise ai.LoiAI('Không kết nối được', tam=True, mat=True)
    core.doc = lambda *a, **k: contextlib.nullcontext()
    ai.cai, ai.cau_hinh, ai.can_doc, ai.con_luot, ai.doc_hoi_thoai = (lambda db: {'bat': True}), (lambda db, m: {'bat': True}), (lambda db: ['x']), (lambda db, c: True), hong
    try:
        cho_ = [ai.luot() for _ in range(8)]
        t.ok('chờ thưa dần, không quá một giờ', cho_ == [90, 180, 360, 720, 1440, 2880, 3600, 3600], cho_)
        ai.doc_hoi_thoai = lambda hid: {}
        t.ok('được một lượt thì về nhịp thường', ai.luot() == 5)
        ai.doc_hoi_thoai = hong
        t.ok('hỏng lại thì bắt đầu từ 90 giây', ai.luot() == 90)
    finally:
        for (m, k), v in giu.items():
            setattr(m, k, v)
