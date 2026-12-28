"""Kiểm Mục tiêu và Giao việc: quyền giao, bốn bước, giới hạn, chuông, số tự lấy, giấu số, thẻ Văn phòng. Dữ liệu bịa. Chạy: python -X utf8 -B trung_tam/kiem/muc_tieu_kiem.py"""
import os
import sys
import time

os.environ['HP_TB_NHIP'] = '1'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import Nguoi  # noqa: E402
from ns_du_an import May360, goi, ky, ng  # noqa: E402

T, MT, V = '/tt/api/', '/tt/api/muc-tieu', '/tt/api/viec'
NAY = time.strftime('%Y-%m-%d')
QUY = f'{NAY[:4]}-{(int(NAY[5:7]) + 2) // 3}'
SAU = f'{int(NAY[:4]) + 1}-1' if QUY[5] == '4' else f'{NAY[:4]}-{int(QUY[5]) + 1}'

with May360(0) as m:
    kt = m.kt
    m.gio(NAY + 'T07:00:00')
    for ma in ('mot', 'hai', 'ba', 'bon'):
        m.ghi_so(ma, goi([ng(1, 'Quản lý cũ', viec_nay=1)], nay=ky(don=90, hoan=6, huy=4, tien_cu=12_500_000, viec_han=40, dung_hen=30), khach={'da_mua': 200, 'mua_lai': 50, 'tong': 300, 'ngu': 1, 'chua_giao': 0}))
    chu, hr, gd, tn, a, b, c, la = (m.nguoi(t) for t in ('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'))
    I = {t: u.get(T + 'toi')[1]['user']['id'] for t, u in dict(chu=chu, hr=hr, gd=gd, tn=tn, a=a, b=b, c=c, la=la).items()}
    m.crm("DELETE FROM thanh_vien")
    m.crm("INSERT INTO thanh_vien(tai_khoan_id,du_an_id) SELECT ?,id FROM du_an", I['gd'])
    m.crm("INSERT INTO thanh_vien(tai_khoan_id,du_an_id) SELECT ?,id FROM du_an WHERE ma='mot'", I['a'])
    ngay = lambda n: time.strftime('%Y-%m-%d', time.localtime(time.time() + n * 86400))  # noqa: E731
    thu2 = 7 - time.localtime().tm_wday  # số ngày tới thứ Hai tuần sau

    def tin(u, loai):
        return [i for i in u.get(T + 'tb?loc=chua&moi=100')[1]['ds'] if i['loai'] == loai]

    def viec(ai_, **k):
        return {'ten': 'Gọi lại 40 khách', 'xong_khi': '40 khách có ghi kết quả', 'han': ngay(2), 'ai': I[ai_], 'uu': False, 'duyet': True} | k

    def giao(u, ai, **k):
        return u.post(V, viec(ai, **k))

    def buoc(u, i, v, **k):
        return u.post(V + '/buoc', {'id': i, 'viec': v} | ({'ly_do': 'Đã làm xong'} if v == 'xong' else {}) | k)[0]
    # ---------- Giao việc: quyền ----------
    kt('chưa đăng nhập thì không xem được', [Nguoi(m.cong).get(d)[0] for d in (MT, V, V + '/toi', V + '/giao', V + '/mot?id=1')] == [401] * 5)
    kt('ai cũng có màn này', all('muc-tieu' in u.get(T + 'toi')[1]['user']['quyen'] for u in (chu, hr, a, la)))
    kt('giao được cho ai', [sorted(n['id'] for n in u.get(V + '/giao')[1]['nguoi']) for u in (a, tn, hr)] == [[I['a']], sorted((I['tn'], I['a'], I['b'])), [I['hr']]] and len(gd.get(V + '/giao')[1]['nguoi']) == 8, [u.get(V + '/giao')[1]['nguoi'] for u in (a, tn, hr)])
    kt('không giao được cho người ngoài quyền', [giao(u, t)[0] for u, t in ((a, 'b'), (a, 'tn'), (tn, 'c'), (tn, 'gd'), (hr, 'a'), (la, 'a'))] == [403] * 6)
    s, r = giao(tn, 'a')
    v1 = r['id']
    kt('trưởng nhóm giao cho nhóm mình', s == 200)
    kt('người được giao có chuông', len(tin(a, 'viec_moi')) == 1 and not tin(b, 'viec_moi'))
    kt('dữ liệu sai bị từ chối', [tn.post(V, viec('a', **k))[0] for k in ({'ten': ''}, {'xong_khi': ''}, {'han': ngay(-1)}, {'han': '2026-02-31'}, {'han': ngay(400)}, {'kq_id': 999}, {'kq_id': [1]}, {'ai': 'x'}, {'ten': None})] == [400] * 9)
    kt('người ngoài không thấy, không đụng được', [u.get(f'{V}/mot?id={v1}')[0] for u in (b, c, la, hr)] == [404] * 4 and [buoc(u, v1, 'nhan') for u in (b, c)] == [404] * 2)
    kt('lọc theo người khác không lộ việc', sum(i['tong'] for i in b.get(f"{V}?ai={I['a']}")[1]['cot']) == 0 and sum(i['tong'] for i in tn.get(f"{V}?ai={I['a']}")[1]['cot']) == 1)
    # ---------- Bốn bước ----------
    kt('số chờ trên menu', a.get(T + 'ns/dem')[1]['viec'] == 1 and tn.get(T + 'ns/dem')[1]['viec'] == 0)
    kt('chỉ người làm nhận được', buoc(tn, v1, 'nhan') == 403)
    kt('chưa nhận thì chưa gửi duyệt được', buoc(a, v1, 'xong') == 409)
    kt('nhận việc, chuông tự hết', buoc(a, v1, 'nhan') == 200 and not tin(a, 'viec_moi') and buoc(a, v1, 'nhan') == 409)
    kt('người làm không tự sửa hạn, không tự hủy', a.post(V, viec('a', id=v1, han=ngay(5)))[0] == 403 and buoc(a, v1, 'bo') == 403)
    kt('gửi duyệt', buoc(a, v1, 'xong') == 200 and len(tin(tn, 'viec_duyet')) == 1 and tn.get(T + 'ns/dem')[1]['viec'] == 1)
    kt('không tự duyệt', buoc(a, v1, 'duyet') == 403)
    kt('trả lại phải có lý do', buoc(tn, v1, 'tra') == 400 and buoc(tn, v1, 'tra', ly_do='Còn thiếu 5 khách') == 200)
    t = tin(a, 'viec_kq')
    kt('người làm biết lý do trả lại, chuông duyệt tự hết', len(t) == 1 and 'thiếu 5 khách' in t[0]['nd'] and not tin(tn, 'viec_duyet'), t)
    kt('lý do còn trên việc', a.get(V + '/toi')[1]['mo'][0]['tra'] == 'Còn thiếu 5 khách')
    kt('gửi lại lần hai vẫn báo', buoc(a, v1, 'xong') == 200 and len(tin(tn, 'viec_duyet')) == 1)
    kt('duyệt xong', buoc(tn, v1, 'duyet') == 200 and buoc(tn, v1, 'duyet') == 409 and tn.get(V)[1]['cot'][3]['tong'] == 1)
    kt('lịch sử đủ các bước', [i['viec'] for i in reversed(a.get(f'{V}/mot?id={v1}')[1]['buoc'])] == ['giao', 'nhan', 'gui', 'tra', 'gui', 'duyet'])
    v2 = giao(a, 'a', ten='Tự đề xuất soạn lời gọi')[1]['id']
    kt('tự đề xuất thì đang làm luôn, quản lý trực tiếp duyệt', buoc(a, v2, 'xong') == 200 and len(tin(tn, 'viec_duyet')) == 1 and buoc(b, v2, 'duyet') == 404 and buoc(a, v2, 'duyet') == 403 and buoc(tn, v2, 'duyet') == 200)
    v3 = giao(gd, 'b', duyet=False)[1]['id']
    kt('việc không cần duyệt: xong là xong', buoc(b, v3, 'nhan') == 200 and buoc(b, v3, 'xong') == 200 and b.get(f'{V}/mot?id={v3}')[1]['viec']['tt'] == 3)
    v4 = giao(gd, 'a')[1]['id']
    kt('việc Giám đốc giao thì Giám đốc duyệt, trưởng nhóm chỉ xem', tn.get(f'{V}/mot?id={v4}')[1]['viec']['lam'] == [] and buoc(tn, v4, 'bo') == 403)
    kt('sửa hạn báo cho người làm', gd.post(V, viec('a', id=v4, han=ngay(4)))[0] == 200 and any('đổi hạn' in i['tieu'] for i in tin(a, 'viec_moi')))
    kt('hủy việc', buoc(gd, v4, 'bo') == 200 and a.get(f'{V}/mot?id={v4}')[0] == 404 and any('hủy' in i['tieu'] for i in tin(a, 'viec_kq')))
    kt('bước bậy bị từ chối', buoc(gd, v3, 'x') == 400 and gd.post(V + '/buoc', {'id': v3, 'viec': ['nhan']})[0] == 400)
    v6 = giao(a, 'a', duyet=False)[1]['id']
    kt('không tắt được duyệt để tự duyệt việc của mình', buoc(a, v6, 'xong') == 200 and a.get(f'{V}/mot?id={v6}')[1]['viec']['tt'] == 2 and buoc(tn, v6, 'tra', ly_do='Làm thêm') == 200 and a.post(V, viec('a', id=v6, duyet=False))[0] == 200 and buoc(a, v6, 'xong') == 200 and buoc(a, v6, 'duyet') == 403)
    kt('đã gửi duyệt thì không sửa được nữa', a.post(V, viec('a', id=v6, ten='Đổi tên'))[0] in (403, 409) and buoc(tn, v6, 'duyet') == 200)
    v7 = giao(gd, 'a')[1]['id']
    buoc(a, v7, 'nhan')
    [gd.post(V, viec('a', id=v7, han=ngay(n))) for n in (5, 7, 5)]
    kt('đổi hạn qua lại lần nào cũng báo', sum('đổi hạn' in i['tieu'] and ngay(5)[8:] in i['tieu'] for i in a.get(T + 'tb?loc=tat-ca&moi=100')[1]['ds']) >= 2, [i['tieu'] for i in a.get(T + 'tb?loc=tat-ca&moi=100')[1]['ds']])
    m.crm('UPDATE tai_khoan SET hoat_dong=0 WHERE id=?', I['gd'])
    kt('người giao bị khóa tài khoản: quản lý trực tiếp nhận chuông và duyệt được', buoc(a, v7, 'xong') == 200 and any(i['nd'] == 'Gọi lại 40 khách' for i in tin(tn, 'viec_duyet')) and len(tn.get(V + '/toi')[1]['cho_duyet']) == 1 and buoc(tn, v7, 'duyet') == 200)
    m.crm('UPDATE tai_khoan SET hoat_dong=1 WHERE id=?', I['gd'])
    v8 = giao(gd, 'gd')[1]['id']
    kt('Giám đốc tự đề xuất thì Chủ hệ thống được báo', buoc(gd, v8, 'xong') == 200 and len(tin(chu, 'viec_duyet')) == 1 and buoc(gd, v8, 'duyet') == 403 and buoc(chu, v8, 'duyet') == 200)
    # ---------- Tối đa 3 việc ưu tiên mỗi tuần ----------
    tuan_sau = ngay(thu2 + 1)
    ds = [giao(tn, 'b', uu=True, han=tuan_sau) for _ in range(4)]
    kt('việc ưu tiên thứ tư trong tuần bị chặn', [i[0] for i in ds] == [200, 200, 200, 400] and '3 việc ưu tiên' in ds[3][1]['loi'])
    kt('hộp giao việc biết số việc ưu tiên từng tuần', next(n['uu'] for n in tn.get(V + '/giao')[1]['nguoi'] if n['id'] == I['b']) == {ngay(thu2): 3})
    kt('tuần khác, việc thường, người khác vẫn giao được', [giao(tn, 'b', uu=True, han=ngay(0))[0], giao(tn, 'b', han=tuan_sau)[0], giao(tn, 'a', uu=True, han=tuan_sau)[0]] == [200] * 3)
    v5 = next(v for v in tn.get(f"{V}?ai={I['b']}")[1]['cot'][0]['ds'] if not v['uu'])
    kt('không lách bằng cách sửa', tn.post(V, viec('b', id=v5['id'], uu=True, han=tuan_sau))[0] == 400 and tn.post(V, viec('b', id=v5['id'], han=tuan_sau, ten='Đổi tên thôi'))[0] == 200)
    kt('gửi duyệt rồi thì nhường chỗ', buoc(b, ds[0][1]['id'], 'nhan') == 200 and buoc(b, ds[0][1]['id'], 'xong') == 200 and giao(tn, 'b', uu=True, han=tuan_sau)[0] == 200)
    kt('trả lại mà đã đủ 3 việc thì hạ xuống bình thường', buoc(tn, ds[0][1]['id'], 'tra', ly_do='Còn thiếu') == 200 and next(n['uu'] for n in tn.get(V + '/giao')[1]['nguoi'] if n['id'] == I['b'])[ngay(thu2)] == 3 and b.get(f"{V}/mot?id={ds[0][1]['id']}")[1]['viec']['uu'] == 0)
    # ---------- Mục tiêu ----------
    K = lambda **k: {'ten': 'Doanh số khách cũ', 'dau': 0, 'dich': 100, 'dv': '', 'ai': I['tn'], 'nguon': '', 'ma': ''} | k  # noqa: E731
    M = lambda *kq, **k: {'quy': QUY, 'ten': 'Bán nhiều hơn cho khách cũ', 'ai': I['gd'], 'kq': list(kq)} | k  # noqa: E731
    kt('chỉ Giám đốc, Chủ hệ thống đặt mục tiêu', [u.post(MT, M(K(), K()))[0] for u in (hr, tn, a)] == [403] * 3 and a.get(MT + f'/so?nguon=don&ma=mot&quy={QUY}')[0] == 403)
    kt('mỗi mục tiêu 2 tới 4 kết quả', [gd.post(MT, M(*[K()] * n))[0] for n in (0, 1, 5)] == [400] * 3)
    kt('số sai bị từ chối', [gd.post(MT, M(K(), K(**k)))[0] for k in ({'dich': 0}, {'dich': 'x'}, {'dau': None}, {'dau': True}, {'ten': ''}, {'nguon': 'la'}, {'nguon': 'don', 'ma': 'khong'}, {'ai': 0})] == [400] * 8 and gd.post(MT, M(K(), K(), quy='2020-1'))[0] == 400 and gd.post(MT, M(K(), 5))[0] == 400)
    s, r = gd.post(MT, M(K(nguon='hoan', ma='mot', dau=18, dich=8), K(nguon='tien_cu', dich=100), K(nguon='dung_hen', ma='hai', dau=50, dich=100), K(ten='Video đạt chuẩn', dv='video', dich=40, ai=I['a'])))
    kt('đặt được', s == 200, r)
    D = gd.get(f'{MT}?quy={QUY}')[1]
    kq = D['ds'][0]['kq']
    kt('tỷ lệ hoàn: (6+4)/(90+10), đích thấp hơn đầu quý vẫn tính đúng', (kq[0]['nay'], kq[0]['p']) == (10, 80), kq[0])
    kt('mọi dự án thì cộng lại', (kq[1]['nay'], kq[1]['p']) == (50, 50), kq[1])
    kt('đúng hẹn của một dự án', (kq[2]['nay'], kq[2]['p']) == (75, 50), kq[2])
    kt('chưa nhập thì là chưa có số, không phải 0', kq[3]['nay'] is None and kq[3]['muc'] == 'chua' and D['ds'][0]['p'] == 60 and D['ds'][0]['thieu'] == 1, D['ds'][0])
    A = a.get(f'{MT}?quy={QUY}')[1]
    kt('nhân viên thấy mục tiêu, phần trăm; con số dự án khác thì giấu', [(k['an'], k['nay'], k['p']) for k in A['ds'][0]['kq']] == [(False, 10, 80), (True, None, 50), (True, None, 50), (False, None, None)] and 'nguoi' not in A and not A['sua'], A['ds'][0]['kq'])
    kt('nhập tay: người đứng tên và cấp trên, không phải ai khác', b.post(MT + '/nhap', {'id': kq[3]['id'], 'gia_tri': 10})[0] == 403 and a.post(MT + '/nhap', {'id': kq[3]['id'], 'gia_tri': 10})[0] == 200 and a.get(f'{MT}?quy={QUY}')[1]['ds'][0]['kq'][3]['p'] == 25)
    kt('số tự lấy thì không nhập tay, số bậy bị từ chối', gd.post(MT + '/nhap', {'id': kq[0]['id'], 'gia_tri': 1})[0] == 400 and [a.post(MT + '/nhap', {'id': kq[3]['id'], 'gia_tri': g})[0] for g in ('1', None, True, 1e15, 10**400)] == [400] * 5)
    kt('điền sẵn mức đầu quý', gd.get(f'{MT}/so?nguon=hoan&ma=mot&quy={SAU}')[1] == {'truoc': 10.0, 'nay': None}, gd.get(f'{MT}/so?nguon=hoan&ma=mot&quy={SAU}'))
    gui = [{i: k[i] for i in ('id', 'ten', 'dau', 'dich', 'dv', 'nguon', 'ma')} | {'ai': k['ai']['id']} for k in kq]
    kt('sửa giữ số đã có, bỏ bớt kết quả', gd.post(MT, M(gui[3], gui[0], id=D['ds'][0]['id'], ten='Tên mới'))[0] == 200 and [(k['ten'], k['nay']) for k in gd.get(f'{MT}?quy={QUY}')[1]['ds'][0]['kq']] == [('Video đạt chuẩn', 10), ('Doanh số khách cũ', 10)])
    m.crm("DELETE FROM thanh_vien WHERE tai_khoan_id=? AND du_an_id=(SELECT id FROM du_an WHERE ma='mot')", I['gd'])
    m.crm('UPDATE ket_qua SET ai=? WHERE id=?', I['tn'], kq[0]['id'])
    m.crm('UPDATE muc_tieu SET ai=?', I['tn'])
    G = gd.get(f'{MT}?quy={QUY}')[1]['ds'][0]['kq'][1]
    kt('Giám đốc không thuộc dự án thì không thấy số, sửa tên không làm mất số', G['an'] and G['dich'] is None and gd.post(MT, M(gui[3], gui[0] | {'dau': None, 'dich': None, 'ten': 'Hoàn ít đi', 'ai': I['tn']}, ai=I['tn'], id=D['ds'][0]['id']))[0] == 200 and chu.get(f'{MT}?quy={QUY}')[1]['ds'][0]['kq'][1]['dich'] == 8)
    gm = {'id': D['ds'][0]['id']}
    kt('Giám đốc không tự mở được số đang bị giấu', [gd.post(MT, M(gui[3], gui[0] | k, **gm, **n))[0] for k, n in (({}, {}), ({'ai': I['gd']}, {'ai': I['tn']}))] == [400] * 2 and gd.post(MT, M(gui[3], gui[0] | {'dau': 0, 'dich': 10, 'ai': I['tn']}, ai=I['tn'], **gm))[0] == 200 and chu.get(f'{MT}?quy={QUY}')[1]['ds'][0]['kq'][1]['dich'] == 8)
    kt('không lấy được số dự án mình không thuộc', gd.get(f'{MT}/so?nguon=don&ma=mot&quy={QUY}')[0] == 400 and gd.get(f'{MT}/so?nguon=don&ma=&quy={QUY}')[0] == 400)
    kt('tối đa 3 mục tiêu một quý', [chu.post(MT, M(K(), K()))[0] for _ in range(3)] == [200, 200, 400] and chu.post(MT, M(K(), K(), quy=SAU))[0] == 200)
    S = a.get(f'{MT}?quy={SAU}')[1]
    kt('quý chưa bắt đầu', S['nhip'] == 0 and S['ds'][0]['muc'] == 'sau')
    kt('việc gắn kết quả đếm ở kết quả', giao(tn, 'a', kq_id=kq[0]['id'])[0] == 200 and a.get(f'{MT}?quy={QUY}')[1]['ds'][0]['kq'][1]['viec']['mo'] == 1 and sum(i['tong'] for i in a.get(f"{V}?kq={kq[0]['id']}")[1]['cot']) == 1)
    # ---------- Văn phòng, nhắc hạn ----------
    W = {p['tk']: p.get('giao') for p in gd.get(T + 'van-phong')[1]['nguoi']}
    kt('thẻ Văn phòng: tối đa 3 việc, ưu tiên trước', len(W[I['b']]['viec']) == 3 and W[I['b']]['viec'][0]['uu'] == 1 and W[I['b']]['so'] >= 4 and W[I['a']]['kq'][0]['ten'] == 'Video đạt chuẩn' and W[I['c']] is None, W)
    # ---------- Việc giao trong chat ----------
    C = T + 'tc/'
    rieng = b.post(C + 'rieng', {'nguoi': I['c']})[1]['phong']['id']
    nhom = tn.post(C + 'nhom', {'ten': 'Nhóm sale', 'nguoi': [I['b'], I['gd'], I['c']]})[1]['phong']['id']
    vc = [b.post(C + 'viec', {'p': rieng, 'nd': 'Chuyện riêng hai người', 'ai': [I['c']], 'han': ngay(2) + 'T09:00'})[1]['tin']['id'],
          tn.post(C + 'viec', {'p': nhom, 'nd': f"Gửi ảnh cho <@{I['b']}>", 'ai': [I['c'], I['b']], 'han': ngay(1) + 'T10:00'})[1]['tin']['id'], c.post(C + 'viec', {'p': nhom, 'nd': 'Tự nhớ', 'ai': [I['c']]})[1]['tin']['id']]
    CT = lambda u: u.get(V + '/toi')[1]['chat']  # noqa: E731
    THE = lambda u, i: next(p for p in u.get(T + 'van-phong')[1]['nguoi'] if p['tk'] == I[i])['giao']  # noqa: E731
    r = CT(c)
    kt('việc trong chat vào Việc của tôi: gần hạn trước, không hạn cuối, đúng người giao', r['tong'] == 3 and [v['tin'] for v in r['ds']] == [vc[1], vc[0], vc[2]] and [(bool(v['giao']), v['phong']) for v in r['ds']] == [(True, 'Nhóm sale'), (True, ''), (False, 'Nhóm sale')] and '<@' not in r['ds'][0]['ten'], r)
    kt('chỉ thấy việc của mình', [CT(u)['tong'] for u in (b, tn, gd, la)] == [1, 0, 0, 0])
    r = THE(gd, 'c')
    kt('thẻ Văn phòng đếm đủ, chỉ bày lời ở nhóm người xem có mặt', r['chat']['so'] == 3 and len(r['chat']['viec']) == 2 and 'Chuyện riêng' not in str(r) and r['so'] == 0, r)
    kt('Chủ hệ thống không ở trong nhóm thì chỉ thấy số', THE(chu, 'c')['chat'] == {'so': 3, 'tre': 0, 'viec': []}, THE(chu, 'c'))
    m.crm('UPDATE tc_viec SET han=? WHERE tin_id=?', ngay(-1) + 'T10:00', vc[1])
    kt('quá hạn thì báo trễ ở cả hai chỗ', CT(c)['ds'][0]['tre'] and THE(gd, 'c')['chat']['tre'] == 1 and THE(gd, 'c')['chat']['viec'][0]['tre'])
    xt = c.get(V + '/toi')[1]['xong_tuan']
    kt('đánh dấu xong thì rời cả hai chỗ, cộng vào số việc xong trong tuần', c.post(C + 'viec/xong', {'id': vc[1], 'xong': True, 'kq': 'Đã làm'})[0] == 200 and CT(c)['tong'] == 2 and THE(gd, 'c')['chat']['so'] == 2 and c.get(V + '/toi')[1]['xong_tuan'] == xt + 1 and CT(b)['tong'] == 1)
    m.crm("UPDATE tc_tin SET xoa='x' WHERE id=?", vc[0])
    m.crm("UPDATE tc_tv SET ra='x' WHERE phong_id=? AND tk_id=?", nhom, I['c'])
    kt('việc đã thu hồi, nhóm đã rời thì không còn', CT(c) == {'tong': 0, 'ds': []} and THE(gd, 'c') is None)
    # ---------- Tốc độ: hỏi thẳng hàm của máy chủ trên cùng dữ liệu ----------
    os.environ['HP_DU_LIEU'] = m.tam
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    from trung_tam import giao_viec, nen, viec_chat  # noqa: E402  đọc HP_DU_LIEU lúc nạp nên phải nạp ở đây
    d, cau = nen.db(), []
    mau, u = nen.one(d.execute(giao_viec.COT + ' LIMIT 1')), nen.one(d.execute('SELECT * FROM tai_khoan WHERE id=?', (I['tn'],)))
    d.set_trace_callback(cau.append)
    lam = [v['lam'] for v in giao_viec.hien([{**mau, 'ai': I[i], 'giao': I['gd'], 'tt': 1, 'hm_id': None} for i in 'abab'], u)]
    kt('danh sách việc của người dưới quyền: hỏi người đã khóa một lần, không hỏi theo từng việc', sum('hoat_dong=0' in s for s in cau) == 1 and lam == [[]] * 4, [cau, lam])
    cau.clear()
    viec_chat.cho_the(I['gd'], list(range(1, 201)))  # công ty đông người mới lộ: ít người thì máy tự chọn đúng đường
    d.set_trace_callback(None)
    ke = [i[3] for i in d.execute('EXPLAIN QUERY PLAN ' + next(s for s in cau if 'ROW_NUMBER' in s))]
    vi = lambda b: next(i for i, s in enumerate(ke) if s.startswith((f'SEARCH {b} ', f'SCAN {b} ')))  # noqa: E731
    kt('thẻ Văn phòng đi từ việc trong chat, không đọc hết tin của các nhóm', vi('w') < vi('t'), ke)
    m.crm('UPDATE giao_viec SET han=? WHERE ai=? AND tt<2', ngay(-1), I['b'])
    m.gio(NAY + 'T09:00:00')
    m.crm('DELETE FROM tb_tin')
    lam = time.localtime().tm_wday != 6
    het = time.time() + 8
    while time.time() < het and not tin(b, 'viec_han'):
        time.sleep(.3)
    t = tin(b, 'viec_han')
    kt('sáng báo việc trễ một tin gộp; Chủ nhật thì thôi', len(t) == 1 and 'trễ hạn' in t[0]['tieu'] if lam else not t, t)
    kt('việc trễ được đánh dấu', b.get(V + '/toi')[1]['mo'][0]['tre'] is True)
    bo = gd.post(MT + '/bo', {'id': D['ds'][0]['id']})[0]
    kt('bỏ mục tiêu, việc vẫn còn', bo == 200 and a.post(MT + '/bo', {'id': 2})[0] == 403 and any(v['kq_id'] == kq[0]['id'] for v in a.get(V + '/toi')[1]['mo']))
