"""Phòng Media, nửa sau: nhận video về, góp ý, duyệt, đưa vào lịch đăng, nhập số, công thức. media.py gọi khi video đã có kịch bản duyệt và một lệnh đang làm."""
import base64

from kiem.anh import png

NGUON = dict(hinh='tu_quay', nhac='kho', giong='nguoi', nguoi_that='khong', ai='khong', that=True)
LINK = 'https://drive.google.com/file/d/ban{}/view'


def kiem_video(t, v, ko, dv):
    """v: mã video đang ở bước Làm video. a là người làm, b là người khác cùng quyền, ql duyệt."""
    ok, ql, a, b = t.ok, t.ql, t.s1, t.s2
    xem = lambda: a.get('media/bai', id=v)[1]  # noqa: E731
    for link in ('', 'http://drive.google.com/x', 'javascript:alert(1)', 'https://localhost/x'):
        ko(f'link video sai bị chặn: {link[:20] or "trống"}', a.post('media/kq', id=v, link=link), (400,))
    ko('ảnh bìa giả bị chặn', a.post('media/kq', id=v, link=LINK.format(1), bia=base64.b64encode(b'<svg onload=1>').decode()), (400,))
    ok('ảnh giả thì chưa ghi phiên bản nào', not xem()['kq'])
    r = a.post('media/kq', id=v, link=LINK.format(1), bia=base64.b64encode(png((1, 2, 3))).decode(), ghi_chu='Bản đầu')
    x = xem()
    ok('nhận video về, sang cột Duyệt video', r[0] == 200 and x['bai']['buoc'] == 4 and x['kq'][0]['phien'] == 1 and x['bai']['bia'], (r, x['bai']))
    ok('lệnh đang làm chuyển sang chờ xem', not any(k['tt'] == 'dang_lam' for k in x['lenh']) and any(k['tt'] == 'cho_xem' for k in x['lenh']), x['lenh'])
    ok('ảnh bìa đọc được', a.get('media/anh', ma=x['kq'][0]['bia'])[0] == 200)
    ko('dán lại link cũ thì báo trùng', a.post('media/kq', id=v, link=LINK.format(1)), (409,))
    k = x['kq'][0]['id']

    # Góp ý
    ok('góp ý theo giây', b.post('media/kq/gop', id=k, giay='1:05', nd='Chữ nhỏ quá')[0] == 200 and xem()['kq'][0]['gop'][0]['giay'] == 65)
    ko('giây sai bị chặn', a.post('media/kq/gop', id=k, giay='abc', nd='x'), (400,))
    ko('góp ý trống bị chặn', a.post('media/kq/gop', id=k, giay='3', nd='  '), (400,))
    g = xem()['kq'][0]['gop'][0]['id']
    ko('không xóa được góp ý của người khác', a.post('media/kq/gop/bo', id=g), (403,))

    # Trả lại, sửa
    ko('người làm không tự duyệt video', a.post('media/kq/duyet', id=k, nguon=NGUON), (403,))
    ko('người làm không tự trả lại', a.post('media/kq/sua', id=k, nd='x'), (403,))
    r = ql.post('media/kq/sua', id=k)
    x = xem()
    ok('trả lại thì có lệnh sửa kèm góp ý', r[0] == 200 and x['bai']['buoc'] == 3 and x['kq'][0]['tt'] == 2 and 'Chữ nhỏ quá' in (r[1].get('chu') or ql.get('media/lenh/chu', id=r[1]['id'])[1]['chu']), r)
    ok('cách làm của lệnh sửa làm được việc sửa', 'sua' in a.get('media/chon')[1]['skill'][x['lenh'][0]['skill']]['viec'], x['lenh'][0])
    ko('chưa có bản mới thì không duyệt bản cũ', ql.post('media/kq/duyet', id=k, nguon=NGUON), (409,))
    if r[1]['tt'] == 'cho_duyet_chi':
        ql.post('media/lenh/duyet_chi', id=r[1]['id'], dong_y=True, tran_chi=1000)
    a.post('media/kq', id=v, link=LINK.format(2))
    k = xem()['kq'][0]['id']

    # Duyệt
    for ten, n in (('thiếu nguồn nhạc', {**NGUON, 'nhac': ''}), ('nguồn lạ', {**NGUON, 'hinh': 'chep_doi_thu'}), ('hình AI mà không gắn nhãn', {**NGUON, 'hinh': 'ai'}), ('chưa xác nhận số liệu thật', {**NGUON, 'that': False})):
        ko(f'chưa duyệt được: {ten}', ql.post('media/kq/duyet', id=k, nguon=n), (400,))
    ko('chưa duyệt thì chưa nhập số', a.post('media/kq/so', id=k, xem=10), (409,))
    ko('chưa duyệt thì chưa vào lịch đăng', ql.post('media/kq/lich', id=k, kenh=[1]), (409,))
    ok('duyệt video', ql.post('media/kq/duyet', id=k, nguon=NGUON)[0] == 200 and xem()['bai']['buoc'] == 5)
    ok('rút lời duyệt rồi duyệt lại được', ql.post('media/kq/mo_lai', id=k)[0] == 200 and xem()['bai']['buoc'] == 4 and ql.post('media/kq/duyet', id=k, nguon=NGUON)[0] == 200)

    # Lịch đăng
    ko('chưa mở màn lịch nội dung thì không đưa vào lịch', a.post('media/kq/lich', id=k, kenh=[1]), (403,))
    bang = 'dv_bai' if dv else 'mkt_bai'
    kenh = []
    if not dv:
        t.sql("INSERT INTO mkt_kenh(ten,nen) VALUES('Kênh thử media','tiktok')")
        kenh = [c['id'] for c in ql.get('media/kq/kenh')[1]['ds'] if c['ten'] == 'Kênh thử media']
        ko('chưa chọn kênh thì báo', ql.post('media/kq/lich', id=k, kenh=[]), (400,))
        ko('kênh bịa bị chặn', ql.post('media/kq/lich', id=k, kenh=[999999]), (400,))
    r = ql.post('media/kq/lich', id=k, kenh=kenh, gio='19:00', caption='Nhắn tin để được tư vấn')
    ok('đưa vào lịch đăng', r[0] == 200 and t.sql(f'SELECT COUNT(*) FROM {bang} WHERE id=?', r[1]['bai'])[0][0] == 1, r)
    ok('bấm hai lần vẫn một bài', ql.post('media/kq/lich', id=k, kenh=kenh, gio='20:00')[1].get('bai') == r[1]['bai'])
    ko('đã vào lịch thì không rút lời duyệt', ql.post('media/kq/mo_lai', id=k), (409,))

    # Nhập số
    for ten, s in (('thiếu lượt xem', {}), ('bấm nhiều hơn xem', dict(xem=10, bam=20)), ('xem hết nhiều hơn còn xem', dict(xem=10, giu3=20, xem_het=30)), ('phần trăm quá 100', dict(xem=10, giu3=130)), ('số âm', dict(xem=-5))):
        ko(f'số sai bị chặn: {ten}', a.post('media/kq/so', id=k, **s), (400,))
    ok('nhập số, ô trống giữ là chưa có', a.post('media/kq/so', id=k, xem='1.200', giu3='41,5', xem_het='12', tin='9')[0] == 200 and xem()['bai']['buoc'] == 6 and xem()['kq'][0]['don'] is None and xem()['kq'][0]['xem'] == 1200, xem()['kq'][0])
    d = a.get('media/kq')[1]
    ok('tab Kết quả có video và số', d['dem']['co_so'] == 1 and d['ds'][0]['xem'] == 1200 and d['thang']['so'] == 1, d['dem'])
    ok('một video thì nói chưa đủ để kết luận', d['thang']['dang'] and all(not r_['du'] for r_ in d['thang']['dang']), d['thang'])
    ok('video đã có số rời khỏi bảng', all(c['id'] != v for cot in a.get('media/bang')[1]['cot'] for c in cot['ds']))
    for ma in ('999999', '-1', 'abc'):
        ko(f'mã phiên bản bịa {ma}', a.post('media/kq/so', id=ma, xem=1))
