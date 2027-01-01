"""Trung tâm giao việc sang Trợ lý chuyên môn qua /noi-bo/dv/tro-ly: quyền người đứng tên, gửi lại, gửi song song, đổi đề, thiếu ô, chưa có vai, quá trần, ba loại việc, trạng thái.
Đường nội bộ không qua @route nên mọi phép sai quyền phải chứng minh là không có lượt nào được tạo."""
import base64
import hashlib
import hmac
import json
import os
import threading
import time
from urllib.parse import urlencode

from kiem.dich_vu import sua_khai
from kiem.dv_tc_chuoi import doi, san, sk

P = '/noi-bo/dv/tro-ly'


def kiem(t):
    ok, khoa = t.ok, os.urandom(32)
    g = san(t, sk('viet-le', ('chu_de', 'Chủ đề', True)), sk('media-bien-kich', ('canh', 'Bối cảnh quay', True)), sk('media-lam-anh'), sk('tho-soat'), sk('mkt-tat'))
    t.ql.post('dv/tc/skill', ma='mkt-tat', bat=False)
    r = t.ql.post('vai_tro/luu', ten='Không lịch', mo_ta='', quyen=['ghi', 'ke-hoach'])[1]
    la = t.ql.post('nhan_vien/luu', name='khong lich', username='khonglich', role=r.get('id'), active=True, password=t.mk)[1]['id']
    r = t.ql.post('vai_tro/luu', ten='Chỉ xem lịch', mo_ta='', quyen=['lich-noi-dung'])[1]
    xem = t.ql.post('nhan_vien/luu', name='chi xem', username='chixem', role=r.get('id'), active=True, password=t.mk)[1]['id']
    r = t.ql.post('vai_tro/luu', ten='Viết không media', mo_ta='', quyen=['lich-noi-dung', 'ghi'])[1]
    viet = t.ql.post('nhan_vien/luu', name='viet bai', username='vietbai', role=r.get('id'), active=True, password=t.mk)[1]['id']
    ql = t.ql.get('me')[1]['user']['id']
    t.mo_lai(CRM_DU_AN=t.du_an, CRM_KHOA=khoa.hex(), CLAUDE_GOC=g.goc, OPENAI_GOC=g.goc, GEMINI_GOC=g.goc)

    def goi(m, p, body=None, **them):
        nd = base64.urlsafe_b64encode(json.dumps(dict(n=ql, m=m, p=p, h=time.time() + 60, ip='127.0.0.1', **them)).encode()).decode().rstrip('=')
        return type(t.ql)(t.port).goi(m, p, body, dau={'X-HP-Danh-Tinh': nd + '.' + hmac.new(khoa, nd.encode(), hashlib.sha256).hexdigest()})
    mo = lambda **b: goi('POST', P, {**dict(nguoi_id=ql, ma_gui='yc-1', skill='mkt-truong', de='Viết bài về cầu trục', o={'chu_de': 'Cầu trục', 'kenh': 'Facebook'}, chuoi=True), **b}, nb=1)  # noqa: E731
    hoi = lambda *ma: goi('GET', P + '?' + urlencode({'ma_gui': ','.join(ma)}), nb=1)  # noqa: E731
    dem = lambda: t.sql('SELECT (SELECT COUNT(*) FROM dv_tc_luot),(SELECT COUNT(*) FROM dv_tc_chuoi),(SELECT COUNT(*) FROM dv_tc_yc),(SELECT COUNT(*) FROM md_bai WHERE mau=0),(SELECT COUNT(*) FROM dv_ap)')[0]  # noqa: E731

    def ko(ten, kq, ma, chu=''):
        ok(ten, kq[0] == ma and isinstance(kq[1], dict) and chu in kq[1].get('loi', '') and kq[1]['loi'] and 'Traceback' not in kq[1]['loi'] and dem() == nay, (kq, dem(), nay))
    try:
        nay = dem()
        # ---------- Sai quyền, dữ liệu hỏng: không có lượt nào ----------
        ko('người đăng nhập bình thường không gọi được đường nội bộ', goi('POST', P, dict(ma_gui='yc-1')), 404)
        ok('không có chữ ký thì không thấy đường nào', t.la.goi('POST', P, {})[0] in (401, 404) and t.la.goi('GET', P + '?ma_gui=yc-1')[0] in (401, 404))
        ko('thiếu quyền Lịch nội dung', mo(nguoi_id=la), 403)
        ko('chỉ được xem, không được ghi', mo(nguoi_id=xem), 403)
        ko('không có trong dự án', mo(nguoi_id=987654), 403)
        ko('việc video cần thêm quyền ghi Media', mo(nguoi_id=viet, skill='media-bien-kich', o={'canh': 'x'}, chuoi=False), 403)
        t.sql('UPDATE users SET active=0 WHERE id=?', viet)
        ko('người đã nghỉ', mo(nguoi_id=viet), 403)
        t.sql('UPDATE users SET active=1 WHERE id=?', viet)
        ko('dự án chưa có vai', mo(skill='mkt-chua-co'), 404, 'Nhập gói')
        ko('vai đang tắt', mo(skill='mkt-tat'), 404)
        kq = mo(o={})
        ko('thiếu ô bắt buộc', kq, 400, 'Chủ đề')
        ok('trả tên từng ô thiếu', kq[1].get('thieu') == ['Chủ đề'], kq)
        for ten, b in (('mã gửi sai dạng', dict(ma_gui="yc-1' OR 1=1")), ('mã gửi là số', dict(ma_gui=1)), ('đề bài trống', dict(de='  ')), ('đề bài quá dài', dict(de='a' * 4001)), ('ô không phải chữ', dict(o={'chu_de': ['x']})), ('ô là danh sách', dict(o=['x'])), ('ô lạ', dict(o={'chu_de': 'x', 'la': 'y'})),
                       ('chuoi không phải đúng sai', dict(chuoi='true')), ('mã người là chữ', dict(nguoi_id='1 OR 1=1')), ('mã vai lạ', dict(skill={'a': 1}))):
            ko(f'dữ liệu hỏng: {ten}', mo(**b), 400)

        # ---------- Chống trùng ----------
        kq = []
        ds = [threading.Thread(target=lambda: kq.append(mo())) for _ in range(6)]
        [x.start() for x in ds], [x.join() for x in ds]
        d = kq[0][1]
        ok('sáu lần gọi song song cùng mã: đúng một chuỗi, mọi câu trả lời như nhau', all(x == kq[0] and x[0] == 200 for x in kq) and t.sql('SELECT COUNT(*) FROM dv_tc_chuoi') == [(1,)] and t.sql('SELECT COUNT(*) FROM dv_tc_yc') == [(1,)], kq)
        ok('trả đủ trường đã chốt', set(d) == {'id', 'loai', 'duong', 'cong', 'chuoi'} and d['loai'] == 'luot' and d['duong'] == f"#tro-ly-cm?id={d['id']}" and d['cong'] == 'api' and d['chuoi'] > 0, d)
        x = doi(lambda: hoi('yc-1')[1]['ds'], lambda v: v[0]['tt'] == 'cho_duyet')
        ok('trạng thái: tới cổng 1, chờ duyệt, đếm đúng bước', x[0]['tt'] == 'cho_duyet' and (x[0]['buoc'], x[0]['tong_buoc'], x[0]['xong_buoc']) == ('Chiến lược', 4, 1) and x[0]['id'] != d['id'] and 'Duyệt kế hoạch' in x[0]['ly'], x)
        nay = dem()
        ok('mất mạng rồi gửi lại: trả đúng bản ghi cũ', mo() == kq[0] and dem() == nay)
        ko('cùng mã mà đổi đề', mo(de='Viết bài khác'), 409)
        ko('cùng mã mà người khác đứng tên', mo(nguoi_id=viet), 409)
        ko('thiếu quyền thì 403, không lộ là mã đã mở', mo(nguoi_id=la), 403)
        ko('thiếu quyền, đổi đề cũng chỉ thấy 403', mo(nguoi_id=la, de='Khác'), 403)
        ko('cùng mã mà đổi ô', mo(o={'chu_de': 'Khác'}), 409)

        # ---------- Ba loại việc ----------
        r = mo(ma_gui='yc-2', skill='viet-le', o={'chu_de': 'x'})
        ok('vai không thuộc chuỗi thì chạy một lượt', r[0] == 200 and r[1]['chuoi'] == 0 and r[1]['loai'] == 'luot', r)
        r = mo(ma_gui='yc-3', skill='media-bien-kich', o={'canh': 'Ở xưởng'}, chuoi=False, de='Video giới thiệu xưởng\nQuay thật')
        b = t.sql('SELECT ten,boi FROM md_bai ORDER BY id DESC LIMIT 1')
        ok('việc video có một đề bài nháp mang lời giao', r[0] == 200 and r[1]['loai'] == 'video' and b == [('Video giới thiệu xưởng', ql)] and t.sql("SELECT COUNT(*) FROM md_ngu_canh WHERE nguon='tro_ly' AND nd LIKE '%Quay thật%'") == [(1,)], (r, b))
        nay = dem()
        ok('gửi lại không thêm đề bài thứ hai', mo(ma_gui='yc-3', skill='media-bien-kich', o={'canh': 'Ở xưởng'}, chuoi=False, de='Video giới thiệu xưởng\nQuay thật') == r and dem() == nay)
        ap = mo(ma_gui='yc-4', skill='media-lam-anh', o={}, chuoi=True, de='Làm ảnh bìa cho bài cầu trục')
        ok('vai thợ đi Xưởng ấn phẩm', ap[0] == 200 and ap[1]['loai'] == 'ap' and ap[1]['chuoi'] == 0 and dem()[4] == nay[4] + 1, ap)
        nay = dem()
        t.sql("UPDATE settings SET value=json_set(value,'$.tran_lan',1) WHERE key='dv_tc'")
        ko('quá trần ngày', mo(ma_gui='yc-5', skill='viet-le', o={'chu_de': 'x'}, chuoi=False), 429)

        # ---------- Hỏi trạng thái ----------
        x = hoi('yc-1', 'yc-2', 'yc-3', 'yc-4', 'yc-999')[1]['ds']
        ok('hỏi nhiều mã một lần, mã lạ thì bỏ qua', [y['ma_gui'] for y in x] == ['yc-1', 'yc-2', 'yc-3', 'yc-4'] and all(set(y) == {'ma_gui', 'id', 'tt', 'buoc', 'tong_buoc', 'xong_buoc', 'ly', 'duong'} for y in x), x)
        ok('không lộ nội dung bài', 'BANCHOT' not in json.dumps(x) and 'Cầu trục' not in json.dumps(x, ensure_ascii=False), x)
        ko('quá 50 mã', hoi(*(f'yc-{i}' for i in range(51))), 400)
        ko('không mã nào', hoi(), 400)
        ko('mã hỏng', hoi('yc-1', "x' OR 1=1"), 400)
        cu = t.sql('SELECT tt,ly FROM dv_tc_chuoi')[0]
        t.sql("UPDATE dv_tc_chuoi SET tt='xong',ly='Đã duyệt nhưng chưa tạo được bài nháp: x'")
        y = hoi('yc-1')[1]['ds'][0]
        ok('đã duyệt mà chưa có nháp thì không báo đạt trơn', y['tt'] == 'loi' and 'chưa tạo được bài nháp' in y['ly'], y)
        t.sql('UPDATE dv_tc_chuoi SET tt=?,ly=?', *cu)
        t.sql("UPDATE dv_tc_luot SET tt='huy' WHERE id=(SELECT luot_id FROM dv_tc_yc WHERE ma_gui='yc-2')")
        ok('hủy trong dự án thì báo dừng', hoi('yc-2')[1]['ds'][0]['tt'] == 'dung')

        # ---------- Ô cần điền ----------
        o = lambda **q: goi('GET', P + '/o?' + urlencode(q), nb=1)  # noqa: E731
        ok('Leader: ô của bước đầu, ô bước sau không bắt buộc', o(skill='mkt-truong', nguoi_id=ql) == (200, dict(co=True, o=[dict(ma='chu_de', ten='Chủ đề', bat_buoc=True), dict(ma='kenh', ten='Kênh đăng', bat_buoc=False)])), o(skill='mkt-truong', nguoi_id=ql))
        ok('chưa có vai thì báo co: false', o(skill='mkt-chua-co', nguoi_id=ql) == (200, dict(co=False, o=[])))
        ko('hỏi ô cũng kiểm quyền', o(skill='mkt-truong', nguoi_id=la), 403)
        ko('thiếu mã người', o(skill='mkt-truong'), 403)

    finally:
        g.tat()


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
