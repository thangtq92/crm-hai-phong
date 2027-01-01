"""POS Cake, Pancake, Claude hỏng đủ kiểu thì lên đơn, xem khách, việc hôm nay vẫn chạy và nhanh; thông lại thì hàng chờ tự gửi, mỗi đơn đúng một lần.
Và mọi cửa gọi AI đều che số điện thoại, email trước khi gửi. Các hệ thống ngoài đều là máy giả ở 127.0.0.1, đứng sau duong_hong.DuongHong."""
import glob
import os
import re
import sqlite3
import threading
import time
from types import SimpleNamespace

from .chat import _mo
from .chat_gia import KHOA_AI, KHOA_TK, ChatGia
from .duong_hong import KIEU, DuongHong
from .pos_gia_ghi import GiaGhi, cho, cho_phep, noi_day

NHANH = 3  # giây cho một thao tác. Chờ mạng thì ít nhất 20 giây, nên vượt mức này là đang ngồi chờ hệ thống ngoài
GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ---------- Che trước khi gửi AI ----------
SO_LIEN_LAC = ('0912345678', '0912.345.678', '(0912) 345 678', '0912 - 345 - 678', '+84 912 345 678', '(+84) 912345678', '0084912345678', 'ĐT.0912345678', 'sđt,0912345678', '024 3825 1234',
               '0912 345 678 12 Lê Lợi', '0 912 345 678', '0912345 678 2 bộ', '84912345678 đồng ý', '0912.345.678 15h', '09 12 34 56 78', '0912/345/678', '0912,345,678', 'O912345678', '+84 912 345 678 12 nhà', '84 912 345 678 5 ngõ', '(0912) 345 678 9h', 'khach.hang+1@vi-du.com.vn')
GIU_NGUYEN = ('Giá 350.000đ, giảm còn 1.250.000 đồng', 'mã AO-0912, SP08651', 'cao 160cm, nặng 50kg, size 84-60-90', 'dự án 84.500.000.000 đ', 'tải 0.35 - 0.5 - 12.5 tấn', 'hợp đồng 0512/2026/HD-01 ngày 09/12/2026 08:30', 'mã vạch 8930001112223', 'hotline 1900 1234',
              'ngày 05.12.2026 15:30', 'lúc 09/12/2026 10 giờ', '84.912.300.678 đ', '84,500,000,000 đ', 'Doanh thu 84.500.000.000', 'size 35 36 37 38 39', 'giá 350.000, 450.000, 550.000')
RIENG = ('345', '3825', 'khach.hang', 'vi-du')
# Nơi được gọi AI. Thêm chỗ mới thì nội dung phải qua ai_chat.hoi, dv_tc_cong.hoi hoặc nv_ai_khoa.hoi (đã che ở đó), rồi mới ghi tên vào đây
# Cửa của Trung tâm nv_ai_khoa.hoi tự che bằng nv_ai_loc.cua, thử đủ SO_LIEN_LAC ở trên trong trung_tam/kiem/nv_ai_noi_loc_kiem.py
CUA_AI = {'loi/crm/nguon/ai_chat.py', 'loi/crm/nguon/goi_lich.py', 'loi/crm/dv_tc_cong.py', 'trung_tam/yc_giao_doi.py', 'trung_tam/nv_ai_khoa.py'}
GOI_HOI = {'loi/crm/dv_tc_cong.py', 'loi/crm/dv_tc_chay.py', 'loi/crm/dv_ap_goi_y.py'}


def che_ai(ok):
    from crm import che_lien_lac as L, dv_mc, dv_tc_cong as C, media_lenh
    from crm.nguon import ai_chat
    lo = lambda s: [r for r in RIENG if r in str(s)]  # noqa: E731
    gui, giu = '\n'.join(SO_LIEN_LAC), '\n'.join(GIU_NGUYEN)
    ok('che đủ các cách viết số điện thoại, email', not [s for s in SO_LIEN_LAC if lo(L.che(s))], [L.che(s) for s in SO_LIEN_LAC if lo(L.che(s))])
    ok('không đụng giá tiền, mã hàng, số đo, ngày', not [s for s in GIU_NGUYEN if L.che(s) != s], [L.che(s) for s in GIU_NGUYEN if L.che(s) != s])
    ok('chat: che theo hội thoại cũng đủ, kể cả địa chỉ', not lo(ai_chat.che(gui)) and ai_chat.che('giao 12 ngõ 5 đường Láng, quận Đống Đa') == '[địa chỉ]', ai_chat.che(gui))

    giu_so = ('Hotline: 0912 345 678', 'Gọi TỔNG ĐÀI 0912345678', 'Số cửa hàng (0912) 345 678', 'số shop 024 3825 1234')
    ok('Cách tư vấn: giữ số trên dòng hotline, tổng đài, số cửa hàng, số shop', all(ai_chat.che_cach(s) == s for s in giu_so), [ai_chat.che_cach(s) for s in giu_so])
    s = ai_chat.che_cach('Hotline 1900 1234\nChị Hoa 0912 345 678\nHồ sơ shop: 0912345678\nHotline thư khach.hang@vi-du.test')
    ok('Cách tư vấn: số ở dòng khác, email vẫn che', not lo(s) and '1900 1234' in s, s)
    ok('chữ tự gõ, hội thoại có chữ hotline vẫn che hết', not lo([f(s) for s in giu_so for f in (L.che, L.che_goi, ai_chat.che)]))

    goi = []
    cu_claude, cu_khac = ai_chat._goi, C._goi
    ai_chat._goi = lambda duong, d, khoa, han: goi.append(d.decode()) or {}
    C._goi = lambda cong, duong, than, k, han: goi.append(str(than)) or {}
    try:
        for cong in C.API:
            C.hoi(cong, C.MAC_CLAUDE, 'x', {p: f'{p} {gui}\n{giu}' for p in ('ctx', 'he', 'nd')})
        ai_chat.hoi('x', C.MAC_CLAUDE, {'system': [{'type': 'text', 'text': gui}], 'messages': [{'role': 'user', 'content': [{'type': 'text', 'text': gui}]}]})
    finally:
        ai_chat._goi, C._goi = cu_claude, cu_khac
    ok('cửa gọi Claude, ChatGPT, Gemini đều che ở cả ba phần của lệnh', len(goi) == 4 and not any(lo(g) for g in goi) and all('1.250.000 đồng' in g and 'AO-0912' in g for g in goi[:3]), [lo(g) for g in goi])
    c = sqlite3.connect(':memory:')
    c.execute('CREATE TABLE dv_dt(ten TEXT, bo INT)')
    s = dv_mc._che(c)(f'{gui}\n{giu}')
    c.close()
    ok('lệnh, hồ sơ dự án để chép sang AI cũng che', not lo(s) and '1.250.000 đồng' in s, s)
    s = media_lenh.soan('kich_ban', {'san_pham': 'Áo AO-0912', 'khach': gui, 'bang_chung': '350.000đ'}, rieng={'giong': 'Thân mật. ' + gui, 'duoc_noi': [{'chu': gui, 'nguon': ''}]})
    ok('lệnh Phòng Media che cả phần khai riêng của dự án', not lo(s) and '350.000đ' in s, lo(s))

    def co(mau):
        ra = set()
        for f in glob.glob(os.path.join(GOC, 'loi', 'crm', '**', '*.py'), recursive=True) + glob.glob(os.path.join(GOC, 'trung_tam', '*.py')) + glob.glob(os.path.join(GOC, 'du_an', '*', '*.py')):
            with open(f, encoding='utf-8') as t:
                if re.search(mau, t.read()):
                    ra.add(os.path.relpath(f, GOC).replace(os.sep, '/'))
        return ra
    ok('không có chỗ gọi AI nào ngoài các cửa đã che', (r := co(r'https?://(?:api\.anthropic\.com|api\.openai\.com|generativelanguage\.)')) == CUA_AI, r ^ CUA_AI)
    ok('chỗ nào gửi nội dung cho AI đều đã khai', (r := co(r'(?<![\w.])(?:ai_chat|ai|C|dv_tc_cong)\.hoi\(')) == GOI_HOI, r ^ GOI_HOI)


# ---------- Hệ thống ngoài hỏng ----------
def kiem(t):
    ok, s1, ql, q = t.ok, t.s1, t.ql, t.sql
    che_ai(ok)
    if not cho_phep(t):
        return
    pos, g = GiaGhi(), ChatGia()
    d_pos, d_chat = DuongHong(pos.goc), DuongHong(g.goc)
    pos.goc = d_pos.goc
    pos.them_bt('AO', 'Đỏ', 'M', ton=500)
    noi_day(t, pos)
    _mo(t, pos, SimpleNamespace(goc=d_chat.goc))
    ok('nối được Page', ql.post('chat/cai/tai_khoan', khoa=KHOA_TK, chon=['p1'])[0] == 200)
    g.noi('h-1', 'Khách Thử', (-5, 'k', 'Mẫu này giá sao shop, số em 0912 - 345 - 678, hotline 0912 345 678'), giao='nv-1')
    ql.post('chat/cai/bat', bat=True, ngay=2)
    ok('có hội thoại để thử', cho(lambda: q("SELECT 1 FROM chat_hoi WHERE id='h-1' AND can_tai=0"), 25))
    ok('bật AI', ql.post('chat/cai/ai', bat=True, khoa=KHOA_AI, cach='Hotline 0966 777 888\nKhách cần gấp thì gọi anh Nam 0987 654 321')[0] == 200)
    don, lau, nen = [], [], []  # don: [(mã đơn, số điện thoại, khách)]; lau: thao tác chậm hoặc hỏng; nen: kết quả các lệnh có người đang chờ hệ thống ngoài

    def do(ten, f, kieu=''):
        luc = time.monotonic()
        st, d = f()
        if st != 200 or time.monotonic() - luc > NHANH:
            lau.append((kieu, ten, st, round(time.monotonic() - luc, 1), d if st != 200 else ''))
        return d

    def len_don(kieu=''):
        cid = t.khach()
        sdt = q('SELECT phone FROM customers WHERE id=?', cid)[0][0]
        d = do('lên đơn', lambda: t.don(cid, phone=sdt, dong=[dict(ma='AO', mau_sac='Đỏ', size='M', so_luong=1)]), kieu)
        don.append((d.get('id'), sdt, cid))
        return d.get('id')

    viec = lambda oid: (q('SELECT tt,loi FROM pos_day WHERE order_id=?', oid) or [('', '')])[0]  # noqa: E731
    a = len_don()
    ok('lúc mạng tốt: đơn tự sang POS Cake', cho(lambda: viec(a)[0] == 'xong', 20) and not lau, (viec(a), lau))

    for kieu, ten in KIEU.items():
        so = len(don)
        d_pos.dat(kieu)
        d_chat.dat(kieu)
        nguoi = threading.Thread(target=lambda k=kieu: nen.append((k, s1.post('chat/doc_ai', id='h-1'))))
        nguoi.start()
        dau = len_don(kieu)
        # đơn đầu làm vòng đẩy chạm mạng hỏng; các thao tác sau đo đúng lúc vòng đó đang kẹt
        cham = cho(lambda: viec(dau)[0] == 'dang' or viec(dau)[1]) if kieu == 'tu_choi' else cho(lambda: d_pos.dem and (kieu == 'tu_choi' or d_chat.dem))  # noqa: B023
        for m, ai in ((s1, 'sale'), (ql, 'quản lý')):
            do(f'{ai} xem danh sách khách', lambda: m.get('khach'), kieu)  # noqa: B023
            do(f'{ai} xem một khách', lambda: m.get('khach/xem', id=don[-1][2]), kieu)  # noqa: B023
            do(f'{ai} xem việc hôm nay', lambda: m.get('viec/hom_nay'), kieu)  # noqa: B023
        len_don(kieu)
        cho_gui = [viec(o)[0] for o, _, _ in don[so:]]
        ok(f'{ten}: đơn nằm trong hàng chờ, không mất, không báo đã gửi', cham and len(cho_gui) == 2 and set(cho_gui) <= {'cho', 'dang'}, (cham, cho_gui))
        ok(f'{ten}: lên đơn, xem khách, việc hôm nay vẫn chạy và nhanh', not [x for x in lau if x[0] == kieu], lau)
    d_pos.dat('')
    d_chat.dat('')
    for _ in range(50):
        if len(nen) == len(KIEU):
            break
        time.sleep(.2)
    ok('AI hỏng: người bấm Đọc lại nhận câu dễ hiểu, không lộ lỗi hệ thống', len(nen) == len(KIEU) and all(st == 400 and re.search('Claude|AI', d['loi']) and 'Traceback' not in str(d) for _, (st, d) in nen), nen)

    # ---------- Thông lại ----------
    ket = lambda: [(o, *viec(o)) for o, _, _ in don if viec(o)[0] != 'xong']  # noqa: E731
    het = time.monotonic() + 45
    while ket() and time.monotonic() < het:  # không ai bấm Gửi lại: chỉ tua giờ hẹn, và có đơn mới để đánh thức vòng đẩy thay cho nhịp 20 giây của máy thật
        q("UPDATE pos_day SET hen=max(hen-4000,0),gui_luc=CASE WHEN gui_luc>0 THEN gui_luc-10 ELSE 0 END WHERE tt='cho'")
        len_don('thông lại')
        cho(lambda: not ket(), 3)
    ok('thông lại: mọi đơn trong hàng chờ tự sang', not ket(), ket())
    lech = [(o, len(pos.cua(s)), q('SELECT COUNT(*) FROM orders WHERE customer_id=?', c)[0][0]) for o, s, c in don if len(pos.cua(s)) != 1 or q('SELECT COUNT(*) FROM orders WHERE customer_id=?', c)[0][0] != 1]
    ok('mỗi đơn đúng một bản ở mỗi bên', not lech and len(pos.don) == len(don) >= 11, (lech, len(pos.don), len(don)))
    vao = [n['than'].get('custom_id') for n in pos.lenh('tao') if n['kq'] == 200]
    ok('POS Cake nhận lệnh tạo đúng một lần cho mỗi đơn', len(vao) == len(set(vao)) == len(don), (len(vao), len(set(vao)), len(don)))
    st, d = s1.post('chat/doc_ai', id='h-1')
    ok('thông lại: AI đọc được ngay, không phải bật lại', st == 200 and ql.get('chat/cai')[1]['ai']['bat'] is True, (st, d))
    gui = str(g.ai)
    ok('gói thật gửi Claude: không có số của khách, Cách tư vấn chỉ còn hotline', g.ai and '345' not in gui and '0987' not in gui and 'Khách Thử' not in gui and '[số điện thoại]' in str(g.ai[-1]['system'][0]) and 'Hotline 0966 777 888' in str(g.ai[-1]['system'][0]), g.ai[-1:])
    ok('không thao tác nào chậm hay hỏng trong cả bài', not lau, lau)
    for d in (d_pos, d_chat):
        d.tat()
