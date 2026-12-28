"""Kiểm đón người mới 30 ngày: ai được bắt đầu, mốc tính từ ngày vào làm, người đi kèm không thêm quyền, ai đọc được điều nên sửa. Chạy: python -X utf8 -B trung_tam/kiem/nguoi_moi_kiem.py"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_bang_cong_doc import cung_luc  # noqa: E402
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
from trung_tam import nguoi_moi as M  # noqa: E402
from trung_tam import nguoi_moi_bai as B  # noqa: E402

U = '/tt/api/nguoi-moi'
Y = 'Người mới không biết hỏi ai khi thiếu hàng mẫu'

with May(0) as m:
    v, kt = m.nv, m.kt
    chu, hr, gd, tn, a, b, c, la = (m.nguoi(i) for i in ('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'))
    db = m.db()
    db.isolation_level = None

    def vao(nv, ngay):
        db.execute('UPDATE nhan_vien SET ngay_vao=? WHERE id=?', (ngay, v[nv]))

    def loi(ten, kq, chu_='', ma=400):
        kt(ten, kq[0] == ma and chu_.lower() in str(kq[1].get('loi', '')).lower(), kq)

    def bat(ai, nv, kem):
        return ai.post(U + '/bat-dau', {'nv_id': v[nv], 'kem_id': v[kem]})

    def ten(ds):
        return [i['ten'] for i in ds]

    def moc(ai=a):
        return {i['so']: i['tt'] for i in ai.get(U)[1]['minh']['moc']}

    # ---------- Phép tính ----------
    r0 = {'ngay_vao': '2026-12-20', 'bat_dau': '2026-12-20T08:00:00', 'kem_ten': 'K', 'chuc_danh': '', 'phong': 'Sale', 'cham': 1, 'y_luc': ''}
    td = lambda nay, xong=(), viec=None, **k: M.tien_do(r0 | k, set(xong), viec, nay)  # noqa: E731
    kt('ngày vào làm là ngày 1', [M.ngay_thu('2026-12-20', n) for n in ('2026-12-20', '2027-01-18')] == [1, 30] and M.ngay_thu('', '2026-12-20') is None)
    kt('bốn mốc đúng ngày, qua cả năm mới', [i['ngay'] for i in td('2026-12-20')] == ['2026-12-20', '2026-12-26', '2027-01-02', '2027-01-18'])
    kt('ngày đầu chỉ mốc 1 đang làm', [i['tt'] for i in td('2026-12-20')] == ['lam', 'sau', 'sau', 'sau'])
    kt('qua hạn mà chưa xong thì trễ', [i['tt'] for i in td('2026-12-21')] == ['tre', 'lam', 'sau', 'sau'])
    muon = {'bat_dau': '2027-01-05T08:00:00'}
    kt('bắt đầu muộn: mốc đã qua có thêm ba ngày', [[i['tt'] for i in td(n, **muon)][:3] for n in ('2027-01-08', '2027-01-09')] == [['lam'] * 3, ['tre'] * 3])
    kt('việc đầu tiên chỉ tính khi phiếu đã xong', [td('2026-12-22', viec={'tt': t})[1]['viec'][-1]['xong'] for t in (0, 2, 3)] == [False, False, True])
    ma = lambda *k: [i[0] for i in B.bai_cua(*k)[1]]  # noqa: E731
    kt('bài theo chức danh trước, phòng sau', 'lam-video-phong-media' in ma('Quay phim', 'Marketing') and 'len-don-dung' in ma('Nhân viên', 'Sale') and ma('Nhân viên', 'Phòng lạ') == ['viec-duoc-giao'])
    kt('chữ nằm trong chữ khác thì không nhận nhầm', ma('Khoa học', 'Đội vịt') == ['viec-duoc-giao'], ma('Khoa học', 'Đội vịt'))
    kt('không phải chấm công thì bỏ bài chấm công', 'cham-cong' not in [i[0] for i in B.bai_cua('', '', 0)[0]])
    noi = os.path.join(GOC, 'huong-dan', 'bai', 'chung')
    if os.path.isdir(noi):  # gói đưa lên không mang bài gốc
        cac = {i[0] for i in (*B.CHUNG, B.VIEC, *(x for _, ds in B.VI_TRI for x in ds))}
        kt('mọi bài trỏ tới đều có thật', not [i for i in cac if not os.path.isfile(os.path.join(noi, i + '.md'))])

    # ---------- Không tự bật ----------
    kt('người làm lâu: không ai thấy tấm Người mới', all(i.get('/tt/api/trang-toi')[1]['nguoi_moi'] == '' for i in (chu, hr, tn, a)))
    d = chu.get(U)[1]
    kt('không tự tạo đợt nào', (d['ds'], d['cho'], d['thieu'], d['minh']) == ([], [], [], None), d)
    loi('người vào từ năm trước thì không bắt đầu được', bat(chu, 'a', 'b'), '30 ngày')
    vao('a', '2026-12-20')
    vao('b', '')
    vao('c', '2026-11-23')  # hôm nay là ngày 30
    d = hr.get(U)[1]
    kt('Nhân sự thấy người đang ở ngày 1 tới 30, vẫn chưa tự bật', ten(d['cho']) == ['Người a', 'Người c'] and [i['ngay'] for i in d['cho']] == [3, 30] and d['ds'] == [], d['cho'])
    kt('hồ sơ thiếu ngày vào làm thì ghi thiếu', ten(d['thieu']) == ['Người b'], d['thieu'])
    loi('thiếu ngày vào làm thì không đoán', bat(hr, 'b', 'a'), 'chưa có ngày vào làm')
    vao('c', '2026-11-22')
    kt('ngày 31 thì thôi', ten(hr.get(U)[1]['cho']) == ['Người a'])
    loi('ngày 31 bấm thẳng cũng không được', bat(hr, 'c', 'b'), '30 ngày')
    vao('c', '2026-12-23')
    loi('chưa tới ngày vào làm thì chưa bắt đầu', bat(hr, 'c', 'b'), '30 ngày')
    vao('c', '2026-12-10')
    vao('b', '2025-01-01')
    kt('trưởng phòng chỉ thấy người của mình', ten(tn.get(U)[1]['cho']) == ['Người a'] and tn.get('/tt/api/trang-toi')[1]['nguoi_moi'] == 'ql')
    kt('nhân viên thường không nhận danh sách nào', [a.get(U)[1][k] for k in ('ds', 'cho', 'thieu', 'kem')] == [[]] * 4)

    # ---------- Bắt đầu ----------
    loi('trưởng phòng không bắt đầu cho người phòng khác', bat(tn, 'c', 'b'), 'không tìm thấy', 404)
    loi('nhân viên không bắt đầu cho người khác', bat(b, 'a', 'b'), 'không tìm thấy', 404)
    loi('không tự bắt đầu cho mình', bat(a, 'a', 'b'), '', 404)
    vao('hr', '2026-12-15')
    loi('Nhân sự cũng không tự bắt đầu cho mình', bat(hr, 'hr', 'b'), 'không tự', 403)
    vao('hr', '2025-01-01')
    kt('không có hồ sơ thì không làm được gì', la.get(U)[1]['minh'] is None and la.post(U + '/bat-dau', {'nv_id': v['a'], 'kem_id': v['b']})[0] == 404)
    loi('tự đi kèm chính mình', bat(tn, 'a', 'a'), 'người khác')
    for t, k in (('id lạ', 999), ('chữ', 'x'), ('trống', None), ('danh sách', [1])):
        loi('người đi kèm, chặn ' + t, tn.post(U + '/bat-dau', {'nv_id': v['a'], 'kem_id': k}))
    kq = cung_luc(*[lambda: bat(tn, 'a', 'b')] * 4)
    kt('bốn lần bấm cùng lúc chỉ ra một đợt', sorted(i[0] for i in kq) == [200, 409, 409, 409] and db.execute('SELECT COUNT(*) FROM nguoi_moi').fetchone()[0] == 1, kq)
    d = tn.get(U)[1]
    dot = d['ds'][0]['id']
    kt('trưởng phòng thấy tiến độ, giao việc được', d['tong'] == 1 and d['ds'][0]['bam'] and d['ds'][0]['giao'] and d['ds'][0]['kem_ten'] == 'Người b' and d['cho'] == [], d['ds'])
    kt('người mới thấy phần của mình, Trang của tôi có tấm', moc() == {1: 'lam', 7: 'lam', 14: 'sau', 30: 'sau'} and a.get('/tt/api/trang-toi')[1]['nguoi_moi'] == 'toi', moc())

    def tin(ai):
        return [i for i in ai.get('/tt/api/tb')[1]['ds'] if i['loai'] == 'nguoi_moi']
    kt('người mới và người đi kèm mỗi người một tin', (len(tin(a)), len(tin(b)), len(tin(c))) == (1, 1, 0))

    cach = lambda ai: 'nguoi_moi' in [i['loai'] for i in ai.get('/tt/api/tb/cach')[1]['ds']]  # noqa: E731
    kt('chỉ người có thể nhận mới thấy loại tin này', [cach(i) for i in (a, b, hr, c, la)] == [True, True, True, False, False])

    # ---------- Người đi kèm không thêm quyền ----------
    kt('người đi kèm không xem được tiến độ khi chưa có quyền sẵn', b.get(U)[1]['ds'] == [] and b.get('/tt/api/trang-toi')[1]['nguoi_moi'] == '')
    kt('người đi kèm không xem được hồ sơ, công của người mới', [b.get(f"/tt/api/ns/ho-so/mot?id={v['a']}")[0], b.get('/tt/api/ns/ho-so')[0]] == [404, 403])
    for duong, o in (('/doi-kem', {'kem_id': v['c']}), ('/dung', {}), ('/viec', {'viec_id': 1})):
        kt('người đi kèm, người mới, phòng khác đều không sửa được đợt: ' + duong, [i.post(U + duong, {'id': dot, **o})[0] for i in (b, a, c, la)] == [404] * 4)
    kt('Giám đốc xem theo quyền sẵn có', ten(gd.get(U)[1]['ds']) == ['Người a'])

    # ---------- Đánh dấu ----------
    for t, k in (('khóa lạ', 'bai:khong-co'), ('việc đầu tiên', 'viec'), ('điều nên sửa', 'y'), ('danh sách', ['gap']), ('trống', None)):
        loi('không tự đánh dấu được: ' + t, a.post(U + '/xong', {'khoa': k}), 'không còn')
    loi('người chưa có đợt thì không đánh dấu', b.post(U + '/xong', {'khoa': 'gap', 'id': dot}), '', 404)
    for k in [i['k'] for i in a.get(U)[1]['minh']['moc'][0]['viec']]:
        a.post(U + '/xong', {'khoa': k})
    a.post(U + '/xong', {'khoa': 'gap'})
    kt('đủ dòng thì mốc 1 xong, bấm hai lần không sao', moc()[1] == 'xong', moc())
    a.post(U + '/xong', {'khoa': 'gap', 'xong': False})
    kt('bỏ đánh dấu được', moc()[1] == 'lam')

    # ---------- Việc nhỏ đầu tiên ----------
    V = '/tt/api/viec'
    phieu = lambda ai, nv: ai.post(V, {'ten': 'Gọi thử năm khách cũ', 'xong_khi': 'Ghi đủ năm kết quả', 'han': '2026-12-25', 'ai': nv})  # noqa: E731
    tk = {r['id']: r['tai_khoan_id'] for r in db.execute('SELECT id,tai_khoan_id FROM nhan_vien')}
    p, p2 = phieu(tn, tk[v['a']])[1]['id'], phieu(tn, tk[v['b']])[1]['id']
    loi('phiếu của người khác thì không nối', tn.post(U + '/viec', {'id': dot, 'viec_id': p2}), '', 404)
    loi('Nhân sự không thấy phiếu này theo quyền Giao việc nên không nối được', hr.post(U + '/viec', {'id': dot, 'viec_id': p}), '', 404)
    kt('nối phiếu vừa giao', tn.post(U + '/viec', {'id': dot, 'viec_id': p})[0] == 200 and a.get(U)[1]['minh']['viec']['id'] == p)
    a.post(V + '/buoc', {'id': p, 'viec': 'nhan'})
    a.post(V + '/buoc', {'id': p, 'viec': 'xong', 'ly_do': 'Đã gọi đủ'})
    kt('chờ duyệt thì chưa tính xong', not a.get(U)[1]['minh']['moc'][1]['viec'][-1]['xong'])
    tn.post(V + '/buoc', {'id': p, 'viec': 'duyet'})
    kt('duyệt xong thì mục việc tự xong', a.get(U)[1]['minh']['moc'][1]['viec'][-1]['xong'])

    # ---------- Đổi người đi kèm ----------
    kt('đổi người đi kèm', tn.post(U + '/doi-kem', {'id': dot, 'kem_id': v['c']})[0] == 200 and a.get(U)[1]['minh']['kem_ten'] == 'Người c' and len(tin(c)) == 1)

    db.execute("UPDATE nhan_vien SET nghi_viec=1,ngay_nghi='2026-12-22' WHERE id=?", (v['c'],))
    nghi = lambda: (a.get(U)[1]['minh'].get('kem_nghi'), tn.get(U)[1]['ds'][0].get('kem_nghi'))  # noqa: E731
    kt('người đi kèm còn làm hết hôm nay thì chưa báo nghỉ', nghi() == (False, False), nghi())
    db.execute("UPDATE nhan_vien SET ngay_nghi='2026-12-21' WHERE id=?", (v['c'],))
    kt('người đi kèm nghỉ việc: người mới và quản lý đều được báo', nghi() == (True, True), nghi())
    db.execute("UPDATE nhan_vien SET nghi_viec=0,ngay_nghi='' WHERE id=?", (v['c'],))

    # ---------- Ngày 30 ----------
    loi('chưa tới ngày 30 thì chưa viết', a.post(U + '/y', {'y': Y}), 'ngày 30')
    vao('a', '2026-11-23')
    db.execute("UPDATE nguoi_moi SET bat_dau='2026-11-23T08:00:00' WHERE id=?", (dot,))
    d = a.get(U)[1]['minh']
    kt('ngày 30 mở ô viết, nói rõ ai đọc được', d['y_mo'] and all(i in d['ai_doc'] for i in ('Quản trị nhân sự', 'Chủ hệ thống', 'không thấy nội dung')), d['ai_doc'])
    loi('viết quá ngắn', a.post(U + '/y', {'y': 'ok'}), 'ít nhất')
    kt('viết được, người mới xem lại được', a.post(U + '/y', {'y': Y})[0] == 200 and a.get(U)[1]['minh']['y'] == Y and moc()[30] == 'xong')
    doc = {t: json.dumps([i.get(U)[1], i.get('/tt/api/tb')[1]], ensure_ascii=False) for t, i in (('chu', chu), ('hr', hr), ('gd', gd), ('tn', tn), ('b', b), ('c', c), ('la', la))}
    kt('chỉ Nhân sự và Chủ hệ thống đọc được nội dung', {t for t, s in doc.items() if Y in s} == {'chu', 'hr'}, [t for t, s in doc.items() if Y in s])
    kt('trưởng phòng chỉ biết là đã viết', tn.get(U)[1]['ds'][0]['y_co'] is True and 'y' not in tn.get(U)[1]['ds'][0])
    kt('nội dung không vào nhật ký', Y not in json.dumps(chu.get('/tt/api/nhat-ky?moi=100')[1], ensure_ascii=False))

    # ---------- Phân trang, dừng, vào lại ----------
    kt('phân trang', tn.get(U + '?trang=2')[1]['ds'] == [] and [tn.get(U + i)[0] for i in ('?moi=1000', '?trang=x', '?trang=0')] == [400] * 3)
    vao('a', '2026-12-22')
    kt('ngày vào làm đổi sang đợt mới thì đợt cũ hết hiệu lực, chờ bấm lại', a.get(U)[1]['minh'] is None and ten(tn.get(U)[1]['cho']) == ['Người a'])
    vao('a', '2026-11-23')
    kt('dừng theo dõi', tn.post(U + '/dung', {'id': dot})[0] == 200 and a.get(U)[1]['minh'] is None and tn.get(U)[1]['tong'] == 0)
    kt('dừng rồi bắt đầu lại được', bat(tn, 'a', 'b')[0] == 200 and a.get(U)[1]['minh']['y'] == '')
    db.execute('UPDATE nhan_vien SET nghi_viec=1,ngay_nghi=? WHERE id=?', ('2026-12-22', v['a']))
    kt('nghỉ việc thì thôi theo dõi', tn.get(U)[1]['ds'] == [])
    nk = json.dumps(chu.get('/tt/api/nhat-ky?moi=100')[1], ensure_ascii=False)
    kt('bắt đầu, đổi, dừng có trong nhật ký', all(i in nk for i in ('Bắt đầu đón người mới', 'Đổi người đi kèm', 'Dừng đón người mới')))
    db.close()
