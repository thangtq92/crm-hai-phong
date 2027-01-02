"""Quản trị marketing của dự án Dịch vụ: chưa giao là chưa bắt đầu, chờ việc trước, chiến dịch, bài, chỉ số, rủi ro, cuộc họp, sức khỏe, kế hoạch mẫu, quyền và chống ghi trùng."""
import json
import os
import subprocess
import sys

from kiem.dich_vu import ng, sua_khai


def kiem(t):
    ok, ql, a, b, la = t.ok, t.ql, t.s1, t.s2, t.la
    A, B = t.id1, t.id2
    from crm import dv_kpi as K, dv_mkt as M
    from crm.core import Loi

    def moi(m, duong, **k):
        st, r = m.post(duong, **k)
        ok(f'thêm được {duong}', st == 200 and r.get('id'), (st, r, k))
        return (r or {}).get('id')

    def ko(ten, kq, ma=(400, 403, 404, 409)):
        ok(ten, kq[0] in ma and kq[1].get('loi'), kq)

    # ---------- Kế hoạch: chưa giao là chưa bắt đầu ----------
    h1 = moi(ql, 'dv/hm', ten='Chưa ai nhận', khach_duyet=False)
    d = ql.get('dv/hm', tt='chua')[1]
    h = next(x for x in d['ds'] if x['id'] == h1)
    ok('chưa giao: nút chính là Giao người, không có Gửi duyệt', h['chua'] and 'giao' in h['nut'] and 'gui' not in h['nut'] and 'vuong' not in h['nut'], h['nut'])
    ok('ô đếm chưa bắt đầu khớp danh sách', d['so']['chua'] == d['tong'] and d['so']['lam'] == d['tong'] + ql.get('dv/hm', tt='dang')[1]['tong'], d['so'])
    ko('không gửi duyệt được khi chưa giao', ql.post('dv/hm/buoc', id=h1, viec='gui', nd='đã làm xong'))
    ql.post('dv/hm/loat', ids=[h1], dat={'lam_id': A, 'han': ng(3)}, lui=0)
    h = ql.get('dv/hm/mot', id=h1)[1]
    ok('giao xong thì gửi duyệt được', not h['chua'] and 'gui' in h['nut'] and 'giao' not in h['nut'], h['nut'])
    h2 = moi(ql, 'dv/hm', ten='Làm sau', lam_id=A, han=ng(5), truoc_id=h1, khach_duyet=False)
    kq = a.post('dv/hm/buoc', id=h2, viec='gui', nd='đã làm xong')
    ok('việc trước chưa xong thì hỏi lại', kq[0] == 409 and 'Chưa ai nhận' in kq[1]['loi'], kq)
    ok('vẫn gửi thì được, lịch sử ghi rõ', a.post('dv/hm/buoc', id=h2, viec='gui', nd='đã làm xong', van_gui=True)[0] == 200 and any('việc trước chưa xong' in s['nd'] for s in ql.get('dv/hm/mot', id=h2)[1]['lich_su']))
    ko('chờ nhau thành vòng thì chặn', ql.post('dv/hm', id=h1, ten='Chưa ai nhận', truoc_id=h2, lam_id=A, han=ng(3)))
    g = ql.get('dv/hm', gom='1')[1]
    ok('gom theo giai đoạn đủ số', sum(x['tong'] for x in g['gom']) == g['so']['tong'], g['gom'])
    gap = ','.join(str(x['id']) for x in g['gom'])
    ok('thu gọn hết thì không còn dòng, tổng từng giai đoạn vẫn đủ', ql.get('dv/hm', gom='1', gap=gap)[1]['tong'] == 0 and ql.get('dv/hm', gom='1', gap=gap)[1]['gom'] == g['gom'])
    ok('không gom thì dạng cũ giữ nguyên', 'gom' not in ql.get('dv/hm')[1])
    r1, r2 = (ql.post('dv/hm', ten='Bấm hai lần', ma_gui='hm-1', khach_duyet=False)[1] for _ in range(2))
    ok('bấm thêm hạng mục hai lần chỉ ra một', r1 == r2 and ql.get('dv/hm', q='Bấm hai lần')[1]['tong'] == 1, (r1, r2))

    # ---------- Chiến dịch ----------
    cd = dict(ten='Chiến dịch thử', muc_tieu='Có khách', kenh=['fb', 'web'], tu=ng(-9), den=ng(10), lam_id=A, tt=1, ngan_sach='10.000.000', da_chi='', kpi=[{'ten': 'Khách', 'don_vi': 'khách', 'muc': '100', 'thuc': ''}])
    c1 = moi(ql, 'dv/cd', **cd, ma_gui='cd-1')
    ok('bấm lại cùng mã gửi không sinh chiến dịch thứ hai', ql.post('dv/cd', **cd, ma_gui='cd-1')[1]['id'] == c1 and ql.get('dv/cd')[1]['tong'] == 1)
    c = ql.get('dv/cd/mot', id=c1)[1]
    ok('số tiền đọc đúng, chưa chi để trống chứ không thành 0', c['ngan_sach'] == 10_000_000 and c['da_chi'] is None and c['kpi'][0]['thuc'] is None and c['muc_do'] == 'xam', c)
    for ten, k in (('kênh lạ', dict(kenh=['x'])), ('ngày ngược', dict(tu=ng(5), den=ng(1))), ('tiền âm', dict(ngan_sach='-5')), ('tiền là chữ', dict(ngan_sach='nhiều')), ('trạng thái lạ', dict(tt=9)), ('chỉ số trùng tên', dict(kpi=[{'ten': 'A'}, {'ten': 'a'}])), ('chạy mà không có ngày', dict(tu='', den='')), ('thiếu tên', dict(ten=' '))):
        ko('chiến dịch sai bị chặn: ' + ten, ql.post('dv/cd', **{**cd, **k}), (400,))
    c2 = [moi(ql, 'dv/cd', ten=f'Chiến dịch phụ {n}', ngan_sach=ns, da_chi=chi) for n, (ns, chi) in enumerate((('10.000.000', '5.000.000'), ('', '20.000.000')))]
    tien = ql.get('dv/cd')[1]['tien']
    ok('đã dùng bao nhiêu phần trăm: chỉ so phần chi của chiến dịch có ngân sách, phần chi ngoài để riêng', tien == dict(ngan_sach=20_000_000, da_chi=25_000_000, chua_nhap=1, chi_co_ns=5_000_000, chi_ngoai=20_000_000), tien)
    for i in c2:
        ql.post('dv/cd/bo', id=i)
    kc = a.get('dv/cd')[1]
    ok('người phụ trách thấy chiến dịch nhưng không thấy ngân sách', kc['tong'] == 1 and 'ngan_sach' not in kc['ds'][0] and kc['tien'] is None and 'ngan_sach' not in a.get('dv/cd/mot', id=c1)[1], kc)
    ok('người khác không thấy', b.get('dv/cd')[1]['tong'] == 0 and b.get('dv/cd/mot', id=c1)[0] == 404 and b.post('dv/cd/so', id=c1, kpi=[])[0] == 404 and b.post('dv/cd/loi', id=c1, nd='x')[0] == 404)
    ko('nhân viên không sửa được chiến dịch', a.post('dv/cd', id=c1, **cd), (403,))
    a.post('dv/cd/so', id=c1, kpi=[{'id': c['kpi'][0]['id'], 'thuc': '20'}], da_chi='999')
    c = ql.get('dv/cd/mot', id=c1)[1]
    ok('người phụ trách ghi kết quả, không ghi được tiền', c['kpi'][0]['thuc'] == 20 and c['da_chi'] is None, c)
    ok('đạt 20% khi qua nửa thời gian là chậm', c['dat'] == 20 and c['thoi_gian'] == 50 and c['muc_do'] == 'do', (c['dat'], c['thoi_gian'], c['muc_do']))
    ko('sửa trên bản cũ thì báo', ql.post('dv/cd', id=c1, updated='2020-01-01T00:00:00', **cd), (409,))

    # ---------- Bài ----------
    b1 = moi(a, 'dv/bai', ten='Bài một', kenh='fb', nd='Chữ bài', cd_id=c1, ngay=ng(1), ma_gui='b-1')
    ok('bấm lại không sinh bài thứ hai', a.post('dv/bai', ten='Bài một', kenh='fb', nd='Chữ bài', cd_id=c1, ngay=ng(1), ma_gui='b-1')[1]['id'] == b1 and a.get('dv/bai')[1]['tong'] == 1)
    x = a.get('dv/bai/mot', id=b1)[1]
    ok('bài của nhân viên đứng tên người đó', x['viet_id'] == A and x['tt'] == 1 and x['gap'], x)
    ok('người khác không thấy bài', b.get('dv/bai')[1]['tong'] == 0 and b.get('dv/bai/mot', id=b1)[0] == 404 and b.post('dv/bai/buoc', id=b1, viec='gui')[0] == 404 and b.post('dv/bai/ngay', id=b1, ngay=ng(2))[0] == 404 and b.post('dv/bai/bo', id=b1)[0] == 404)
    ko('nhân viên không gắn bài vào chiến dịch mình không thấy', b.post('dv/bai', ten='Lạ', kenh='fb', cd_id=c1), (403,))
    ko('kênh lạ', ql.post('dv/bai', ten='x', kenh='x'), (400,))
    ko('link không phải http bị chặn', ql.post('dv/bai', ten='x', kenh='fb', thiet_ke='javascript:alert(1)'), (400,))
    ko('chưa có gì để duyệt', ql.post('dv/bai/buoc', id=moi(ql, 'dv/bai', ten='Trống', kenh='in', viet_id=B), viec='gui'), (400,))
    ko('không nhảy bước', a.post('dv/bai/buoc', id=b1, viec='dang', link='https://example.com'), (409,))
    ok('đổi qua lại trong lúc soạn', a.post('dv/bai/buoc', id=b1, viec='chuyen', toi=2)[1]['tt'] == 2)
    ok('gửi duyệt', a.post('dv/bai/buoc', id=b1, viec='gui')[1]['tt'] == 3)
    ko('đang chờ duyệt thì khóa nội dung', a.post('dv/bai', id=b1, ten='Bài một', kenh='fb', nd='Chữ khác', cd_id=c1, ngay=ng(1)), (409,))
    ok('đang chờ duyệt vẫn dời được ngày', a.post('dv/bai/ngay', id=b1, ngay=ng(2))[0] == 200)
    ko('người viết không tự duyệt', a.post('dv/bai/buoc', id=b1, viec='duyet'), (403, 409))
    ok('số bài chờ duyệt lên huy hiệu của người duyệt', ql.get('viec/dem')[1].get('bai_cho') == 1, ql.get('viec/dem')[1])
    ko('trả sửa phải có lý do', ql.post('dv/bai/buoc', id=b1, viec='tra', nd=''), (400,))
    ok('duyệt thì lên lịch', ql.post('dv/bai/buoc', id=b1, viec='duyet')[1]['tt'] == 4)
    ko('đăng phải có link hoặc ghi chú', a.post('dv/bai/buoc', id=b1, viec='dang'), (400,))
    ko('ngày đăng thật không ở tương lai', a.post('dv/bai/buoc', id=b1, viec='dang', link='https://example.com/1', dang_ngay=ng(1)), (400,))
    ok('đã đăng', a.post('dv/bai/buoc', id=b1, viec='dang', link='https://example.com/1')[1]['tt'] == 5)
    ok('chép sang kênh khác', a.post('dv/bai/nhan-ban', id=b1, kenh=['in', 'fb'])[1].get('so') == 1)
    ko('chép lại thì không sinh trùng', a.post('dv/bai/nhan-ban', id=b1, kenh=['in']), (400,))
    li, ba = ql.get('dv/bai/lich')[1], ql.get('dv/bai/bang')[1]
    ok('bảng đủ sáu cột, tổng khớp danh sách', set(ba['cot']) == set('012345') and sum(v['so'] for v in ba['cot'].values()) == ql.get('dv/bai')[1]['tong'], ba['so'])
    ok('lịch chỉ gồm bài trong khung ngày', all(li['tu'] <= x['ngay'] <= li['den'] for x in li['ds']))
    ko('tháng sai', ql.get('dv/bai/lich', thang='2026-13'), (400,))
    tre = moi(ql, 'dv/bai', ten='Trễ', kenh='web', nd='x', viet_id=A, ngay=ng(-1))
    ok('lọc trễ đúng', [x['id'] for x in ql.get('dv/bai', tt='tre')[1]['ds']] == [tre])
    # chạy ở tiến trình riêng vì quyền của dự án Dịch vụ chỉ nạp khi khai đúng loại dự án
    ra = subprocess.run([sys.executable, '-X', 'utf8', '-c', 'import json,sys; from crm import core, dv_noi_bo; print(json.dumps(dv_noi_bo.tin(core._noi(sys.argv[1]))["tin"]))', t.db_path], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env={**os.environ, 'CRM_DU_AN': t.du_an}, capture_output=True, text=True, encoding='utf-8')
    tin = [x for x in json.loads(ra.stdout or '[]') if x['loai'] == 'dv_bai' and A in x['ai']]
    ok('chuông nhắc đúng bài quá ngày chưa duyệt, không nhắc bài đã đăng', len(tin) == 1 and str(tre) in tin[0]['ids'] and str(b1) not in tin[0]['ids'], tin or ra.stderr[-300:])

    # Người soạn hoặc đổi tên người viết vẫn là người làm, khi còn người khác duyệt được
    vai_b, Q = t.sql('SELECT role FROM users WHERE id=?', B)[0][0], t.sql("SELECT id FROM users WHERE role='quanly' AND active=1 ORDER BY id LIMIT 1")[0][0]
    t.sql("UPDATE users SET role='quanly' WHERE id=?", B)
    bai_ = dict(kenh='fb', ngay=ng(3))
    d1 = moi(ql, 'dv/bai', ten='Soạn hộ', nd='Chữ của quản lý', viet_id=A, **bai_)
    d2 = moi(ql, 'dv/bai', ten='Đổi tên', nd='Chữ', viet_id=Q, **bai_)
    ok('đổi người viết trước khi gửi vẫn được', ql.post('dv/bai', id=d2, ten='Đổi tên', nd='Chữ', viet_id=A, **bai_)[0] == 200)
    d3 = moi(ql, 'dv/bai', ten='Giao đề bài', viet_id=A, **bai_)
    a.post('dv/bai', id=d3, ten='Giao đề bài', nd='Chữ của người viết', viet_id=A, **bai_)
    gui = [ql.post('dv/bai/buoc', id=i, viec='gui')[0] for i in (d1, d2, d3)]
    nut = [{'duyet', 'tra'} & set(ql.get('dv/bai/mot', id=i)[1]['nut']) for i in (d1, d2, d3)]
    cho = [m.get('viec/dem')[1].get('bai_cho') for m in (ql, b)]
    kq = [ql.post('dv/bai/buoc', id=i, viec='duyet') for i in (d1, d2, d3)]
    ok('người soạn, người đổi tên người viết không tự duyệt; chỉ giao đề bài thì vẫn duyệt được', gui == [200] * 3 and [k[0] for k in kq] == [403, 403, 200] and nut == [set(), set(), {'duyet', 'tra'}] and 'tự duyệt' in kq[0][1]['loi'], (gui, kq, nut))
    ok('huy hiệu chờ duyệt không đếm bài mình không duyệt được', cho == [1, 3], cho)
    ok('người duyệt khác duyệt được', b.post('dv/bai/buoc', id=d1, viec='duyet')[0] == 200)
    # Ai sửa chữ thì thành người soạn, kể cả khi bài đã có chữ. Người viết cũ không mất tên khi bị đổi
    mot_ = lambda m, i: m.get('dv/bai/mot', id=i)[1]  # noqa: E731
    d4 = moi(a, 'dv/bai', ten='Sửa chữ', nd='Chữ của a', viet_id=A, **bai_)
    ql.post('dv/bai', id=d4, ten='Sửa chữ', nd='Chữ quản lý viết lại', viet_id=A, **bai_)
    a.post('dv/bai/buoc', id=d4, viec='gui')
    r = ql.post('dv/bai/buoc', id=d4, viec='duyet')
    ok('người sửa chữ sau cùng không tự duyệt', r[0] == 403 and not {'duyet', 'tra'} & set(mot_(ql, d4)['nut']), r)
    ok('nút Duyệt ẩn thì màn có lý do, người duyệt được thì không', 'sửa' in mot_(ql, d4).get('khoa_duyet', '') and mot_(b, d4).get('khoa_duyet') == '' and 'quyền duyệt' in mot_(a, d4).get('khoa_duyet', ''), (mot_(ql, d4).get('khoa_duyet'), mot_(a, d4).get('khoa_duyet')))
    ok('bài chưa gửi duyệt thì không hiện lý do', mot_(ql, moi(ql, 'dv/bai', ten='Còn nháp', viet_id=A, **bai_)).get('khoa_duyet') == '')
    ok('người không đụng vào chữ thì duyệt được', b.post('dv/bai/buoc', id=d4, viec='duyet')[0] == 200)
    d5 = moi(b, 'dv/bai', ten='Người viết cũ', nd='Chữ của b', viet_id=B, **bai_)
    t.sql("UPDATE dv_bai SET soan='[]' WHERE id=?", d5)  # bài có từ trước khi có cột soan
    ql.post('dv/bai', id=d5, ten='Người viết cũ', nd='Chữ của b', viet_id=A, **bai_)
    ql.post('dv/bai/buoc', id=d5, viec='gui')
    soan_ = lambda i: json.loads(t.sql('SELECT soan FROM dv_bai WHERE id=?', i)[0][0])  # noqa: E731
    ok('đổi người viết: người viết cũ vẫn là người soạn, người đổi đứng sau cùng', soan_(d5) == [B, Q], soan_(d5))
    ok('mọi người duyệt đều đã đụng vào: chỉ người đụng sau cùng không duyệt được, không ai kẹt', (ql.post('dv/bai/buoc', id=d5, viec='duyet')[0], b.post('dv/bai/buoc', id=d5, viec='duyet')[0]) == (403, 200))
    d6 = moi(ql, 'dv/bai', ten='Chỉ đổi ngày', viet_id=A, **bai_)
    a.post('dv/bai', id=d6, ten='Chỉ đổi ngày', nd='Chữ của a', viet_id=A, **bai_)
    ql.post('dv/bai', id=d6, ten='Chỉ đổi ngày', nd='Chữ của a', viet_id=A, kenh='fb', ngay=ng(4))
    ok('chỉ dời ngày đăng thì không thành người soạn', soan_(d6) == [A], soan_(d6))
    t.sql('UPDATE users SET mau=1 WHERE id=?', B)
    a.post('dv/bai/buoc', id=d6, viec='gui')
    d7 = moi(ql, 'dv/bai', ten='Còn mình', nd='Chữ', viet_id=A, **bai_)
    ql.post('dv/bai/buoc', id=d7, viec='gui')
    ok('người duyệt khác chỉ là tài khoản mẫu thì không tính', 'duyet' in mot_(ql, d7)['nut'], mot_(ql, d7)['nut'])
    t.sql('UPDATE users SET mau=0 WHERE id=?', B)
    t.sql('UPDATE users SET role=? WHERE id=?', vai_b, B)
    ok('không còn ai khác duyệt được thì tự duyệt như cũ', ql.post('dv/bai/buoc', id=d2, viec='duyet')[0] == 200)
    t.sql("UPDATE dv_bai SET bo=1 WHERE ten='Còn nháp'")
    t.sql(f'UPDATE dv_bai SET bo=1 WHERE id IN({d1},{d2},{d3},{d4},{d5},{d6},{d7})')

    # ---------- Chỉ số ----------
    ok('chia tuần đúng', [K.so_tuan('2026-02'), K.so_tuan('2026-03'), K.cuoi_tuan('2026-03', 5), K.tuan_xong('2026-03', '2026-03-08'), K.tuan_xong('2026-03', '2026-03-07'), K.tuan_xong('2026-03', '2026-04-01'), K.tuan_xong('2026-03', '2026-02-28')] == [4, 5, 31, 1, 0, 5, 0])
    k = lambda **x: K.tinh(dict(cach='cong', nguoc=0, muc=310, so={}) | x, '2026-03', '2026-03-16')  # noqa: E731  đã qua 14 trên 31 ngày: phải đạt 140
    ok('đúng tiến độ, hơi chậm, chậm', [k(so={1: 70, 2: 70})['muc_do'], k(so={1: 60, 2: 60})['muc_do'], k(so={1: 50, 2: 50})['muc_do']] == ['la', 'cam', 'do'], k(so={1: 60, 2: 60}))
    ok('chưa nhập hoặc chưa có mục tiêu thì không chấm', k()['muc_do'] == 'xam' and k()['thieu'] == [1, 2] and k(muc=None, so={1: 5})['muc_do'] == 'xam')
    ok('càng thấp càng tốt', [k(nguoc=1, cach='tb', so={1: v})['muc_do'] for v in (300, 360, 400)] == ['la', 'cam', 'do'])
    ok('số mới nhất và trung bình', K.gop('cuoi', {1: 5, 3: 9}) == 9 and K.gop('tb', {1: 5, 2: 8}) == 6.5 and K.gop('cong', {}) is None)
    ok('đọc số kiểu Việt', [M.so_thuc(v, 'x') for v in ('1.200.000', '2,5', '1.234,5', 3, '', None, 2.5)] == [1200000, 2.5, 1234.5, 3, None, None, 2.5])
    for v in ('-1', '1e9', 'abc', True, '1.2.3', 'nan'):
        try:
            M.so_thuc(v, 'x')
            ok(f'số sai bị chặn: {v}', False)
        except Loi:
            ok(f'số sai bị chặn: {v}', True)
    ok('lấy bộ mẫu, mục tiêu để trống', ql.post('dv/kpi/chep', tu='mau')[1].get('so') == len(K.MAU) and all(x['muc'] is None for x in ql.get('dv/kpi')[1]['ds']))
    ko('lấy lại không sinh trùng', ql.post('dv/kpi/chep', tu='mau'), (400,))
    ds = ql.get('dv/kpi')[1]
    k1, kd = ds['ds'][0], next(x for x in ds['ds'] if x['tu_dem'])
    ok('CRM tự đếm bài đăng đúng hẹn', kd['thuc'] == 1, kd)
    ok('đặt mục tiêu, giao người nhập', ql.post('dv/kpi', id=k1['id'], ten=k1['ten'], don_vi='lượt', cach='cong', muc='3.100', nhap_id=A)[0] == 200)
    ok('người được giao nhập được, người khác không', a.post('dv/kpi/so', tuan=1, so={str(k1['id']): '700'})[0] == 200 and b.post('dv/kpi/so', tuan=1, so={str(k1['id']): '1'})[0] == 403)
    ko('không nhập tay chỉ số tự đếm', ql.post('dv/kpi/so', tuan=1, so={str(kd['id']): 5}), (400,))
    ko('tuần chưa tới', ql.post('dv/kpi/so', thang=K.lui_thang(ng(0)[:7], -1), tuan=1, so={str(k1['id']): 5}))
    ok('nhập lại là sửa, không cộng thêm', a.post('dv/kpi/so', tuan=1, so={str(k1['id']): '800'})[0] == 200 and next(x for x in ql.get('dv/kpi')[1]['ds'] if x['id'] == k1['id'])['thuc'] == 800)
    ko('hai chỉ số trùng tên trong tháng', ql.post('dv/kpi', ten=k1['ten'].upper()), (400,))
    ko('nhân viên không đặt mục tiêu', a.post('dv/kpi', ten='Lạ'), (403,))
    sau = K.lui_thang(ng(0)[:7], -1)
    ok('chép sang tháng sau kèm mục tiêu', ql.post('dv/kpi/chep', thang=sau, tu='truoc')[1].get('so') == len(K.MAU) and ql.get('dv/kpi', thang=sau)[1]['ds'][0]['muc'] == 3100)

    # ---------- Rủi ro ----------
    r1 = moi(a, 'dv/rr', ten='Khách chậm', kha=4, anh=5, xl_id=B)
    r = ql.get('dv/rr/mot', id=r1)[1]
    ok('nhân viên báo thì chưa tự giao cho người khác', r['xl_id'] == A and r['diem'] == 20 and r['cao'] == 'cao', r)
    ok('người khác không thấy', b.get('dv/rr')[1]['tong'] == 0 and b.get('dv/rr/mot', id=r1)[0] == 404 and b.post('dv/rr/tt', id=r1, tt=1)[0] == 404)
    ko('mức ngoài 1 tới 5', ql.post('dv/rr', ten='x', kha=6), (400,))
    ko('xong phải ghi đã xử lý thế nào', a.post('dv/rr/tt', id=r1, tt=2), (400,))
    ok('ô ma trận đếm đúng', ql.get('dv/rr')[1]['o'] == {'4-5': 1} and ql.get('dv/rr', kha=4, anh=5)[1]['tong'] == 1 and ql.get('dv/rr', kha=1)[1]['tong'] == 0)

    # ---------- Cuộc họp ----------
    kq = ql.post('dv/hop', ten='Họp tuần', ngay=ng(0), quyet='Chốt ngày', viec=[{'ten': 'Gửi báo giá', 'lam_id': A, 'han': ng(4)}, {'ten': ''}], ma_gui='h-1')
    ok('việc sau họp thành hạng mục', kq[1].get('so_viec') == 1 and any(x['ten'] == 'Gửi báo giá' for x in a.get('dv/hm')[1]['ds']), kq)
    hop = kq[1]['id']
    ok('bấm lại không sinh thêm họp, thêm việc', ql.post('dv/hop', ten='Họp tuần', ngay=ng(0), viec=[{'ten': 'Gửi báo giá', 'lam_id': A, 'han': ng(4)}], ma_gui='h-1')[1]['id'] == hop and ql.get('dv/hop')[1]['tong'] == 1)
    ko('thêm lại việc cũ', ql.post('dv/hop/viec', id=hop, viec=[{'ten': 'Gửi báo giá', 'lam_id': A, 'han': ng(4)}]), (400,))
    n = ql.get('dv/hm')[1]['tong']
    ko('một việc sai thì không ghi việc nào', ql.post('dv/hop/viec', id=hop, viec=[{'ten': 'Việc đúng'}, {'ten': 'Việc sai', 'han': '2026-02-31'}]), (400,))
    ok('đúng là không ghi dở', ql.get('dv/hm')[1]['tong'] == n)
    ko('nhân viên không xem biên bản cả dự án', a.get('dv/hop'), (403,))

    # ---------- Sức khỏe, báo cáo tuần ----------
    s = ql.get('dv/tong')[1]['dk']
    ok('sức khỏe có lý do và đường tới', s['muc'] in ('la', 'cam', 'do', 'xam') and len(s['phan']) >= 7 and all(p['ly_do'] and p['href'].startswith('#') for p in s['phan']) and s['viec'], s)
    ok('nhân viên không thấy đánh giá cả dự án', a.get('dv/tong')[1]['dk']['muc'] is None and not a.get('dv/tong')[1]['dk']['phan'])
    from crm import dv_suc as S
    t2 = ql.get('dv/tuan')[1]['tu']
    doi = [S.thang_so(t2, ng(0)), ng(0)[:7]]  # tuần vắt hai tháng thuộc tháng trước: đặt chỉ số mẫu vào đúng tháng của tuần, xem xong trả lại
    t.sql('UPDATE dv_kpi SET thang=? WHERE thang=?', *doi)
    noi, khach = ql.get('dv/tuan')[1]['mkt'], ql.get('dv/tuan', khach=1)[1]['mkt']
    ok('báo cáo tuần nội bộ, bản gửi khách lấy chỉ số cùng một tháng', noi['thang'] == khach['thang'] == doi[0], noi['thang'])
    t.sql('UPDATE dv_kpi SET thang=? WHERE thang=?', *doi[::-1])
    ok('báo cáo tuần có chiến dịch, bài, chỉ số, rủi ro', noi['cd'] and noi['bai_dang']['so'] == 1 and noi['kpi'] and noi['rr'], noi)
    ok('bản gửi khách không có rủi ro, tiền, người viết, bài trễ', not khach['rr'] and 'ngan_sach' not in str(khach) and 'viet_id' not in str(khach) and not khach['bai_tre']['so'], khach)

    # ---------- Kế hoạch mẫu ----------
    ko('nhân viên không áp mẫu', a.post('dv/ke-mau', ma='noi-dung', tu=ng(0), phan=['bai']), (403,))
    for m in ql.get('dv/ke-mau')[1]['ds']:
        st, so = ql.post('dv/ke-mau', ma=m['ma'], tu=ng(1), phan=['cd', 'hm', 'bai', 'kpi'], ma_gui='m-' + m['ma'])
        ok('áp mẫu ' + m['ma'], st == 200 and so['cd'] == len(m['cd']) and so['bai'] == len(m['bai']), (st, so))
        ko('áp lại không sinh trùng', ql.post('dv/ke-mau', ma=m['ma'], tu=ng(1), phan=['cd', 'hm', 'bai', 'kpi']), (400,))
    ok('mẫu không tự điền ngân sách, mục tiêu', all(c['ngan_sach'] is None and all(k['muc'] is None for k in c['kpi']) for c in ql.get('dv/cd', moi_trang=50)[1]['ds'] if c['id'] != c1))
    ok('bỏ chiến dịch thì bài và hạng mục vẫn còn', ql.post('dv/cd/bo', id=c1)[0] == 200 and ql.get('dv/bai/mot', id=b1)[1]['cd_id'] is None)

    k = lambda so: K.tinh(dict(cach='cong', so=so, muc=3100, nguoc=0), '2026-12', '2026-12-25')  # noqa: E731
    ok('chỉ số so với hết tuần đã qua, đã nhập tuần này thì so với hôm nay', (k({1: 700, 2: 700, 3: 700})['can'], k({1: 700, 2: 700, 3: 700, 4: 100})['can']) == (68, 81), k({1: 700, 2: 700, 3: 700, 4: 100}))
    # ---------- Quyền ----------
    GET = ('cd', 'cd/chon', 'bai', 'bai/lich', 'bai/bang', 'bai/chon', 'kpi', 'rr', 'hop', 'ke-mau')
    POST = ('cd', 'cd/so', 'cd/loi', 'cd/bo', 'bai', 'bai/buoc', 'bai/nhan-ban', 'bai/ngay', 'bai/loi', 'bai/bo', 'kpi', 'kpi/so', 'kpi/chep', 'kpi/bo', 'rr', 'rr/tt', 'rr/loi', 'rr/bo', 'hop', 'hop/viec', 'hop/bo', 'ke-mau')
    ok('chưa đăng nhập thì không vào được đường nào', all(la.get('dv/' + p)[0] == 401 for p in GET) and all(la.post('dv/' + p)[0] in (401, 403) for p in POST))
    t.sql("UPDATE users SET role='ke_toan' WHERE id=?", B)
    ok('kế toán xem chiến dịch, chỉ số, không thấy tiền, không ghi được', b.get('dv/cd')[0] == 200 and b.get('dv/cd')[1]['tien'] is None and b.get('dv/kpi')[0] == 200 and b.get('dv/bai')[0] == 403 and b.get('dv/rr')[0] == 403 and all(b.post('dv/' + p, id=1)[0] in (403, 404) for p in POST), [(p, b.post('dv/' + p, id=1)[0]) for p in POST])
    # Dự án có từ trước: vai trò cũ không tự được mở màn mới, Tổng quan và Kế hoạch vẫn chạy
    from crm import quyen as Q
    import sqlite3
    c = sqlite3.connect(':memory:')
    c.executescript("CREATE TABLE vai_tro(id TEXT,ten TEXT,mo_ta TEXT,quyen TEXT,thu_tu INT);CREATE TABLE settings(key TEXT PRIMARY KEY,value TEXT);INSERT INTO vai_tro VALUES('nv','','','[\"dashboard\",\"ke-hoach\",\"ghi\"]',1)")
    goc_dv, Q.DV = Q.DV, True
    try:
        Q.tao_san(c)
    finally:
        Q.DV = goc_dv
    ok('nâng cấp không tự đổi quyền của vai trò đã có', json.loads(c.execute('SELECT quyen FROM vai_tro').fetchone()[0]) == ['dashboard', 'ke-hoach', 'ghi'])
    r = ql.post('vai_tro/luu', id='nv', ten='Nhân viên làm', mo_ta='', quyen=['dashboard', 'ke-hoach', 'cho-duyet', 'tri-thuc', 'ghi'])
    d = a.get('dv/tong')
    ok('vai trò cũ chưa có màn mới: Tổng quan, Kế hoạch vẫn mở, không lộ phần chưa được xem', r[0] == 200 and d[0] == 200 and not d[1]['dk']['cd'] and not d[1]['dk']['bai'] and a.get('dv/hm')[0] == 200 and all(a.get('dv/' + p)[0] == 403 for p in ('cd', 'bai', 'kpi', 'rr', 'hop')), (r, d))
    sai = [p for p in (*POST,) for v in ('x', -1, None, [], {}) if ql.post('dv/' + p, id=v, ten=v, ngay=v, viec=v, so=v, kpi=v)[0] >= 500]
    ok('gửi sai kiểu không làm hỏng máy chủ', not sai, sai)


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
