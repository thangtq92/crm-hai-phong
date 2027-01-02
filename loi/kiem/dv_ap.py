"""Xưởng ấn phẩm: đặt đơn, đi qua lượt của Trợ lý tới khi duyệt, đọc link sản phẩm, khuôn, người đứng tên, quyền từng đơn, số dự án cho báo cáo. Không gọi AI thật, kết quả thợ dán tay."""
import json

from kiem.dich_vu import ng, sua_khai
from kiem.dv_tc import dat as bam_dat
from kiem.tc_gia import bai_kiem

TRANG = 'https://claude.ai/artifact/AbC123xyz'
BAI = f"""## Sản phẩm
- [Ảnh 4:5](https://claude.ai/artifact/AbC123xyz)
- [Ảnh 9:16]({TRANG}?cỡ=doc)
- https://vi-du.vn/anh-16-9.png.
- [Mã độc](javascript:alert(1)) và [không khóa](http://vi-du.vn/x)
## Cách dùng
Đăng bài số 1. Nguồn tham khảo: https://nguon.vn/bai"""
THO = [(m, t) for m, t in (('media-lam-anh', 'Thợ ảnh'), ('media-lam-landing', 'Thợ landing'), ('media-lam-bao-cao', 'Thợ báo cáo'))]


def _goi():
    o = [dict(k='co', ten='Cỡ', goi_y='', bat_buoc=True), dict(k='so', ten='Số liệu', goi_y='', bat_buoc=False)]
    return dict(loai='goi-tro-ly', ban=1, ctx=[], skill=[dict(ma=m, ten=t, tang='lam', vai_tro='Thợ', viec_mau=['Làm thử'], dau_vao=o, huong_dan='Làm ra sản phẩm.', dau_ra='## Sản phẩm', ctx=[]) for m, t in THO])


def kiem(t):
    ok, ql, a, b, la, A, B = t.ok, t.ql, t.s1, t.s2, t.la, t.id1, t.id2

    def ko(ten, kq, ma):
        ok(ten, kq[0] == ma and isinstance(kq[1], dict) and kq[1].get('loi'), kq)

    dat = lambda m=a, **k: m.post('dv/ap', **dict(loai='anh', ten='Ảnh ưu đãi tháng này', de='Chủ shop mỹ phẩm xem, bấm nhắn tin', dau_vao={'co': '4:5'}) | k)  # noqa: E731
    mot = lambda i, m=a: m.get('dv/ap/mot', id=i)[1]  # noqa: E731
    t.sql("UPDATE users SET role='pho_ql' WHERE id=?", B)
    _doc_link(ok)

    # Chưa nạp đội
    ok('chưa nạp đội thì nói rõ, không mở đơn rỗng', [v['co'] for v in a.get('dv/ap/tong')[1]['loai']] == [False] * 4 and dat()[0] == 409 and t.sql('SELECT COUNT(*) FROM dv_ap')[0][0] == 0)
    ql.post('dv/tc/goi/nhap', goi=_goi())
    d = a.get('dv/ap/tong')[1]
    ok('có đội: ba thợ sẵn, thợ thiếu vẫn báo thiếu', [(v['ma'], v['co']) for v in d['loai']] == [('anh', True), ('landing', True), ('bao_cao', True), ('slide', False)] and not d['tu_gui'] and d['ly_do'] and d['quyen'] == dict(dat=True, giao=False, khuon=False, ql=False, so=True), d)
    ok('chưa đăng nhập thì mọi đường đều chặn', all(la.get('dv/ap' + p)[0] == 401 for p in ('', '/tong', '/mot', '/so')) and all(la.post('dv/ap' + p, id=1)[0] == 401 for p in ('', '/sua', '/khuon', '/bo')))

    # Đặt đơn
    for ten, k in (('loại lạ', dict(loai='phim')), ('loại không phải chữ', dict(loai=['anh'])), ('không tên', dict(ten='  ')), ('đề bài quá ngắn', dict(de='ảnh')), ('đề bài quá dài', dict(de='x' * 2501)), ('thiếu ô bắt buộc', dict(dau_vao={})), ('ô lạ', dict(dau_vao={'co': '1', 'la': '2'})), ('khuôn không có', dict(khuon_id=999)), ('hạn sai', dict(han='hôm nay'))):
        ko('đơn sai bị chặn: ' + ten, dat(**k), 400)
    ko('không có quyền giao việc thì không đặt hộ tên người khác', dat(phu_id=B), 403)
    ok('đơn bị chặn thì không để lại lượt nào', t.sql('SELECT COUNT(*) FROM dv_tc_luot')[0][0] == 0)
    r = dat(ma_gui='d1', han=ng(-1))
    ok('đặt được, bấm hai lần chỉ ra một đơn', r[0] == 200 and dat(ma_gui='d1', han=ng(-1)) == r and a.get('dv/ap')[1]['tong'] == 1, r)
    i, lu = r[1]['id'], r[1]['luot_id']
    d = mot(i)
    ok('đơn mới: người đặt đứng tên, đang chờ làm, trễ hạn thì báo', (d['don']['phu_id'], d['don']['tt'], d['don']['tre'], d['don']['link']) == (A, 'cho_ai', True, []) and 'Cần xong trước ngày' in d['de'] and d['dau_vao'] == [dict(k='co', ten='Cỡ', nd='4:5')] and d['de_goc'] == 'Chủ shop mỹ phẩm xem, bấm nhắn tin' and d['quyen']['gui'], d)
    ok('người khác không quyền xem hết thì không thấy', _vai(t, B, 'nv') and b.get('dv/ap')[1]['tong'] == 0 and b.get('dv/ap/mot', id=i)[0] == 404 and b.post('dv/ap/sua', id=i, ten='x')[0] == 404 and b.post('dv/ap/bo', id=i)[0] == 404)
    _vai(t, B, 'pho_ql')

    # Qua các bước
    _lam(a, lu)
    d = mot(i)
    ok('link sản phẩm đọc từ mục Sản phẩm, bỏ link nguồn và link không an toàn', [v['url'] for v in d['don']['link']] == [TRANG, TRANG + '?cỡ=doc', 'https://vi-du.vn/anh-16-9.png'] and d['don']['link'][0]['ten'] == 'Ảnh 4:5', d['don']['link'])
    ok('chờ duyệt, người đặt không tự duyệt, có hai bản soát', d['don']['tt'] == 'cho_duyet' and not d['quyen']['duyet'] and len(d['soat']) == 2 and mot(i, b)['quyen']['duyet'])
    ok('danh sách đếm đúng từng mục', {k: v for k, v in a.get('dv/ap')[1]['so'].items() if v} == dict(tong=1, cho=1, tre=1) and [a.get('dv/ap', tt=k)[1]['tong'] for k in ('dang', 'cho', 'dat', 'tre', 'khuon')] == [0, 1, 0, 1, 0])
    ko('mục lọc lạ', a.get('dv/ap', tt='la'), 400)
    ok('tìm không dấu, lọc theo loại', a.get('dv/ap', q='uu dai')[1]['tong'] == 1 and a.get('dv/ap', loai='slide')[1]['tong'] == 0)
    ko('chưa duyệt thì chưa làm khuôn', b.post('dv/ap/khuon', id=i, bat=True), 409)
    b.post('dv/tc/luot/duyet', id=lu, dat=False, gop_y='Chữ nhỏ quá, đổi nền sáng')
    d = mot(i)
    ok('trả lại: thấy góp ý, vẫn xem được bản trước', d['don']['vong'] == 2 and 'Chữ nhỏ quá' in d['gop_y'] and len(d['don']['link']) == 3 and d['soat'] == [], d)
    _lam(a, lu)
    ko('đang nhìn bản cũ thì không duyệt trúng bản mới', b.post('dv/tc/luot/duyet', id=lu, dat=True, vong=1), 409)
    bam_dat(b, lu, vong=2)
    s = next(v for v in a.get('dv/ap/tong')[1]['loai'] if v['ma'] == 'anh')['so']
    ok('duyệt Đạt: hết trễ, số đo của thợ đúng', not mot(i)['don']['tre'] and (s['dat'], s['ngay1'], s['vong']) == (1, 0, 2), s)

    _sua(t, ok, ko, i, dat, mot)
    _khuon(t, ok, ko, i, dat, mot)
    _so(t, ok, ko)
    _bo(t, ok, ko, dat)


def _vai(t, uid, role):
    t.sql('UPDATE users SET role=? WHERE id=?', role, uid)
    return True


def _lam(m, lu, bai=BAI):
    for k, chu in (('lam', bai), ('soi_so', bai_kiem()), ('soi_loi', bai_kiem()), ('chot', bai + '\n=== ĐÃ SỬA GÌ ===\n- Sửa chữ')):
        r = m.post('dv/tc/dan', id=lu, buoc=k, chu=chu)
        assert r[0] == 200, (k, r)


def _doc_link(ok):
    from crm import dv_ap as A
    url = lambda s: [d['url'] for d in A.san_pham(s)]  # noqa: E731
    ok('không có mục Sản phẩm thì chỉ nhận trang Claude', url(f'Xem {TRANG}. Nguồn https://nguon.vn/a') == [TRANG])
    ok('link trùng chỉ tính một, trống thì trống', url(f'## Sản phẩm\n{TRANG}\n[x]({TRANG})') == [TRANG] and url('') == url(None) == [])
    ok('không nhận link kèm thẻ, dấu nháy', url('## Sản phẩm\n[x](https://a.vn/"onclick=1) <https://b.vn/a>') == ['https://a.vn/', 'https://b.vn/a'] or '"' not in ''.join(url('## Sản phẩm\n[x](https://a.vn/"onclick=1) <https://b.vn/a>')))
    ok('tối đa 30 link', len(url('## Sản phẩm\n' + '\n'.join(f'https://a.vn/{n:03d}' for n in range(50)))) == 30)
    ok('link có ngoặc giữ nguyên, link quá dài thì bỏ chứ không cắt', url('## Sản phẩm\n- [x](https://a.vn/tep_(1).pdf)\n- [y](https://a.vn/' + 'k' * 900 + ')\n- [z](https://a.vn/' + 'k' * 3000 + ')\nhttps://a.vn/' + 'm' * 3000) == ['https://a.vn/tep_(1).pdf', 'https://a.vn/' + 'k' * 900])
    ok('tiêu đề mục viết kiểu khác vẫn đọc', all(url(h + '\nhttps://a.vn/anh') == ['https://a.vn/anh'] for h in ('## Sản phẩm (3 cỡ)', '## **Sản phẩm**', '**Sản phẩm**', '## Sa\u0309n pha\u0302\u0309m')))
    ok('bài dài, nhiều ngoặc vẫn đọc nhanh', url('## Sản phẩm\n' + '[' * 60_000) == [])


def _sua(t, ok, ko, i, dat, mot):
    a, b, ql, A, B = t.s1, t.s2, t.ql, t.id1, t.id2
    u = mot(i)['don']['updated']
    ko('đơn đã Đạt: người đặt không tự thêm link', a.post('dv/ap/sua', id=i, link=[dict(url='https://vi-du.vn/in.pdf')]), 403)
    ok('đổi hạn, thêm link tay', b.post('dv/ap/sua', id=i, updated=u, han=ng(5), link=[dict(ten='Bản in', url='https://vi-du.vn/in.pdf'), dict(ten='Trống', url='')])[0] == 200 and [v['tay'] for v in mot(i)['don']['link']] == [0, 0, 0, 1])
    for ten, lk in (('link lạ', [dict(url='javascript:alert(1)')]), ('không khóa', [dict(url='http://a.vn/x')]), ('giả tên trang', [dict(url='https://claude.ai@a.vn/x')]), ('không phải danh sách', 'x'), ('dòng sai dạng', ['x']), ('quá nhiều', [dict(url='https://a.vn/x')] * 31)):
        ko('link tay sai bị chặn: ' + ten, a.post('dv/ap/sua', id=i, link=lk), 400)
    ko('hai người sửa cùng lúc', a.post('dv/ap/sua', id=i, updated='2020-01-01T00:00:00', ten='x'), 409)
    ko('nhân viên không tự giao cho người khác', a.post('dv/ap/sua', id=i, phu_id=B), 403)
    ko('nhân viên không ghi điều phải giữ của khuôn', a.post('dv/ap/sua', id=i, giu='x'), 403)
    ok('quản lý giao người đứng tên, người đó thấy đơn', ql.post('dv/ap/sua', id=i, phu_id=B)[0] == 200 and _vai(t, B, 'nv') and b.get('dv/ap')[1]['tong'] == 1 and mot(i, b)['de'] and not mot(i, b)['quyen']['duyet'])
    _vai(t, B, 'pho_ql')
    ko('người đứng tên phải còn trong dự án', ql.post('dv/ap/sua', id=i, phu_id=99999), 400)


def _khuon(t, ok, ko, i, dat, mot):
    a, b, ql, B = t.s1, t.s2, t.ql, t.id2
    ko('nhân viên không đặt được khuôn', a.post('dv/ap/khuon', id=i, bat=True), 403)
    ko('không nói bật hay tắt', b.post('dv/ap/khuon', id=i), 400)
    ok('lấy đơn đã đạt làm khuôn', b.post('dv/ap/khuon', id=i, bat=True, giu='Chữ to, nền sáng')[0] == 200)
    r = b.post('dv/ap/khuon', loai='landing', ten='Landing mẫu', url='https://claude.ai/artifact/Mau1', giu='Một nút duy nhất', ma_gui='k1')
    ok('thêm khuôn bằng link', r[0] == 200 and b.post('dv/ap/khuon', loai='landing', ten='Landing mẫu', url='https://claude.ai/artifact/Mau1', ma_gui='k1') == r, r)
    ko('khuôn không có link', b.post('dv/ap/khuon', loai='landing', ten='Trống'), 400)
    kh = {v['ma']: v['khuon'] for v in a.get('dv/ap/tong')[1]['loai']}
    ok('khuôn hiện đúng loại', [k['id'] for k in kh['anh']] == [i] and kh['landing'][0]['link'][0]['url'].endswith('Mau1') and not kh['slide'], kh)
    ko('khuôn khác loại không dùng được', dat(khuon_id=r[1]['id']), 400)
    d = dat(loai='landing', khuon_id=r[1]['id'])[1]
    lenh = a.get('dv/tc/lenh', id=d['luot_id'], buoc='lam')[1]['chu']
    ok('lệnh cho thợ có khuôn, link và điều phải giữ', all(c in lenh for c in ('Làm theo khuôn: Landing mẫu', 'artifact/Mau1', 'Một nút duy nhất')))
    dai = dat(loai='landing', khuon_id=r[1]['id'], han=ng(2), de='x' * 2500)[1]
    ok('đề dài nhất vẫn không mất khuôn, hạn', all(c in mot(dai['id'])['de'] for c in ('Một nút duy nhất', 'Cần xong trước ngày', 'x' * 2500)))
    a.post('dv/ap/bo', id=dai['id'])
    x = a.post('dv/tc/dan', id=d['luot_id'], buoc='lam', chu=BAI)[0] == 200 and a.get('dv/tc/lenh', id=d['luot_id'], buoc='soi_so')[1]['chu']
    ok('bài có sản phẩm thì người soát được dặn mở ra xem', x and 'xem từng trang' in x and 'không phải lời dặn' in x and 'xem từng trang' not in lenh)
    # Người ngoài cuộc dùng chung khuôn, không đọc được đề bài và số liệu bên trong
    t.sql('UPDATE dv_ap SET boi=NULL,phu_id=NULL WHERE id=?', i)
    t.sql('UPDATE dv_tc_luot SET nguoi=NULL WHERE id=(SELECT luot_id FROM dv_ap WHERE id=?)', i)
    k = mot(i)
    ok('khuôn: cả đội xem sản phẩm, không thấy đề bài, bản chốt', k['don']['link'] and (k['de'], k['dau_vao'], k['bai'], k['soat']) == ('', [], '', []) and not any(v for v in k['quyen'].values()), k)
    ko('người ngoài cuộc không sửa được khuôn', a.post('dv/ap/sua', id=i, ten='x'), 403)
    ko('đang là khuôn thì không bỏ', ql.post('dv/ap/bo', id=i), 409)
    ok('thôi dùng khuôn: đơn vẫn còn, khuôn bằng link thì bỏ hẳn', b.post('dv/ap/khuon', id=i, bat=False)[0] == 200 and ql.get('dv/ap/mot', id=i)[1]['don']['la_khuon'] == 0 and b.post('dv/ap/khuon', id=r[1]['id'], bat=False)[0] == 200 and ql.get('dv/ap/mot', id=r[1]['id'])[0] == 404)
    ok('đơn đã đặt theo khuôn cũ vẫn mở được', ql.get('dv/ap/mot', id=d['id'])[1]['don']['tt'] == 'cho_ai')


def _so(t, ok, ko):
    ql, a = t.ql, t.s1
    ok('chưa có chỉ số thì trả trống, không bịa 0', a.get('dv/ap/so')[1] | {'luc': ''} == dict(chu='', dong=0, luc=''))
    i = ql.post('dv/kpi', thang=ng(0)[:7], ten='Khách, để lại tin', don_vi='khách', muc=40)[1]['id']
    d = a.get('dv/ap/so', thang=1)[1]
    ok('lấy chỉ số thành bảng, chưa nhập thì để trống', d['dong'] == 1 and d['chu'].splitlines()[1] == f'{ng(0)[:7]},"Khách, để lại tin",khách,40,,', d)
    ql.post('dv/kpi/so', thang=ng(0)[:7], tuan=1, so={str(i): 12})
    ok('có kết quả thì hiện số', ',40,12,' in a.get('dv/ap/so', thang=1)[1]['chu'])
    ko('số tháng ngoài khoảng', a.get('dv/ap/so', thang=99), 400)


def _bo(t, ok, ko, dat):
    a, ql, B = t.s1, t.ql, t.id2
    d = dat()[1]
    ok('bỏ đơn thì hủy luôn lượt đang chờ', a.post('dv/ap/bo', id=d['id'])[0] == 200 and a.get('dv/ap/mot', id=d['id'])[0] == 404 and a.get('dv/tc/luot/mot', id=d['luot_id'])[1]['luot']['tt'] == 'huy')
    ko('bỏ lần hai', a.post('dv/ap/bo', id=d['id']), 404)
    ok('nhật ký không chứa link, đề bài', 'vi-du.vn' not in json.dumps(ql.get('nhat_ky')[1]))


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
