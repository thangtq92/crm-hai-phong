"""Câu hay đi cùng đơn chốt: che thông tin khách, cắt đúng lúc chốt, đủ mẫu mới kết luận, duyệt mới vào kịch bản, đúng quyền."""
import json
import os
import sqlite3

from .chat import _mo
from .chat_gia import ChatGia
from .pos_gia_ghi import GiaGhi, cho, noi_day

HOI_SIZE = 'Chị cho em xin chiều cao cân nặng để em tư vấn size ạ'
CHAT_VAI = 'Mẫu này vải mềm mát, mặc ở nhà rất thoải mái ạ'
IT = 'Bên em có đủ màu cho mình chọn thoải mái ạ'
SAU = 'Chị nhớ mở hàng ra xem trước giúp em nhé'
MAY = 'Cảm ơn mình đã nhắn tin cho cửa hàng ạ'
KEM_TEN = 'Mẫu đỏ tôn da lắm, hợp dáng mình đó'
HIEM = 'Câu này chỉ có vài khách được nghe thôi ạ'


def _che(t):
    from crm import cau_che as c
    ok = t.ok
    che = lambda s, *ten: c.tach(s, ten)
    for ten, vao, biet, ra in (
            ('tên ngắn', 'Dạ chị Hà ơi mẫu này còn size M ạ', (), 'Dạ chị [Tên KH] ơi mẫu này còn size M ạ'),
            ('tên viết thường đã biết', 'dạ chị vy xem giúp em mẫu này nhé', ('Trần Vy',), 'dạ chị [Tên KH] xem giúp em mẫu này nhé'),
            ('họ tên viết liền', 'Mẫu này Nguyễn Thị Thử mặc rất hợp ạ', (), 'Mẫu này [Tên KH] mặc rất hợp ạ'),
            ('tên người nhận khác tên Facebook', 'Dạ chị thử xem mẫu đỏ nhé ạ', ('Facebook Khác', 'Lê Mẫu Thử'), 'Dạ chị [Tên KH] xem mẫu đỏ nhé ạ'),
            ('câu thường giữ nguyên', HOI_SIZE, ('Trần Vy',), HOI_SIZE)):
        kq = che(vao, *biet)
        ok(ten, kq == [ra], kq)
    ok('viết hoa cả câu thì bỏ, tên đất không bị coi là tên khách', che('CHỊ HÀ XEM GIÚP EM MẪU NÀY NHÉ') == [] and che('Mình ở Hà Nội thì hai ngày là nhận được ạ') == ['Mình ở Hà Nội thì hai ngày là nhận được ạ'], che('Mình ở Hà Nội thì hai ngày là nhận được ạ'))
    for ten, vao in (('số điện thoại', 'Em gọi chị số 0900000123 nhé ạ'), ('số viết rời', 'Em gọi chị số 0900 000 123 nhé ạ'), ('mã đơn', 'Mã đơn hàng của mình là 48213 chị nhé'), ('mã vận đơn', 'Mình tra giúp em mã SPXVN0123456 nhé'),
                     ('đường dẫn', 'Chị xem thêm ở https://vi-du.vn/abc nhé'), ('email', 'Chị gửi vào thu@vi-du.vn giúp em nhé'), ('địa chỉ', 'Giao về số nhà 12 ngõ 5 đường Mẫu cho mình nhé'), ('số tài khoản', 'Chị chuyển vào tài khoản 19001234567 giúp em')):
        ok(f'câu dính {ten} thì bỏ hẳn', che(vao) == [], che(vao))
    for ten, vao in (('số khoanh tròn', 'Số chị là ⓪⑨⓪⓪⓪⓪⓪①②③ đúng không ạ'), ('số mũ', 'Số chị là ⁰⁹⁰⁰⁰⁰⁰¹²³ đúng không ạ'), ('chữ ngoài bảng tiếng Việt', 'Dạ 王芳 ơi mẫu này còn size M nha')):
        ok(f'{ten}: khóa gộp không thấy phần này nên phải bỏ câu', che(vao) == [], che(vao))
    for vao, biet in (('Dạ Vy ơi mẫu này còn size M nha', ()), ('Dạ vy ơi mẫu này còn size M nha', ('Trần Vy',)), ('Dạ Ngọc Lan ơi mẫu này còn size M nha', ()), ('Dạ c.Vy ơi mẫu này còn size M nha', ()), ('Da chi Lan oi mau nay con size M nha', ()), ('Dạ 𝐕𝐲 ơi mẫu này còn size M nha', ())):
        kq = che(vao, *biet)
        ok(f'tên gọi không kèm xưng hô, viết tắt, không dấu: {vao[:18]}', len(kq) == 1 and '[Tên KH]' in kq[0] and not any(w in c.bo_dau_cau(kq[0]).split() for w in ('vy', 'lan', 'ngoc')), kq)
    ok('số tách bằng dấu khác hay viết bằng chữ: không vào kịch bản', all(map(c.con_rieng, ('Số chị là 0900,000,123 nhé', 'Số chị là 0900/000/123 nhé', 'Số chị là 0900_000_123 nhé', 'Số chị là (090) 0000 (123) nhé', 'Số chị là không chín không không một hai ba nhé', 'So chi la khong chin khong khong mot hai ba nhe', 'Dạ Vy ơi lấy mẫu này nhé'))))
    ok('câu thường không bị chặn nhầm', not any(map(c.con_rieng, ('Chị ơi mẫu này 199.000đ, hai bộ 350.000đ ạ', 'Mẫu này giá 199,000 còn 299,000 là bộ dài ạ', 'Mình ơi size M từ 45-50kg, size L từ 50/55kg ạ', 'Dạ bên em có ba màu, bốn size cho mình chọn ạ', 'Chị xem chi tiết mẫu này giúp em nhé'))))
    ok('người duyệt gõ tên, số, mã thì nhận ra', all(map(c.con_rieng, ('Chị Hà ơi lấy mẫu này nhé', 'Gọi em số 0900000123 nhé', 'Chị xem đơn 48213 giúp em'))) and not c.con_rieng('Chị [Tên KH] lấy size M hay L ạ'))


def _thong_ke(t):
    from crm import cau_chot as c
    ok = t.ok
    y = c.y_chot
    ok('ý chốt của khách: số, địa chỉ, nói lấy; hỏi giá thì không', y('0900000123') and y('Chốt cho chị bộ này') and not y('Bộ này bao nhiêu tiền?') and not y('Chốt giá bao nhiêu vậy em?'), [y('0900000123'), y('Chốt cho chị bộ này'), y('Bộ này bao nhiêu tiền?')])
    ok('câu chỉ có sau khi chốt', all(c.SAU_CHOT.search(s) for s in ('em da len don cho chi roi a', 'em len don cho chi xong roi', 'cam on chi da dat hang', 'don cua chi mai giao a', 'em gui chi ma van don')) and not c.SAU_CHOT.search('chi cho em xin chieu cao can nang'))
    kq = c.so_sanh([(True, {'a'})] * 20 + [(False, set())] * 60)
    ok('dưới 30 khách chốt thì chưa kết luận', kq['a']['loai'] == 'it', kq)
    kq = c.so_sanh([(True, {'a', 'b'})] * 30 + [(True, set())] * 10 + [(False, {'b'})] * 30 + [(False, set())] * 30)
    ok('đi cùng rõ thì hay, ngang nhau thì không', kq['a']['loai'] == 'hay' and c.so_sanh([(i < 50, {'b'} if i % 2 else set()) for i in range(100)])['b']['loai'] == 'khong', kq)
    ok('thử Fisher khớp giá trị tính tay', abs(c._p(3, 3, 3, 6) - .05) < 1e-9, c._p(3, 3, 3, 6))


def _gieo(t):
    """40 khách chốt, 60 khách không. Câu hỏi size đi cùng đơn, câu chất vải thì ngang nhau."""
    ng = lambda n, gio: t.sql(f"SELECT date('now','localtime','-{n} day')")[0][0] + f'T{gio}:00'
    hoi, tin, kh, don = [], [], [], []

    def nguoi(i, chot, cau, dot=20, don_ngay=None, tt='Giao thành công'):
        sdt, ten = f'09000{i:05d}', f'Khách Mẫu{i}'
        hoi.append((f'h{i}', 'p1', 'INBOX', ten, sdt, ng(dot, '08:00'), f'ps{i}'))
        kh.append((50000 + i, ten, sdt, ng(dot, '08:00'), ng(dot, '08:00')))
        ds = [('khach', '', 'Mẫu này còn không shop'), ('may', '', MAY), *(('shop', f'Sale {1 + (i + j) % 2}', c) for j, c in enumerate(cau)), ('khach', '', f'{sdt} giao giúp chị' if chot else 'để chị xem đã'), ('shop', 'Sale 1', SAU if chot else 'Dạ vâng ạ')]
        if chot:
            ds.append(('shop', 'Sale 1', 'Em lên đơn cho chị rồi ạ, chị yên tâm nhé'))
        tin.extend((f'h{i}-{j}', f'h{i}', ng(dot, f'08:{j:02d}'), *x) for j, x in enumerate(ds))
        if chot or don_ngay:
            don.append((50000 + i, 'Bán', 100000, 100000, ten, sdt, 'x', 'COD', ng(1, '08:00')[:10], tt, ng(don_ngay or dot, '08:40'), 1, 'Hàng'))
    for i in range(100):
        c = i < 40
        nguoi(i, c, [*([HOI_SIZE] if i < 32 or 40 <= i < 48 else []), *([CHAT_VAI] if i % 2 else []), *([IT] if i % 10 == 0 else []), *([HIEM] if i in (1, 2, 50) else []), *([f'Chị Mẫu{i} ơi, {KEM_TEN}'] if i % 5 == 0 else []), f'Dạ {i} chị {i} em giữ mã đơn 4{i:04d} nhé'])
    nguoi(200, True, [HOI_SIZE], don_ngay=20, tt='Hủy đơn')      # chỉ có đơn hủy
    nguoi(201, False, [HOI_SIZE], don_ngay=90)                    # đã mua từ trước
    nguoi(202, True, [HOI_SIZE], dot=2)                           # mới hỏi, chưa ngã ngũ
    db = sqlite3.connect(t.db_path, timeout=30)
    with db:
        db.executemany('INSERT INTO chat_hoi(id,page_id,loai,ten,sdt,dot_tu,psid) VALUES(?,?,?,?,?,?,?)', hoi)
        db.executemany('INSERT INTO chat_tin(id,hoi_id,luc,ben,ten,chu) VALUES(?,?,?,?,?,?)', tin)
        db.executemany('INSERT INTO customers(id,name,phone,created,updated) VALUES(?,?,?,?,?)', kh)
        db.executemany('INSERT INTO orders(customer_id,loai,subtotal,total,receiver,phone,address,pay,eta,status,created,so_luong,hang) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)', don)
    db.close()


def kiem(t):
    ok, ql, s1 = t.ok, t.ql, t.s1
    if 'pancake' not in str(t.kb.get('ket_noi', {})):
        return ok('dự án không nối hội thoại thì không có đường này', ql.get('cau_chot')[0] == 404)
    _che(t)
    _thong_ke(t)
    pos, g = GiaGhi(), ChatGia()
    noi_day(t, pos, day=False)
    _mo(t, pos, g)
    _gieo(t)

    # ---------- Quyền ----------
    ok('chưa đăng nhập: không xem được', t.la.get('cau_chot')[0] == 401)
    ok('sale chỉ có khách của mình: không xem được', s1.get('cau_chot')[0] == 403)
    ok('sale không duyệt, không rút được', s1.post('cau_chot/duyet', khoa='a', cau='b', khi='c')[0] == 403 and s1.post('cau_chot/rut', khoa='a')[0] == 403)

    # ---------- Kết quả ----------
    d = cho(lambda: (lambda r: r[1] if r[0] != 200 or not r[1]['dang'] else None)(ql.get('cau_chot')), 60) or {}
    ok('tính xong, đếm đúng khách từng bên', d.get('chot') == 40 and d.get('khong') == 60 and d['du'], {k: v for k, v in d.items() if k != 'ds'})
    ok('bỏ khách đơn hủy, khách cũ, khách mới hỏi', d['bo']['huy'] == 1 and d['bo']['cu'] == 1, d['bo'])
    ok('câu hỏi size là câu duy nhất hay đi cùng đơn', [c['cau'] for c in d['ds']] == [HOI_SIZE], d['ds'])
    c = (d['ds'] or [{}])[0]
    ok('tỷ lệ đúng', (c.get('co'), c.get('chot'), c.get('tl'), c.get('tl_khac'), c.get('sale')) == (40, 32, 80.0, 13.3, 2), c)
    tat = {m: ql.get('cau_chot', loc=m, moi_trang=100)[1]['ds'] for m in ('hay', 'it', 'khong')}
    cau = [x['cau'] for ds in tat.values() for x in ds]
    ok('câu ngang nhau nằm ở Không khác biệt, câu ít khách ở Chưa đủ số', [x['cau'] for x in tat['khong']] == [CHAT_VAI] and IT in [x['cau'] for x in tat['it']], tat)
    ok('không có câu gửi sau lúc chốt, câu tự động, câu dưới 5 khách', not any(s in x for x in cau for s in (SAU, 'lên đơn', MAY, HIEM)), cau)
    ok('không lộ tên, số, mã đơn', not any(s in json.dumps(tat, ensure_ascii=False) for s in ('Mẫu5', 'mẫu5', '09000', 'mã đơn')), cau)
    ok('câu gọi tên nhiều khách gộp làm một', [x for x in cau if 'tôn da' in x] == [f'Chị [Tên KH] ơi, {KEM_TEN}'], cau)
    p = ql.get('cau_chot', loc='it', moi_trang=1)[1]
    ok('chia trang, mục lọc sai thì báo', len(p['ds']) == 1 and p['tong'] == len(tat['it']) and ql.get('cau_chot', loc='x')[0] == 400)

    # ---------- Duyệt ----------
    kb = lambda m=ql: [x['ten'] for x in m.get('meta')[1]['kich_ban']['chot']]
    tep = os.path.join(t.thu_da, 'kich_ban.json')
    goc, truoc = open(tep, encoding='utf-8').read(), kb()
    k = c.get('khoa')
    duyet = lambda khoa=k, cau=HOI_SIZE, khi='khách hỏi còn size không': ql.post('cau_chot/duyet', khoa=khoa, cau=cau, khi=khi)
    ok('chưa duyệt thì kịch bản không có câu nào thêm', not any('còn size không' in x for x in truoc))
    ok('không duyệt được câu chưa đủ số hay câu tự bịa', duyet(tat['it'][0]['khoa'])[0] == 400 and duyet(tat['khong'][0]['khoa'])[0] == 400 and duyet('cau tu nghi ra')[0] == 400)
    ok('không nhận câu còn tên, số, thiếu dùng khi nào, quá ngắn', [duyet(cau=x)[0] for x in ('Chị Hà ơi lấy mẫu này nhé', 'Gọi em số 0900000123 nhé', 'ngắn')] == [400] * 3 and duyet(khi='')[0] == 400)
    ok('duyệt thì vào phần Chốt đơn, sale thấy', duyet()[0] == 200 and kb(s1) == truoc + ['Chốt khi khách hỏi còn size không'], kb(s1)[-2:])
    ok('danh sách nói câu đã vào, ai duyệt', [(x['khoa'], x['boi']) for x in ql.get('cau_chot')[1]['da_duyet']] == [(k, 'Quản lý')])
    ok('duyệt lại thì sửa câu cũ, không thêm câu', duyet(khi='khách hỏi size')[0] == 200 and kb() == truoc + ['Chốt khi khách hỏi size'], kb()[-2:])
    ok('tệp kịch bản của dự án không đổi', open(tep, encoding='utf-8').read() == goc)
    ok('rút ra thì mất khỏi kịch bản, rút lần nữa thì báo', ql.post('cau_chot/rut', khoa=k)[0] == 200 and kb() == truoc and ql.post('cau_chot/rut', khoa=k)[0] == 404)
    ok('có ghi nhật ký', [r[0] for r in t.sql("SELECT viec FROM nhat_ky WHERE viec LIKE '%kịch bản' ORDER BY id")] == ['Đưa câu vào kịch bản'] * 2 + ['Rút câu khỏi kịch bản'])
