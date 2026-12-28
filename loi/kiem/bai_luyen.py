"""Bài luyện tuần này: tối đa hai điểm, đúng phiếu, đúng người thấy, không đổi gì trong dữ liệu."""
import datetime as dt
import json


def kiem(t):
    ok, ql, s1, s2 = t.ok, t.ql, t.s1, t.s2
    st, d = s1.get('diem/bai_luyen')
    if st == 404 or 'cham_diem' not in ql.get('meta')[1]['kich_ban']:
        return ok('dự án không chấm điểm cuộc gọi thì không có bài luyện', True)
    tc = ql.get('meta')[1]['kich_ban']['cham_diem']
    nay = dt.date.fromisoformat(t.sql("SELECT date('now','localtime')")[0][0])
    hai = nay - dt.timedelta(nay.weekday())

    def phieu(uid, ngay, yeu=(), tao=None, rank='Đạt', gop=None):
        """yeu: các tiêu chí chỉ được 0 điểm."""
        diem = {str(i): 0 if i in yeu else m['toi_da'] for i, m in enumerate(tc)}
        t.sql('INSERT INTO scores(user_id,call_date,points,comments,violation,total,rank,created) VALUES(?,?,?,?,?,?,?,?)', uid, str(ngay), json.dumps(diem), json.dumps(gop or {}), 'Không', sum(diem.values()), rank, (str(tao or ngay)) + 'T09:00:00')
    n = lambda k: hai - dt.timedelta(k)

    ok('chưa có phiếu thì nói chưa có', st == 200 and [(x['so'], x['diem']) for x in d['ds']] == [(0, [])] and d['ds'][0]['user_id'] == t.id1, d)
    phieu(t.id1, nay, rank='Chưa chấm đủ', yeu=(0,))
    ok('phiếu chấm dở không tính', s1.get('diem/bai_luyen')[1]['ds'][0]['so'] == 0)
    phieu(t.id1, n(3), (1, 8), gop={'8': 'Nên hỏi chị lấy size nào'})
    phieu(t.id1, n(5), (1, 8, 7))
    phieu(t.id1, n(6), (8, 7))
    phieu(t.id1, n(8), (8, 2))
    phieu(t.id1, n(40), (3, 4))
    phieu(t.id1, nay, (5, 6))
    d = s1.get('diem/bai_luyen')[1]
    b = d['ds'][0]
    ok('tối đa hai điểm, hay yếu nhất đứng đầu', [x['tieu_chi'] for x in b['diem']][0] == 8 and len(b['diem']) == 2 and b['diem'][1]['tieu_chi'] in (1, 7), b['diem'])
    ok('chỉ lấy phiếu bốn tuần trước thứ Hai', b['so'] == 4 and (b['diem'][0]['lan'], b['diem'][0]['dat']) == (4, 0) and b['diem'][1]['lan'] == 2, b)
    ok('kèm góp ý mới nhất và chuẩn', b['diem'][0]['gop_y'] == 'Nên hỏi chị lấy size nào' and b['diem'][0]['ten'] == tc[8]['ten'], b['diem'][0])
    ok('câu mẫu lấy từ kịch bản, tối đa hai', all(len(x['cau']) <= 2 and all(c['loi'] for c in x['cau']) for x in b['diem']) and any(x['cau'] for x in b['diem']), b['diem'])
    ok('tuần từ thứ Hai tới Chủ nhật', (d['tu'], d['den']) == (str(hai), str(hai + dt.timedelta(6))), d)

    phieu(t.id2, nay, (9,))
    ok('người mới: lấy phiếu đầu tiên của tuần này', [x['tieu_chi'] for x in s2.get('diem/bai_luyen')[1]['ds'][0]['diem']] == [9])

    # ---------- Ai thấy ----------
    ok('chưa đăng nhập: không xem được', t.la.get('diem/bai_luyen')[0] == 401)
    d = s2.get('diem/bai_luyen', user_id=t.id1)[1]
    ok('sale gửi mã người khác vẫn chỉ nhận bài của mình', [x['user_id'] for x in d['ds']] == [t.id2] and not d['ca_doi'], d)
    d = ql.get('diem/bai_luyen')[1]
    ten = [x['ten'] for x in d['ds']]
    ok('quản lý thấy cả đội, xếp theo tên, không có điểm tổng hay thứ hạng', d['ca_doi'] and {t.id1, t.id2} <= {x['user_id'] for x in d['ds']} and ten == sorted(ten) and not {'hang', 'tong_diem', 'xep'} & set(d['ds'][0]), d)
    ok('quản lý lọc một người, chia trang', [x['user_id'] for x in ql.get('diem/bai_luyen', user_id=t.id1)[1]['ds']] == [t.id1] and len(ql.get('diem/bai_luyen', moi_trang=1)[1]['ds']) == 1 and ql.get('diem/bai_luyen', user_id='x')[0] == 400)
    ok('xem bài không đánh dấu phiếu đã đọc', not t.sql("SELECT 1 FROM scores WHERE seen_at<>''"))
