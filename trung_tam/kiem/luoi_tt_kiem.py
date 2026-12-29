"""Lưới an toàn cho các đường ít được kiểm của Trung tâm. Dữ liệu bịa, dự án giả.
/tt/api/viec/ngay/nhom, /tt/api/viec/ngay/vao, /tt/api/viec/ngay/ra: phần viec_ngay_kiem.py chưa có. /tt/api/viec/phan-hoi/bo, /tt/api/viec/phan-hoi/cai: phần viec_phoi_hop_kiem.py chưa có.
/tt/api/suc-khoe/o-dau, /tt/api/nhan-su/rut, /tt/api/du-an/linh-vuc, /tt/api/tc/nhom/sua.
Chạy: python -X utf8 -B trung_tam/kiem/luoi_tt_kiem.py"""
import datetime as dt
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_du_an import May360  # noqa: E402

T = '/tt/api/'
NAY = dt.date.today()
QUA, HAN = (NAY - dt.timedelta(1)).isoformat(), (NAY + dt.timedelta(20)).isoformat()
LA = (None, 0, -1, 'x', [], {}, 1.5e300, 2**70)  # mã sai kiểu, ngoài khoảng


def cau(r, ma):
    """Từ chối đúng mã và có câu cho người dùng."""
    return r[0] == ma and isinstance(r[1], dict) and isinstance(r[1].get('loi'), str) and len(r[1]['loi']) > 3


with May360(0) as m:
    kt = m.kt
    m.gio(f'{NAY}T10:00:00')
    chu, hr, gd, tn, a, b, c, la = (m.nguoi(t) for t in ('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'))
    khach = type(a)(m.cong)
    I = {t: u.get(T + 'toi')[1]['user']['id'] for t, u in dict(chu=chu, hr=hr, gd=gd, tn=tn, a=a, b=b, c=c, la=la).items()}
    nk = lambda viec: [r[0] for r in m.crm('SELECT chi_tiet FROM nhat_ky WHERE viec=? ORDER BY id', viec)]  # noqa: E731

    # ---------- Việc trong ngày ----------
    N = T + 'viec/ngay'

    def giao(u, ai, ten):
        s, r = u.post(T + 'viec', {'ten': ten, 'xong_khi': 'Có file', 'han': HAN, 'ai': I[ai], 'uu': False, 'duyet': True})
        assert s == 200, r
        return r['id']

    nhom = lambda u, q='': u.get(f'{N}/nhom{q}')  # noqa: E731
    so = lambda r: [(i['ai']['id'], i['chon'], i['vuong'], i['vao'][:16], i['ra'][:16]) for i in r[1]['ds']]  # noqa: E731
    kt('nhóm: chưa ai ghi thì rỗng, không lỗi', nhom(tn)[1] == {'ngay': NAY.isoformat(), 'tong': 0, 'ds': []}, nhom(tn))
    va, vb, vc = [giao(tn, 'a', f'Việc {i}') for i in range(3)], giao(tn, 'b', 'Việc của B'), giao(gd, 'c', 'Việc của C')
    GIO = f'{NAY}T10:00'
    a.post(N + '/vao', {'viec': [va[0], va[0], str(va[1])]})
    kt('vào: mã lặp chỉ tính một lần', [i['id'] for i in a.get(N)[1]['chon']] == sorted(va[:2]) and a.get(N)[1]['vao'][:16] == GIO, a.get(N))
    b.post(N + '/vao', {'viec': [vb]})
    b.post(N + '/ra', {'vuong': {'nd': 'Chưa có mẫu in', 'go': I['tn'], 'viec_id': vb}})
    c.post(N + '/vao', {'viec': [vc]})
    kt('nhóm: trưởng phòng chỉ thấy người của mình, đúng số việc chọn, số chỗ vướng, giờ vào ra', so(nhom(tn)) == [(I['a'], 2, 0, GIO, ''), (I['b'], 1, 1, GIO, GIO)], nhom(tn))
    kt('nhóm: Giám đốc, Chủ hệ thống thấy mọi phòng', all([i[0] for i in so(nhom(u))] == [I['a'], I['b'], I['c']] for u in (gd, chu)))
    gd.post(N + '/ra')
    kt('nhóm: không tự thấy mình, người khác thì thấy', I['gd'] not in [i[0] for i in so(nhom(gd))] and I['gd'] in [i[0] for i in so(nhom(chu))])
    kt('nhóm: đủ các ô màn hình dùng', all(set(i) == {'ai', 'vao', 'ra', 'chon', 'vuong'} and i['ai']['ten'] for i in nhom(gd)[1]['ds']), nhom(gd))
    m.crm("INSERT INTO viec_ngay(ai,ngay,vao) VALUES(?,?,'x')", I['a'], QUA)
    kt('nhóm: xem lại hôm qua chỉ ra người ghi hôm qua', so(nhom(tn, f'?ngay={QUA}')) == [(I['a'], 0, 0, 'x', '')] and nhom(tn, f'?ngay={QUA}')[1]['ngay'] == QUA)
    kt('nhóm: ngày sai, chưa tới', [cau(nhom(tn, '?ngay=' + i), 400) for i in ('abc', '2026-02-30', (NAY + dt.timedelta(1)).isoformat())] == [True] * 3)
    kt('nhóm: số trang, số dòng lạ không làm hỏng; trang sau rỗng, tổng giữ nguyên', nhom(tn, '?trang=x&moi=-5')[1]['tong'] == 2 and nhom(tn, '?trang=2')[1] == {'ngay': NAY.isoformat(), 'tong': 2, 'ds': []})
    kt('vào: mã lạ bị từ chối, lựa chọn cũ còn nguyên', all(cau(a.post(N + '/vao', {'viec': [k]}), 400) for k in LA) and [i['id'] for i in a.get(N)[1]['chon']] == sorted(va[:2]))
    m.crm('UPDATE giao_viec SET bo=1 WHERE id=?', va[0])
    kt('việc bị hủy thì rời danh sách đã chọn, số ở màn nhóm giảm theo, không chọn lại được', [i['id'] for i in a.get(N)[1]['chon']] == [va[1]] and so(nhom(tn))[0][1] == 1 and cau(a.post(N + '/vao', {'viec': [va[0]]}), 409))
    kt('ra: người gỡ, việc sai kiểu bị từ chối, không sinh phiếu', all(cau(a.post(N + '/ra', {'vuong': {'nd': 'Chưa có mẫu in', 'go': k}}), 400) for k in LA)
       and cau(a.post(N + '/ra', {'vuong': {'nd': 'Chưa có mẫu in', 'go': I['tn'], 'viec_id': 'x'}}), 400) and cau(a.post(N + '/ra', {'vuong': []}), 400) and a.get(N)[1]['vuong'] == [] and a.get(N)[1]['ra'] == '')

    # ---------- Phản hồi việc ----------
    P = T + 'viec/phan-hoi'
    LUC = f'{NAY}T08:00:00'
    for i, (ai, tre) in enumerate(((I['a'], 1), (I['tn'], 1), (I['c'], 1), (I['b'], 0)), 1):
        m.crm("INSERT INTO viec_phan_hoi(id,loai,ma,ai,giao,luc,han,tre) VALUES(?,'phieu',?,?,?,?,?,?)", 9000 + i, 9000 + i, ai, I['gd'], LUC, f'{NAY}T08:30:00', tre)
    dong = lambda i: m.crm('SELECT bo,bo_boi,bo_ly_do FROM viec_phan_hoi WHERE id=?', 9000 + i)[0]  # noqa: E731
    bo = lambda u, i, **k: u.post(P + '/bo', {'id': 9000 + i, 'bo': True, 'ly_do': 'Họp khách'} | k)  # noqa: E731
    kt('bỏ chậm: người của phòng khác, của cấp trên thì không thấy', cau(bo(tn, 3), 404) and cau(bo(a, 2), 404) and cau(bo(b, 1), 404) and cau(bo(hr, 1), 404))
    kt('bỏ chậm: không ai tự bỏ của mình, kể cả trưởng phòng', cau(bo(tn, 2), 403) and cau(bo(a, 1), 403))
    kt('bỏ chậm: chưa chậm thì không có gì để bỏ', cau(bo(tn, 4), 404))
    kt('bỏ chậm: bo không phải đúng sai, thiếu lý do, mã lạ', all(cau(bo(tn, 1, **k), 400) for k in ({'bo': 1}, {'bo': None}, {'bo': 'true'}, {'ly_do': ' ab '}, {'ly_do': None}, *({'id': i} for i in LA))))
    kt('các lần bị từ chối không đổi gì', [dong(i) for i in (1, 2, 3, 4)] == [('', None, '')] * 4)
    kt('chưa đăng nhập thì không bỏ, không đặt được', [bo(khach, 1)[0], khach.post(P + '/cai', {'bat': True, 'phut': 30, 'lan': 3})[0]] == [401] * 2)
    kt('trưởng phòng bỏ được cho người của mình', bo(tn, 1, ly_do='Họp khách ' + 'x' * 400)[0] == 200)
    r = next(i for i in tn.get(f"{P}?ai={I['a']}")[1]['ds'] if i['id'] == 9001)
    kt('màn thấy ai bỏ, lý do cắt còn 200 chữ, nhật ký có ghi', r['bo'] and r['bo_boi'] == 'Người tn' and len(r['bo_ly_do']) == 200 and r['bo_duoc'] is True and len(nk('Bỏ lần chậm phản hồi')) == 1, r)
    kt('tính lại thì xóa sạch tên, lý do, có nhật ký', bo(tn, 1, bo=False)[0] == 200 and dong(1) == ('', None, '') and len(nk('Tính lại lần chậm phản hồi')) == 1, dong(1))
    kt('Giám đốc bỏ được cho mọi phòng', bo(gd, 3)[0] == 200 and dong(3)[1:] == (I['gd'], 'Họp khách'))
    cai = lambda u, **k: u.post(P + '/cai', {'bat': True, 'phut': 45, 'lan': 7} | k)  # noqa: E731
    dang = lambda: gd.get(P)[1]['cai']  # noqa: E731
    cu = dang()
    kt('hạn: nhân viên, trưởng phòng, Nhân sự không đặt được', all(cau(cai(u), 403) for u in (a, tn, hr, la)) and dang() == cu)
    kt('hạn: ngoài khoảng, sai kiểu', all(cau(cai(gd, **k), 400) for k in ({'phut': 4}, {'phut': 241}, {'phut': True}, {'phut': 30.0}, {'lan': 0}, {'lan': 31}, {'lan': None}, {'bat': 'x'}, {'bat': None})) and dang() == cu)
    kt('hạn: đặt xong màn đọc lại đúng, có nhật ký', cai(gd) == (200, {'bat': True, 'phut': 45, 'lan': 7}) and dang() == {'bat': True, 'phut': 45, 'lan': 7} and nk('Đổi hạn phản hồi việc') == ['Bật, 45 phút, từ 7 lần'])
    kt('hạn: hai đầu khoảng đều được', [cai(gd, phut=p, lan=n)[0] for p, n in ((5, 1), (240, 30))] == [200] * 2)
    truoc = m.crm('SELECT COUNT(*) FROM viec_phan_hoi WHERE tre=1')
    kt('tắt: bỏ phần đang chờ, lần chậm đã ghi thì giữ', cai(chu, bat=False)[0] == 200 and m.crm("SELECT COUNT(*) FROM viec_phan_hoi WHERE tra='' AND tre=0") == [(0,)] and m.crm('SELECT COUNT(*) FROM viec_phan_hoi WHERE tre=1') == truoc)

    # ---------- Đổi tên nhóm chat ----------
    C = T + 'tc/'
    G = a.post(C + 'nhom', {'ten': 'Nhóm cũ', 'mo_ta': 'Trước', 'nguoi': [I['b']]})[1]['phong']['id']
    R = a.post(C + 'rieng', {'nguoi': I['b']})[1]['phong']['id']
    sua = lambda u, **k: u.post(C + 'nhom/sua', {'id': G, 'ten': 'Nhóm mới', 'mo_ta': 'Việc chung'} | k)  # noqa: E731
    ph = lambda u: next((i for i in u.get(C + 'phong')[1]['phong'] if i['id'] == G), {})  # noqa: E731
    he = lambda: [i['nd'] for i in b.get(f'{C}tin?p={G}')[1]['ds'] if 'đổi tên' in i['nd']]  # noqa: E731
    kt('nhóm chat: thành viên thường 403, người ngoài 404, chưa đăng nhập 401', cau(sua(b), 403) and cau(sua(c), 404) and cau(sua(chu), 404) and sua(khach)[0] == 401)
    kt('nhóm chat: tên ngắn, trống, mã lạ, cuộc nhắn riêng', all(cau(sua(a, **k), 400) for k in ({'ten': ''}, {'ten': None}, {'ten': ' x '}, {'id': R}, *({'id': i} for i in LA))) and cau(sua(a, id=99999), 404))
    kt('nhóm chat: bị từ chối thì tên, mô tả giữ nguyên, không có tin báo', (ph(b)['ten'], ph(b).get('mo_ta')) == ('Nhóm cũ', 'Trước') and he() == [], ph(b))
    s, r = sua(a)
    kt('nhóm chat: trả lại đúng phòng vừa sửa', s == 200 and (r['phong']['id'], r['phong']['ten'], r['phong']['mo_ta']) == (G, 'Nhóm mới', 'Việc chung'), r)
    kt('nhóm chat: người khác thấy tên mới và một tin báo', (ph(b)['ten'], ph(b)['mo_ta']) == ('Nhóm mới', 'Việc chung') and he() == ['đã đổi tên nhóm thành “Nhóm mới”'], he())
    kt('nhóm chat: chỉ đổi mô tả thì không báo thêm', sua(a, mo_ta='Khác')[0] == 200 and ph(b)['mo_ta'] == 'Khác' and len(he()) == 1)
    kt('nhóm chat: quá dài thì cắt, xuống dòng thành cách', sua(a, ten='Hai\ndòng ' + 'x' * 200, mo_ta='y' * 900)[0] == 200 and ph(b)['ten'].startswith('Hai dòng x') and len(ph(b)['ten']) == 80 and len(ph(b)['mo_ta']) == 300, ph(b))
    a.post(C + 'nhom/roi', {'id': G})
    kt('nhóm chat: rời nhóm rồi thì không sửa được nữa, trưởng nhóm mới thì được', cau(sua(a), 404) and sua(b, ten='Của B')[0] == 200 and ph(b)['ten'] == 'Của B')

    # ---------- Lĩnh vực để tạo nhanh dự án ----------
    L = T + 'du-an/linh-vuc'
    kt('lĩnh vực: chỉ Chủ hệ thống', [u.get(L)[0] for u in (khach, a, hr, gd)] == [401, 403, 403, 403])
    s, r = chu.get(L)
    ma = [i['k'] for i in r['ds']]
    kt('lĩnh vực: đủ ô màn hình dùng, mã không trùng, có Lĩnh vực khác ở cuối', s == 200 and set(r) == {'ds', 'ten'} and r['ten'] == '' and all(set(i) == {'k', 'ten', 'mo_ta'} and i['ten'] and i['mo_ta'] for i in r['ds'])
       and len(set(ma)) == len(ma) >= 10 and ma[-1] == 'khac' and {'thoi_trang', 'my_pham'} <= set(ma), r)
    da_co = m.crm('SELECT COUNT(*) FROM du_an')
    kt('lĩnh vực ngoài danh sách thì không tạo dự án', all(cau(chu.post(T + 'du-an/nhanh', {'ten': 'Thử nhanh', 'linh_vuc': k}), 400) for k in ('', None, 'la', ['khac'], ma[0] + ' ')) and m.crm('SELECT COUNT(*) FROM du_an') == da_co)

    # ---------- Rút khỏi dự án ----------
    S = T + 'nhan-su/'
    rut = lambda u, ai, da, **k: u.post(S + 'rut', {'id': I[ai], 'ma': da} | k)  # noqa: E731
    vao = lambda ai, da: (dict(la=la, a=a, b=b)[ai]).get(f'/{da}/api/soi')[0]  # noqa: E731

    def ho_so(da):
        with open(os.path.join(m.tam, da, 'nguoi.json'), encoding='utf-8') as f:
            return {n['id']: n for n in json.load(f)}

    kt('dựng: nối người giữ 7 khách, thêm một Sale, một Quản lý', [chu.post(S + 'noi', {'ma': 'mot', 'nguoi_id': 2, 'tai_khoan_id': I['a']})[0], chu.post(S + 'du-an', {'id': I['b'], 'ma': 'mot', 'vai_tro': 'sale'})[0],
                                                                               chu.post(S + 'du-an', {'id': I['b'], 'ma': 'hai', 'vai_tro': 'sale'})[0], chu.post(S + 'du-an', {'id': I['la'], 'ma': 'mot', 'vai_tro': 'quanly'})[0]] == [200] * 4)
    kt('dựng: ba người vào được dự án', [vao(i, 'mot') for i in ('a', 'b', 'la')] == [200] * 3)
    kt('rút: nhân viên, trưởng phòng, Giám đốc không được; chưa đăng nhập 401', all(cau(rut(u, 'b', 'mot'), 403) for u in (a, tn, gd)) and rut(khach, 'b', 'mot')[0] == 401)
    kt('rút: Nhân sự không rút được Quản lý dự án, không đụng tài khoản Giám đốc', cau(rut(hr, 'la', 'mot'), 403) and cau(rut(hr, 'gd', 'mot'), 403))
    kt('rút: mã lạ, dự án lạ, người không ở dự án', all(cau(hr.post(S + 'rut', {'id': i, 'ma': 'mot'}), 400) for i in LA) and cau(hr.post(S + 'rut', {'id': 9999, 'ma': 'mot'}), 404)
       and all(cau(rut(hr, 'b', k), 404) for k in ('khong-co', None, ['mot'], {}, "mot'--")) and cau(rut(hr, 'c', 'mot'), 400) and cau(rut(hr, 'a', 'hai'), 400))
    r = rut(hr, 'a', 'mot')
    kt('rút: còn khách thì hỏi giao cho ai trước', cau(r, 409) and '7 khách' in r[1]['loi'], r)
    kt('rút: người nhận lạ, là chính người đó, sai kiểu thì từ chối', all(cau(rut(hr, 'a', 'mot', giao_cho={'mot': k}), 400) for k in (99, 2, 'x', [1])) and cau(rut(hr, 'a', 'mot', giao_cho='x'), 409))
    kt('các lần bị từ chối không ai mất quyền, khách giữ nguyên', [vao(i, 'mot') for i in ('a', 'b', 'la')] == [200] * 3 and ho_so('mot')[2]['so_khach'] == 7 and nk('Rút khỏi dự án') == [])
    kt('rút: xong thì mất quyền vào ngay, khách sang người nhận, hồ sơ dự án khóa', rut(hr, 'a', 'mot', giao_cho={'mot': 1}) == (200, {'loi': []}) and vao('a', 'mot') == 403
       and [(ho_so('mot')[i]['so_khach'], ho_so('mot')[i]['active']) for i in (1, 2)] == [(7, 1), (0, 0)], ho_so('mot'))
    kt('rút: nhật ký ghi người và nơi nhận khách; rút lần nữa thì báo không ở dự án', nk('Rút khỏi dự án') == ['Người a, khách giao cho hồ sơ số 1'] and cau(rut(hr, 'a', 'mot'), 400))
    kt('rút: chỉ rời đúng một dự án, tài khoản vẫn dùng được', rut(hr, 'b', 'mot') == (200, {'loi': []}) and (vao('b', 'mot'), vao('b', 'hai')) == (403, 200) and b.get(T + 'toi')[1]['user']['id'] == I['b'])
    t = next(i for i in chu.get(T + 'nhan-su')[1]['ds'] if i['id'] == I['b'])
    kt('rút: màn Tài khoản chỉ còn dự án kia', [v['ma'] for v in t['du_an']] == ['hai'], t['du_an'])
    kt('rút: Chủ hệ thống rút được Quản lý dự án', rut(chu, 'la', 'mot')[0] == 200 and vao('la', 'mot') == 403)

    # ---------- RAM, ổ đĩa đang ở đâu ----------
    O = T + 'suc-khoe/o-dau'
    MB = 2**20
    k = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'suc-khoe.db'), timeout=20)
    k.execute("INSERT OR REPLACE INTO kiem VALUES('dung_luong',?,?)", ('2026-12-20T03:00:00', json.dumps({'noi': [{'ma': 'mot', 'db': 4 * MB, 'media': 7 * MB, 'sao': 9 * MB, 'log': 0}], 'ma': 3 * MB, 'bang': [], 'ngoai': {}})))
    k.commit()
    k.close()
    kt('ở đâu: chỉ Chủ hệ thống và Giám đốc', [u.get(O)[0] for u in (khach, a, tn, hr)] == [401, 403, 403, 403])
    s, d = chu.get(O)
    kt('ở đâu: đủ ô màn hình dùng', s == 200 and set(d) == {'ram', 'dia'} and set(d['ram']) == {'tong', 'dung', 'dem', 'trong', 'trao', 'o', 'nguong'} and set(d['dia']) == {'tong', 'dung', 'trong', 'o', 'luc'}, d)
    o = {i['k']: i for i in d['dia']['o']}
    kt('ở đâu: ổ đĩa lấy số đo trong ngày, kèm lúc đo', [o[i]['byte'] // MB for i in ('crm', 'anh', 'sao', 'ma')] == [4, 7, 9, 3] and all(i['ten'] for i in o.values()) and d['dia']['luc'] == '2026-12-20T03:00:00', d['dia'])
    kt('ở đâu: đang dùng cộng còn trống bằng tổng; RAM trong khoảng', d['dia']['dung'] + d['dia']['trong'] == d['dia']['tong'] and 0 < d['ram']['dung'] <= d['ram']['tong'] and 0 < d['ram']['nguong'] <= 100, d)
    kt('ở đâu: máy Linux thì có dòng Trung tâm và dự án đang chạy, đúng tên', not os.path.exists('/proc/self/smaps_rollup') or {'Trung tâm', 'Dự án Một'} <= {i['ten'] for i in d['ram']['o'] if i['k'] == 'crm'}, d['ram'])
    s, g = gd.get(O)
    kt('ở đâu: Giám đốc thấy số tổng, không thấy từng phần', s == 200 and g['ram']['o'] == g['dia']['o'] == [] and g['dia']['tong'] == d['dia']['tong'] and g['ram']['tong'] == d['ram']['tong'], g)
    kt('ở đâu: Giám đốc xem rồi thì Chủ hệ thống vẫn đủ từng phần', chu.get(O)[1]['ram']['o'] == d['ram']['o'])
