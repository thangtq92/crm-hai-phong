"""Câu AI soạn: gửi nguyên, sửa hay bỏ; nhắc người tự trả lời; tồn kho cạnh câu soạn; số đo. Thử với Pancake, Claude và POS Cake giả trên máy này."""
import json
import sqlite3
import time

from .chat import _mo, can_gio_vn
from .chat_gia import KHOA_AI, KHOA_TK, ChatGia
from .pos_gia_ghi import GiaGhi, cho, noi_day

CAU = 'Dạ mẫu này giá 250.000đ một bộ ạ, mình cao và nặng bao nhiêu để em tư vấn size cho vừa nhé'
SUA = 'Dạ mẫu này giá 250.000đ một bộ ạ, chị cao và nặng bao nhiêu để em chọn size cho vừa ạ'
KHAC = 'Chị ơi em gọi điện cho mình nhé'


def _luat(ok):
    from crm.nguon import ai_soan, chat_nhac
    for cau, loai in (('Shop làm ăn kiểu gì vậy', 'buc'), ('Bực mình quá, nhắn mãi không ai trả lời', 'buc'), ('Shop này lừa khách à', 'buc'), ('that vong qua', 'buc'), ('Hàng lỗi rồi em ơi', 'khieu_nai'), ('Giao nhầm size cho chị', 'khieu_nai'),
                      ('Chị muốn trả hàng', 'khieu_nai'), ('Áo bị rách đường may', 'khieu_nai'), ('hoan tien cho minh', 'khieu_nai'), ('Bớt chút đi em', 'giam_gia'), ('Đắt thế', 'giam_gia'), ('có giảm giá không shop', 'giam_gia'), ('giam 20k nha', 'giam_gia'), ('dat qua', 'giam_gia'),
                      ('Cái này có công dụng gì', 'suc_khoe'), ('Da em hay bị dị ứng', 'suc_khoe'), ('Bầu dùng được không', 'suc_khoe'), ('có trị rụng tóc không', 'suc_khoe'), ('Uống chung với thuốc được không', 'suc_khoe')):
        ok('nhận ra: ' + cau, loai in chat_nhac.loai(cau), chat_nhac.loai(cau))
    for cau in ('Mẫu này chất lụa hả em', 'Chat lua a shop', 'Có hàng hồng không', 'hang gia bao nhieu', 'Chưa được em ơi, để chị xem', 'Đặt qua đây luôn được không', 'Trả tiền khi nhận hàng nhé', 'Chị 52kg mặc size gì', 'Lấy cho chị 2 bộ đỏ đô size M', 'Bầu mặc size nào vừa', 'Ship cho chị mai nhé', 'Đổi size được không em', '', None):
        ok(f'không nhắc nhầm: {cau}', chat_nhac.loai(cau) == [], chat_nhac.loai(cau))
    for cau in ('Có được kiểm tra hàng không em', 'Cho kiểm tra lại hàng trước khi nhận nhé', 'Chị to cao mặc size gì', 'chi to cao mac size gi', 'Dạ đây ạ', 'da day em', 'Vải da dày hay mỏng', 'Có hai màu à em', 'chi co hai be gai',
                'Có mẫu nào khác anh xem với', 'Màu hồng đúng mẫu không em', 'Mặc cả ngày có nóng không', 'Chân quá ngắn mặc được không', 'Mặt dây có chắc không', 'Mặc đi ưng lắm', 'Đọc hai tin trên chưa em'):
        ok(f'câu hỏi mua bình thường thì không giấu câu soạn: {cau}', chat_nhac.loai(cau) == [], chat_nhac.loai(cau))
    for cau, loai in (('Có giảm không shop', 'giam_gia'), ('giam di em', 'giam_gia'), ('Giảm nữa đi', 'giam_gia'), ('Mặc cả được không', 'giam_gia'), ('Đợi mãi không thấy trả lời', 'buc'), ('Chị sẽ tố cáo shop', 'buc'), ('Chán quá', 'buc'), ('chan qua', 'buc'), ('Đồ mất dạy', 'buc'),
                      ('Đặt cả tuần chưa thấy giao', 'khieu_nai'), ('Hàng khác ảnh quá', 'khieu_nai'), ('hang khac hinh', 'khieu_nai'), ('Hông giống hình', 'khieu_nai'), ('Mặc một lần đã rách', 'khieu_nai'), ('muon tra hang', 'khieu_nai'),
                      ('Có hại da không', 'suc_khoe'), ('co hai khong em', 'suc_khoe'), ('Đau dạ dày dùng được không', 'suc_khoe'), ('Dạ dày yếu có dùng được không', 'suc_khoe'), ('Bị dị ứng', 'suc_khoe'), ('di ung', 'suc_khoe')):
        ok('vẫn nhận ra: ' + cau, loai in chat_nhac.loai(cau), chat_nhac.loai(cau))
    g = ai_soan.giong
    ok('trùng hẳn, chỉ khác hoa thường, dấu câu, khoảng trắng là 100', g(CAU, CAU.upper().replace(',', ' ') + ' ♥!') == 100)
    ok('sửa vài chữ thì giống nhiều, câu khác thì giống ít', ai_soan.SUA <= g(CAU, SUA) < 100 and g(CAU, KHAC) < ai_soan.SUA, (g(CAU, SUA), g(CAU, KHAC)))
    ok('câu soạn nằm trong một tin dài vẫn là có dùng', ai_soan.SUA <= g(CAU, 'Em chào chị. ' + CAU + '. ' + 'Bên em miễn phí giao toàn quốc và được xem hàng trước khi nhận. ' * 5) < 100)
    ok('một chữ có sẵn trong tin dài thì không tính, câu trống thì 0', g('dạ', 'dạ ' + 'chị xem hàng nhé ' * 5) < ai_soan.SUA and g('', 'a') == g('a', '♥') == 0)


def kiem(t):
    can_gio_vn()
    ok, ql, s1, s2, q, pos, g = t.ok, t.ql, t.s1, t.s2, t.sql, GiaGhi(), ChatGia()
    _luat(ok)
    for mau, size, n in (('Đỏ đô', 'M', 50), ('Đỏ đô', 'L', 0), ('Xanh', 'M', 7), ('Xanh', 'L', 3)):
        pos.them_bt('B12', mau, size, ton=n)
    pos.them_bt('B15', 'Xanh', 'M', ton=0)
    noi_day(t, pos)
    _mo(t, pos, g)
    st, d = ql.post('chat/cai/tai_khoan', khoa=KHOA_TK, chon=['p1'])
    ok('nối Page', st == 200, d)
    hoi = 'Mẫu B12 giá sao em, còn hàng không'
    for h in ('nguyen', 'sua', 'bo', 'ngoai', 'thay', 'han', 'lai'):
        g.noi('h-' + h, 'Khách ' + h, (-6, 'k', hoi), giao='nv-1')
    g.noi('h-buc', 'Khách bực', (-6, 'k', 'Giá B12 sao em'), (-5, 'k', 'Nhắn mãi không ai trả lời, làm ăn kiểu gì vậy'), giao='nv-1')
    g.noi('h-mon', 'Khách chốt', (-6, 'k', 'Lấy cho chị 1 bộ B12 đỏ đô size M, còn B15 không'), giao='nv-1')
    g.tra_ai = lambda chu: {'goi_y': CAU, 'mon': [{'ma': 'B12', 'mo_ta': 'Bộ B12', 'mau': 'đỏ đô', 'size': 'M', 'so_luong': 1}] if 'đỏ đô' in chu else []}
    ql.post('chat/cai/bat', bat=True)
    ql.post('chat/cai/ai', bat=True, khoa=KHOA_AI)
    ok('AI soạn đủ các câu', cho(lambda: q("SELECT COUNT(*) FROM chat_ai WHERE kq<>''")[0][0] == 9, 60), (q('SELECT hoi_id,loi FROM chat_ai'), q('SELECT id,can_tai,khach_luc FROM chat_hoi'), ql.get('chat')[1].get('tt'), ql.get('chat/cai')[1].get('chay')))
    kq = lambda h: (q('SELECT kq,giong FROM chat_soan WHERE hoi_id=? ORDER BY luc DESC', 'h-' + h) or [(None, None)])[0]
    goi_ai = len(g.ai)
    keo = lambda: (ql.post('chat/cai/bat', bat=True), ql.post('chat/cai/ai', bat=True))
    xem = lambda h, m=s1: m.get('chat/xem', id='h-' + h)[1]

    # ---------- Lưu vừa đủ ----------
    cot = {r[1] for r in q('PRAGMA table_info(chat_soan)')}
    ok('chỉ lưu mã băm, độ giống, mốc giờ; không có chữ câu soạn, lời khách, tên người gửi', cot == {'hoi_id', 'luc', 'den_luc', 'bam', 'hoi', 'kq', 'giong', 'crm', 'gui_luc', 'hoi_lai'} and '250' not in str(q('SELECT hoi,kq,giong,crm FROM chat_soan')) and 'Khách' not in str(q('SELECT * FROM chat_soan')), cot)
    ok('câu đang hiện thì chờ kết quả, ghi điều khách hỏi', q("SELECT kq,hoi,length(bam) FROM chat_soan WHERE hoi_id='h-nguyen'") == [('', 'gia,hang', 32)], q('SELECT * FROM chat_soan'))

    # ---------- Nhắc người tự trả lời ----------
    x = xem('buc')
    ok('khách bực thì nhắc tự trả lời', x['soan']['nhac'] == ['Khách đang bực'], x['soan'])
    ok('câu soạn bị giấu thì không tính vào tỷ lệ', kq('buc') == ('nguoi', None), kq('buc'))
    ok('khách thường thì không nhắc', xem('nguyen')['soan']['nhac'] == [])

    # ---------- Tồn kho ----------
    mon = {m['ma']: m for m in xem('mon')['soan']['ton']['mon']}
    ok('tồn đúng màu, size khách chốt, lấy từ kho', (mon['B12']['tt'], mon['B12'].get('con'), mon['B12']['mau_sac'], mon['B12']['size'], mon['B12']['o']) == ('con', 50, 'Đỏ đô', 'M', []), mon)
    ok('mã khách hỏi thêm cũng có tồn, hết hàng thì nói hết', (mon['B15']['tt'], mon['B15']['con']) == ('het', 0), mon)
    m = xem('nguyen')['soan']['ton']
    ok('khách mới nói mã thì hiện tồn từng loại', m['luc'] and m['mon'][0]['con'] == 60 and sorted(m['mon'][0]['o']) == [['Xanh L', 1, 3], ['Xanh M', 1, 7], ['Đỏ đô L', 0, 0], ['Đỏ đô M', 1, 50]], m)
    ql.post('vai_tro/luu', ten='Chỉ nhắn', quyen=['tin-nhan', 'viec', 'xem_het', 'ghi'])
    ql.post('nhan_vien/luu', name='nhan', username='nhan', role=q("SELECT id FROM vai_tro WHERE ten='Chỉ nhắn'")[0][0], active=True, password=t.mk)
    nhan = type(ql)(t.port)
    nhan.post('login', username='nhan', password=t.mk)
    m = xem('nguyen', nhan)['soan']['ton']['mon'][0]
    ok('không có quyền xem hàng thì chỉ thấy còn hay hết, không thấy số', 'con' not in m and m['tt'] == 'con' and all(len(o) == 2 for o in m['o']), m)
    ok('sale khác không xem được', s2.get('chat/xem', id='h-nguyen')[0] == 404)
    q("UPDATE settings SET value=json_set(value,'$.shop','khac') WHERE key LIKE '%\\_kho' ESCAPE '\\' AND json_valid(value) AND json_extract(value,'$.shop') IS NOT NULL")
    m = xem('nguyen')['soan']['ton']
    ok('không có tồn của đúng cửa hàng thì nói chưa có, không bịa số', m['luc'] == '' and m['mon'][0]['tt'] == 'khong_ro' and 'con' not in m['mon'][0], m)

    # ---------- Gửi nguyên, sửa, bỏ ----------
    n = len(g.ghi)
    s1.post('chat/gui', id='h-nguyen', chu=CAU + ' ♥')
    s1.post('chat/gui', id='h-lai', chu=CAU)
    s1.post('chat/gui', id='h-sua', chu=SUA)
    s1.post('chat/gui', id='h-bo', chu=KHAC)
    ok('chỉ có tin người bấm gửi', len(g.ghi) == n + 4, g.ghi[n:])
    ql.post('chat/cai/ai', bat=True)
    ok('gửi nguyên thì biết ngay', cho(lambda: kq('nguyen')[0] and kq('lai')[0], 40) and kq('nguyen') == ('nguyen', 100), kq('nguyen'))
    ok('câu khác thì chờ, vì có thể còn gửi tiếp', kq('sua')[0] == '' and kq('bo')[0] == '', (kq('sua'), kq('bo')))
    ok('trả lời rồi thì hết nhắc, hết hiện tồn', xem('sua')['soan'] == {'nhac': [], 'ton': None})
    time.sleep(1.5)
    g.noi('h-ngoai', 'Khách ngoai', (0, 's', KHAC))
    g.noi('h-thay', 'Khách thay', (0, 'k', 'Có màu xanh không em'))
    time.sleep(1.5)
    for h in ('sua', 'bo', 'ngoai'):
        g.noi('h-' + h, 'Khách ' + h, (0, 'k', 'Ok em'))
    g.noi('h-thay', 'Khách thay', (0, 's', KHAC))
    time.sleep(1.5)
    g.noi('h-thay', 'Khách thay', (0, 'k', 'Ok em'))
    keo()
    ok('có kết quả đủ', cho(lambda: keo() and all(kq(h)[0] for h in ('sua', 'bo', 'ngoai', 'thay')), 40), q('SELECT hoi_id,kq,giong,crm FROM chat_soan'))
    ok('sửa vài chữ là sửa', kq('sua')[0] == 'sua' and 50 <= kq('sua')[1] < 100, kq('sua'))
    ok('trả lời từ CRM bằng câu khác là bỏ', kq('bo')[0] == 'bo', kq('bo'))
    ok('trả lời ở Pancake bằng câu khác thì không tính, vì ở đó không thấy câu soạn', kq('ngoai')[0] == 'ngoai', kq('ngoai'))
    ok('khách nhắn thêm trước khi có người trả lời thì không tính là bỏ', kq('thay')[0] == 'thay', kq('thay'))
    ok('chưa ai trả lời thì còn chờ', kq('han')[0] == '')
    for b, c in (('chat_soan', 'luc'), ('chat_soan', 'den_luc'), ('chat_tin', 'luc')):
        q(f"UPDATE {b} SET {c}=strftime('%Y-%m-%dT%H:%M:%S',{c},'-25 hours') WHERE hoi_id='h-han'")
    ok('quá 24 giờ không ai trả lời là bỏ', cho(lambda: keo() and kq('han')[0], 40) and kq('han')[0] == 'bo', kq('han'))
    ok('có kết quả thì xóa luôn mã băm', not q("SELECT 1 FROM chat_soan WHERE kq<>'' AND bam<>''"))

    # ---------- Khách hỏi lại ----------
    q("UPDATE chat_soan SET gui_luc=strftime('%Y-%m-%dT%H:%M:%S','now','localtime','-25 hours') WHERE hoi_id IN('h-lai','h-nguyen')")
    for i, chu in enumerate(('Thế giá bao nhiêu em', 'Chị ở Hà Nội')):
        q("INSERT INTO chat_tin(id,hoi_id,luc,ben,chu) VALUES(?,'h-lai',strftime('%Y-%m-%dT%H:%M:%S','now','localtime','-24 hours'),'khach',?)", f'lai-{i}', chu)
    ok('hỏi lại đúng điều đã hỏi thì đếm, chuyện khác thì không', cho(lambda: keo() and q("SELECT hoi_lai FROM chat_soan WHERE hoi_id='h-lai'")[0][0] is not None, 40) and q("SELECT hoi_id,hoi_lai FROM chat_soan WHERE hoi_id IN('h-lai','h-nguyen') ORDER BY 1") == [('h-lai', 1), ('h-nguyen', 0)], q('SELECT hoi_id,hoi_lai,gui_luc FROM chat_soan'))
    ok('chưa đủ 24 giờ thì chưa đếm', q("SELECT hoi_lai FROM chat_soan WHERE hoi_id='h-sua'") == [(None,)])

    # ---------- AI đọc lại, tiền, lượt gọi ----------
    truoc = kq('mon')[0]
    st, d = s1.post('chat/doc_ai', id='h-mon')
    r = q("SELECT kq FROM chat_soan WHERE hoi_id='h-mon' ORDER BY luc")
    ok('AI soạn câu mới thì câu cũ không tính, câu mới chờ kết quả', st == 200 and truoc == '' and r == [('thay',), ('',)], (st, d, r))
    ok('không gọi AI thêm lượt nào ngoài đọc hội thoại', len(g.ai) == q('SELECT SUM(lan) FROM chat_ai_ngay')[0][0] and len(g.ai) >= goi_ai + 1, len(g.ai))
    n = len(g.ai)
    q('UPDATE chat_ai_ngay SET usd=99')
    ok('chạm trần thì vẫn không đọc thêm', s1.post('chat/doc_ai', id='h-mon')[0] == 400 and len(g.ai) == n)
    ok('không có tin nào tự gửi', sum('/messages' in p for p, _ in g.ghi) == 4, len(g.ghi))

    # ---------- Số đo ----------
    ok('sale không xem được số đo, chưa đăng nhập cũng không', s1.get('chat/so_soan')[0] == 403 and t.la.get('chat/so_soan')[0] == 401)
    ok('khoảng ngày lạ bị từ chối', ql.get('chat/so_soan', ngay=9)[0] == 400 and ql.get('chat/so_soan', ngay='a')[0] == 400)
    st, d = ql.get('chat/so_soan')
    ok('ít mẫu thì chưa ra tỷ lệ, vẫn đếm được', st == 200 and d['ty_le'] is None and d['hoi_lai']['ty_le'] is None and d['tien']['moi_don'] is None and (d['dem']['nguyen'], d['dem']['sua'], d['dem']['bo'], d['mau']) == (2, 1, 2, 5), d)
    q("WITH RECURSIVE s(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM s WHERE i<35) INSERT INTO chat_soan(hoi_id,luc,den_luc,kq,hoi,hoi_lai) SELECT 'x'||i,strftime('%Y-%m-%dT%H:%M:%S','now','localtime'),'','nguyen','gia',i<=7 FROM s")
    d = ql.get('chat/so_soan', ngay=7)[1]
    ok('đủ mẫu thì ra tỷ lệ trên số câu có hiện', d['mau'] == 40 and d['ty_le'] == {'nguyen': 92.5, 'sua': 2.5, 'bo': 5.0} and d['hoi_lai'] == {'mau': 37, 'cau': 8, 'lan': 8, 'ty_le': 21.6}, d)
    cu = t.khach(s1, phone='0900000777')
    st, r = t.don(cu, m=s1, phone='0900000777', dong=[{'ma': 'B12', 'mau_sac': 'Đỏ đô', 'size': 'M', 'so_luong': 1}], chat_id='h-mon')
    t.don(t.khach(s1), m=s1, dong=[{'ma': 'B12', 'mau_sac': 'Đỏ đô', 'size': 'M', 'so_luong': 1}])
    d = ql.get('chat/so_soan')[1]['tien']
    ok('đơn chốt chỉ đếm đơn của hội thoại AI đã đọc', st == 200 and d == {'usd': 99, 'don': 1, 'moi_don': None}, (r, d))
    from crm.nguon import ai_soan
    c = sqlite3.connect(t.db_path)
    c.row_factory = sqlite3.Row
    du, ai_soan.DU_DON = ai_soan.DU_DON, 1
    try:
        ok('tiền AI mỗi đơn chốt', ai_soan.so_do(c, 30)['tien']['moi_don'] == 99)
        c.execute("UPDATE orders SET status='Hủy đơn'")
        ok('đơn hủy không tính', ai_soan.so_do(c, 30)['tien'] == {'usd': 99, 'don': 0, 'moi_don': None})
    finally:
        ai_soan.DU_DON = du
        c.close()
    q("UPDATE chat_soan SET luc='2020-01-01T00:00:00' WHERE hoi_id='x1'")
    ok('dòng quá hạn giữ tin thì tự xóa', cho(lambda: keo() and not q("SELECT 1 FROM chat_soan WHERE hoi_id='x1'"), 40))
    ok('không lộ khóa', KHOA_AI not in json.dumps(ql.get('chat/so_soan')[1]))
