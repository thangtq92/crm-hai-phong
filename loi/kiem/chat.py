"""Tin nhắn khách: lấy hội thoại Pancake, chấm khách, AI đọc, soạn đơn, báo sale. Thử với Pancake, Claude và POS Cake giả trên máy này."""
import json
import os
import time

from .chat_gia import KHOA_AI, KHOA_PAGE, KHOA_TK, ChatGia
from .pos_gia_ghi import GiaGhi, cho, noi_day



def can_gio_vn():
    """Pancake trả giờ UTC, phần mềm đổi sang giờ Việt Nam rồi so với giờ máy. Máy chạy múi giờ khác thì mọi phép về chờ, đã trả lời đều sai, lúc nào cũng vậy chứ không riêng nửa đêm: dừng ngay và nói rõ."""
    lech = time.localtime().tm_gmtoff // 60
    if lech != 420:
        raise RuntimeError(f'Máy đang lệch UTC {lech} phút, bài này cần giờ Việt Nam (420 phút). Chạy lại với TZ=Asia/Ho_Chi_Minh')


def _mo(t, pos, chat):
    """Mở lại máy với dự án thử có thêm phần chat."""
    tep = os.path.join(t.thu_da, 'du_an.json')
    with open(tep, encoding='utf-8') as f:
        kb = json.load(f)
    kb['ket_noi']['chat'] = {}
    with open(tep, 'w', encoding='utf-8') as f:
        json.dump(kb, f)
    return t.mo_lai(CRM_DU_AN=t.thu_da, PANCAKE_GOC=pos.goc, PANCAKE_CHAT_GOC=chat.goc, CLAUDE_GOC=chat.goc)


def kiem(t):
    can_gio_vn()
    ok, ql, s1, s2, q, pos, g = t.ok, t.ql, t.s1, t.s2, t.sql, GiaGhi(), ChatGia()
    if 'chat' not in t.kb.get('ket_noi', {}):
        ok('dự án không khai chat thì không có màn', ql.get('chat')[0] == 404)
    for size in ('M', 'L'):
        pos.them_bt('B12', 'Đỏ đô', size, ton=50)
    pos.them_bt('B15', 'Xanh', 'M', ton=50)
    noi_day(t, pos)
    ma = [r[0] for r in q("SELECT ma FROM san_pham WHERE ma LIKE 'B1%' ORDER BY ma")]
    ok('có hàng để thử', ma == ['B12', 'B15'], ma)
    _mo(t, pos, g)

    # ---------- Quyền và cài đặt ----------
    st, d = ql.get('chat')
    ok('chưa nối thì màn vẫn mở', st == 200 and d['ds'] == [] and not d['tt']['co_page'], d)
    ok('sale vào được màn, không vào được cài đặt', s1.get('chat')[0] == 200 and s1.get('chat/cai')[0] == 403)
    ok('chưa đăng nhập thì không xem được', t.la.get('chat')[0] == 401)
    ok('chưa có Page thì không bật được', ql.post('chat/cai/bat', bat=True)[0] == 400)
    st, d = ql.post('chat/cai/page', id='p1', ten='Page Một', khoa='khoa-sai-0123456789012345')
    ok('khóa sai bị từ chối, không lặp lại khóa', st == 400 and 'khoa-sai' not in json.dumps(d), d)
    ok('khóa tài khoản sai bị từ chối', ql.post('chat/cai/tai_khoan', khoa='khoa-sai-0123456789012345')[0] == 400)
    lay = lambda **k: ql.post('chat/cai/tai_khoan', khoa=KHOA_TK, **k)
    st, d = lay()
    ok('khóa tài khoản cho danh sách Page để chọn, chưa nối gì, không lộ khóa', st == 200 and [(p['ten'], p['co'], p['da']) for p in d['page']] == [('Page Hai', False, False), ('Page Một', True, False)]
       and KHOA_PAGE not in json.dumps(d) and not ql.get('chat/cai')[1]['page'] and not any('generate' in p for p in g.goi), d)
    g.kin = True
    ok('Pancake giấu khóa thì hỏi đích danh', [p['co'] for p in lay()[1]['page']] == [False, True])
    g.kin = False
    ok('chọn Page sai kiểu, rỗng bị từ chối', [lay(chon=c)[0] for c in ([], 'p1', [1])] == [400] * 3)
    g.page['p-khach'], g.tao_kem = ('Page Khách', ''), False
    st, d = lay(chon=['p2', 'p-khach', 'la'])
    ok('Page chưa có khóa thì tạo rồi nối, không đủ quyền thì nói rõ', st == 200 and d['co'] == ['Page Hai'] and [h['ten'] for h in d['hong']] == ['Page Khách'] and 'quản trị viên' in d['hong'][0]['vi'], d)
    ok('Page không chọn thì không đụng tới', [p['id'] for p in ql.get('chat/cai')[1]['page']] == ['p2'] and sum('generate' in p for p in g.goi) == 2)
    ql.post('chat/cai/page_doi', id='p2', bo=True)
    del g.page['p-khach']
    g.page['p2'], g.tao_kem = ('Page Hai', ''), True
    ok('lời đáp kèm khóa thì dùng luôn', lay(chon=['p2'])[1]['co'] == ['Page Hai'])
    ql.post('chat/cai/page_doi', id='p2', bo=True)
    g.page['p2'] = ('Page Hai', '')
    truoc = sum('generate' in p for p in g.goi)
    ok('Page đã có khóa thì nối thẳng, không tạo lại khóa', lay(chon=['p1'])[1] == {'co': ['Page Một'], 'hong': []} and sum('generate' in p for p in g.goi) == truoc)
    g.goi[:] = [p for p in g.goi if 'generate' not in p]
    st, d = ql.get('chat/cai')
    ok('cài đặt chỉ hiện đuôi khóa', d['page'][0]['khoa'] == KHOA_PAGE[-4:] and KHOA_PAGE not in json.dumps(d) and KHOA_TK not in json.dumps(d), d['page'])
    tep = ''.join(open(os.path.join(r, f), encoding='utf-8', errors='ignore').read() for r, _, fs in os.walk(t.tmp.name) for f in fs if f.endswith(('.json', '.log')))
    ok('khóa tài khoản không được lưu', KHOA_TK not in tep and not any(KHOA_TK in str(r) for r in q('SELECT value FROM settings')))

    # ---------- Lấy hội thoại, chấm khách ----------
    cu = t.khach(phone='0987000111')
    g.noi('h-nong', 'Lan Anh', (-40, 'm', 'Chào bạn'), (-38, 'k', 'Mẫu B12 giá bao nhiêu em, chị 52kg'), (-36, 's', 'Dạ 250k, chị mặc size M ạ'), (-20, 'k', 'Ok lấy cho chị 2 bộ màu đỏ đô'), (-19, 'k', 'Nguyễn Lan Anh 0987 654 321\nsố nhà 12 đường Láng, phường Láng Thượng, quận Đống Đa, Hà Nội'),
          giao='nv-1', ad='ad-77')
    g.noi('h-am', 'Hoa', (-30, 'k', 'Mẫu này còn size L không shop, giá sao'), giao='')
    g.noi('h-chao', 'Minh', (-30, 'k', 'Hello'), (-29, 's', 'Dạ em chào mình'))
    g.noi('h-choi', 'Vy', (-50, 'k', 'Bao nhiêu 1 bộ'), (-45, 's', 'Dạ 250k ạ'), (-40, 'k', 'Thôi không mua đâu'))
    g.noi('h-cu', 'Khách Cũ', (-30, 'k', 'Còn hàng không em, số chị 0987000111'))
    g.noi('h-nhieu', 'Nhiều Tin', *[(-600 + i, 'k' if i % 2 else 's', f'Tin số {i}') for i in range(75)])
    g.noi('h-bl', 'Bình Luận', (-10, 'k', 'Giá sao shop'), loai='COMMENT')
    ok('bật được', ql.post('chat/cai/bat', bat=True, ngay=2)[0] == 200)
    ok('lấy đủ hội thoại', cho(lambda: q('SELECT COUNT(*) FROM chat_hoi WHERE can_tai=0')[0][0] == 7, 25), q('SELECT id,can_tai FROM chat_hoi'))
    h = {r[0]: r[1:] for r in q('SELECT id,muc,sdt,dau,cho_tu,uid,diem FROM chat_hoi')}
    ok('khách chốt, cho số, địa chỉ là nóng', h['h-nong'][0] == 'nong' and h['h-nong'][1] == '0987654321' and '"dia_chi"' in h['h-nong'][2], h['h-nong'])
    ok('khách hỏi giá, size là quan tâm', h['h-am'][0] == 'am', h['h-am'])
    ok('khách chỉ chào là chưa rõ', h['h-chao'][0] == 'nguoi' and h['h-chao'][3] == '', h['h-chao'])
    ok('khách từ chối thì hạ mức', h['h-choi'][0] == 'nguoi', h['h-choi'])
    ok('nhân viên trùng tên được nối tự động', h['h-nong'][4] == t.id1, h['h-nong'])
    ok('tải đủ tin qua nhiều trang, không trùng', q("SELECT COUNT(*) FROM chat_tin WHERE hoi_id='h-nhieu'")[0][0] == 75)
    ok('tin tự động không tính là đã trả lời', q("SELECT ben FROM chat_tin WHERE hoi_id='h-nong' ORDER BY luc LIMIT 1")[0][0] == 'may')
    ds = lambda m, **k: [x['id'] for x in m.get('chat', moi_trang=100, **k)[1]['ds']]
    ok('danh sách cần làm: nóng lên đầu, không có khách từ chối', ds(ql)[0] == 'h-nong' and 'h-am' in ds(ql) and 'h-choi' not in ds(ql) and 'h-chao' not in ds(ql), ds(ql))
    ok('sale khác không thấy khách của sale1', 'h-nong' in ds(s1) and 'h-nong' not in ds(s2) and 'h-am' in ds(s2), ds(s2))
    ok('sale khác không mở được bằng mã', s2.get('chat/xem', id='h-nong')[0] == 404 and s2.post('chat/nhan', id='h-nong')[0] == 404)
    ok('tìm theo tên không dấu và theo số', ds(ql, loc='het', q='lan anh') == ['h-nong'] and ds(ql, loc='het', q='0987654') == ['h-nong'], ds(ql, loc='het', q='lan anh'))
    so_luot = g.goi.count('/public_api/v1/pages/p1/conversations/h-chao/messages')
    ql.post('chat/cai/bat', bat=True)
    time.sleep(1.5)
    ok('hội thoại không đổi thì không tải lại tin', g.goi.count('/public_api/v1/pages/p1/conversations/h-chao/messages') == so_luot)
    ok('vòng nền không gửi lệnh ghi nào sang Pancake', not any(p.startswith('POST') for p in g.goi), g.goi)

    # ---------- Cột lọc như Pancake ----------
    lo = lambda m=ql, **k: set(ds(m, loc='het', **k))
    ok('tất cả xếp theo tin mới nhất', ds(ql, loc='het')[0] == 'h-bl', ds(ql, loc='het'))
    ok('lọc có số và chưa có số bù nhau', 'h-nong' in lo(so=1) and not lo(so=1) & lo(so=0) and lo(so=1) | lo(so=0) == lo(), (lo(so=1), lo(so=0)))
    ok('lọc bình luận, tin nhắn', lo(loai='COMMENT') == {'h-bl'} and 'h-bl' not in lo(loai='INBOX'))
    ok('lọc chưa trả lời, chờ lâu nhất lên đầu', 'h-chao' not in lo(cho='moi') and ds(ql, loc='het', cho='lau')[0] == 'h-choi', ds(ql, loc='het', cho='lau'))
    ok('chưa đọc theo trạng thái bên Pancake', 'h-nong' in lo(tin='chua_doc') and 'h-chao' not in lo(tin='chua_doc'), lo(tin='chua_doc'))
    ok('lọc theo quảng cáo', lo(qc='ad-77,ad-0') == {'h-nong'})
    ok('nguồn quảng cáo đếm đúng', [(r['id'], r['so']) for r in ql.get('chat/nguon')[1]['ds']] == [('ad-77', 1)] and s2.get('chat/nguon')[1]['ds'] == [], ql.get('chat/nguon'))
    nay, tu = time.strftime('%Y-%m-%d'), time.strftime('%Y-%m-%d', time.localtime(time.time() - 86400))  # tin thử lùi vài giờ, chạy sau nửa đêm thì rơi vào hôm qua
    ok('lọc khoảng ngày', lo(tu='2020-01-01', den='2020-01-02') == set() and 'h-bl' in lo(tu=tu, den=nay) and ql.get('chat', tu="1' OR 1")[0] == 400)
    ok('lọc nhân viên, chưa ai phụ trách', 'h-nong' in lo(nguoi=t.id1) and 'h-am' not in lo(nguoi=t.id1) and 'h-nong' not in lo(nguoi='chua'), lo(nguoi=t.id1))
    d = ql.get('chat')[1]
    ok('không có gì đổi thì không gửi lại danh sách', ql.get('chat', ban=d['ban'])[1] == {'ban': d['ban'], 'cu': True})
    ok('thẻ của Page về CRM kèm màu', ['HỦY ĐƠN', '#b01217'] in d['the'], d['the'])

    # ---------- Trả lời, thẻ, ghi chú, ảnh ----------
    g.anh['k-h-nong'] = b'\x89PNG\r\n\x1a\n\0\0\0\rIHDR\0\0\0\x28\0\0\0\x28' + b'0' * 50
    r = s1.post('chat/anh', hoi='h-nong')
    ok('sale lấy được ảnh đại diện khách của mình', r[0] == 200 and r[1] == g.anh['k-h-nong'], r)
    ok('sale khác không lấy được ảnh khách', s2.post('chat/anh', hoi='h-nong')[0] == 404)
    ok('khách không có ảnh thì báo không có', s1.post('chat/anh', hoi='h-chao')[0] == 404)
    ok('sale khác không trả lời, gắn thẻ, ghi chú được khách của người khác', all(s2.post('chat/' + p, id='h-nong', chu='a', the='1', them=True)[0] == 404 for p in ('gui', 'the', 'ghi_chu', 'doc')) and g.ghi == [], g.ghi)
    ok('tin trống không gửi', s1.post('chat/gui', id='h-nong', chu='  ')[0] == 400 and g.ghi == [])
    ok('sale trả lời', s1.post('chat/gui', id='h-nong', chu='Dạ chị xem hàng thoải mái ạ')[0] == 200)
    ok('gửi đúng một lần, đúng tên người gửi', len(g.ghi) == 1 and g.ghi[0][1] == {'action': 'reply_inbox', 'message': 'Dạ chị xem hàng thoải mái ạ', 'sender_id': 'nv-1'}, g.ghi)
    x = s1.get('chat/xem', id='h-nong')[1]
    ok('tin vừa gửi hiện ngay, hết chờ, hết chưa đọc', x['tin'][-1]['chu'] == 'Dạ chị xem hàng thoải mái ạ' and x['cho_tu'] == '' and x['da_xem'] == 1, x['tin'][-1])
    ql.post('chat/cai/bat', bat=True)
    s1.post('chat/tai', id='h-nong')
    r = q("SELECT ben,ten,tam FROM chat_tin WHERE hoi_id='h-nong' AND chu LIKE 'Dạ chị xem%'")
    ok('đọc lại từ Pancake không nhân đôi tin, vẫn là người trả lời', len(r) == 1 and r[0][0] == 'shop' and r[0][2] == 0, r)
    ok('khách im lại chờ khi nhắn tiếp', x['cho_tu'] == '')
    q("UPDATE chat_page SET bat=0 WHERE id='p1'")
    r1 = s1.post('chat/tai', id='h-nong')
    q("UPDATE chat_page SET bat=1 WHERE id='p1'")
    q("UPDATE settings SET value=json_set(value,'$.bat',json('false')) WHERE key='nguon_chat'")
    r2 = s1.post('chat/tai', id='h-nong')
    q("UPDATE settings SET value=json_set(value,'$.bat',json('true')) WHERE key='nguon_chat'")
    ok('tắt lấy tin của Page hay toàn kết nối thì nút lấy tin mới không dùng khóa, báo câu dễ hiểu', all(st == 400 and 'tắt lấy tin' in d.get('loi', '') for st, d in (r1, r2)) and s1.post('chat/tai', id='h-nong')[0] == 200, (r1, r2))
    g.gui_hong = {'success': False, 'message': 'This message is sent outside of allowed window ' + KHOA_PAGE}
    st, d = s1.post('chat/gui', id='h-nong', chu='Thử hết hạn')
    ok('Facebook từ chối thì nói rõ, không ghi tin, không lộ khóa', st == 400 and 'hết hạn' in d['loi'] and KHOA_PAGE not in d['loi'] and not q("SELECT 1 FROM chat_tin WHERE chu='Thử hết hạn'"), d)
    g.gui_hong = None
    ok('trả lời bình luận gắn đúng bình luận của khách', ql.post('chat/gui', id='h-bl', chu='Dạ em nhắn riêng ạ')[0] == 200 and g.ghi[-1][1]['action'] == 'reply_comment' and g.ghi[-1][1]['message_id'] == 'h-bl-m1', g.ghi[-1])
    png = g.anh['k-h-nong']
    n = len(g.ghi)
    st, d = s1.goi('POST', '/api/chat/len_anh?id=h-nong', raw=png)
    ok('đưa ảnh lên Pancake, khách chưa nhận gì', st == 200 and d['ma'] == 'nd-1' and len(g.ghi) == n + 1 and png in g.ghi[-1][1], d)
    ok('gửi cả cụm ảnh trong một tin, không kèm chữ', s1.post('chat/gui', id='h-nong', anh=['nd-1', 'nd-2'])[0] == 200 and len(g.ghi) == n + 2 and g.ghi[-1][1]['content_ids'] == ['nd-1', 'nd-2'] and 'message' not in g.ghi[-1][1] and s1.get('chat/xem', id='h-nong')[1]['tin'][-1]['dinh'][0][0] == 'Ảnh', g.ghi[-1])
    s1.post('chat/gui', id='h-nong', anh=['nd-3', 'nd-4', 'nd-5'])
    s1.post('chat/gui', id='h-nong', anh=['nd-6'])
    s1.post('chat/tai', id='h-nong')
    r = q("SELECT json_array_length(dinh),ben,ten,tam FROM chat_tin WHERE hoi_id='h-nong' AND dinh<>'[]'")
    ok('ba cụm ảnh gửi liền nhau đọc lại vẫn đúng tên người gửi, không nhân đôi', sorted(r) == [(1, 'shop', 'sale1', 0), (2, 'shop', 'sale1', 0), (3, 'shop', 'sale1', 0)], r)
    n = len(g.ghi)
    ok('ảnh kèm chữ, quá 10 ảnh, mã lạ, bình luận, khách người khác: không gửi', all(r[0] in (400, 404) for r in (s1.post('chat/gui', id='h-nong', anh=['a'], chu='b'), s1.post('chat/gui', id='h-nong', anh=['a'] * 11), s1.post('chat/gui', id='h-nong', anh=[1]), ql.post('chat/gui', id='h-bl', anh=['a']), s2.post('chat/gui', id='h-nong', anh=['a']), s2.goi('POST', '/api/chat/len_anh?id=h-nong', raw=png))) and len(g.ghi) == n, g.ghi[n:])
    ok('tệp không phải ảnh, ảnh quá nặng bị chặn', s1.goi('POST', '/api/chat/len_anh?id=h-nong', raw=b'<svg>')[0] == 400 and s1.goi('POST', '/api/chat/len_anh?id=h-nong', raw=png + b'0' * 500_000)[0] == 400)
    # Câu trả lời nhanh kèm ảnh
    from crm.nguon import pk_chat as ch
    g.mau, g.anh['m1'] = [('gia', 'Dạ mẫu này 595.000đ', 'm1', 'm2'), ('chao', 'Chào chị')], png
    goi = object.__new__(ch.Goi)
    goi.get = lambda duong, **k: g.doc('/public_api/v1/pages/p1' + duong, {'page_access_token': KHOA_PAGE})[1]
    mau = goi.tin_mau()
    ok('đọc câu trả lời nhanh giữ đủ ảnh, đúng thứ tự', mau == [['gia', 'Dạ mẫu này 595.000đ', [g.goc + '/anh/m1', g.goc + '/anh/m2'], 0], ['chao', 'Chào chị', [], 0]], mau)
    q('UPDATE chat_page SET mau=?', json.dumps([*mau, ['cu', 'Bản lưu cũ', 3]]))
    tm = s1.get('chat/xem', id='h-nong')[1]['tin_mau']
    ok('màn nhận mã ảnh, bản lưu cũ không làm hỏng màn', [len(m[2]) for m in tm] == [2, 0, 0] and g.goc not in json.dumps(tm), tm)
    ok('lấy được ảnh của câu trả lời nhanh', s1.post('chat/anh', hoi='h-nong', mau=tm[0][2][0]) [1] == png)
    ok('mã ảnh lạ, sale khác thì không', s1.post('chat/anh', hoi='h-nong', mau='khong-co')[0] == 404 and s2.post('chat/anh', hoi='h-nong', mau=tm[0][2][0])[0] == 404)
    ok('gắn thẻ', s1.post('chat/the', id='h-nong', the='1', them=True)[0] == 200 and g.ghi[-1][1] == {'action': 'add', 'tag_id': '1'} and lo(the='Đã đặt hàng') == {'h-nong'}, g.ghi[-1])
    ok('bỏ thẻ', s1.post('chat/the', id='h-nong', the='1')[0] == 200 and g.ghi[-1][1]['action'] == 'remove' and lo(the='Đã đặt hàng') == set())
    ok('thẻ lạ bị chặn', s1.post('chat/the', id='h-nong', the='99', them=True)[0] == 404)
    ok('ghi chú kèm tên người viết', s1.post('chat/ghi_chu', id='h-nong', chu='Thích lụa')[0] == 200 and '/page_customers/kh-h-nong/notes' in g.ghi[-1][0] and 'Thích lụa' in s1.get('chat/xem', id='h-nong')[1]['ghi_chu'][0][1], g.ghi[-1])
    n = len(g.ghi)
    ok('mở xem thì đánh dấu đã đọc bên Pancake, đọc rồi thì thôi', s2.post('chat/doc', id='h-am')[0] == 200 and s2.post('chat/doc', id='h-am')[0] == 200 and len(g.ghi) == n + 1 and g.ghi[-1][0].endswith('/h-am/read'), g.ghi[n:])
    ok('để lại chưa đọc', s2.post('chat/doc', id='h-am', chua=True)[0] == 200 and 'h-am' in lo(tin='chua_doc'))
    # Gửi dồn: chặn trước khi gọi Pancake, khách không bị dội tin
    n = len(g.ghi)
    lap = [ql.post('chat/gui', id='h-bl', chu='Dạ em chào chị')[0] for _ in range(7)]
    ok('lặp một câu tới lần thứ sáu thì dừng, khách không nhận thêm', lap[:5] == [200] * 5 and lap[5:] == [429] * 2 and len(g.ghi) == n + 5, lap)
    don_ = []
    while 429 not in don_ and len(don_) < 45:  # mức 10 tin trong 12 giây, 40 tin trong một phút: máy đang bận thì gửi chậm hơn, phải gửi nhiều hơn mới chạm
        don_.append(ql.post('chat/gui', id='h-bl', chu=f'Dạ mẫu số {len(don_)}')[0])
    ok('gửi quá nhanh thì bị bảo chờ, người khác vẫn gửi được', 429 in don_ and don_[0] == 200 and len(g.ghi) == n + 5 + don_.count(200) and s1.post('chat/gui', id='h-nong', chu='Dạ em đây ạ')[0] == 200, don_)
    bom = png[:16] + b'\0\0\x4e\x20' * 2 + png[24:]
    ok('ảnh vài KB nhưng bung ra 400 triệu điểm bị chặn', s1.goi('POST', '/api/chat/len_anh?id=h-nong', raw=bom)[0] == 400)
    ql.post('chat/cai/gui', bat=False)
    n = len(g.ghi)
    ok('quản lý tắt trả lời thì không lệnh ghi nào đi', s1.post('chat/gui', id='h-nong', chu='a')[0] == 400 and s1.post('chat/the', id='h-nong', the='1', them=True)[0] == 400 and len(g.ghi) == n and s1.get('chat/xem', id='h-nong')[1]['gui'] is False)
    ok('sale không đổi được cài đặt này', s1.post('chat/cai/gui', bat=True)[0] == 403 and ql.post('chat/cai/gui', bat=True)[0] == 200)
    from crm.nguon import pk_chat as ch
    ok('chỉ lấy ảnh ở kho Pancake, Facebook', ch.duoc_lay('https://content.pancake.vn/a.jpg') and ch.duoc_lay('https://scontent.fhan5-2.fna.fbcdn.net/a.jpg') and not any(ch.duoc_lay(u) for u in ('http://content.pancake.vn/a', 'https://pancake.vn.ke-gian.com/a', 'https://127.0.0.1/a', 'https://a@content.pancake.vn/a', 'https://content.pancake.vn:8080/a', 'https://169.254.169.254/x', 'file:///c:/a')))
    # Trả lời ở trên làm khách hết chờ: khách nhắn tiếp để các phép sau có khách đang chờ
    g.noi('h-nong', 'Lan Anh', (-6, 'k', 'Ship cho chị sớm nhé'))
    q("DELETE FROM chat_tin WHERE hoi_id='h-nong' AND id LIKE '%-g%'")
    g.tin['h-nong'] = [m for m in g.tin['h-nong'] if '-g' not in m['id']]
    s1.post('chat/tai', id='h-nong')

    # ---------- Báo ----------
    q("UPDATE settings SET value=json_set(value,'$.bat_luc','2000-01-01') WHERE key='nguon_chat'")
    _mo(t, pos, g)
    ok('có lời báo', cho(lambda: q('SELECT 1 FROM chat_bao'), 25))
    b1 = {(b['hoi_id'], b['loai']) for b in s1.get('chat/dem')[1]['bao']}
    b2 = {b['hoi_id'] for b in s2.get('chat/dem')[1]['bao']}
    ok('sale1 được báo khách để lại số và khách nóng đang chờ', {('h-nong', 'so'), ('h-nong', 'nong')} <= b1, b1)
    ok('người khác chỉ được báo khách chưa ai phụ trách', 'h-nong' not in b2 and 'h-am' in b2, b2)
    ok('khách chỉ chào thì không báo', not any(b[0] == 'h-chao' for b in b1))
    cuoi = s1.get('chat/dem')[1]['cuoi']
    s1.post('chat/da_xem', den=cuoi)
    ok('xem rồi thì không báo lại', s1.get('chat/dem')[1]['bao'] == [])

    # ---------- Nhận, xong ----------
    ok('sale2 nhận khách chưa ai phụ trách', s2.post('chat/nhan', id='h-am')[0] == 200 and 'h-am' not in ds(s1), ds(s1))
    ok('đã có người nhận thì người khác không mở được', s1.get('chat/xem', id='h-am')[0] == 404)
    s2.post('chat/xong', id='h-am')
    ok('bấm Xong thì hết trong danh sách', 'h-am' not in ds(s2))
    s2.post('chat/xong', id='h-am', mo=True)
    ok('mở lại được', 'h-am' in ds(s2))

    # Khách không liên hệ: số vẫn thấy, màn không cho bấm gọi
    so_nong = q("SELECT sdt FROM chat_hoi WHERE id='h-nong'")[0][0]
    ok('khách thường thì gọi được', so_nong and s1.get('chat/xem', id='h-nong')[1]['khong_goi'] is False)
    q('INSERT INTO chan_so(phone,created) VALUES(?,?)', so_nong, '2026-01-01')
    ok('số đã từ chối liên hệ thì báo không gọi', s1.get('chat/xem', id='h-nong')[1]['khong_goi'] is True)
    q('DELETE FROM chan_so WHERE phone=?', so_nong)
    _khach_cho(t, q, ds)

    # ---------- AI ----------
    ok('chưa bật AI thì không đọc', s1.post('chat/doc_ai', id='h-nong')[0] == 400 and g.ai == [])
    x = s1.get('chat/xem', id='h-nong')[1]
    ok('chưa có AI vẫn soạn được từ mã khách nhắc', [m['ma'] for m in x['nhap']['mon']] == ['B12'] and 'Láng' in x['nhap']['tin_giao'], x['nhap'])
    ok('chưa có khóa thì không bật được AI', ql.post('chat/cai/ai', bat=True)[0] == 400)
    n = len(g.goi)
    ok('chuỗi lạ (mật khẩu tự điền) không được nhận làm khóa, không gửi ra ngoài', all(ql.post('chat/cai/ai', bat=True, khoa=k)[0] == 400 for k in ('MatKhauDangNhapRatDai123456', 'sk-ant-admin01-0123456789abcdefgh')) and not any('/v1/m' in p for p in g.goi[n:]) and not ql.get('chat/cai')[1]['ai']['khoa'])
    st, d = ql.post('chat/cai/ai', bat=True, khoa='sk-ant-khong-dung-0123456789')
    ok('khóa đúng dạng mà Claude không nhận thì không lưu', st == 400 and 'không nhận khóa' in str(d) and not ql.get('chat/cai')[1]['ai']['khoa'], d)
    ok('sửa được cách tư vấn', ql.post('chat/cai/ai', bat=False, cach='Luôn chào bằng tên cửa hàng')[0] == 200 and ql.get('chat/cai')[1]['ai']['cach'] == 'Luôn chào bằng tên cửa hàng')

    def tra(chu):
        if 'đỏ đô' in chu:
            return {'muc': 'nong', 'tom_tat': 'Khách lấy 2 bộ B12 đỏ đô.', 'chot': True, 'mon': [{'ma': 'b12', 'mo_ta': 'Bộ B12', 'mau': 'đỏ đô', 'size': 'M', 'so_luong': 2}, {'ma': 'XX99', 'mo_ta': 'Mẫu lạ', 'mau': 'Tím', 'size': None, 'so_luong': 1}],
                    'tin_chung': [4, 99], 'tin_dia_chi': [5, 3], 'gia_bao': 500000}
        return {}
    g.tra_ai = tra
    st, d = ql.post('chat/cai/ai', bat=True, khoa=KHOA_AI)
    ok('bật AI', st == 200, d)
    ok('AI tự đọc khách đáng đọc', cho(lambda: {r[0] for r in q("SELECT hoi_id FROM chat_ai WHERE kq<>''")} >= {'h-nong', 'h-am'}, 25), q('SELECT hoi_id,loi FROM chat_ai'))
    ok('không tốn tiền đọc khách chỉ chào, bình luận', not q("SELECT 1 FROM chat_ai WHERE hoi_id IN('h-chao','h-bl')"))
    gui = '\n'.join(a['messages'][0]['content'] for a in g.ai)
    ok('không gửi tên, số, địa chỉ khách', not any(s in gui for s in ('Lan Anh', '0987', '654 321', 'Láng', 'Đống Đa')) and '[số điện thoại]' in gui and '[địa chỉ]' in gui, gui)
    ok('lệnh gửi AI đúng khuôn', all('temperature' not in a and 'tool_choice' not in a and a['output_config']['format']['type'] == 'json_schema' and a['system'][-1]['cache_control'] for a in g.ai))
    ok('AI nhận cách tư vấn của cửa hàng', all('Luôn chào bằng tên cửa hàng' in a['system'][0]['text'] for a in g.ai))
    ql.post('chat/cai/ai', cach='')
    ok('xóa trắng thì về bản mẫu của dự án', ql.get('chat/cai')[1]['ai']['cach_rieng'] is False)
    ok('danh mục gửi kèm có mã, màu, giá', 'B12' in g.ai[0]['system'][-1]['text'] and 'Đỏ đô' in g.ai[0]['system'][-1]['text'])
    x = s1.get('chat/xem', id='h-nong')[1]
    mon = x['nhap']['mon']
    ok('món AI đọc được khớp danh mục', mon[0]['ma'] == 'B12' and mon[0]['mau_sac'] == 'Đỏ đô' and mon[0]['size'] == 'M' and mon[0]['so_luong'] == 2, mon)
    ok('mã AI bịa thì bỏ, giữ lời tả', mon[1]['ma'] == '' and mon[1]['mo_ta'] == 'Mẫu lạ', mon)
    ok('tin căn cứ chỉ nhận tin thật của khách', len(x['ai']['kq']['tin_chung']) == 1 and len(x['ai']['kq']['tin_dia_chi']) == 1, x['ai'])
    ok('tính tiền AI', abs(q('SELECT usd/lan FROM chat_ai_ngay')[0][0] - (1000 * 4 + 2000 * .2 + 500 * 20) / 1e6) < 1e-9, q('SELECT * FROM chat_ai_ngay'))
    n = len(g.ai)
    q('UPDATE chat_ai_ngay SET usd=99')
    ok('chạm trần thì thôi đọc', s1.post('chat/doc_ai', id='h-nong')[0] == 400 and len(g.ai) == n)
    q('UPDATE chat_ai_ngay SET usd=0')
    g.hong_ai = (200, {'stop_reason': 'refusal', 'content': [], 'usage': {'input_tokens': 10, 'output_tokens': 0}})
    ok('AI từ chối thì báo, giữ kết quả cũ', s1.post('chat/doc_ai', id='h-nong')[0] == 400 and s1.get('chat/xem', id='h-nong')[1]['nhap']['mon'][0]['ma'] == 'B12')
    g.hong_ai = (400, {'error': {'message': 'Your credit balance is too low'}})
    g.noi('h-am', 'Hoa', (-2, 'k', 'Có màu xanh không shop'))
    ql.post('chat/cai/bat', bat=True)
    ql.post('chat/cai/ai', bat=True)
    ok('hết tiền thì tự tắt và nói rõ', cho(lambda: ql.get('chat')[1]['tt']['ai_dung'] != '', 45) and not ql.get('chat/cai')[1]['ai']['bat'], ql.get('chat')[1]['tt'])
    tt = lambda m: [m.get('chat')[1]['tt'][k] for k in ('ai_dung', 'ai_dung_luc')]
    ok('YC-19: AI đang bật mà tự dừng thì chỉ người vào được Cài đặt thấy lý do', all(tt(ql)) and tt(s1) == ['', ''] and tt(s2) == ['', ''], (tt(ql), tt(s1)))
    g.hong_ai = None
    ql.post('chat/cai/ai', bat=False)
    cai = ql.get('chat/cai')[1]['ai']
    ok('YC-19: tắt AI có chủ ý thì màn tin nhắn hết báo, lý do vẫn còn ở Cài đặt', tt(ql) == ['', ''] and 'hết tiền' in cai['dung'] and not cai['bat'], (tt(ql), cai['dung']))
    from crm.nguon import ai_chat
    q("UPDATE settings SET value=json_remove(value,'$.ai.tu_dung') WHERE key='nguon_chat'")
    ok('YC-19: máy đã dừng từ bản trước, chưa có giờ dừng, cũng không báo', ai_chat.MAC_DINH['tu_dung'] == '' and tt(ql) == ['', ''], tt(ql))
    ok('khóa Claude không lộ ra', KHOA_AI not in json.dumps(ql.get('chat/cai')[1]))

    # ---------- Lên đơn ----------
    st, d = t.don(t.khach(s1, phone='0987654321'), m=s1, phone='0987654321', dong=[{'ma': 'B12', 'mau_sac': 'Đỏ đô', 'size': 'M', 'so_luong': 2}], chat_id='h-nong')
    ok('lên đơn từ hội thoại', st == 200 and q("SELECT don_id FROM chat_hoi WHERE id='h-nong'")[0][0] == d.get('id'), d)
    ok('có đơn thì rời danh sách cần làm', 'h-nong' not in ds(s1) and 'h-nong' in ds(s1, loc='don'), ds(s1))
    ok('đơn sang POS Cake mang đúng hội thoại, Page, quảng cáo', cho(lambda: pos.lenh('tao'), 15) and all((pos.nhat_ky[-1]['than'] if 'than' in pos.nhat_ky[-1] else {}).get(k) == v for k, v in {'conversation_id': 'h-nong', 'page_id': 'p1', 'ad_id': 'ad-77'}.items()), pos.nhat_ky[-1:])
    st, d = t.don(cu, m=ql, phone='0987000111', dong=[{'ma': 'B15', 'mau_sac': 'Xanh', 'size': 'M', 'so_luong': 1}])
    ok('đơn lên ở nơi khác cho cùng số cũng tính là đã có đơn', st == 200 and 'h-cu' in ds(ql, loc='don'), d)
    s2.post('chat/nhan', id='h-am')
    st, d = t.don(t.khach(s1), m=s1, dong=[{'ma': 'B15', 'mau_sac': 'Xanh', 'size': 'M', 'so_luong': 1}], chat_id='h-am')
    ok('không nối được đơn vào hội thoại của người khác', st == 200 and q("SELECT don_id FROM chat_hoi WHERE id='h-am'")[0][0] is None, d)

    # ---------- Hỏng khóa, gỡ ----------
    g.khoa_hong = True
    ql.post('chat/cai/bat', bat=True)
    ok('khóa hỏng thì báo trên màn, không lộ khóa', cho(lambda: ql.get('chat')[1]['tt']['loi'], 25) and KHOA_PAGE not in json.dumps(ql.get('chat')[1]), ql.get('chat')[1]['tt'])
    ok('gỡ Page thì hết khóa', ql.post('chat/cai/page_doi', id='p1', bo=True)[0] == 200 and ql.get('chat/cai')[1]['page'] == [])
    q("UPDATE chat_hoi SET da_xem=0,kh_id='kh-h-nong' WHERE id='h-nong'")
    n, r = len(g.ghi), [ql.post('chat/gui', id='h-nong', chu='Page không khóa'), ql.goi('POST', '/api/chat/len_anh?id=h-nong', raw=png), ql.post('chat/ghi_chu', id='h-nong', chu='a'), ql.post('chat/doc', id='h-nong')]
    ok('Page không có khóa: gửi tin, đưa ảnh, ghi chú, đánh dấu đã xem đều trả câu dễ hiểu, không phải lỗi 500, không lệnh nào đi', all(st == 400 and 'Page này chưa có khóa' in d.get('loi', '') for st, d in r) and len(g.ghi) == n, r)
    r = [ql.post('chat/tai', id='h-nong')[0] for _ in range(42)]
    ok('lấy tin mới dồn dập thì bị bảo chờ', r[0] == 400 and r[-1] == 429, r)
    q("UPDATE chat_tin SET luc='2020-01-01T00:00:00' WHERE hoi_id='h-nhieu'")
    ql.post('chat/cai/bat', bat=False)
    ok('tin quá hạn giữ thì tự xóa', cho(lambda: q("SELECT COUNT(*) FROM chat_tin WHERE hoi_id='h-nhieu'")[0][0] == 0, 15))


def _khach_cho(t, q, ds):
    """Khách chờ trả lời: số gửi Trung tâm, gợi ý giao cho ai, nút Giao."""
    import datetime as dt
    import sqlite3

    from crm import bao_tin, cho_khach, du_an, noi_bo
    if 'chat' not in du_an.D['ket_noi']:  # quyền xem tin nhắn chỉ có ở dự án khai chat, phần dưới gọi thẳng hàm nên thử ở dự án đó
        return t.ok('dự án không khai chat thì không gửi phần khách chờ', 'cho' not in _tat_ca(t, bao_tin))
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    luc = lambda phut: (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds')  # noqa: E731

    def doc(fn):
        d = sqlite3.connect('file:' + t.db_path.replace('\\', '/') + '?mode=ro', uri=True, timeout=10)
        d.row_factory = sqlite3.Row
        try:
            return fn(d)
        finally:
            d.close()

    def hoi(ma, nhan, *tin, loai='INBOX', xong=''):
        kh, sh = [p for p, b in tin if b == 'khach'], [p for p, b in tin if b == 'shop']
        cho = [p for p in kh if not sh or p < min(sh)]
        q('INSERT INTO chat_hoi(id,page_id,loai,ten,nhan,khach_luc,cho_tu,dot_tu,xong_luc,cap_nhat,can_tai) VALUES(?,?,?,?,?,?,?,?,?,?,0)', ma, 'p1', loai, 'Khách ' + ma, nhan, luc(min(kh)), luc(max(cho)) if cho else '', luc(max(kh)), xong, luc(min(kh)))
        for i, (p, b) in enumerate(tin):
            q('INSERT INTO chat_tin(id,hoi_id,luc,ben,ten) VALUES(?,?,?,?,?)', f'{ma}-{i}', ma, luc(p), b, 'x')
    cu = q('SELECT id,cho_tu FROM chat_hoi')
    q("UPDATE chat_hoi SET cho_tu=''")  # chỉ xét các khách thêm ở đây
    hoi('w1', None, (40, 'khach'), (38, 'khach'))
    hoi('w2', None, (30, 'khach'), (29, 'may'))
    hoi('w3', t.id1, (20, 'khach'))
    hoi('w4', t.id2, (50, 'khach'), (45, 'shop'))
    hoi('w5', None, (60, 'khach'), xong=luc(55))
    hoi('w6', None, (60, 'khach'), loai='COMMENT')
    kq = doc(lambda d: bao_tin.tat_ca(d, {}))
    c = kq['cho']
    ok('gửi Trung tâm đúng khách đang chờ, kèm người phụ trách, không kèm tên khách', {r[0]: r[2] for r in c['ds']} == {'w1': None, 'w2': None, 'w3': t.id1} and 'Khách w' not in json.dumps(c, ensure_ascii=False) and not kq['hong'], c)
    ok('quản lý nhận tin chờ lâu, không bị tính là người trực tin nhắn', {t.id1, t.id2} <= set(c['sale']) and not set(c['truong']) & {t.id1, t.id2} and c['truong'] and not set(c['sale']) & set(c['truong']) and kq['nhan']['cho_lau'] == c['truong'], c)
    nay, truoc = dt.date.today().isoformat(), (dt.date.today() - dt.timedelta(days=1)).isoformat()
    lu = {r[0]: r[1:] for r in doc(lambda d: noi_bo.cho_tra_loi(d, None, {'tu': truoc, 'den': nay}))['ds'] if r[0].startswith('w')}
    ok('lượt chờ tính từ tin đầu, tin tự động không phải trả lời, bấm Xong là hết lượt', set(lu) == {'w1', 'w2', 'w3', 'w4', 'w5'} and lu['w4'][1] and not lu['w1'][1] and not lu['w2'][1] and lu['w5'][2] and (dt.datetime.fromisoformat(lu['w1'][0]) < dt.datetime.now() - dt.timedelta(minutes=39)), lu)
    ok('khoảng ngày quá dài bị từ chối', _loi(lambda: doc(lambda d: noi_bo.cho_tra_loi(d, None, {'tu': '2026-01-01', 'den': '2026-06-01'}))))
    ok('gợi ý: ít khách chờ trước, bằng nhau thì ít khách hôm nay, chia đều dần', cho_khach.goi_y(4, [1, 2, 3], {1: (1, 1), 2: (0, 5), 3: (0, 2)}) == [3, 2, 1, 3] and cho_khach.goi_y(2, [], {}) == [None, None])
    ok('sale không xem, không giao được', s1.get('chat/cho')[0] == 403 and s1.post('chat/giao', id='w1', uid=t.id1)[0] == 403)
    st, d = ql.get('chat/cho', ca=f'{t.id1},{t.id2}')
    ok('khách chưa ai phụ trách, chờ lâu nhất trước, gợi ý người trong ca giữ ít hơn', st == 200 and [r['id'] for r in d['ds']] == ['w1', 'w2'] and d['ds'][0]['goi_y'] == t.id2 and d['tong'] == 2, d)
    ok('chỉ gợi ý người đang trong ca, không ai trong ca thì để trống', {r['goi_y'] for r in ql.get('chat/cho', ca=str(t.id1))[1]['ds']} == {t.id1} and {r['goi_y'] for r in ql.get('chat/cho')[1]['ds']} == {None})
    ok('xem gợi ý không tự giao', not q("SELECT 1 FROM chat_hoi WHERE id IN('w1','w2') AND nhan IS NOT NULL"))
    ok('giao cho người không nhận khách bị từ chối', ql.post('chat/giao', id='w1', uid=c['truong'][0])[0] == 400 and ql.post('chat/giao', id='khong-co', uid=t.id1)[0] == 404)
    ok('giao được, người kia hết thấy', ql.post('chat/giao', id='w1', uid=t.id2)[0] == 200 and q("SELECT nhan FROM chat_hoi WHERE id='w1'")[0][0] == t.id2 and 'w1' not in ds(s1, loc='het') and 'w1' in ds(s2, loc='het'))
    ok('đã có người nhận thì không giành', ql.post('chat/giao', id='w1', uid=t.id1)[0] == 409)
    hoi('w7', t.id1, (60, 'khach'), (12, 'khach'), (8, 'khach'), (2, 'khach'), xong=luc(55))
    hoi('w8', t.id1, (200, 'khach'), (10, 'shop'), xong=luc(195))
    cho7 = next(r[1] for r in doc(lambda d: cho_khach.dang_cho(d, bao_tin.Nguoi(d)))['ds'] if r[0] == 'w7')
    ok('bấm Xong rồi khách nhắn liền mấy tin: chờ tính từ tin đầu sau lúc Xong, không chạy lại theo từng tin', 11 <= (dt.datetime.now() - dt.datetime.fromisoformat(cho7)).total_seconds() / 60 < 14, cho7)
    lu = [r for r in doc(lambda d: cho_khach.luot(d, truoc, nay)) if r[0] == 'w8']
    ok('bấm Xong rồi hôm sau cửa hàng mới nhắn thêm: không tính là trả lời muộn', len(lu) == 1 and lu[0][2] == '' and lu[0][3], lu)
    q("DELETE FROM chat_tin WHERE hoi_id LIKE 'w_'")
    q("DELETE FROM chat_hoi WHERE id LIKE 'w_'")
    for i, x in cu:
        q('UPDATE chat_hoi SET cho_tu=? WHERE id=?', x, i)


def _tat_ca(t, bao_tin):
    import sqlite3
    d = sqlite3.connect(t.db_path, timeout=10)
    d.row_factory = sqlite3.Row
    try:
        return bao_tin.tat_ca(d, {})
    finally:
        d.close()


def _loi(fn):
    from crm.core import Loi
    try:
        fn()
    except Loi:
        return True
    return False
