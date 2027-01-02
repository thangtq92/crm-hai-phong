"""Kiểm nhân sự AI trò chuyện (D1, D2, D5, D6): mặc định tắt, không vượt mức tiền khi hỏi cùng lúc, khóa không nằm ngoài tệp riêng, chờ AI không làm chậm người khác.
Lọc tên, số, khóa và lệnh trong nhóm ở nv_ai_noi_loc_kiem.py. Máy AI là máy giả trên máy này, không gọi thật. Chạy: python3 -X utf8 -B trung_tam/kiem/nv_ai_noi_kiem.py"""
import glob
import json
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nv_ai_noi_khung import A, GOI, KHOA, KIEU, T, dung  # noqa: E402
from ns_chung import GOC, May  # noqa: E402

from trung_tam import nen, nv_ai_khoa as K, nv_ai_nghe as NG, nv_ai_noi as NOI  # noqa: E402

GIAO = 'Viết giúp tôi bài về quản lý kho nhé'
NOI_THAT = 'Máy chỉ chặn được câu có dấu hiệu dễ nhận. Tên viết thường, số tiền viết bằng chữ, mật khẩu không ghi rõ vẫn có thể gửi đi. Đừng viết thông tin khách khi hỏi AI.'

with May(0) as m:
    kt = m.kt
    kt('Chủ hệ thống khác người duyệt bản, và mọi người khác: 403', [n.get(A)[0] for n in (m.nguoi('chu'), m.nguoi('a'), m.nguoi('gd'), m.nguoi('hr'))] + [n.post(A, {'viec': v, 'khoa': KHOA, 'mat_khau': m.mk, 'bat': True, 'tran': 10})[0] for n in (m.nguoi('chu'), m.nguoi('a')) for v in ('luu', 'dat', 'tat', 'bo', 'thu')] == [403] * 14)
    k_ = dung(m)
    c, q, a, MK, AI, ia, ai, so, tl, dang, noi, dat, sach, HOI = (k_[t] for t in 'c q a MK AI ia ai so tl dang noi dat sach HOI'.split())

    # ---------- D1: chưa bật, thiếu khóa, mức 0 ----------
    t = q.get(A)
    kt('mặc định: chưa khóa, tắt, mức 0, gợi ý 10 USD', t[0] == 200 and (t[1]['co'], t[1]['bat'], t[1]['tran'], t[1]['goi_y'], t[1]['cao_nhat'], t[1]['model']) == (False, False, 0, 10, 200, 'claude-sonnet-5-6'), t)
    _, r = noi(q, ai + HOI)
    kt('chưa bật: câu hỏi không thành việc, nói rõ là đang tắt', 'đang tắt' in r[0]['nd'] and 'YC-' not in r[0]['nd'], r)
    _, cu = noi(q, ai + GIAO)
    kt('chưa bật: trả lời như trước nay, câu giao việc vẫn ra mã', 'Tôi đã ghi việc này thành YC-' in cu[0]['nd'], cu)
    kt('thiếu khóa, mức 0 thì không bật được', dat()[0] == 400 and dat(tran=0)[0] == 400)
    kt('sai mật khẩu thì không lưu khóa', [q.post(A, {'viec': 'luu', 'khoa': KHOA, 'mat_khau': x})[0] for x in ('sai', '', None)] == [400] * 3 and not os.path.exists(K._tep()))
    kt('khóa sai dạng, khóa quản trị thì từ chối', [q.post(A, {'viec': 'luu', 'khoa': x, 'mat_khau': m.mk})[0] for x in ('abc', 'sk-ant-admin01-' + 'a' * 30, None, ['x'], KHOA + '\nX: y')] == [400] * 5)
    r = q.post(A, {'viec': 'luu', 'khoa': KHOA, 'mat_khau': m.mk})
    kt('lưu khóa, chưa tự bật', r[0] == 200 and r[1]['co'] and not r[1]['bat'] and os.name == 'nt' or oct(os.stat(K._tep()).st_mode)[-3:] == '600', r)
    _, r = noi(q, ai + 'Vì sao bài về kho ít người đọc như vậy?')
    kt('có khóa mà chưa bật: vẫn đáp theo sổ', len(r) == 1 and not GOI, r)
    kt('mức tiền sai kiểu, âm, quá cao, không phải số; loại AI lạ; sai mật khẩu', [dat(**x)[0] for x in ({'tran': -1}, {'tran': 201}, {'tran': '5'}, {'tran': True}, {'tran': None}, {'tran': 0}, {'model': 'x'}, {'model': ['x']}, {'bat': 1}, {'mat_khau': 'sai'})] == [400] * 10 and not K.cai()['bat'])
    kt('đặt mức mà chưa bật được', dat(bat=False)[0] == 200 and not K.san())
    r = q.post(A, {'viec': 'thu'})
    kt('thử một câu chạy được khi chưa bật, ghi đúng số tiền thật', r[0] == 200 and r[1]['usd'] == .003 and K.da_dung() == 3000, r)
    kt('gọi đúng đường, đúng khóa, không đưa công cụ nào', GOI[0]['duong'] == '/v1/messages' and GOI[0]['khoa'] == KHOA and 'tools' not in GOI[0]['than'], GOI[0])
    sach()
    _, r = noi(q, ai + GIAO)
    kt('D1 chưa bật: máy AI nhận 0 lượt, câu trả lời y như lúc chưa có khóa', not GOI and r[0]['nd'].split('YC-')[0] == cu[0]['nd'].split('YC-')[0], r)
    kt('bật', dat()[0] == 200 and K.san())
    K._luu(K.cai() | {'tran': 0})
    kt('D1 đã bật mà mức 0: không gọi', noi(q, ai + 'Tại sao bài dài khó đọc vậy?')[1] and not GOI)
    os.rename(K._tep(), K._tep() + '.x')
    dat()
    K._luu(K.cai() | {'bat': True, 'tran': 10_000_000})
    kt('D1 mất khóa: không gọi, không lỗi', noi(q, ai + 'Tại sao ảnh dọc dễ xem hơn vậy?')[1] and not GOI and not K.san())
    os.rename(K._tep() + '.x', K._tep())
    kt('bật lại', dat()[0] == 200)
    NOI.bao_bat()
    NOI.bao_bat()
    kt('bật lần đầu: báo nhóm đúng một tin, nói chữ gửi đi đâu', so("SELECT COUNT(*) FROM tc_tin WHERE phong_id=? AND nd LIKE '%gửi tới AI Claude%'", MK) == 1)

    kt('màn, tin báo nhóm, bài hướng dẫn nói cùng một câu về giới hạn của máy', so("SELECT COUNT(*) FROM tc_tin WHERE phong_id=? AND nd LIKE ?", MK, f'%{NOI_THAT}%') == 1 and all(NOI_THAT in open(os.path.join(GOC, *f.split('/')), encoding='utf-8').read() for f in ('trung_tam/web/js/pl-ai-noi.js', 'huong-dan/bai/chung/trao-doi-noi-bo.md')))

    # ---------- Hỏi, trả lời ----------
    y = so('SELECT COUNT(*) FROM yc_muc')
    i, r = noi(a, ai + HOI)
    kt('câu hỏi: đúng agent trả lời trong chủ đề, không tạo yêu cầu, không nhắc được cả nhóm', len(r) == 1 and r[0]['tk_id'] == AI['mkt-bien-tap'] and r[0]['goc_id'] == i and r[0]['nd'] == 'Nên viết về kho trước @all.' and so('SELECT COUNT(*) FROM yc_muc') == y and not so('SELECT COUNT(*) FROM tc_nhac WHERE tin_id=? AND tk_id<>?', r[0]['id'], ia), r)
    d = dict(c.execute('SELECT * FROM ai_noi_so').fetchone())
    kt('sổ tiền: số thật thay mức đã giữ', (d['tien'], d['tt'], d['vao'], d['ra'], d['tk_id'], d['tin']) == (3000, 'xong', 1000, 100, ia, i), d)
    NG.nghe(i)
    kt('đọc lại cùng một tin: không gọi AI lần hai', len(GOI) == 1)
    sach()
    for nd in (ai + 'tới đâu rồi?', ai + 'chào bạn', ai + 'Cảm ơn bạn nhé', ai + 'viết giúp ba bài về kho cho xưởng cơ khí được không?', '<@all> theo mọi người nên đăng lúc mấy giờ?'):
        noi(q, nd, 1.2)
    kt('hỏi tình hình, chào, cảm ơn, giao việc, nhắn cả nhóm: không tốn tiền', not GOI, GOI)

    # ---------- D2: nhiều câu cùng lúc ----------
    sach()
    dat(tran=.05)
    KIEU['cho'] = .6
    ids, khoa = [], threading.Lock()

    def mot(n):
        r = dang(q if n % 2 else a, ai + f'Theo bạn nên viết bài số {n} ra sao?')
        with khoa:
            ids.append(r[1]['tin']['id'])
    ds = [threading.Thread(target=mot, args=(n,)) for n in range(10)]
    [x.start() for x in ds]
    [x.join() for x in ds]
    cao = 0
    for _ in range(80):
        cao = max(cao, so('SELECT COALESCE(SUM(tien),0) FROM ai_noi_so'))
        if all(tl(i) for i in ids):
            break
        time.sleep(.05)
    kt('D2 mười câu cùng lúc: lúc nào cũng trong mức 0,05 USD, câu nào cũng có trả lời', 0 < cao <= 50_000 and 1 <= len(GOI) < 10 and all(tl(i) for i in ids), (cao, len(GOI), [len(tl(i)) for i in ids]))
    kt('câu không đủ tiền: đáp theo sổ và nói rõ', any('hết mức tiền' in tl(i)[0]['nd'] and 'trong sổ' in tl(i)[0]['nd'] or 'Tôi đang giữ' in tl(i)[0]['nd'] for i in ids if tl(i)))
    kq = []
    sach()
    KIEU['cho'] = 0
    ds = [threading.Thread(target=lambda: (kq.append(K.giu(1, MK, 'x', None, None, 20_000)), nen.nha())) for _ in range(12)]
    [x.start() for x in ds]
    [x.join() for x in ds]
    kt('giữ chỗ cùng lúc ở nhiều luồng: chỉ hai chỗ 0,02 lọt vào mức 0,05', sum(bool(i) for i, _ in kq) == 2 and K.da_dung() == 40_000, kq)
    kt('báo Chủ một lần trong tháng khi sắp hết mức', so("SELECT COUNT(*) FROM tb_tin WHERE khoa LIKE 'ai-noi:%:50000' AND tai_khoan_id=1") == 1)
    kt('mức cao nhất không thấp hơn số thật của câu dài nhất', K.muc_cao('claude-sonnet-5-6', 'ạ' * 1000, '') >= 3000 * 2 + 1500 * 10)

    # ---------- Lượt ----------
    dat()
    sach()
    for n in range(K.MOI_NGUOI):
        K.chot(K.giu(ia, 1, 'x', None, None, 10)[0], 'xong', 10)
    _, r = noi(a, ai + 'Theo bạn nên đăng lúc nào?')
    kt('quá 20 câu một giờ: không gọi, nói rõ', not GOI and 'đủ số câu' in r[0]['nd'], r)
    for n in range(K.MOI_NHOM):
        c.execute("INSERT INTO ai_noi_so(thang,luc,tk_id,phong,tien,tt) VALUES(?,?,999,?,1,'xong')", (nen.hom_nay()[:7], nen.bay_gio(), MK))
    _, r = noi(q, ai + 'Theo bạn nên đăng lúc nào?')
    kt('quá 60 câu một ngày của nhóm: không gọi', not GOI and 'đủ số câu' in r[0]['nd'], r)

    # ---------- Hỏng ----------
    for k, tt in ((401, 'hong'), (429, 'hong'), (529, 'hong'), (302, 'hong'), (500, 'chua_ro'), (504, 'chua_ro'), ('dut', 'chua_ro')):
        sach()
        KIEU['k'] = k
        _, r = noi(q, ai + f'Theo bạn lỗi {k} nghĩa là gì?')
        d = dict(c.execute('SELECT tt,tien FROM ai_noi_so').fetchone())
        kt(f'máy AI {k}: có câu báo, tiền {"về 0" if tt == "hong" else "giữ mức cao"}, gọi đúng một lần', d['tt'] == tt and (d['tien'] == 0) == (tt == 'hong') and len(GOI) == 1 and r and 'chưa trả lời được' in r[0]['nd'] and 'KHOABIMAT' not in r[0]['nd'], (d, r, len(GOI)))
    # Màn Kết nối và khóa phải nói đúng: bị từ chối, gần hết mức thì không được ghi Đang chạy
    man = lambda: next((n['nhom'], n['nut'], n['ct'] or n['tt']) for h in q.get('/tt/api/khoa-ket-noi')[1]['ds'] if h['ma'] == 'ai-noi' for n in h['ds'])  # noqa: E731
    sach()
    noi(q, ai + 'Theo bạn nên viết bài gì?')  # một lượt tốt để xóa lần 401 ở vòng trên
    KIEU['k'] = 429
    noi(q, ai + 'Theo bạn lúc AI bận thì sao?')
    bt = man()
    KIEU['k'] = 401
    noi(q, ai + 'Theo bạn khóa hỏng thì sao?')
    hong = man()
    sach()
    noi(q, ai + 'Theo bạn nên đăng lúc nào?')
    kt('khóa AI bị từ chối thì sang Cần làm ngay, bận thì không, gọi được lại thì hết', bt[0] == 'chay' and hong == ('lam', 'mo', 'Claude không nhận khóa AI này') and man()[0] == 'chay', (bt, hong, man()))
    sach()
    c.execute("INSERT INTO ai_noi_so(thang,luc,tk_id,tien,tt) VALUES(?,?,1,?,'xong')", (nen.hom_nay()[:7], nen.bay_gio(), K.cai()['tran'] - 100))
    gan = man()
    sach()
    kt('còn tiền mà không đủ một câu thì sang Cần làm ngay', gan == ('lam', 'mo', 'Hết mức tiền tháng này') and man()[0] == 'chay', gan)
    sach()
    i, _ = noi(q, 'Câu bị ngắt giữa chừng', .1)
    c.execute("INSERT INTO ai_noi_so(thang,luc,tk_id,phong,ma,tin,goc,tien) VALUES(?,'2026-12-31T08:00:00',1,?,'mkt-bien-tap',?,?,9000)", (nen.hom_nay()[:7], MK, i, i))
    NOI.don()
    NOI.don()
    kt('máy chủ mở lại giữa chừng: báo người hỏi một lần, giữ nguyên tiền', len(tl(i)) == 1 and 'ngắt giữa chừng' in tl(i)[0]['nd'] and so('SELECT tien FROM ai_noi_so') == 9000)
    sach()
    KIEU['cho'] = 1.5
    i = dang(q, ai + 'Theo bạn câu này có nên hỏi không?')[1]['tin']['id']
    time.sleep(.7)
    r = q.post(T + 'thu-hoi', {'ids': [i]})
    c.execute("UPDATE tc_tin SET xoa='x' WHERE id=?", (i,))
    time.sleep(1.6)
    kt('người hỏi đã thu hồi câu hỏi: không trả lời nữa', len(GOI) == 1 and not tl(i))

    # ---------- D6: AI chậm không làm chậm người khác ----------
    sach()
    KIEU['cho'] = 60
    dang(q, ai + 'Theo bạn nên chờ bao lâu?')
    time.sleep(8)  # qua khung đếm gửi nhanh, để số đo dưới đây chỉ là thời gian của máy chủ
    for _ in range(40):
        if GOI:
            break
        time.sleep(.05)
    tu, t0 = a.get(T + 'phong')[1], time.monotonic()
    n = so("SELECT COUNT(*) FROM tc_nhac WHERE tk_id=?", ia)
    i, r = noi(q, f'<@{ia}> xem giúp phần này nhé', .1)
    kt('D6 đang chờ AI: tin nhắc tên tới người khác dưới 2 giây', GOI and so("SELECT COUNT(*) FROM tc_nhac WHERE tk_id=?", ia) == n + 1 and time.monotonic() - t0 < 2)
    _, r = noi(a, ai + 'tới đâu rồi?', 2)
    kt('D6 đang chờ AI: agent vẫn đáp câu khác dưới 2 giây, ghi dữ liệu không bị khóa', r and time.monotonic() - t0 < 4, r)
    t0 = time.monotonic()
    kt('tắt được ngay không cần mật khẩu, kể cả khi đang chờ AI', q.post(A, {'viec': 'tat'})[1]['bat'] is False and time.monotonic() - t0 < 1)

    # ---------- D5: khóa không nằm ở đâu ngoài tệp riêng ----------
    ra = ''.join(json.dumps(q.get(d)[1], ensure_ascii=False) for d in (A, '/tt/api/khoa-ket-noi', '/tt/api/doi-ai/bao-cao', '/tt/api/phong-lap-trinh/ban-do', '/tt/api/nhat-ky'))
    kt('D5 không đường nào trả khóa', KHOA not in ra and 'AI trò chuyện' in ra)
    for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
        kt(f'D5 bảng {t} không chứa khóa', KHOA not in repr([tuple(r) for r in c.execute(f'SELECT * FROM "{t}"')]))
    c.execute('PRAGMA wal_checkpoint(TRUNCATE)')
    lo = [os.path.relpath(f, m.tam) for f in glob.glob(os.path.join(m.tam, '**'), recursive=True) if os.path.isfile(f) and f != K._tep() and KHOA.encode() in open(f, 'rb').read()]
    kt('D5 không tệp nào khác chứa khóa', lo == [], lo)
    kt('bỏ khóa cần mật khẩu, bỏ xong là tắt, mất tệp', q.post(A, {'viec': 'bo'})[0] == 400 and q.post(A, {'viec': 'bo', 'mat_khau': m.mk})[1]['co'] is False and not os.path.exists(K._tep()) and not K.san())
    nk = ' '.join(r[0] for r in c.execute("SELECT chi_tiet FROM nhat_ky WHERE viec='AI trò chuyện'"))
    kt('nhật ký đủ dán, bật, tắt, bỏ', all(t in nk for t in ('Dán khóa AI', 'Bật, mức 10 USD', 'Tắt', 'Bỏ khóa AI')), nk)
    nen.nha()
    c.close()
