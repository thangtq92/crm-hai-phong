"""Kiểm Khách từ landing: chỉ nhận từ trang đã khai, dữ liệu xấu bị từ chối, gửi lại không thêm dòng, đúng người mới xem được, không lộ khách ra nhật ký và chuông. Dữ liệu bịa.
Chạy: python -X utf8 -B trung_tam/kiem/khach_web_kiem.py   Thêm --giu <tệp> để giữ máy mở cho việc soi màn, ghi cổng ra tệp."""
import http.client
import json
import os
import sqlite3
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import May  # noqa: E402

os.environ['HP_PROXY'] = '1'  # địa chỉ lấy ở X-Forwarded-For, để giả nhiều nơi gửi
G, F, TRANG = '/tt/api/khach-web', '/tt/api/khach-web/form', 'https://trang.thu.vn'

with May(8771) as m:
    kt = m.kt
    chu, a, b, gd = (m.nguoi(t) for t in ('chu', 'a', 'b', 'gd'))
    ia = a.get('/tt/api/toi')[1]['user']['id']
    ib = b.get('/tt/api/toi')[1]['user']['id']

    def gui(ma, d, goc=TRANG, method='POST', tho=None, ip='203.0.113.5'):
        """(mã trả lời, câu trả lời, trang được đọc trả lời)."""
        c = http.client.HTTPConnection('127.0.0.1', m.cong, timeout=20)
        c.request(method, f'/nhan/{ma}', tho if tho is not None else json.dumps(d).encode() if method == 'POST' else None, {'X-Forwarded-For': ip, 'X-Forwarded-Proto': 'https', 'Content-Type': 'text/plain', 'User-Agent': 'Mozilla/5.0 Chrome/131.0', **({'Origin': goc} if goc else {})})
        r = c.getresponse()
        t = r.read()
        c.close()
        return r.status, json.loads(t) if t[:1] == b'{' else t, r.getheader('Access-Control-Allow-Origin')

    def tot(**k):
        return {'ten': 'Khách Thử', 'sdt': '0900 000 001', 'email': '', 'cong_ty': 'Công ty Thử', 'nhu_cau': 'Cần báo giá', 'trang': TRANG + '/crm?ma=rieng#x', 'utm_source': 'facebook', 'dong_y': True, **k}

    # ---------- Quyền, khai nơi nhận ----------
    kt('nhân viên, lãnh đạo không khai được nơi nhận', [a.get(F)[0], a.post(F, {})[0], gd.get(F)[0], gd.post(F, {})[0]] == [403] * 4)
    kt('chưa được chọn thì không có màn, không xem được', a.get(G)[0] == 403 and 'khach-web' not in a.get('/tt/api/toi')[1]['user']['quyen'] and 'khach-web' in chu.get('/tt/api/toi')[1]['user']['quyen'])
    for v in ('http://trang.thu.vn', 'https://x@trang.thu.vn', 'javascript:alert(1)', 'https://localhost', 'https://127.0.0.1', '*', 'https://*.vn', ''):
        kt(f'từ chối địa chỉ trang lạ {v}', chu.post(F, {'ten': 'Thử', 'trang': [v]})[0] == 400)
    kt('từ chối dữ liệu sai kiểu', all(chu.post(F, {'ten': 'Thử', 'trang': [TRANG], **k})[0] == 400 for k in ({'trang': 'x'}, {'trang': []}, {'nguoi': 'x'}, {'nguoi': [999999]}, {'nguoi': [{}]}, {'du_an_id': 99999}, {'ten': ''})))
    f1 = chu.post(F, {'ten': 'Trang A', 'trang': ['Trang.thu.vn/gioi-thieu'], 'nguoi': [ia]})[1]
    f2 = chu.post(F, {'ten': 'Trang B', 'trang': [TRANG], 'nguoi': []})[1]
    kt('tạo được, mã khó đoán', len(f1.get('ma', '')) == 22 and f1['ma'] != f2['ma'], f1)

    # ---------- Nhận ----------
    kt('đúng trang thì nhận', gui(f1['ma'], tot()) == (200, {'ok': True}, TRANG), gui)
    kt('trang lạ, không nói từ đâu, mã sai: cùng một câu, không cho đọc', len({json.dumps(gui(*v)) for v in ((f1['ma'], tot(), 'https://la.vn'), (f1['ma'], tot(), None), (f1['ma'], tot(), 'null'), ('a' * 22, tot()), ('x', tot()), ("' OR 1=1 --".replace(' ', '%20'), tot()))}) == 1 and gui(f1['ma'], tot(), 'https://la.vn')[0::2] == (403, None))
    kt('mở bằng GET thì không được', gui(f1['ma'], {}, method='GET')[0] == 403)
    k = chu.get(G)[1]['ds'][0]
    kt('số về một dạng, địa chỉ trang bỏ phần riêng', (k['sdt'], k['trang'], k['utm_source'], k['dong_y'], k['tt']) == ('0900000001', TRANG + '/crm', 'facebook', 1, 'moi'), k)
    kt('gửi lại trong ngày thì gộp, ghi thêm điều mới', gui(f1['ma'], tot(sdt='+84 900000001', nhu_cau='Gọi sau 5 giờ'))[0] == 200 and [(k['lan'], k['nhu_cau']) for k in chu.get(G)[1]['ds']] == [(2, 'Cần báo giá\nGọi sau 5 giờ')], chu.get(G)[1]['ds'])
    xem = lambda f, q='': chu.get(f"{G}?form={f['id']}&moi=100{q}")[1]  # noqa: E731
    f3 = chu.post(F, {'ten': 'Trang C', 'trang': [TRANG], 'nguoi': []})[1]
    noi = lambda i, **k: gui(f3['ma'], tot(**k), ip=f'198.51.100.{i}')[0]  # noqa: E731
    noi(1, sdt='0900000011', email='a@thu.vn')
    noi(2, sdt='0900000012', email='a@thu.vn')
    kt('cùng email mà số khác: giữ cả hai số, không bỏ số khách vừa để lại', sorted(k['sdt'] for k in xem(f3)['ds']) == ['0900000011', '0900000012'], xem(f3))
    noi(3, sdt='', email='b@thu.vn')
    noi(4, sdt='0900000013', email='b@thu.vn')
    kt('lần sau mới cho số thì điền vào dòng cũ', [(k['sdt'], k['lan']) for k in xem(f3)['ds'] if k['email'] == 'b@thu.vn'] == [('0900000013', 2)], xem(f3))
    k = next(k for k in xem(f3)['ds'] if k['sdt'] == '0900000013')
    for v in ([], {}, 5):
        kt(f'trạng thái sai kiểu {v}: 400, không hỏng máy', chu.post(G, {'id': k['id'], 'sua': 0, 'tt': v})[0] == 400)
    kt('số lần sửa sai kiểu: 400', all(chu.post(G, {'id': k['id'], 'sua': v, 'tt': 'goi'})[0] == 400 for v in (2**70, True, None, '0', -1)))
    chu.post(G, {'id': k['id'], 'sua': 0, 'tt': 'thoi'})
    noi(5, sdt='0900000013', email='b@thu.vn')
    kt('khách đã loại mà gửi lại thì là khách mới', [k['tt'] for k in xem(f3)['ds'] if k['sdt'] == '0900000013'] == ['moi', 'thoi'])
    ma = [gui(f3['ma'], tot(sdt=f'09000002{i:02d}'), ip=f'2001:db8:1:1::{i + 1:x}')[0] for i in range(14)]
    kt('đổi địa chỉ trong cùng một mạng IPv6 không né được trần', 429 in ma, ma)
    for i in range(205):
        gui(f3['ma'], tot(sdt=f'0901{i:06d}'), ip=f'100.{64 + i // 200}.{i % 200}.9')
    d = xem(f3)
    kt('bị gửi dồn: không từ chối ai, phần dư vào ngăn Nghi gửi rác', d['dem']['rac'] > 0 and gui(f3['ma'], tot(sdt='0902000001'), ip='192.0.2.77')[0] == 200 and xem(f3, '&tim=0902000001')['tong'] == 1, d['dem'])
    kt('form khác không bị ảnh hưởng', gui(f1['ma'], tot(sdt='0902000002'), ip='192.0.2.78')[0] == 200 and xem(f1, '&tim=0902000002')['ds'][0]['tt'] == 'moi')
    X = G + '/xoa'
    kt('chỉ Chủ xóa được', [a.post(X, {'rac': True})[0], gd.post(X, {'rac': True})[0]] == [403, 403])
    kt('dọn rác chỉ đụng ngăn rác của form đó', chu.post(X, {'rac': True, 'form': f3['id']})[0] == 200 and xem(f3)['dem']['rac'] == 0 and xem(f3)['dem']['moi'] == d['dem']['moi'])
    i = xem(f1, '&tim=0902000002')['ds'][0]['id']
    kt('xóa một khách', chu.post(X, {'id': i})[1] == {'so': 1} and chu.post(X, {'id': i})[0] == 404 and chu.post(X, {})[0] == 400)
    for ten, d in (('thiếu tên', {'ten': ''}), ('số sai', {'sdt': '12345'}), ('không có số lẫn email', {'sdt': ''}), ('chưa đồng ý', {'dong_y': False}), ('đồng ý giả', {'dong_y': 'true'})):
        kt(f'từ chối: {ten}', gui(f2['ma'], tot(**d))[0] == 400)
    m_ = lambda **k: gui(f2['ma'], tot(**k))  # noqa: E731
    time.sleep(.1)

    # ---------- Người xem ----------
    kt('người được chọn thấy đúng nơi nhận của mình', [k['form'] for k in a.get(G)[1]['ds']] == ['Trang A'] and 'khach-web' in a.get('/tt/api/toi')[1]['user']['quyen'] and b.get(G)[0] == 403)
    kid = a.get(G)[1]['ds'][0]
    sua = lambda n, **k: n.post(G, {'id': kid['id'], 'sua': kid['sua'], **k})  # noqa: E731
    kt('người ngoài không sửa được', sua(b, tt='chot')[0] == 403 and gd.post(G, {'id': kid['id'], 'sua': 0, 'tt': 'chot'})[0] == 403)
    kt('không giao cho người chưa được xem', sua(a, phu_trach=ib)[0] == 400 and sua(a, tt='la')[0] == 400 and sua(a)[0] == 400)
    kt('sửa được', sua(a, tt='goi', phu_trach=ia, ghi_chu='Đã gọi')[0] == 200)
    kt('mở từ trước mà lưu sau thì không đè', sua(chu, tt='thoi')[0] == 409 and xem(f1)['ds'][0]['tt'] == 'goi')
    kt('lọc, tìm', xem(f1, '&tt=goi')['tong'] == 1 and xem(f1, '&tt=chot')['ds'] == [] and xem(f1, '&tim=0900000')['tong'] == 1 and xem(f1, '&tim=%25')['tong'] == 0)
    kt('tham số lạ không làm hỏng', all(chu.get(G + v)[0] in (200, 400) for v in ('?trang=-1', '?trang=x', '?moi=99999', '?form=x', '?id=0', '?tt=x', '?trang=9999999999999999999')))

    # ---------- Dừng nhận, máy gửi rác, trần ----------
    c = sqlite3.connect(next(os.path.join(m.tam, 'trung-tam', t) for t in ('crm.db', 'nhan-su.db') if os.path.exists(os.path.join(m.tam, 'trung-tam', t))), timeout=10)
    vet = json.dumps([c.execute('SELECT * FROM nhat_ky').fetchall(), c.execute('SELECT * FROM tb_tin').fetchall()], ensure_ascii=False, default=str)
    kt('có chuông, không kèm tên hay số khách', 'khách mới từ landing' in vet or 'Có khách mới từ landing' in vet, vet[-300:])
    kt('nhật ký, chuông không lộ khách', not any(s in vet for s in ('Khách Thử', '0900000001', 'Công ty Thử')))
    f4 = chu.post(F, {'ten': 'Trang D', 'trang': [TRANG], 'nguoi': []})[1]
    chuong = lambda: c.execute("SELECT COALESCE(SUM(so),0) FROM tb_tin WHERE gop=?", (f"kw:{f4['id']}",)).fetchone()[0]  # noqa: E731
    lan = lambda i, **k: gui(f4['ma'], tot(sdt='0903000001', **k), ip=f'198.51.101.{i}')[0]  # noqa: E731
    lan(1)
    c.execute("UPDATE kw_khach SET tt='rac' WHERE form_id=?", (f4['id'],))  # như khách gửi đúng lúc form bị gửi dồn
    c.execute('DELETE FROM tb_tin WHERE gop=?', (f"kw:{f4['id']}",))
    c.commit()
    lan(2, nhu_cau='Cần gọi gấp')
    k = xem(f4)['ds']
    kt('khách ở ngăn rác gửi lại lúc hết dồn: về Mới, có chuông, giữ điều mới ghi', [(r['tt'], r['lan'], 'Cần gọi gấp' in r['nhu_cau']) for r in k] == [('moi', 2, True)] and chuong() == 1, (k, chuong()))
    lan(3)
    kt('gửi lần nữa thì không báo chuông lần hai', chuong() == 1 and xem(f4)['ds'][0]['lan'] == 3, chuong())
    chu.post(G, {'id': k[0]['id'], 'sua': 0, 'tt': 'rac'})
    lan(4)
    kt('người đã tự xếp vào ngăn rác thì gửi lại vẫn ở đó', [r['tt'] for r in xem(f4)['ds']] == ['rac'] and chuong() == 1, xem(f4)['ds'])
    # Ngăn rác sắp đầy: người nhận và Chủ biết trước khi lượt cũ bị bỏ. f3 đang bị gửi dồn từ phần trên
    ichu, r3 = chu.get('/tt/api/toi')[1]['user']['id'], f3['id']
    chu.post(F, {'id': r3, 'ten': 'Trang C', 'trang': [TRANG], 'nguoi': [ia]})
    def day(n):  # đưa ngăn rác của f3 về đúng n dòng
        c.execute("DELETE FROM kw_khach WHERE form_id=? AND tt='rac'", (r3,))
        c.executemany("INSERT INTO kw_khach(form_id,ten,sdt,tt,luc,cuoi) VALUES(?,'Rác thử',?,'rac','2026-01-01T00:00:00','2026-01-01T00:00:00')", [(r3, f'0904{i:06d}') for i in range(n)])
        c.commit()
    keu = lambda: sorted(r[0] for r in c.execute("SELECT tai_khoan_id FROM tb_tin WHERE tieu LIKE 'Ngăn Nghi gửi rác%'"))  # noqa: E731
    rac = lambda i: gui(f3['ma'], tot(sdt=f'0905{i:06d}'), ip=f'198.51.102.{i}')[0]  # noqa: E731
    day(1598)
    kq = [(rac(i), keu()) for i in (1, 2, 3)]
    kt('ngăn rác tới 80%: người nhận và Chủ mỗi người một chuông trong ngày, lượt sau không kêu thêm', kq == [(200, []), (200, sorted((ia, ichu))), (200, sorted((ia, ichu)))], kq)
    bo = lambda n: next((f.get('rac_bo') for f in n.get(G + f'?form={r3}')[1]['form'] if f['id'] == r3), None)  # noqa: E731
    truoc = bo(a)
    day(2000)
    rac(4), rac(5)
    d = xem(f3, '&tt=rac')
    kt('đầy thì vẫn giữ trần, bỏ lượt cũ nhất, màn nói đã bỏ mấy lượt', (truoc, bo(a), bo(chu)) == (0, 2, 2) and d['tong'] == 2000 and xem(f3, '&tim=0904000001')['tong'] == 0 and xem(f3, '&tim=0905000005')['tong'] == 1 and len(keu()) == 2, (truoc, bo(a), d['tong']))
    vet = json.dumps(c.execute("SELECT tieu,nd FROM tb_tin WHERE tieu LIKE 'Ngăn Nghi gửi rác%'").fetchall(), ensure_ascii=False)
    kt('chuông ngăn rác không có tên, số khách', 'Trang C' in vet and not any(s in vet for s in ('Rác thử', 'Khách Thử', '0904', '0905')), vet)
    fid = f2['id']
    chu.post(F, {'id': fid, 'ten': 'Trang B', 'trang': [TRANG], 'nguoi': [], 'bat': False})
    kt('tạm dừng thì thôi nhận, mã giữ nguyên', m_()[0] == 403 and next(f for f in chu.get(F)[1]['ds'] if f['id'] == fid)['ma'] == f2['ma'])
    chu.post(F, {'id': fid, 'ten': 'Trang B', 'trang': [TRANG], 'nguoi': [], 'bat': True})
    kt('ô bẫy có chữ: báo đã nhận nhưng không ghi', m_(website='http://rac', sdt='0900000009')[0] == 200 and chu.get(G + f'?form={fid}')[1]['tong'] == 0)
    kt('thân hỏng, quá lớn thì từ chối', gui(f1['ma'], None, tho=b'[1]')[0] == 400 and gui(f1['ma'], None, tho=b'x' * 20_000)[0] == 403)
    ma = [m_(sdt=f'09000001{i:02d}')[0] for i in range(14)]
    kt('gửi dồn thì bị chặn', 429 in ma and ma[-1] == 429, ma)
    kt('bị chặn thì trang vẫn đọc được lý do', gui(f2['ma'], tot())[2] == TRANG)

    if '--giu' in sys.argv:
        with open(sys.argv[sys.argv.index('--giu') + 1], 'w') as f:
            f.write(json.dumps({'cong': m.cong, 'mk': m.mk}))
        time.sleep(60)
