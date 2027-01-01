"""AI điền giúp phiếu đặt ấn phẩm: hỏi bằng AI có khóa và bằng phiên Claude Code, đọc kết quả bẩn, bỏ số bịa, không lộ tệp nội bộ, chỉ người hỏi xem được, học từ đơn trước. AI là máy giả ở 127.0.0.1."""
import json
import time

from kiem.dv_ap import BAI, _lam, sua_khai
from kiem.dv_tc import dung
from kiem.dv_tc_gui import P, TK, URL, V
from kiem.tc_gia import KHOA

GOC = 900_000_000
O = [dict(k='co', ten='Cỡ', goi_y='Ví dụ 4:5', bat_buoc=True), dict(k='gia', ten='Giá', goi_y='', bat_buoc=False), dict(k='so_lieu', ten='Số liệu', goi_y='', bat_buoc=False)]
GOI = dict(loai='goi-tro-ly', ban=1, ctx=[dict(ma='thuong', ten='Thường', noi_dung='CTXTHUONG bảo hành 24 tháng', mat=False), dict(ma='kin', ten='Kín', noi_dung='CTXKIN', mat=True), dict(ma='xuong-khuon-anh', ten='Khuôn', noi_dung='CTXKHUON', mat=False)],
           skill=[dict(ma='media-lam-anh', ten='Thợ ảnh', tang='lam', vai_tro='Thợ', viec_mau=[], dau_vao=O, huong_dan='HDTHO', dau_ra='x', ctx=['thuong', 'kin', 'xuong-khuon-anh'])])


def pa(n, **vao):
    return dict(ten=f'Ảnh hướng {n}', de=f'Chủ shop đang mất khách cũ, hướng {n}. Nhắn tin hỏi.', vao=dict(co='4:5') | vao)


def tra(*ds):
    return 'Đây ạ:\n```json\n' + json.dumps(dict(phuong_an=list(ds)), ensure_ascii=False) + '\n```'


def kiem(t):
    g = dung(t)
    try:
        _chay(t, t.ok, g)
    finally:
        g.tat()


def _chay(t, ok, g):
    ql, a, b, la = t.ql, t.s1, t.s2, t.la

    def ko(ten, kq, ma):
        ok(ten, kq[0] == ma and isinstance(kq[1], dict) and kq[1].get('loi'), kq)
    hoi = lambda m=a, **k: m.post('dv/ap/goi-y', **dict(loai='anh', sp='Phần mềm chăm khách', mo_ta='Shop thời trang, khách mua một lần rồi thôi') | k)  # noqa: E731

    def cho(i, m=a):
        het = time.time() + 10
        while (d := m.get('dv/ap/goi-y', id=i)[1])['tt'] == 'dang' and time.time() < het:
            time.sleep(.03)
        return d
    ko('chưa nạp thợ', hoi(), 409)
    ql.post('dv/tc/goi/nhap', goi=GOI)
    ko('chưa có AI nào thì nói rõ vì sao', hoi(), 409)
    ok('đầu hộp đặt biết chưa có AI', a.get('dv/ap/goi-y')[1]['cong'] == '' and a.get('dv/ap/goi-y')[1]['ly_do'])
    ok('đặt thẳng không cần AI vẫn được', a.post('dv/ap', loai='anh', ten='Tự ghi', de='Shop xem rồi nhắn tin', dau_vao=dict(co='4:5'))[0] == 200)
    ok('chưa đăng nhập thì chặn', la.get('dv/ap/goi-y')[0] == 401 and la.post('dv/ap/goi-y', sp='x')[0] == 401)

    # AI có khóa
    r = ql.post('dv/tc/cong', ma='claude', khoa=KHOA['claude'], mat_khau=t.mk)
    assert r[0] == 200, r
    for ten, k in (('loại lạ', dict(loai='phim')), ('không tên sản phẩm', dict(sp=' ')), ('mô tả quá dài', dict(mo_ta='x' * 2001)), ('ô lạ', dict(giu=dict(la='x'))), ('số liệu không gửi qua đây', dict(giu=dict(so_lieu='1'))), ('ô không phải chữ', dict(giu=dict(co=[1]))), ('danh sách đã đưa sai dạng', dict(tranh='x'))):
        ko('bị chặn: ' + ten, hoi(**k), 400)
    ok('phiếu sai thì không gọi AI', not g.nhan and t.sql('SELECT COUNT(*) FROM dv_ap_gy')[0][0] == 0)
    g.tra['lam'] = tra(pa(1, gia='99.000 đồng', la='bỏ', so_lieu='bịa'), pa(2, gia='Nhận báo giá'), dict(ten='', de='x'), pa(4))
    i = hoi()[1]['id']
    d = cho(i)
    ok('nhận phương án đúng dạng, bỏ ô lạ, bỏ giá tự nghĩ, tối đa ba', d['tt'] == 'xong' and [p['ten'] for p in d['pa']] == ['Ảnh hướng 1', 'Ảnh hướng 2'] and [p['vao'] for p in d['pa']] == [dict(co='4:5'), dict(co='4:5', gia='Nhận báo giá')], d)
    chu = g.nhan[-1][2]
    ok('gửi bối cảnh thường, không gửi tệp kín, khuôn dựng, cách làm của thợ', 'CTXTHUONG' in chu and not any(c in chu for c in ('CTXKIN', 'CTXKHUON', 'HDTHO')) and 'Phần mềm chăm khách' in chu, [c in chu for c in ('CTXTHUONG', 'CTXKIN', 'CTXKHUON', 'HDTHO', 'Phần mềm chăm khách')])
    ok('tiền ghi vào sổ chung', t.sql("SELECT luot_id,tt,usd>0 FROM dv_tc_goi") == [(GOC + i, 'xong', 1)], t.sql('SELECT * FROM dv_tc_goi'))
    ok('giá có trong mô tả thì giữ', cho(hoi(mo_ta='Trải nghiệm 99.000 đồng một tuần')[1]['id'])['pa'][0]['vao'].get('gia') == '99.000 đồng')
    ko('người khác không xem được gợi ý', b.get('dv/ap/goi-y', id=i), 404)
    ok('sản phẩm gần đây chỉ của mình', [x['sp'] for x in a.get('dv/ap/goi-y')[1]['gan_day']] == ['Phần mềm chăm khách'] and b.get('dv/ap/goi-y')[1]['gan_day'] == [])
    cho(hoi(giu=dict(de='GIUDE của tôi'), tranh=['HUONGCU'])[1]['id'])
    ok('ô đã sửa và hướng đã đưa tới được AI', 'GIUDE' in g.nhan[-1][2] and 'HUONGCU' in g.nhan[-1][2])
    g.tra['lam'] = tra(pa(1, gia='99.000 đồng'), pa('2 \ud800'))
    d = cho(hoi(tranh=['Giá 99.000 đồng'])[1]['id'])
    ok('số AI tự nghĩ ở lần trước không thành nguồn của lần sau, ký tự hỏng không làm hỏng bước lưu', d['tt'] == 'xong' and [p['vao'].get('gia') for p in d['pa']] == [None, None], d)
    ok('gợi ý tính tiền nhưng không ăn vào số lượt mỗi ngày của Trợ lý', (lambda h: h['lan'] == 0 and h['usd'] > 0)(ql.get('dv/tc/tong')[1]['han']), ql.get('dv/tc/tong')[1]['han'])
    g.tra['lam'] = tra(pa(1) | dict(de='Giảm ngay 777 suất cho khách quen, xem xong nhắn tin'))
    d = cho(hoi()[1]['id'])
    ok('số AI tự viết ở đề bài được nêu ra, cỡ ảnh 4:5 thì không', d['pa'][0]['la'] == ['777'], d)
    for ten, s in (('không phải JSON', 'xin lỗi'), ('sai dạng', '{"phuong_an": [1, {"ten": ["x"], "de": 5}]}'), ('ngoặc lồng sâu', '{"phuong_an":' + '[' * 50_000), ('trống', '{"phuong_an": []}')):
        g.tra['lam'] = s
        d = cho(hoi()[1]['id'])
        ok('AI trả bẩn thì báo, không hỏng màn: ' + ten, d['tt'] == 'hong' and 'Tạo lại' in d['loi'] and d['pa'] == [], d)
    g.tra['lam'] = tra(pa(1))
    g.loi['lam'] = (500, {})
    ok('AI lỗi thì báo', cho(hoi()[1]['id'])['tt'] == 'hong')
    g.loi.clear()

    # Học từ đơn trước
    lu = a.post('dv/ap', loai='anh', ten='DONDAT', de='Lời người dùng đã sửa', dau_vao=dict(co='4:5'))[1]
    _lam(a, lu['luot_id'], BAI)
    b.post('dv/tc/luot/duyet', id=lu['luot_id'], dat=False, gop_y='GOPYTRA chữ nhỏ')
    _lam(a, lu['luot_id'], BAI)
    b.post('dv/tc/luot/duyet', id=lu['luot_id'], dat=True, vong=2)
    ke = t.sql('SELECT id FROM dv_hm WHERE truoc_id=?', lu['hm_id'])[0][0]
    a.post('dv/hm/buoc', id=ke, viec='gui', nd='BAIHOC nền sáng')
    d = cho(hoi()[1]['id'])
    ok('AI đọc phiếu đã đạt, lý do trả lại, bài học sau khi dùng', all(c in g.nhan[-1][2] for c in ('DONDAT', 'GOPYTRA', 'BAIHOC')) and d['hoc'] == 3, d)
    t.sql("UPDATE users SET role='nv' WHERE id=?", t.id2)
    cho(hoi(b)[1]['id'], b)
    ok('người không được xem đơn đó thì gợi ý không lộ nội dung', not any(c in g.nhan[-1][2] for c in ('DONDAT', 'GOPYTRA', 'BAIHOC')))
    t.sql("UPDATE users SET role='pho_ql' WHERE id=?", t.id2)

    _phien(t, ok, ko, g, hoi, cho)
    t.sql("UPDATE dv_ap_gy SET luc='2020-01-01T00:00:00' WHERE id=?", i)
    ma = [hoi()[0] for _ in range(32)]
    ok('hỏi dồn thì chặn', ma[-1] == 429 and not t.sql('SELECT 1 FROM dv_ap_gy WHERE id=?', i))


def _phien(t, ok, ko, g, hoi, cho):
    """Không có khóa AI: nhờ phiên Claude Code qua đúng đường của lượt."""
    ql, la = t.ql, t.la
    ql.post('dv/tc/cong', ma='claude', bo=True, khoa='', mat_khau=t.mk)
    t.sql("UPDATE settings SET value='{}' WHERE key='dv_tc_cong'")
    if ql.get('dv/ap/goi-y')[1]['cong'] == 'claude':
        ql.post('dv/tc/cong', ma='claude', bat=False)
    k = ql.post(V, viec='tao', mat_khau=t.mk)[1]['khoa']
    ql.post(V, viec='noi', dia_chi=URL, khoa=TK, mat_khau=t.mk)
    ok('chuyển sang phiên Claude Code', ql.get('dv/ap/goi-y')[1]['cong'] == 'phien', ql.get('dv/ap/goi-y'))
    n, i = len(g.mo), hoi()[1]['id']
    het = time.time() + 5
    while len(g.mo) == n and time.time() < het:
        time.sleep(.03)
    ok('mở một phiên, chỉ gửi mã việc', len(g.mo) == n + 1 and g.mo[-1][2] == {'text': f'Lượt {GOC + i}'}, g.mo)
    lay = lambda m: la.goi('GET', f'{P}?luot={m}', {}, dau={'Authorization': 'Bearer ' + k})  # noqa: E731
    nop = lambda x, kq: la.goi('POST', P, dict(id=x['id'], buoc=x['buoc'], dau=x['dau'], ket_qua=kq), dau={'Authorization': 'Bearer ' + k})  # noqa: E731
    x = lay(GOC + i)[1]['ds']
    ok('phiên lấy được lệnh, không có tệp kín', len(x) == 1 and 'phuong_an' in x[0]['lenh'] and 'CTXKIN' not in x[0]['lenh'], x)
    ko('nộp sai dạng thì được làm lại', nop(x[0], 'không biết'), 400)
    ko('dấu lạ thì không nhận', nop(x[0] | dict(dau='x'), tra(pa(1))), 404)
    ok('nộp đúng thì màn thấy', nop(x[0], tra(pa(1), pa(2)))[0] == 200 and len(cho(i)['pa']) == 2)
    ok('xong rồi thì hết việc, nộp nữa không nhận', lay(GOC + i)[1]['ds'] == [] and nop(x[0], tra(pa(9)))[0] == 404 and lay(GOC + 999)[1]['ds'] == [])
    i = hoi()[1]['id']
    t.sql("UPDATE dv_ap_gy SET luc='2026-01-01T00:00:00' WHERE id=?", i)
    d = t.s1.get('dv/ap/goi-y', id=i)[1]
    ok('chờ quá lâu thì báo, vẫn gửi luôn được', d['tt'] == 'hong' and 'gửi luôn' in d['loi'] and lay(GOC + i)[1]['ds'] == [], d)

    from crm import dv_tc_mo as M
    M._chan, dem = type(M._chan)(M.Loi), 0
    try:
        for dem in range(M.MOI_GIO):
            M.nhip_phu()
    except Exception as e:  # noqa: BLE001
        ok('điền phiếu chỉ dùng được một phần ba số lần mở phiên, đơn thật còn chỗ', dem <= M.MOI_GIO // 3 and 'Gửi luôn' in str(e), (dem, e))
        M.nhip(t.id1)
    else:
        ok('điền phiếu phải bị chặn', False)


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
