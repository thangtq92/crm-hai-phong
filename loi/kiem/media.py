"""Phòng Media: từ mẫu tới hàng đợi, quyền từng vai, video không phải của mình, link độc, chi chưa duyệt, dữ liệu mẫu. Chạy cho cả bán lẻ và Dịch vụ."""
import base64
import datetime as dt
import io
import json
import os
import zipfile

from kiem.anh import png
from kiem.dich_vu import ng


def kiem(t):
    ok, ql, a, b, la = t.ok, t.ql, t.s1, t.s2, t.la

    def ko(ten, kq, ma=(400, 403, 404, 409)):
        ok(ten, kq[0] in ma and isinstance(kq[1], dict) and kq[1].get('loi') and 'Traceback' not in str(kq[1]), kq)

    # ---------- Quyền ----------
    ko('chưa đăng nhập thì không đọc được', la.get('media/bang'), (401, 403))
    ko('vai đang có không tự được mở màn', a.get('media/bang'), (403,))
    ko('vai đang có không ghi được', a.post('media/mau', loai='kich_ban', loi='Câu một.\nCâu hai.'), (403,))
    vai = ql.get('vai_tro')
    r = ql.post('vai_tro/luu', ten='Người làm media', mo_ta='', quyen=['phong-media', 'media_ghi', 'ghi'])
    ok('tạo được vai làm media', r[0] == 200, (r, str(vai[1])[:200]))
    ma = r[1].get('id') or t.sql("SELECT id FROM vai_tro WHERE ten='Người làm media'")[0][0]
    for i, u in ((t.id1, 'sale1'), (t.id2, 'sale2')):
        t.sql('UPDATE users SET role=? WHERE id=?', ma, i)
    ok('được tick thì mở được', a.get('media/bang')[0] == 200, a.get('media/bang'))

    # ---------- Mẫu ----------
    st, m = a.post('media/mau', loai='link', link='https://www.tiktok.com/@abc/video/7300000000000000001?is_from_webapp=1', cua='doi_thu', doi_thu='Bên A', loi='Bạn có hay gặp chuyện này không?\nMình đổi sang cách này.\nNhắn tin để được tư vấn.')
    ok('dán link và lời mẫu', st == 200 and m['id'], m)
    d = a.get('media/mau/xem', id=m['id'])[1]
    ok('tách được chặng của lời mẫu', len(d['chang']) == 3 and all(c['ten_chang'] for c in d['chang']), d['chang'])
    ko('cùng video dán lại thì báo trùng', a.post('media/mau', loai='link', link='https://www.tiktok.com/@abc/video/7300000000000000001', cua='doi_thu'), (409,))
    for link in ('javascript:alert(1)', 'data:text/html,x', 'file:///c:/x', 'https://a b.com/x', 'https://u:p@evil.com/x', '//evil.com', 'https://x.com/"><script>'):
        ko(f'link độc bị chặn: {link[:18]}', a.post('media/mau', loai='link', link=link, cua='doi_thu'), (400,))
    ko('người khác không sửa được mẫu', b.post('media/mau', id=m['id'], loai='link', cua='minh', loi='x'), (403,))
    ko('ảnh ngoài kho không đọc được', a.get('media/anh', ma='../../t.db'))

    # ---------- Đề bài, gợi ý ----------
    han = ng(20)
    ko('hạn đã qua bị chặn', a.post('media/bai', ten='Video thử', han=ng(-1)), (400,))
    ko('kênh lạ bị chặn', a.post('media/bai', ten='Video thử', kenh='khong-co'), (400,))
    v = a.post('media/bai', ten='Video thử')[1]['id']
    ko('đề bài thiếu thì chưa dựng kịch bản', a.post('media/kb/tao', id=v, kieu='khung'), (400,))
    de = dict(san_pham='Gói thử', muc_tieu='tin_nhan', khach='Người 30 tuổi', noi_dau='Làm mãi chưa xong', thong_diep='Làm gọn trong một buổi', bang_chung='Hình quay thật', kenh='tiktok', giay=30, han=han, tran_chi='0', nguyen_lieu=[c[0] for c in a.get('media/chon')[1]['nguyen_lieu']])
    ok('bỏ dở vẫn lưu nháp, điền nốt sau', a.post('media/bai', id=v, mau=[m['id']], **de)[0] == 200)
    x = a.get('media/bai', id=v)[1]
    ok('đề bài đủ, có mẫu tham chiếu, khổ tự chọn theo kênh', not x['bai']['thieu'] and x['mau'][0]['id'] == m['id'] and x['bai']['kho'] == '9:16', x['bai'])
    ko('gửi bản cũ thì không ghi đè', a.post('media/bai', id=v, v=1, ten='Đè'), (409,))
    g = a.get('media/bai/goi_y', id=v)[1]['ds']
    ok('gợi ý xếp theo điểm, có lý do', 1 <= len(g) <= 5 and [s['diem'] for s in g] == sorted((s['diem'] for s in g), reverse=True) and all(s['ly_do'] for s in g), g)
    skill = a.get('media/chon')[1]['skill']
    ok('gợi ý nào cũng có cách đứng ra dựng', all('dung' in skill[s['skill_dung']]['viec'] for s in g), g)
    re = next(s for s in g if not skill[s['skill_dung']]['ton_tien'])
    a.post('media/bai', id=v, dang=re['dang'], skill=re['skill_dung'])

    # ---------- Kế hoạch ----------
    x = a.get('media/bai', id=v)[1]
    ok('kế hoạch tính lùi, bước cuối không quá hạn', len(x['ke']) >= 5 and x['ke'][-1]['den'] <= han and all(k['tu'] <= k['den'] for k in x['ke']), x['ke'])
    ok('có câu nói kịp hay không', x['ke_tt'] and isinstance(x['ke_tt']['cau'], list), x['ke_tt'])
    ok('giao được một bước', a.post('media/ke/giao', id=v, thu_tu=0, nguoi_id=t.id2)[0] == 200 and a.get('media/bai', id=v)[1]['ke'][0]['nguoi_id'] == t.id2)
    ok('màn Kế hoạch có video này', any(k['id'] == v and k['ke'] for k in a.get('media/dong')[1]['ds']))

    # ---------- Kịch bản ----------
    ok('dựng khung kịch bản', a.post('media/kb/tao', id=v, kieu='khung')[0] == 200)
    x = a.get('media/bai', id=v)[1]
    k = x['kb'][0]
    ok('khung đủ thời lượng, lời điền sẵn lấy từ đề bài', x['bai']['buoc'] == 1 and k['canh'][-1]['den'] == 30 and any(c['loi'] == de['thong_diep'] or c['loi'] == de['noi_dau'] for c in k['canh']), k['canh'])
    canh = [{**c, 'loi': 'Xem thử nhé.', 'hinh': 'Quay cận', 'chu': 'Xem thử'} for c in k['canh']]
    canh[0].update(loi='Bạn làm mãi chưa xong phải không?', chu='Làm mãi chưa xong?')
    canh[-1].update(loi='Nhắn tin để được tư vấn.', chu='Nhắn tin ngay')
    ko('cảnh chồng nhau bị chặn', a.post('media/kb/luu', id=k['id'], canh=[{**canh[0], 'tu': 0, 'den': 9}, {**canh[1], 'tu': 3, 'den': 12}]), (400,))
    ko('người ngoài không sửa được kịch bản', la.post('media/kb/luu', id=k['id'], canh=canh), (401, 403))
    r = a.post('media/kb/luu', id=k['id'], v=k['v'], canh=canh)
    ok('lưu xong chấm lại', r[0] == 200 and isinstance(r[1]['diem'], int), r)
    ok('chép được lệnh viết kịch bản, có dữ liệu đề bài', 'Làm gọn trong một buổi' in a.get('media/kb/lenh', id=v)[1]['chu'])
    ko('dán chữ linh tinh thì báo rõ', a.post('media/dan', viec='kich_ban', id=v, chu='xin chào'), (400,))
    tra = {'ban': [{'ten': 'Hỏi thẳng', 'canh': [{kk: c[kk] for kk in ('tu', 'den', 'vai', 'hinh', 'loi', 'chu', 'am', 'lieu')} for c in canh]}], 'luu_y': [], 'can_hoi': []}
    r = a.post('media/dan', viec='kich_ban', id=v, chu='Kết quả:\n```json\n' + json.dumps(tra, ensure_ascii=False) + '\n```')
    ok('dán kết quả từ Claude thành bản mới', r[0] == 200 and len(a.get('media/bai', id=v)[1]['kb']) == 2, r)
    ko('người làm không tự duyệt được', a.post('media/kb/duyet', id=k['id'], dong_y=True), (403,))
    r = a.post('media/kb/gui', id=v)
    ok('gửi duyệt', r[0] == 200 and a.get('media/bai', id=v)[1]['bai']['buoc'] == 2, (r, [y['loi'] for y in a.get('media/bai', id=v)[1]['kb']]))
    ko('trả lại phải ghi lý do', ql.post('media/kb/duyet', id=k['id'], ly_do=''), (400,))
    ko('chưa duyệt thì chưa vào hàng đợi', a.post('media/lenh', id=v), (409,))
    r = ql.post('media/kb/duyet', id=k['id'], dong_y=True)
    ok('quản lý duyệt', r[0] == 200 and a.get('media/bai', id=v)[1]['bai']['buoc'] == 3, r)

    # ---------- Hàng đợi ----------
    r = a.post('media/lenh', id=v)
    ok('đưa vào hàng đợi, có lệnh để chép', r[0] == 200 and r[1]['tt'] == 'dang_lam' and 'Xem thử nhé' in r[1]['chu'], str(r)[:300])
    ko('không tạo trùng lệnh đang chờ', a.post('media/lenh', id=v, tran_chi=1), (409,))
    ko('trạm dựng chưa mở', a.post('media/lenh', id=v, cach='tram'), (400,))
    l = a.get('media/bai', id=v)[1]['lenh'][0]
    ok('hàng đợi ghi đúng tên cách dựng', l['skill'] == re['skill_dung'] and l['ten_skill'] == skill[re['skill_dung']]['ten'], l)
    ok('chép lại được lệnh', a.get('media/lenh/chu', id=l['id'])[1]['chu'] == r[1]['chu'])
    ok('ô đếm trong hàng đợi tăng', a.get('media/bang')[1]['o']['tram'] == 1, a.get('media/bang')[1]['o'])
    a.post('media/lenh/huy', id=l['id'])
    ton = next((s for s, y in a.get('media/chon')[1]['skill'].items() if y['ton_tien'] and 'dung' in y['viec']), None)
    if ton:
        r = a.post('media/lenh', id=v, skill=ton, tran_chi='500.000')
        ok('cách làm tốn tiền phải chờ duyệt chi, người tạo chưa thấy lệnh', r[1].get('tt') == 'cho_duyet_chi' and 'chu' not in r[1], r)
        ko('chưa duyệt chi thì không chép được lệnh', a.get('media/lenh/chu', id=r[1]['id']), (403,))
        ko('người làm không tự duyệt chi', a.post('media/lenh/duyet_chi', id=r[1]['id'], dong_y=True, tran_chi=1), (403,))
        ko('duyệt chi phải có mức', ql.post('media/lenh/duyet_chi', id=r[1]['id'], dong_y=True), (400,))
        ok('duyệt chi xong thì chép được', ql.post('media/lenh/duyet_chi', id=r[1]['id'], dong_y=True, tran_chi='400000')[0] == 200 and a.get('media/lenh/chu', id=r[1]['id'])[0] == 200)

    # ---------- Nhận video, duyệt, lịch đăng, nhập số ----------
    if not ton:
        a.post('media/lenh', id=v)
    kiem_video(t, v, ko, _dv())

    # ---------- Tệp lời ----------
    kiem_tep_loi(t, ko)

    # ---------- Bản ghi của người khác, mã bịa ----------
    v2 = ql.post('media/bai', ten='Video của quản lý')[1]['id']
    ko('không sửa được video của người khác', a.post('media/bai', id=v2, ten='Đổi'), (403, 404))
    ko('không bỏ được video của người khác', a.post('media/bai/bo', id=v2), (403, 404))
    for d_ in ('999999', '-1', 'abc', "1 OR 1=1"):
        ko(f'mã bịa {d_}', a.get('media/bai', id=d_))
    ok('tìm không dấu', any(y['id'] == v2 for c in ql.get('media/bang', q='cua quan ly')[1]['cot'] for y in c['ds']))
    ok('bỏ video thì biến khỏi bảng', ql.post('media/bai/bo', id=v2)[0] == 200 and ql.get('media/bai', id=v2)[0] == 404)

    # ---------- Dữ liệu mẫu ----------
    ko('người làm không thêm dữ liệu mẫu', a.post('media/mau_thu'), (403,))
    n = ql.post('media/mau_thu')[1]
    d = ql.get('media/bang')[1]
    ok('bộ mẫu trải đủ sáu cột và có video đã có số', n['so'] == 15 and all(any(y['mau'] for y in c['ds']) for c in d['cot']) and len(d['cot']) == 6, (n, [c['so'] for c in d['cot']]))
    k = ql.get('media/kq')[1]
    ok('số mẫu không trộn với số thật', k['dem']['co_so'] == 7 and k['thang']['so'] == 1 and not k['thang']['mau'], (k['dem'], k['thang']['so']))
    ok('kịch bản mẫu đạt, không còn lỗi đỏ', t.sql('SELECT COUNT(*) FROM md_kb k JOIN md_bai b ON b.id=k.bai_id WHERE b.mau=1 AND k.dat=0')[0][0] == 0, t.sql('SELECT k.loi FROM md_kb k JOIN md_bai b ON b.id=k.bai_id WHERE b.mau=1 AND k.dat=0')[:2])
    ok('thêm mẫu lần hai không nhân đôi', ql.post('media/mau_thu')[1]['so'] == 0 or ql.get('media/bang')[1]['o']['tong'] == d['o']['tong'])
    ql.post('media/mau_thu', xoa=True)
    ok('xóa mẫu sạch, giữ video thật', t.sql('SELECT COUNT(*) FROM md_bai WHERE mau=1')[0][0] == 0 and t.sql('SELECT COUNT(*) FROM md_kb WHERE bai_id NOT IN(SELECT id FROM md_bai)')[0][0] == 0 and a.get('media/bai', id=v)[0] == 200)
    ok('ngày trong bài kiểm hợp lệ', dt.date.fromisoformat(han) > dt.date.today())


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
    r = ql.post('media/kq/duyet', id=k, nguon={**NGUON, 'ai': ''})
    ok('câu báo thiếu giữ nguyên chữ AI', r[0] == 400 and 'AI tạo' in r[1]['loi'], r)
    ko('chưa duyệt thì chưa nhập số', a.post('media/kq/so', id=k, xem=10), (409,))
    ko('chưa duyệt thì chưa vào lịch đăng', ql.post('media/kq/lich', id=k, kenh=[1]), (409,))
    ok('duyệt video', ql.post('media/kq/duyet', id=k, nguon=NGUON)[0] == 200 and xem()['bai']['buoc'] == 5)
    r = a.post('media/lenh', id=v)
    ko('video đã duyệt thì không tạo lệnh làm lại', r, (409,))
    ok('bước và lời duyệt còn nguyên', 'Rút lời duyệt' in str(r[1].get('loi')) and xem()['bai']['buoc'] == 5 and xem()['kq'][0]['tt'] == 1, (r, xem()['bai']['buoc']))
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


SRT = '1\r\n00:00:00,000 --> 00:00:02,500\r\nBạn có hay quên việc không?\r\n\r\n2\r\n00:00:02,500 --> 00:00:06,000\r\n<i>Mình ghi lại một lần là xong.</i>\r\n\r\n3\r\n00:00:06,000 --> 00:00:09,000\r\nNhắn tin để được tư vấn.\r\n'


def kiem_tep_loi(t, ko):
    ok, a = t.ok, t.s1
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
    ko('tệp .srt chỉ có mốc giờ, không có lời, thì báo rõ', gui(a, b'1\n00:00:01,000 --> 00:00:02,000\n\n'), (400,))
    ko('tệp quá lớn bị chặn', gui(a, b'a ' * 1_100_000), (400, 413))
    dai = gui(a, SRT.encode(), 'x.txt')[1]['chu']
    r = a.post('media/mau', loai='kich_ban', cua='doi_thu', ten='Mẫu từ tệp lời', loi=dai)
    ok('chữ từ tệp lưu được thành mẫu, tách được chặng', r[0] == 200 and a.get('media/mau/xem', id=r[1]['id'])[1]['chang'], r)
    ko('người không có quyền Media không gửi được tệp', t.la.goi('POST', '/api/media/mau/tep?ten=x.srt', raw=SRT.encode()) if t.la else (403, {}), (401, 403))


def _dv():
    with open(os.path.join(os.path.dirname(__file__), '..', '..', 'du_an', os.environ.get('KIEM_DU_AN', '_mau'), 'du_an.json'), encoding='utf-8') as f:
        return json.load(f).get('loai') == 'dich_vu'


kiem.dich_vu = True
kiem.vai = 'nv' if _dv() else 'sale'
