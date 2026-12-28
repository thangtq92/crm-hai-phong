"""Phòng Media, phần thêm sau: soi video và tệp lời, làm cả loạt, khóa trạm dựng. media.py gọi. Đường trạm đi trọn qua Trung tâm thì kiểm ở trung_tam/kiem/media_kiem.py."""
import base64
import io
import json
import zipfile

from kiem.anh import png
from kiem.dich_vu import ng

SRT = '1\r\n00:00:00,000 --> 00:00:02,500\r\nBạn có hay quên việc không?\r\n\r\n2\r\n00:00:02,500 --> 00:00:06,000\r\n<i>Mình ghi lại một lần là xong.</i>\r\n\r\n3\r\n00:00:06,000 --> 00:00:09,000\r\nNhắn tin để được tư vấn.\r\n'


def _anh(mau):
    return 'data:image/png;base64,' + base64.b64encode(png(mau)).decode()


def kiem_soi(t, ko):
    """Tệp lời đọc rồi bỏ; số đo và khung hình do trình duyệt gửi lên thì máy chủ vẫn kiểm từng ô."""
    ok, ql, a, b = t.ok, t.ql, t.s1, t.s2
    gui = lambda n, d, ten='loi.srt': n.goi('POST', f'/api/media/mau/tep?ten={ten}', raw=d)  # noqa: E731
    r = gui(a, SRT.encode('utf-8-sig'))
    ok('đọc tệp .srt, bỏ mốc giờ và thẻ', r[0] == 200 and r[1]['cau'] == 3 and '-->' not in r[1]['chu'] and '<i>' not in r[1]['chu'] and 'ghi lại một lần' in r[1]['chu'], r)
    ok('đọc tệp .txt', gui(a, 'Câu một.\nCâu hai.'.encode())[1]['cau'] == 2)
    n = io.BytesIO()
    with zipfile.ZipFile(n, 'w') as z:
        z.writestr('word/document.xml', '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Lời trong Word.</w:t></w:r></w:p></w:body></w:document>')
    ok('đọc tệp .docx', 'Lời trong Word' in str(gui(a, n.getvalue())[1]))
    ko('tệp nhị phân bị chặn', gui(a, b'\x00\x01\x02' * 500), (400,))
    ko('tệp trống bị chặn', gui(a, b''), (400,))
    ko('tệp quá lớn bị chặn', gui(a, b'a ' * 1_100_000), (400, 413))
    do = {'giay': 12.4, 'rong': 720, 'cao': 1280, 'cat': [2.1, 5.0, 8.75], 'am': [10, 40, 0], 'lang': [[5.2, 6.4]], 'thua': False}
    khung = [{'giay': 0.4, 'anh': _anh((9, 9, 9))}, {'giay': 6, 'anh': _anh((20, 90, 200))}]
    ko('chưa soi thì chưa lưu được mẫu loại tệp', a.post('media/mau', loai='tep', cua='tham_khao', ten='Trống'), (400,))
    r = a.post('media/mau', loai='tep', cua='doi_thu', ten='Mẫu soi trên máy', do=do, khung=khung)
    x = a.get('media/mau/xem', id=r[1].get('id'))[1]
    ok('lưu số đo và khung hình', r[0] == 200 and x['giay'] == 12.4 and x['so_canh'] == 4 and x['do']['cat'] == do['cat'] and len(x['khung']) == 2 and x['kho'] == '9:16', (r, x))
    ok('khung hình đọc lại được', a.get('media/anh', ma=x['khung'][0]['ma'])[0] == 200)
    for ten, d_ in (('thời lượng âm', {**do, 'giay': -1}), ('mốc cắt là chữ', {**do, 'cat': ['x']}), ('mốc cắt ngoài video', {**do, 'cat': [99]}), ('không phải bảng', 'x')):
        ko(f'số đo sai bị chặn: {ten}', a.post('media/mau', loai='tep', cua='tham_khao', ten='Sai ' + ten, do=d_, khung=[]), (400,))
    ko('khung hình giả bị chặn', a.post('media/mau', loai='tep', cua='tham_khao', ten='Ảnh giả', do=do, khung=[{'giay': 1, 'anh': base64.b64encode(b'<svg/>').decode()}]), (400,))
    ko('quá nhiều khung hình bị chặn', a.post('media/mau', loai='tep', cua='tham_khao', ten='Nhiều ảnh', do=do, khung=khung * 7), (400,))
    ql.post('media/mau/bo', id=r[1]['id'])
    ok('bỏ mẫu thì người khác không mở lại được', b.get('media/mau/xem', id=r[1]['id'])[0] == 404)


def kiem_loat(t, de, ko):
    """de: đề bài đủ ý. Lập loạt không được nửa vời: sai một ô là không có video nào sinh ra."""
    ok, ql, a, b = t.ok, t.ql, t.s1, t.s2
    dem = lambda: t.sql('SELECT COUNT(*) FROM md_bai WHERE bo=0')[0][0]  # noqa: E731
    v = a.post('media/bai', ten='Loạt thử', **de)[1]['id']
    ko('chưa chọn dạng thì chưa lập loạt', a.post('media/loat', id=v, so_ban=4, han=ng(40)), (400,))
    g = a.get('media/bai/goi_y', id=v)[1]['ds'][0]
    a.post('media/bai', id=v, dang=g['dang'], skill=g['skill_dung'])
    r = a.get('media/loat/thu', id=v, so_ban=4, nhip=3, han=ng(40))
    truoc = dem()
    ok('xem trước lịch của loạt, chưa ghi gì', r[0] == 200 and r[1]['kip'] and len(r[1]['ngay']) == 4 and r[1]['ngay'] == sorted(r[1]['ngay']) and r[1]['ngay'][-1] <= ng(40), r)
    ok('hạn gấp thì nói thẳng là không kịp', a.get('media/loat/thu', id=v, so_ban=20, nhip=7, han=ng(3))[1]['kip'] is False)
    for ten, b_ in (('một video', dict(so_ban=1)), ('quá nhiều', dict(so_ban=31)), ('hạn đã qua', dict(han=ng(-1))), ('hạn quá xa', dict(han=ng(500))), ('nhiều ý hơn video', dict(so_ban=2, y='a\nb\nc')), ('người lạ', dict(nguoi={'viet': 999999}))):
        ko(f'loạt sai bị chặn: {ten}', a.post('media/loat', **{**dict(id=v, so_ban=4, nhip=3, han=ng(40)), **b_}), (400,))
    ko('không lập loạt từ video của người khác', b.post('media/loat', id=v, so_ban=4, han=ng(40)), (403, 404))
    ok('sai thì không sinh video nào', dem() == truoc, (dem(), truoc))
    r = a.post('media/loat', id=v, so_ban=4, nhip=3, han=ng(40), y='Ý thứ nhất\nÝ thứ hai', nguoi={'viet': t.id1, 'dung': t.id2})
    ds = t.sql('SELECT id,loat_so,ten,thong_diep,han,buoc,giu_id FROM md_bai WHERE loat_id=? ORDER BY loat_so', v)
    ok('lập loạt: đủ số, đánh số liền nhau, đều sang bước Kịch bản', r[0] == 200 and r[1]['so'] == 4 and [d[1] for d in ds] == [1, 2, 3, 4] and all(d[5] == 1 for d in ds) and dem() == truoc + 3, (r, ds))
    ok('mỗi video một ý, hết ý thì giữ thông điệp chung', ds[0][3] == 'Ý thứ nhất' and ds[1][3] == 'Ý thứ hai' and ds[3][3] == de['thong_diep'], ds)
    k = a.get('media/bai', id=ds[2][0])[1]
    ok('video trong loạt có kế hoạch riêng, giao đúng vai', k['ke'][-1]['den'] == ds[2][4] and {s['nguoi_id'] for s in k['ke'] if s['vai'] == 'dung'} == {t.id2} and k['loat_tong'] == 4, k['ke'])
    ok('lọc bảng theo loạt', sum(c['so'] for c in a.get('media/bang', loat=v)[1]['cot']) == 4)
    ko('đã thuộc loạt thì không lập loạt nữa', a.post('media/loat', id=ds[1][0], so_ban=3, han=ng(40)), (409,))
    ql.post('media/bai/bo', id=ds[3][0])
    ok('bỏ một video trong loạt, các video khác còn nguyên', a.get('media/bai', id=v)[1]['loat_tong'] == 3)


def kiem_khoa_tram(t, ko):
    ok, ql, a = t.ok, t.ql, t.s1
    ko('người làm không xem được khóa trạm', a.get('media/tram'), (403,))
    ko('người làm không tạo được khóa trạm', a.post('media/tram/tao', ten='Máy lạ'), (403,))
    ko('tạo khóa phải đặt tên máy', ql.post('media/tram/tao', ten=' '), (400,))
    r = ql.post('media/tram/tao', ten='Máy thử')
    khoa = r[1]['khoa']
    ds = ql.get('media/tram')[1]['ds']
    ok('khóa chỉ hiện lúc tạo, sau đó chỉ còn bốn ký tự cuối', r[0] == 200 and khoa.startswith('hpt_') and khoa not in json.dumps(ds) and ds[0]['duoi'] == khoa[-4:], ds)
    ok('máy chủ chỉ giữ băm, nhật ký không có khóa', all(khoa not in str(t.sql(f'SELECT * FROM {b}')) for b in ('md_tram', 'nhat_ky', 'md_nk')))
    ok('thu hồi khóa', ql.post('media/tram/thu_hoi', id=r[1]['id'])[0] == 200 and ql.get('media/tram')[1]['ds'][0]['thu_hoi'])
    ko('thu hồi hai lần thì báo', ql.post('media/tram/thu_hoi', id=r[1]['id']), (409,))
    for _ in range(10):
        ql.post('media/tram/tao', ten='Máy')
    ko('không mở quá mười khóa cùng lúc', ql.post('media/tram/tao', ten='Máy thừa'), (400,))
    for d in ql.get('media/tram')[1]['ds']:
        if not d['thu_hoi']:
            ql.post('media/tram/thu_hoi', id=d['id'])
