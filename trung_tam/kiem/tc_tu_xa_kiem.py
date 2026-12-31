"""Khóa hpa_ của Trợ lý chuyên môn đi qua Trung tâm: chưa đăng nhập vẫn tới được đúng một đường, khóa của dự án nào chỉ mở dự án đó, dò khóa bị chặn, tạo khóa phải gõ lại mật khẩu ở Trung tâm.
Khóa đọc và nộp được gì trong dự án: loi/kiem/dv_tc_khoa.py. Chạy: python -X utf8 -B trung_tam/kiem/tc_tu_xa_kiem.py"""
import datetime as dt
import http.client
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import May, Nguoi  # noqa: E402

X, P = '/api/dv/tc/tu-xa', '/api/dv/tc/cong/phien'
ng = lambda n: (dt.date.today() + dt.timedelta(days=n)).isoformat()  # noqa: E731


def chi_dau(cong, khoa, dai):
    """Gửi mỗi phần đầu, khai gói dài mà không gửi thân: trả lời được nghĩa là đã từ chối trước khi đọc."""
    h = http.client.HTTPConnection('127.0.0.1', cong, timeout=10)
    try:
        h.putrequest('POST', f'/khach-a{X}')
        for k, v in (('X-CRM', '1'), ('Authorization', 'Bearer ' + khoa), ('Content-Length', str(dai))):
            h.putheader(k, v)
        h.endheaders()
        return h.getresponse().status
    finally:
        h.close()


with May(8759) as m:
    kt, la = m.kt, Nguoi(m.cong)
    goi = lambda k, d=f'/khach-a{X}', method='GET', body=None, **dau: la.goi(method, d, body, {**({'Authorization': 'Bearer ' + k} if k else {}), **dau})  # noqa: E731
    chu, tn, a, c = (m.nguoi(t) for t in ('chu', 'tn', 'a', 'c'))
    I = {t: n.get('/tt/api/toi')[1]['user']['id'] for t, n in (('tn', tn), ('a', a), ('c', c))}
    for ma, ql, nguoi in (('khach-a', 'tn', [('a', 'nv')]), ('khach-b', 'c', [])):
        r = chu.post('/tt/api/du-an/tao', {'loai': 'dich_vu', 'ma': ma, 'ten': f'Dự án {ma}', 'khach': 'Khách A', 'doi_lam': '', 'nhom': ['Video'], 'quan_ly': I[ql], 'kem_toi': True, 'giai_doan': [{'ten': 'Nền tảng', 'tu': ng(-9), 'den': ng(60)}],
                                           'hang_muc': [{'ten': 'Việc mẫu', 'gd': 0}], 'cau_cam': [], 'nguoi': [{'id': I[t], 'vai': v} for t, v in nguoi]})
        kt('tạo dự án ' + ma, r[0] == 200, r)
    kt('chưa có khóa thì đóng', [goi(k)[0] for k in ('', 'hpa_' + 'a' * 43)] == [401, 401])
    kt('sai mật khẩu thì không tạo', chu.post(f'/khach-a{P}', {'viec': 'tao', 'mat_khau': 'sai'})[0] == 400)
    kt('tự khai đã kiểm mật khẩu cũng không được', chu.post(f'/khach-a{P}', {'viec': 'tao', 'mk': True})[0] == 400)
    kt('nhân viên có mật khẩu đúng vẫn không tạo được', a.post(f'/khach-a{P}', {'viec': 'tao', 'mat_khau': m.mk})[0] == 403)
    kt('quản lý dự án gõ đúng mật khẩu vẫn không tạo, không bỏ được', [q.post(f'/khach-{d}{P}', {'viec': v, 'mat_khau': m.mk})[0] for q, d in ((tn, 'a'), (c, 'b')) for v in ('tao', 'bo')] == [403] * 4)
    r = chu.post(f'/khach-a{P}', {'viec': 'tao', 'mat_khau': m.mk})
    kt('Chủ hệ thống gõ đúng mật khẩu thì tạo được', r[0] == 200 and bool(re.fullmatch(r'hpa_[\w-]{43}', r[1].get('khoa', ''))), r)
    k = r[1]['khoa']
    k2 = chu.post(f'/khach-b{P}', {'viec': 'tao', 'mat_khau': m.mk})[1]['khoa']
    kt('có khóa thì gọi được, chưa có việc', goi(k) == (200, {'ds': []}), goi(k))
    kt('khóa của dự án này không mở dự án kia', goi(k2)[0] == 401 and goi(k, f'/khach-b{X}')[0] == 401 and goi(k2, f'/khach-b{X}')[0] == 200)
    kt('dự án lạ, dự án không phải Dịch vụ, khóa sai: cùng một câu', len({json.dumps(goi(v, d)) for v, d in ((k, f'/khong-co{X}'), (k, f'/msmile{X}'), ('hpa_' + 'z' * 43, f'/khach-a{X}'))}) == 1)

    # Khóa không mở đường nào khác qua Trung tâm
    khac = [('GET', f'/khach-a/api/{p}') for p in ('me', 'meta', 'dv/hm', 'dv/tc/tong', 'dv/tc/luot', 'dv/tc/ctx', 'dv/tc/cong', 'dv/tc/cong/phien')] + [('POST', f'/khach-a/api/{p}') for p in ('dv/tc/luot/duyet', 'dv/tc/ctx', 'dv/tc/cong', 'dv/tc/cong/phien', 'dv/hm', 'nhan_vien/luu')] + [('GET', '/tt/api/nhan-su'), ('GET', '/tt/api/so-yeu-cau/tu-xa'), ('GET', '/tt/api/so-loi/tu-xa'), ('GET', f'/khach-a/noi-bo/nguoi'), ('GET', f'/khach-a{X}/'), ('GET', f'/khach-a{X}/x')]
    kq = [(d, goi(k, d, me)[0]) for me, d in khac]
    kt('khóa không mở đường nào khác', all(s in (401, 404) for _, s in kq), [v for v in kq if v[1] not in (401, 404)])
    kt('không nhận danh tính tự khai', goi('hpa_' + 'y' * 43, **{'X-HP-Danh-Tinh': 'x.y'})[0] == 401)

    # Làm một bước thật qua hai lớp
    tn.post('/khach-a/api/dv/tc/ctx', {'ma': 'thuong', 'ten': 'Thường', 'noi_dung': 'Tải trọng 50 tấn', 'mat': 0})
    tn.post('/khach-a/api/dv/tc/ctx', {'ma': 'kin', 'ten': 'Kín', 'noi_dung': 'BIMATNOIBO', 'mat': 1})
    tn.post('/khach-a/api/dv/tc/skill', {'ma': 'viet', 'ten': 'Viết', 'huong_dan': 'Viết ngắn', 'ctx': ['thuong', 'kin']})
    i = tn.post('/khach-a/api/dv/tc/luot', {'skill': 'viet', 'de': 'Viết bài', 'dau_vao': {}, 'so_luong': 2, 'cong_lam': 'phien', 'cong_kiem': 'phien'})
    d = goi(k)[1]['ds']
    kt('phiên nhận lệnh, không có tệp nội bộ', len(d) == 1 and '50 tấn' in d[0]['lenh'] and 'BIMATNOIBO' not in d[0]['lenh'], (i, d))
    dai = 'Bài làm. ' * 3000
    kt('nộp kết quả dài', goi(k, method='POST', body={'id': d[0]['id'], 'buoc': d[0]['buoc'], 'ket_qua': dai}) == (200, {'ok': True}))
    kt('kết quả vào đúng bước', tn.get(f"/khach-a/api/dv/tc/luot/mot?id={d[0]['id']}")[1]['vong'][0]['buoc'][0]['md'] == dai.strip())
    kt('gói quá cỡ', chi_dau(m.cong, k, 700_000) == 413)
    h = http.client.HTTPConnection('127.0.0.1', m.cong, timeout=20)
    h.request('POST', f'/khach-a{X}', b'{}', {'Authorization': 'Bearer ' + k})
    kt('thiếu dấu X-CRM thì từ chối', h.getresponse().status == 403)
    h.close()
    kt('bỏ khóa thì đóng ngay', chu.post(f'/khach-a{P}', {'viec': 'bo', 'mat_khau': m.mk})[0] == 200 and goi(k)[0] == 401)
    ma = [goi('hpa_' + 'q' * 43)[0] for _ in range(14)]
    kt('dò khóa thì bị chặn', 429 in ma and set(ma) <= {401, 429}, ma)
    kt('dò bằng gói lớn cũng bị chặn trước khi đọc', chi_dau(m.cong, 'hpa_' + 'q' * 43, 50_000) in (401, 429))
