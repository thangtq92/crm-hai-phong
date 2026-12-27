"""Kiểm Chat nội bộ: ghim tin, xóa ở phía mình, thu hồi và chuyển tiếp nhiều tin, ai được làm gì. Dữ liệu bịa.
Chạy: python -X utf8 -B trung_tam/kiem/trao_doi_ghim_kiem.py"""
import os
import secrets
import sys

os.environ['HP_TB_NHIP'] = '3600'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import May, Nguoi  # noqa: E402

T = '/tt/api/tc/'
with May(8737) as m:
    kt = m.kt
    a, b, c, tn, chu = (m.nguoi(t) for t in ('a', 'b', 'c', 'tn', 'chu'))
    ID = {t: i for i, t in enumerate(('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'), 1)}

    def gui(u, p, nd, **k):
        return u.post(T + 'gui', {'p': p, 'nd': nd, 'khoa': secrets.token_hex(8), **k})[1]['tin']['id']

    def phong(u, p):
        return next((i for i in u.get(T + 'phong')[1]['phong'] if i['id'] == p), None)

    def tin(u, p, q=''):
        return {i['id']: i for i in u.get(T + f'tin?p={p}{q}')[1]['ds']}

    def tim(u, q):
        return [i['id'] for i in u.get(T + 'tim?q=' + q)[1]['ds']]

    def so(u):
        return u.get(T + 'phong')[1]['so']

    P = a.post(T + 'nhom', {'ten': 'Nhóm thử', 'nguoi': [ID['b'], ID['tn']]})[1]['phong']['id']
    P2 = c.post(T + 'nhom', {'ten': 'Nhóm khác', 'nguoi': [ID['b']]})[1]['phong']['id']
    t1, t2, t3 = gui(a, P, 'xoai mot'), gui(b, P, 'xoai hai'), gui(b, P, 'xoai ba')
    k1 = gui(c, P2, 'xoai kin')
    # ---------- Người ngoài ----------
    ngoai = [c.post(T + d, v)[0] for d, v in (('ghim', {'id': t1, 'co': True}), ('ghim', {'id': t1, 'co': False}), ('xoa', {'id': t1}), ('xoa', {'ds': [t1, t2]}), ('thu-hoi', {'id': t1}), ('thu-hoi', {'ds': [t1]}), ('chuyen', {'ds': [t1], 'nguoi': [ID['a']]}))]
    kt('người ngoài phòng không ghim, xóa, thu hồi, chuyển được', ngoai == [404] * 7, ngoai)
    kt('Chủ hệ thống ngoài phòng cũng vậy', [chu.post(T + d, {'id': t1, 'co': True})[0] for d in ('ghim', 'xoa', 'thu-hoi')] == [404] * 3)
    kt('trộn tin của phòng mình không ở vào danh sách thì từ chối cả', [a.post(T + d, {'ds': [t1, k1], 'nguoi': [ID['tn']]})[0] for d in ('xoa', 'thu-hoi', 'chuyen')] == [404] * 3 and not tin(a, P)[t1].get('xoa'))
    kt('tin của hai phòng khác nhau, dù ở cả hai, cũng từ chối', b.post(T + 'xoa', {'ds': [t2, k1]})[0] == 404 and t2 in tin(b, P))
    kt('chưa đăng nhập thì 401', [Nguoi(m.cong).post(T + i, {'id': t1})[0] for i in ('ghim', 'xoa', 'thu-hoi')] == [401] * 3)
    xau = [a.post(T + 'xoa', v)[0] for v in ({}, {'ds': []}, {'ds': 'x'}, {'ds': [{}]}, {'ds': ["1' OR 1"]}, {'ds': list(range(1, 60))}, {'id': None})] + [a.post(T + 'ghim', {'id': t1, 'co': 1})[0]]
    kt('dữ liệu gửi sai bị từ chối', all(i in (400, 404) for i in xau), xau)
    # ---------- Ghim ----------
    n = b.get(T + 'phong')[1]['stt']
    chua = phong(tn, P)['chua']
    ma, kq = b.post(T + 'ghim', {'id': t1, 'co': True})
    kt('thành viên thường ghim được, cả phòng thấy', ma == 200 and [[g['id'], g['boi'], g['nd']] for g in phong(tn, P)['tin_ghim']] == [[t1, ID['b'], 'xoai mot']], kq)
    kt('máy đang mở nhận ngay', [g['id'] for g in a.get(T + f'cho?tu={n}&lau=0')[1]['phong'][0]['tin_ghim']] == [t1])
    kt('dòng báo ghim không tính là tin chưa đọc', phong(tn, P)['chua'] == chua and 'đã ghim' in list(tin(tn, P).values())[-1]['nd'])
    b.post(T + 'ghim', {'id': t1, 'co': True})
    kt('ghim lại không thành hai', len(phong(a, P)['tin_ghim']) == 1 and sum(i['kieu'] == 'dong' and 'ghim' in i['nd'] for i in tin(a, P).values()) == 1)
    kt('người khác không phải trưởng nhóm thì không bỏ ghim được', tn.post(T + 'ghim', {'id': t1, 'co': False})[0] == 403)
    kt('trưởng nhóm bỏ ghim được', a.post(T + 'ghim', {'id': t1, 'co': False})[0] == 200 and phong(b, P)['tin_ghim'] == [])
    nhieu = [gui(a, P, f'ghim {i}') for i in range(6)]
    kt('mỗi phòng ghim nhiều nhất 5 tin', [a.post(T + 'ghim', {'id': i, 'co': True})[0] for i in nhieu] == [200] * 5 + [400])
    a.post(T + 'sua', {'id': nhieu[4], 'nd': 'lời mới'})
    kt('ghim mới nhất đứng đầu, sửa tin thì chỗ ghim đổi theo', [phong(b, P)['tin_ghim'][0][k] for k in ('id', 'nd')] == [nhieu[4], 'lời mới'])
    a.post(T + 'thu-hoi', {'id': nhieu[4]})
    kt('thu hồi tin đang ghim thì tự bỏ ghim', nhieu[4] not in [g['id'] for g in phong(b, P)['tin_ghim']] and len(phong(b, P)['tin_ghim']) == 4)
    kt('tin đã thu hồi, dòng hệ thống không ghim được', a.post(T + 'ghim', {'id': nhieu[4], 'co': True})[0] == 400 and a.post(T + 'ghim', {'id': next(i['id'] for i in tin(a, P).values() if i['kieu'] == 'dong'), 'co': True})[0] == 400)
    # ---------- Xóa ở phía mình ----------
    x = gui(a, P, 'xoai cuoi')
    n, truoc = tn.get(T + 'phong')[1]['stt'], so(tn)['chua']
    tn.post(T + 'ghim', {'id': nhieu[5], 'co': True})
    ma, kq = tn.post(T + 'xoa', {'ds': [t2, x, nhieu[0]]})
    kt('xóa nhiều tin một lúc, trả dấu ẩn không kèm nội dung', ma == 200 and [i.get('an') for i in kq['ds']] == [1] * 3 and not any('nd' in i for i in kq['ds']), kq.get('ds'))
    kt('phía mình không còn thấy ở dòng tin', not {t2, x, nhieu[0]} & set(tin(tn, P)) and not {x} & set(tin(tn, P, f'&quanh={x}')))
    kt('người khác vẫn thấy nguyên', {t2, x, nhieu[0]} <= set(tin(a, P)) and tin(b, P)[x]['nd'] == 'xoai cuoi')
    kt('không ra ở tìm kiếm của mình, người khác vẫn tìm thấy', t2 not in tim(tn, 'xoai') and t1 in tim(tn, 'xoai') and t2 in tim(a, 'xoai'))
    kt('tin cuối của phòng lùi về tin còn thấy', phong(tn, P)['cuoi']['id'] not in (x, 0) and phong(a, P)['cuoi']['id'] != x)
    kt('số chưa đọc giảm theo', so(tn)['chua'] < truoc, [truoc, so(tn)])
    kt('chỗ ghim: mình thôi thấy, người khác vẫn thấy', nhieu[0] not in [g['id'] for g in phong(tn, P)['tin_ghim']] and nhieu[0] in [g['id'] for g in phong(a, P)['tin_ghim']])
    r = tn.get(T + f'cho?tu={n}&lau=0')[1]
    kt('máy khác của chính mình nhận dấu ẩn', {i['id'] for i in r['tin'] if i.get('an')} == {t2, x, nhieu[0]} and all('nd' not in i for i in r['tin'] if i.get('an')))
    kt('máy của người khác không nhận dấu ẩn', not any(i.get('an') for i in a.get(T + f'cho?tu={n}&lau=0')[1].get('tin', [])))
    a.post(T + 'icon', {'id': x, 'icon': '👍', 'co': True})
    kt('tin đã xóa có người thả icon cũng không hiện lại', all(i.get('an') for i in tn.get(T + f'cho?tu={r["stt"]}&lau=0')[1]['tin'] if i['id'] == x))
    kt('mở thẳng tin đã xóa thì báo rõ', tn.get(T + f'chu-de?goc={x}') [0] == 404 and 'phía mình' in tn.get(T + f'chu-de?goc={x}')[1]['loi'])
    # ---------- Chủ đề ----------
    g = gui(tn, P, 'goc chu de')
    r1, r2 = gui(a, P, 'tra loi mot', goc=g), gui(b, P, 'tra loi hai', goc=g)
    kt('có trả lời mới', so(tn)['chu_de'] == 1)
    tn.post(T + 'xoa', {'ds': [r1, r2]})
    kt('xóa hết trả lời: hết số chủ đề mới, đếm trả lời không tính', so(tn)['chu_de'] == 0 and not tin(tn, P)[g].get('tl') and tin(a, P)[g]['tl']['n'] == 2)
    r3 = gui(a, P, 'tra loi ba', goc=g)
    tn.post(T + 'xoa', {'id': g})
    cd = tn.get(T + f'chu-de?goc={g}')[1]
    kt('xóa tin gốc: vẫn đọc được trả lời còn lại, tin gốc không lộ nội dung', cd['goc'].get('an') == 1 and 'nd' not in cd['goc'] and [i['id'] for i in cd['ds']] == [r3], cd)
    ds = tn.get(T + 'chu-de-cua-toi')[1]['ds']
    kt('Chủ đề của tôi không lộ tin đã xóa', [[i['goc'].get('an'), i['cuoi']['id']] for i in ds] == [[1, r3]], ds)
    # ---------- Việc ----------
    v = a.post(T + 'viec', {'p': P, 'nd': 'gọi khách', 'ai': [ID['b']], 'khoa': secrets.token_hex(8)})[1]['tin']['id']
    kt('việc mình chưa làm xong thì chưa xóa được', b.post(T + 'xoa', {'ds': [t1, v]})[0] == 400 and t1 in tin(b, P))
    b.post(T + 'viec/xong', {'id': v, 'xong': True, 'kq': 'đã gọi'})
    kt('xong rồi thì xóa được, sổ việc đã xong vẫn còn', b.post(T + 'xoa', {'id': v})[0] == 200 and v not in tin(b, P) and b.get(T + 'viec?cua=toi&xong=1')[1]['ds'][0].get('nd') == 'gọi khách')
    # ---------- Thu hồi nhiều ----------
    s1, s2 = gui(b, P, 'cua b mot'), gui(b, P, 'cua b hai')
    kt('trộn tin người khác: không thu hồi tin nào', b.post(T + 'thu-hoi', {'ds': [s1, t1]})[0] == 403 and not tin(a, P)[s1].get('xoa'))
    ma, kq = b.post(T + 'thu-hoi', {'ds': [s1, s2]})
    kt('thu hồi nhiều tin của mình: cả nhóm hết thấy', ma == 200 and kq['tin']['id'] == s1 and all(tin(a, P)[i].get('xoa') and 'nd' not in tin(a, P)[i] for i in (s1, s2)))
    kt('trưởng nhóm gỡ tin người khác', a.post(T + 'thu-hoi', {'ds': [t2, t3]})[0] == 200 and tin(b, P)[t3].get('xoa') == 1)
    # ---------- Chuyển tiếp nhiều ----------
    e = [gui(a, P, f'chuyen {i}') for i in range(3)]
    khoa = secrets.token_hex(8)
    goi = {'ds': e[::-1], 'phong': [], 'nguoi': [ID['c']], 'kem': 'xem giúp', 'khoa': khoa}
    ma, kq = a.post(T + 'chuyen', goi)
    r = kq['phong'][0]['id']
    a.post(T + 'chuyen', goi)
    nd = [i['nd'] for i in tin(c, r).values()]
    kt('chuyển nhiều tin: đúng thứ tự cũ, kèm lời nhắn, gửi lại không thành hai', nd == ['chuyen 0', 'chuyen 1', 'chuyen 2', 'xem giúp'], nd)
    kt('chuyển cả tin đã thu hồi, quá 20 tin thì từ chối', a.post(T + 'chuyen', {'ds': [e[0], s1], 'nguoi': [ID['c']]})[0] == 400 and a.post(T + 'chuyen', {'ds': list(range(1, 22)), 'nguoi': [ID['c']]})[0] == 400)
    q = tin(c, r)
    kt('nhắn riêng: người này bỏ ghim được tin người kia ghim', a.post(T + 'ghim', {'id': min(q), 'co': True})[0] == 200 and c.post(T + 'ghim', {'id': min(q), 'co': False})[0] == 200 and phong(a, r)['tin_ghim'] == [])
    kt('nhắn riêng: không thu hồi được tin của người kia', c.post(T + 'thu-hoi', {'ds': list(q)})[0] == 403)
    b.post(T + 'nhom/roi', {'id': P})
    kt('rời nhóm rồi thì không đụng được nữa', [b.post(T + i, {'id': t1, 'co': True})[0] for i in ('ghim', 'xoa', 'thu-hoi')] == [404] * 3)
