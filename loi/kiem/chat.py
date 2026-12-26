"""Tin nhắn khách: lấy hội thoại Pancake, chấm khách, AI đọc, soạn đơn, báo sale. Thử với Pancake, Claude và POS Cake giả trên máy này."""
import json
import os
import subprocess
import sys
import time

from .chat_gia import KHOA_AI, KHOA_PAGE, KHOA_TK, ChatGia
from .pos_gia_ghi import GiaGhi, cho, noi_day

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _mo(t, pos, chat):
    """Mở lại máy với dự án thử có thêm phần chat."""
    tep = os.path.join(t.thu_da, 'du_an.json')
    with open(tep, encoding='utf-8') as f:
        kb = json.load(f)
    kb['ket_noi']['chat'] = {}
    with open(tep, 'w', encoding='utf-8') as f:
        json.dump(kb, f)
    t.sv.terminate()
    t.sv.wait()
    t.sv = subprocess.Popen([sys.executable, os.path.join(ROOT, 'server.py')], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            env={**os.environ, 'CRM_DU_AN': t.thu_da, 'CRM_DB': t.db_path, 'CRM_PORT': str(t.port), 'CRM_HOST': '127.0.0.1', 'PYTHONUTF8': '1', 'PANCAKE_GOC': pos.goc, 'PANCAKE_CHAT_GOC': chat.goc, 'CLAUDE_GOC': chat.goc})
    for _ in range(150):
        try:
            return t.la.get('me')
        except OSError:
            time.sleep(.1)


def kiem(t):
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
    st, d = ql.post('chat/cai/tai_khoan', khoa=KHOA_TK)
    ok('khóa tài khoản lấy được Page có khóa, báo Page thiếu', st == 200 and d == {'co': ['Page Một'], 'thieu': ['Page Hai']}, d)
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
    ok('CRM không gửi lệnh ghi nào sang Pancake', not any(p.startswith('POST') for p in g.goi), g.goi)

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

    # ---------- AI ----------
    ok('chưa bật AI thì không đọc', s1.post('chat/doc_ai', id='h-nong')[0] == 400 and g.ai == [])
    x = s1.get('chat/xem', id='h-nong')[1]
    ok('chưa có AI vẫn soạn được từ mã khách nhắc', [m['ma'] for m in x['nhap']['mon']] == ['B12'] and 'Láng' in x['nhap']['tin_giao'], x['nhap'])
    ok('chưa có khóa thì không bật được AI', ql.post('chat/cai/ai', bat=True)[0] == 400)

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
    g.hong_ai = None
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
    q("UPDATE chat_tin SET luc='2020-01-01T00:00:00' WHERE hoi_id='h-nhieu'")
    ql.post('chat/cai/bat', bat=False)
    ok('tin quá hạn giữ thì tự xóa', cho(lambda: q("SELECT COUNT(*) FROM chat_tin WHERE hoi_id='h-nhieu'")[0][0] == 0, 15))
