"""Kiểm phiếu giao việc chi tiết: việc cha con, bước nhỏ, trao đổi, việc của nhóm chat, phiếu mở từ chat, bảng việc, tổng hợp, bộ mẫu. Dữ liệu bịa. Chạy: python -X utf8 -B trung_tam/kiem/viec_day_du_kiem.py"""
import os
import sys
import time
from urllib.parse import quote

os.environ['HP_TB_NHIP'] = '1'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import Nguoi  # noqa: E402
from ns_du_an import May360  # noqa: E402

T, V, C = '/tt/api/', '/tt/api/viec', '/tt/api/tc/'
NAY = time.strftime('%Y-%m-%d')

with May360(0) as m:
    kt = m.kt
    m.gio(NAY + 'T07:00:00')
    chu, hr, gd, tn, a, b, c, la = (m.nguoi(t) for t in ('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'))
    I = {t: u.get(T + 'toi')[1]['user']['id'] for t, u in dict(chu=chu, hr=hr, gd=gd, tn=tn, a=a, b=b, c=c, la=la).items()}
    ngay = lambda n: time.strftime('%Y-%m-%d', time.localtime(time.time() + n * 86400))  # noqa: E731

    def tin(u, loai):
        return [i for i in u.get(T + 'tb?loc=chua&moi=100')[1]['ds'] if i['loai'] == loai]

    def giao(u, ai, **k):
        return u.post(V, {'ten': 'Gọi lại khách cũ', 'xong_khi': 'Có ghi kết quả', 'han': ngay(5), 'ai': I[ai], 'uu': False, 'duyet': True} | k)

    def buoc(u, i, v, **k):
        return u.post(V + '/buoc', {'id': i, 'viec': v} | ({'ly_do': 'Đã làm xong'} if v == 'xong' else {}) | k)[0]

    def mot(u, i):
        return u.get(f'{V}/mot?id={i}')[1]
    kt('chưa đăng nhập thì không vào được', [Nguoi(m.cong).get(V + d)[0] for d in ('/bang', '/tong', '/mau', '/tu-chat?tin=1')] == [401] * 4)
    # ---------- Việc cha, việc con, bước nhỏ ----------
    s, r = giao(tn, 'a', mo_ta='Xem file https://vi-du.vn/a?b=1&c=2', muc=['Lọc danh sách', '', 'Gọi'], con=[{'ten': 'Chuẩn bị ưu đãi', 'ai': I['b']}, {'ten': 'Nhắn khách không nghe máy'}])
    p = r.get('id')
    D = mot(a, p)
    c1, c2 = (next(i for i in D['con'] if i['ai']['id'] == I[n]) for n in 'ba')
    kt('giao kèm mô tả, bước nhỏ, việc con trong một lần', s == 200 and D['mo_ta'].endswith('c=2') and [i['nd'] for i in D['muc']] == ['Lọc danh sách', 'Gọi'] and len(D['con']) == 2 and D['viec']['pt'] == 0, D)
    kt('việc con giao cho người khác thì người đó có chuông, người làm việc cha chỉ một chuông', len(tin(b, 'viec_moi')) == 1 and len(tin(a, 'viec_moi')) == 1)
    kt('người làm việc con thấy việc cha, không đổi được gì ở việc cha', mot(b, c1['id'])['viec']['cha'] == {'id': p, 'ten': 'Gọi lại khách cũ'} and mot(b, p)['viec']['lam'] == [] and buoc(b, p, 'nhan') == 403 and b.post(V + '/muc', {'id': p, 'viec': 'them', 'nd': 'x'})[0] == 403)
    kt('người làm việc con không mở được việc con của người khác, chỉ biết còn mấy việc', b.get(f"{V}/mot?id={c2['id']}")[0] == 404 and (len(mot(b, p)['con']), mot(b, p)['con_khac']) == (1, 1))
    kt('người ngoài vẫn không thấy', [c.get(f'{V}/mot?id={i}')[0] for i in (p, c1['id'], c2['id'])] == [404] * 3 and [c.post(V + d, {'id': p, 'viec': 'them', 'nd': 'x'})[0] for d in ('/muc', '/loi')] == [404] * 2)
    kt('nhận việc cha thì việc con của mình cũng nhận', buoc(a, p, 'nhan') == 200 and mot(a, c2['id'])['viec']['tt'] == 1 and mot(b, c1['id'])['viec']['tt'] == 0)
    kt('còn việc con thì chưa báo xong được', buoc(a, p, 'xong') == 409)
    kt('việc con của chính mình: xong là xong, không chờ duyệt riêng', buoc(a, c2['id'], 'xong') == 200 and mot(a, c2['id'])['viec']['tt'] == 3)
    kt('việc con của người khác thì người giao duyệt', buoc(b, c1['id'], 'nhan') == 200 and buoc(b, c1['id'], 'xong') == 200 and mot(b, c1['id'])['viec']['tt'] == 2 and buoc(a, c1['id'], 'duyet') == 403 and buoc(tn, c1['id'], 'duyet') == 200)
    k = D['muc'][0]['id']
    kt('tích bước nhỏ, tiến độ tính cả bước và việc con', a.post(V + '/muc', {'id': p, 'viec': 'tich', 'muc': k, 'xong': True})[0] == 200 and mot(tn, p)['viec']['pt'] == 75, mot(tn, p)['viec'])
    kt('thêm, xóa bước; dữ liệu sai bị từ chối', a.post(V + '/muc', {'id': p, 'viec': 'them', 'nd': 'Báo lại'})[1].get('muc', [])[-1:][0]['nd'] == 'Báo lại' and len(a.post(V + '/muc', {'id': p, 'viec': 'xoa', 'muc': k})[1]['muc']) == 2 and [a.post(V + '/muc', {'id': p, **n})[0] for n in ({'viec': 'x'}, {'viec': 'tich', 'muc': 'a', 'xong': True}, {'viec': 'tich', 'muc': 1, 'xong': 'co'}, {'viec': 'them', 'nd': ' '})] == [400] * 4)
    kt('không tích được bước của việc khác', a.post(V + '/muc', {'id': c2['id'], 'viec': 'tich', 'muc': D['muc'][1]['id'], 'xong': True})[0] == 409 and [i['xong'] for i in mot(a, p)['muc']] == ['', ''])
    kt('chỉ một cấp việc con, hạn không sau việc cha', giao(a, 'a', cha_id=p, han=ngay(9))[0] == 400 and giao(tn, 'b', cha_id=c1['id'])[0] == 400)
    kt('không giao việc con cho người ngoài quyền', giao(a, 'b', cha_id=p)[0] == 403 and giao(tn, 'a', con=[{'ten': 'Việc con', 'ai': I['c']}])[0] == 403 and giao(b, 'b', cha_id=p)[0] == 403)
    kt('việc con sai dạng bị từ chối, không ghi nửa chừng', [giao(tn, 'a', ten='Không được ghi', **n)[0] for n in ({'con': [{'ten': ''}]}, {'con': 'x'}, {'con': [1]}, {'con': [{'ten': 'Việc con'}] * 11}, {'muc': ['x'] * 61}, {'cha_id': 999})] == [400] * 5 + [404] and not tn.get(f"{V}/bang?q={quote('khong duoc ghi')}")[1]['tong'])
    c3 = giao(a, 'a', ten='Tự chia thêm', cha_id=p)[1]['id']
    kt('người làm tự chia thêm việc con cho mình', mot(tn, p)['viec']['con'] == {'tong': 3, 'xong': 2} and mot(a, c3)['viec']['tt'] == 1 and mot(a, c3)['viec']['duyet'] == 0)
    kt('xong hết thì gửi duyệt được, sau đó khóa các bước', buoc(a, c3, 'xong') == 200 and buoc(a, p, 'xong') == 200 and a.post(V + '/muc', {'id': p, 'viec': 'them', 'nd': 'x'})[0] == 409 and giao(a, 'a', cha_id=p)[0] == 409 and buoc(tn, p, 'duyet') == 200 and mot(a, p)['viec']['pt'] == 100)
    r = giao(tn, 'a', ten='Việc sẽ hủy', con=[{'ten': 'Con của a'}, {'ten': 'Con của b', 'ai': I['b']}])[1]['id']
    cb = next(i['id'] for i in mot(tn, r)['con'] if i['ai']['id'] == I['b'])
    kt('hủy việc cha thì việc con hủy theo, người làm việc con được báo', buoc(tn, r, 'bo') == 200 and b.get(f'{V}/mot?id={cb}')[0] == 404 and any(i['nd'] == 'Con của b' for i in tin(b, 'viec_kq')))
    # ---------- Trao đổi ----------
    s = tn.post(V + '/loi', {'id': c3, 'nd': 'Em làm tới đâu rồi'})[0]
    kt('trao đổi trong phiếu, người làm có chuông', s == 200 and any(i['nd'] == 'Em làm tới đâu rồi' for i in tin(a, 'hoi_dap')) and mot(a, c3)['buoc'][0]['nd'] == 'Em làm tới đâu rồi' and mot(a, c3)['viec']['loi'] == 1 and a.post(V + '/loi', {'id': c3, 'nd': ''})[0] == 400)
    # ---------- Nhóm chat ----------
    pid = tn.post(C + 'nhom', {'ten': 'Nhóm thử', 'nguoi': [I['a'], I['c']]})[1]['phong']['id']
    kt('giao việc cho nhóm: người làm phải ở trong nhóm', giao(tn, 'b', phong_id=pid)[0] == 400 and giao(b, 'b', phong_id=pid)[0] == 404)
    g = giao(tn, 'a', ten='Việc của nhóm', phong_id=pid, con=[{'ten': 'Phần của nhóm'}])[1]['id']
    kt('cả nhóm xem được việc của nhóm, người ngoài nhóm thì không', mot(c, g)['viec']['phong'] == {'id': pid, 'ten': 'Nhóm thử'} and len(mot(c, g)['con']) == 1 and mot(c, g)['viec']['lam'] == [] and b.get(f'{V}/mot?id={g}')[0] == 404)
    kt('bảng việc của nhóm', c.get(f'{V}/bang?phong={pid}')[1]['tong'] == 2 and b.get(f'{V}/bang?phong={pid}')[0] == 404 and b.get(f'{V}/tong?phong={pid}')[0] == 404)
    ds = c.get(f'{C}tin?p={pid}')[1]['ds']
    kt('trong nhóm có tin báo kèm nút mở phiếu', any(i['kieu'] == 'ht' and f'viec={g}' in i.get('chuyen', '') for i in ds), ds)
    c.post(C + 'nhom/roi', {'id': pid})
    kt('rời nhóm thì hết xem được', c.get(f'{V}/mot?id={g}')[0] == 404)
    # ---------- Phiếu mở từ việc trong chat ----------
    t = tn.post(C + 'viec', {'p': pid, 'nd': 'Chụp 3 mẫu mới\nLấy ánh sáng tự nhiên', 'ai': [I['a'], I['tn']], 'han': ngay(2) + 'T09:00'})[1]['tin']['id']
    tc = lambda u: u.get(V + '/toi')[1]['chat']['tong']  # noqa: E731
    r = a.get(f'{V}/tu-chat?tin={t}')[1]; 'ten' in r or print('TU-CHAT', r)
    kt('điền sẵn từ lời việc trong chat', (r['ten'], r['han'], r['viec_id']) == ('Chụp 3 mẫu mới', ngay(2), None) and 'ánh sáng' in r['mo_ta'] and tc(a) == 1, r)
    kt('người không có phần thì không mở được phiếu', b.get(f'{V}/tu-chat?tin={t}')[0] == 404 and giao(b, 'a', tin=t)[0] == 404 and a.get(f"{V}/tu-chat?tin={t}&nguoi={I['tn']}")[0] == 404 and giao(a, 'tn', tin=t)[0] == 403)
    s, r = giao(a, 'a', ten='Chụp 3 mẫu mới', tin=t, muc=['Chọn mẫu'])
    g = r.get('id')
    v = mot(a, g)['viec']
    kt('phiếu giữ đúng người giao trong chat, không đếm hai lần', s == 200 and v['giao']['id'] == I['tn'] and v['tt'] == 1 and tc(a) == 0 and giao(a, 'a', tin=t)[0] == 409, r)
    kt('có phiếu rồi thì không tích xong trong chat', a.post(C + 'viec/xong', {'id': t, 'xong': True})[0] == 409 and mot(a, g)['tin'] == t)
    kt('duyệt phiếu thì việc trong chat xong theo', buoc(a, g, 'xong') == 200 and buoc(tn, g, 'duyet') == 200 and next(i for i in a.get(f'{C}tin?p={pid}')[1]['ds'] if i['id'] == t)['viec']['ai'] and all(bool(i[1]) == (i[0] == I['a']) for i in next(i for i in a.get(f'{C}tin?p={pid}')[1]['ds'] if i['id'] == t)['viec']['ai']))
    t2 = tn.post(C + 'viec', {'p': pid, 'nd': 'Việc thứ hai', 'ai': [I['a']], 'han': ''})[1]['tin']['id']
    g2 = giao(tn, 'a', tin=t2)[1]['id']
    kt('hủy phiếu thì việc trong chat trở lại như cũ', tc(a) == 0 and buoc(tn, g2, 'bo') == 200 and tc(a) == 1)
    # ---------- Các đường lách từng thấy khi rà mã ----------
    rieng = giao(b, 'b', ten='Việc riêng của B')[1]['id']
    kt('không lách quyền giao bằng cách gửi kèm việc cha và tin chat', [giao(b, 'gd', cha_id=rieng, tin=t2)[0], giao(b, 'gd', cha_id=rieng)[0], giao(b, 'gd', tin=t2, uu=True)[0]] == [403, 403, 404])
    pr = b.post(C + 'nhom', {'ten': 'Nhóm hai', 'nguoi': [I['tn'], I['a']]})[1]['phong']['id']
    t3 = b.post(C + 'viec', {'p': pr, 'nd': 'Nhờ sửa bảng giá', 'ai': [I['tn']], 'han': ngay(3) + 'T09:00'})[1]['tin']['id']
    s, r = giao(tn, 'tn', ten='Nhờ sửa bảng giá', tin=t3, con=[{'ten': 'Soát lại giá', 'ai': I['a']}, {'ten': 'Gửi bảng cũ', 'ai': I['b']}])
    g3 = r.get('id')
    con = {i['ai']['id']: i for i in mot(tn, g3)['con']}
    kt('việc con ghi đúng người chia, người giao trong chat không tự báo xong phần của mình', mot(tn, g3)['viec']['giao']['id'] == I['b'] and all(i['giao']['id'] == I['tn'] and i['duyet'] == 1 for i in con.values()) and con[I['b']]['tt'] == 0 and buoc(b, con[I['a']]['id'], 'bo') in (403, 404), con)
    kt('có phiếu thì chưa hủy phiếu chưa thu hồi được tin', b.post(C + 'thu-hoi', {'id': t3})[0] == 409)
    g4 = giao(tn, 'a', ten='Việc có phần của quản lý', con=[{'ten': 'Phần của trưởng nhóm', 'ai': I['tn']}])[1]['id']
    k = mot(tn, g4)['con'][0]
    kt('quản lý không tự duyệt phần của mình qua việc con', k['duyet'] == 1 and buoc(tn, k['id'], 'xong') == 200 and mot(tn, k['id'])['viec']['tt'] == 2 and buoc(tn, k['id'], 'duyet') == 403)
    kt('rút hạn việc cha sớm hơn việc con còn mở thì bị chặn', (giao(tn, 'a', cha_id=g4, ten='Phần nữa', han=ngay(5))[0], tn.post(V, {'id': g4, 'ten': 'Việc có phần của quản lý', 'xong_khi': 'Có ghi kết quả', 'han': ngay(1), 'uu': False, 'duyet': True})[0]) == (200, 400))
    cn = next(i for i in mot(a, g4)['con'] if i['ai']['id'] == I['a'])
    kt('xin lùi hạn việc con quá hạn việc cha thì bị chặn', a.post(V + '/lui', {'viec': cn['id'], 'han': ngay(9), 'ly_do': 'Chưa kịp'})[0] == 400)
    m.crm('UPDATE giao_viec SET han=? WHERE id=?', ngay(-1), g4)
    kt('việc cha đã trễ vẫn chia được việc con hạn hôm nay', giao(tn, 'a', cha_id=g4, ten='Làm nốt hôm nay', han=NAY)[0] == 200 and giao(tn, 'a', cha_id=g4, ten='Để mai', han=ngay(1))[0] == 400)
    m.crm('UPDATE giao_viec SET bo=1 WHERE id IN(?,?) OR cha_id IN(?,?)', g3, g4, g3, g4)
    m.crm('UPDATE giao_viec SET bo=1 WHERE id=?', rieng)
    # ---------- Bảng việc, tổng hợp ----------
    x = giao(tn, 'b', ten='Đối soát đơn hoàn', uu=True, han=NAY)[1]['id']
    y = giao(tn, 'b', ten='Kiểm kho cuối tháng')[1]['id']
    m.crm('UPDATE giao_viec SET han=? WHERE id=?', ngay(-2), y)
    cot = lambda q='', u=tn: {k['khoa']: k for k in u.get(f'{V}/bang?{q}')[1]['cot']}  # noqa: E731
    k = cot(f"ai={I['b']}")
    kt('xếp theo hạn đúng cột', [k[i]['tong'] for i in ('tre', 'nay', 'sap', 'duyet', 'xong')] == [1, 1, 0, 0, 1] and k['tre']['ds'][0]['id'] == y and k['nay']['ds'][0]['id'] == x, {i: v['tong'] for i, v in k.items()})
    kt('xếp theo bước, ưu tiên, người', cot(f"ai={I['b']}&nhom=buoc")['0']['tong'] == 2 and cot(f"ai={I['b']}&nhom=uu")['uu']['tong'] == 1 and str(I['b']) in cot('nhom=nguoi'))
    kt('tìm không dấu, tìm theo mã', tn.get(f"{V}/bang?q={quote('doi soat')}")[1]['tong'] == 1 and tn.get(f'{V}/bang?q=V{y}')[1]['tong'] == 1 and tn.get(f"{V}/bang?q={quote('%')}")[1]['tong'] == 0)
    kt('ẩn việc con', tn.get(f'{V}/bang?an_con=1')[1]['tong'] < tn.get(f'{V}/bang')[1]['tong'])
    r = tn.get(f'{V}/bang?cot=tat-ca&moi=10&trang=1')[1]
    kt('xem danh sách theo trang', len(r['ds']) == min(10, r['tong']) and len({i['id'] for i in r['ds']}) == len(r['ds']))
    kt('người khác chỉ đếm việc mình được thấy', la.get(f'{V}/bang')[1]['tong'] == 0 and la.get(f'{V}/tong')[1]['nguoi'] == [] and gd.get(f'{V}/bang')[1]['tong'] >= tn.get(f'{V}/bang')[1]['tong'])
    kt('lọc bậy bị từ chối', [tn.get(f'{V}/bang?{q}')[0] for q in ('nhom=x', 'cot=x', 'ai=x', 'kq=1;', 'mt=a')] == [400] * 5)
    r = tn.get(f'{V}/tong')[1]
    kt('tổng hợp khớp bảng việc', r['tre'] == cot()['tre']['tong'] and r['nay'] == cot()['nay']['tong'] and r['xong'] == cot()['xong']['tong'] == sum(i['xong'] for i in r['ngay']) == sum(i['xong'] for i in r['nguoi']) and len(r['ngay']) == 14, r)
    # ---------- Bộ mẫu ----------
    M = a.get(f'{V}/mau')[1]
    kt('bộ mẫu dùng được ngay trong hộp giao việc', len(M['ds']) >= 4 and all(2 <= len(i['kq']) <= 4 and all(n['viec'] for n in i['kq']) for i in M['ds']))
    v = M['ds'][0]['kq'][0]['viec'][0]
    kt('giao theo mẫu', giao(tn, 'a', ten=v['ten'], xong_khi=v['xong_khi'], mo_ta=v['mo_ta'], muc=v['muc'], con=[{'ten': i['ten']} for i in v['con']], han=ngay(v['ngay']))[0] == 200)
