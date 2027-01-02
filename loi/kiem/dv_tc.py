"""Trợ lý chuyên môn: quyền, gói, phiên bản, chạy ba luồng với AI giả, trần chi, hỏng và chạy lại, duyệt, đưa đi, chép tay.
Ba điều phải chứng minh: tệp nội bộ không lọt ra ở cả bốn cổng; hai người kiểm không thấy bài nhau; khóa phiên chỉ mở đúng bước cổng phiên (kiểm ở dv_tc_khoa.py)."""
import json
import re
import threading
import time

from kiem.dich_vu import sua_khai
from kiem.tc_gia import CHOT, KHOA, MAT, NHAP, Gia, bai_kiem, kieu_goi

SK = dict(ma='viet-mau', ten='Viết bài mẫu', tang='lam', vai_tro='Người viết', viec_mau=['Viết bài về cầu trục'], dau_vao=[dict(k='chu_de', ten='Chủ đề', goi_y='', bat_buoc=True), dict(k='them', ten='Thêm', goi_y='', bat_buoc=False)], huong_dan='Viết ngắn.', dau_ra='Một bài.', ctx=['cong-ty', 'noi-bo', 'mo-kin'])
CTX = [dict(ma='cong-ty', ten='Công ty mẫu A', noi_dung='Tải trọng 50 tấn. Bảo hành 24 tháng.', mat=0), dict(ma='noi-bo', ten='Ghi chú kín', noi_dung=f'Mã kín {MAT}', mat=1), dict(ma='mo-kin', ten='Kín nhưng mở', noi_dung='MOKIN giá sàn', mat=1, cho_ai=1)]


def goi(skill=(SK,), ctx=CTX):
    return dict(loai='goi-tro-ly', ban=1, skill=list(skill), ctx=list(ctx))


def cho_xong(m, i, tt=('cho_duyet', 'hong', 'dat', 'huy'), giay=25):
    het = time.time() + giay
    while time.time() < het:
        d = m.get('dv/tc/luot/mot', id=i)[1]
        if d['luot']['tt'] in tt:
            return d
        time.sleep(.05)
    return d


def buoc(d, k, v=-1):
    return next(b for b in d['vong'][v]['buoc'] if b['k'] == k)


def dung(t):
    """Vai, gói mẫu, khóa AI giả. Trả (gia, hàm gửi lượt)."""
    g = Gia()
    t.mo_lai(CRM_DU_AN=t.du_an, CLAUDE_GOC=g.goc, OPENAI_GOC=g.goc, GEMINI_GOC=g.goc)
    t.sql("UPDATE users SET role='pho_ql' WHERE id=?", t.id2)
    return g


def gui(m, cong='chep', kiem='', **k):
    return m.post('dv/tc/luot', **{**dict(skill='viet-mau', de='Viết về cầu trục', dau_vao={'chu_de': 'Cầu trục'}, so_luong=3, cong_lam=cong, cong_kiem=kiem or cong), **k})


def chat_luong(ok):
    """Số đạt ngay lần đầu, số lần bị trả của từng vai: đếm bằng đúng câu lệnh đang chạy, trên kho tạm trong bộ nhớ."""
    import sqlite3
    from crm import dv_mkt_so, dv_tc
    db = sqlite3.connect(':memory:')
    db.row_factory = sqlite3.Row
    db.executescript(re.search(r'CREATE TABLE IF NOT EXISTS dv_tc_skill.*?;', open(dv_tc.__file__, encoding='utf-8').read(), re.S)[0] + re.search(r'CREATE TABLE IF NOT EXISTS dv_tc_luot.*?;', open(dv_tc.__file__, encoding='utf-8').read(), re.S)[0])
    db.executemany("INSERT INTO dv_tc_skill(id,ma,ten,created,updated) VALUES(?,?,?,'','')", ((1, 'mkt-a', 'A'), (2, 'qc-b', 'B')))
    for tt, vong, mau in (('dat', 1, 0), ('dat', 1, 0), ('dat', 3, 0), ('cho_ai', 2, 0), ('cho_duyet', 1, 0), ('hong', 1, 0), ('dat', 1, 1), ('dat', 2, 1)):
        db.execute("INSERT INTO dv_tc_luot(skill_id,skill_ban,de,cong_lam,cong_kiem,tt,vong,mau,created,updated) VALUES(1,1,'x','chep','chep',?,?,?,'','')", (tt, vong, mau))
    v = dv_mkt_so.vai(db)
    ok('chất lượng vai: đếm lượt đã duyệt và lượt bị trả, bỏ lượt mẫu, lượt chưa duyệt', [v['mkt-a'][k] for k in ('lan', 'dat1', 'lai')] == [4, 2, 3] and [v['qc-b'][k] for k in ('lan', 'dat1', 'lai')] == [0, 0, 0], v)
    db.close()


def dat(m, i, **k):
    """Bấm Đạt như màn: đọc bản đang chờ rồi gửi kèm dấu của bản đó."""
    return m.post('dv/tc/luot/duyet', id=i, dat=True, dau=m.get('dv/tc/luot/mot', id=i)[1]['luot'].get('dau'), **k)


def kiem(t):
    ok = t.ok
    chat_luong(ok)

    def ko(ten, kq, ma=(400, 403, 404, 409)):
        ok(ten, kq[0] in ma and isinstance(kq[1], dict) and kq[1].get('loi'), kq)
    g = dung(t)
    try:
        _goi(t, ok, ko)
        _quyen(t, ok, ko)
        _chep(t, ok, ko)
        _cong(t, ok, ko, g)
        _chay(t, ok, ko, g)
        _hong(t, ok, ko, g)
        _tran(t, ok, ko, g)
        _dua(t, ok, ko)
        _mau(t, ok)
    finally:
        g.tat()


def _goi(t, ok, ko):
    ql = t.ql
    x = ql.post('dv/tc/goi/xem', goi=goi())
    ok('xem gói trước, không ghi gì', x[0] == 200 and (x[1]['them'], x[1]['sua'], x[1]['thieu']) == (4, 0, []) and ql.get('dv/tc/tong')[1]['skill'] == [], x)
    ko('người thường không nhập được gói', t.s1.post('dv/tc/goi/nhap', goi=goi()), (403,))
    ko('gói sai một mục thì báo đúng mục', ql.post('dv/tc/goi/nhap', goi=goi(ctx=[*CTX[:1], dict(ma='Sai Mã', ten='x', noi_dung='y')])))
    ok('gói sai thì không ghi nửa vời', ql.get('dv/tc/ctx')[1]['ds'] == [])
    ko('sai loại gói', ql.post('dv/tc/goi/xem', goi={'loai': 'khac'}))
    ok('gói quá 3 MB bị từ chối', ql.goi('POST', '/api/dv/tc/goi/xem', raw=json.dumps({'goi': goi(), 'x': 'a' * 3_100_000}))[0] == 413)
    r = ql.post('dv/tc/goi/nhap', goi=goi(), ma_gui='g1')
    ok('nhập gói', r == (200, dict(them=4, sua=0, bo=0)) and ql.post('dv/tc/goi/nhap', goi=goi(), ma_gui='g1') == r, r)
    ok('nhập lại không tạo trùng', ql.post('dv/tc/goi/nhap', goi=goi())[1] == dict(them=0, sua=0, bo=4))
    c = {d['ma']: d for d in ql.get('dv/tc/ctx')[1]['ds']}
    ok('gói không tự mở được tệp nội bộ cho AI', (c['noi-bo']['mat'], c['noi-bo']['cho_ai'], c['mo-kin']['cho_ai']) == (1, 0, 0), c)
    ql.post('dv/tc/goi/nhap', goi=goi(ctx=[{**CTX[1], 'mat': 0}]))
    ok('gói không hạ được tệp nội bộ xuống thường', ql.get('dv/tc/ctx', ma='noi-bo')[1]['mat'] == 1)
    ok('tệp không ghi rõ thì coi là nội bộ', ql.post('dv/tc/ctx', ma='la', ten='Lạ', noi_dung='x')[0] == 200 and ql.get('dv/tc/ctx', ma='la')[1]['mat'] == 1)
    ql.post('dv/tc/ctx', ma='mo-kin', cho_ai=1)
    ok('quản lý bật cho AI đọc từng tệp', ql.get('dv/tc/ctx', ma='mo-kin')[1]['cho_ai'] == 1)
    ql.post('dv/tc/goi/nhap', goi=goi(ctx=[{**CTX[2], 'noi_dung': 'MOKIN đổi'}]))
    ok('gói đổi nội dung thì công tắc tắt lại', ql.get('dv/tc/ctx', ma='mo-kin')[1]['cho_ai'] == 0)
    ql.post('dv/tc/ctx', ma='mo-kin', cho_ai=1)
    ql.post('dv/tc/skill', **{**SK, 'huong_dan': 'Viết thật ngắn.'}, ban=1)
    s = ql.get('dv/tc/skill', ma='viet-mau')[1]
    ok('sửa skill là lên phiên bản, xem lại được bản cũ', s['ban'] == 2 and s['ban_cu'][0]['ban'] == 1 and ql.get('dv/tc/skill', ma='viet-mau', ban=1)[1]['huong_dan'] == 'Viết ngắn.', s)
    ko('hai người sửa cùng lúc', ql.post('dv/tc/skill', **SK, ban=1), (409,))
    ko('nội dung quá 60.000 chữ', ql.post('dv/tc/ctx', ma='dai', ten='x', noi_dung='a' * 60_001))


def _quyen(t, ok, ko):
    a = t.s1
    ok('chưa đăng nhập thì không vào được', all(t.la.get('dv/tc/' + p)[0] == 401 for p in ('tong', 'luot', 'ctx', 'cong', 'lenh')))
    q = a.get('dv/tc/tong')[1]
    ok('nhân viên dùng được, không duyệt, không quản lý', q['quyen'] == dict(dung=True, duyet=False, ql=False) and len(q['skill']) == 1 and q['skill'][0]['ctx'][0].keys() == {'ma', 'ten', 'mat', 'cho_ai'}, q)
    for p, b in (('skill', SK), ('ctx', CTX[0]), ('cong', dict(ma='gpt', khoa='x')), ('cong/tran', dict(tran_usd=99)), ('cong/phien', dict(viec='tao', mat_khau=t.mk))):
        ko('nhân viên, người duyệt không sửa được ' + p, a.post('dv/tc/' + p, **b), (403,))
        ko('người duyệt không sửa được ' + p, t.s2.post('dv/tc/' + p, **b), (403,))
    ko('nhân viên không xem được cổng', a.get('dv/tc/cong'), (403,))
    ko('nhân viên không đọc được tệp nội bộ', a.get('dv/tc/ctx', ma='noi-bo'), (403,))
    ok('danh sách không kèm nội dung tệp', MAT not in json.dumps(t.ql.get('dv/tc/ctx')[1]) and MAT not in json.dumps(a.get('dv/tc/tong')[1]))
    for ten, k in (('một luồng', dict(so_luong=1)), ('skill lạ', dict(skill='khong-co')), ('thiếu ô bắt buộc', dict(dau_vao={})), ('ô lạ', dict(dau_vao={'chu_de': 'x', 'la': 'y'})), ('không ghi việc', dict(de=' ')), ('cổng chưa có khóa', dict(cong_lam='claude')), ('cổng lạ', dict(cong_lam='x')), ('hạng mục lạ', dict(hm_id=99999))):
        ko('phiếu sai bị chặn: ' + ten, gui(a, **k))


def _chep(t, ok, ko):
    a, b, ql = t.s1, t.s2, t.ql
    r = gui(a, ma_gui='l1')
    ok('gửi hai lần chỉ ra một lượt', r[0] == 200 and gui(a, ma_gui='l1') == r and a.get('dv/tc/luot')[1]['tong'] == 1, r)
    i = r[1]['id']
    lenh = lambda b_, m=a: m.get('dv/tc/lenh', id=i, buoc=b_)  # noqa: E731
    s = lenh('lam')[1]['chu']
    ok('CỔNG CHÉP: lệnh có bối cảnh thường, tệp kín đã mở; không có tệp nội bộ', 'Tải trọng 50 tấn' in s and 'MOKIN' in s and MAT not in s and 'Ghi chú kín' not in s and MAT not in lenh('het')[1]['chu'], s[:300])
    u = a.post('dv/tc/uoc', skill='viet-mau', dau_vao={}, so_luong=3, cong_lam='chep', cong_kiem='chep')[1]
    ok('báo trước tệp nào bị bỏ ra vì nội bộ', u['ctx_bo'] == [dict(ma='noi-bo', ten='Ghi chú kín')] and u['usd'] == 0, u)
    ko('chưa có bản nháp thì chưa kiểm', lenh('soi_so'), (409,))
    ko('chưa tới bước chốt', a.post('dv/tc/dan', id=i, buoc='chot', chu='x'), (409,))
    ko('dán trống', a.post('dv/tc/dan', id=i, buoc='lam', chu=' '))
    a.post('dv/tc/dan', id=i, buoc='lam', chu=NHAP)
    a.post('dv/tc/dan', id=i, buoc='soi_so', chu='```json\n' + bai_kiem(97) + '\n```')
    ko('người kiểm trả sai dạng', a.post('dv/tc/dan', id=i, buoc='soi_loi', chu='bài tốt'))
    s2 = lenh('soi_loi')[1]['chu']
    ok('người kiểm thứ hai thấy bản nháp, không thấy bài của người thứ nhất', 'BANNHAP' in s2 and 'NHANXET97' not in s2)
    a.post('dv/tc/dan', id=i, buoc='soi_loi', chu=bai_kiem(60, 'câu sai'))
    ok('người chốt thấy cả hai bản kiểm', all(c in lenh('chot')[1]['chu'] for c in ('NHANXET97', 'NHANXET60', 'câu sai')))
    a.post('dv/tc/dan', id=i, buoc='chot', chu=CHOT)
    d = a.get('dv/tc/luot/mot', id=i)[1]
    ok('xong thì chờ người duyệt, không tự đạt', d['luot']['tt'] == 'cho_duyet' and (d['luot']['diem'], d['luot']['loi_nang'], d['luot']['lech']) == (60, 1, 1), d['luot'])
    ok('hai bên kiểm lệch nhau thì nêu điểm lệch', len(d['lech']) == 3 and 'Lệch nhau 37 điểm' in d['lech'], d['lech'])
    ok('CRM tự soi: số lạ, thẻ cần xác nhận', d['vong'][0]['may'] == dict(tu_cam=[], so_la=['777'], can_xn=1), d['vong'][0]['may'])
    ok('danh sách đã sửa tách khỏi bản chốt', buoc(d, 'chot')['sua_gi'] == '- Sửa một câu' and 'ĐÃ SỬA' not in buoc(d, 'chot')['md'])
    ko('người gửi không tự duyệt', a.post('dv/tc/luot/duyet', id=i, dat=True), (403,))
    ko('trả lại phải ghi lý do', b.post('dv/tc/luot/duyet', id=i, dat=False, gop_y='x'))
    ok('trả lại mở vòng mới, giữ vòng cũ', b.post('dv/tc/luot/duyet', id=i, dat=False, gop_y='GOPY viết ngắn lại')[0] == 200 and [v['so'] for v in a.get('dv/tc/luot/mot', id=i)[1]['vong']] == [1, 2])
    s = lenh('lam')[1]['chu']
    ok('vòng mới có góp ý và bản trước', 'GOPY viết ngắn lại' in s and 'BANCHOT' in s and MAT not in s)
    ko('dán cả gói thiếu phần', a.post('dv/tc/dan', id=i, buoc='het', chu='=== LUỒNG lam ===\nx'))
    ca = f'=== LUỒNG lam ===\n{NHAP}\n=== LUỒNG soi_so ===\n{bai_kiem()}\n=== LUỒNG soi_loi ===\n{bai_kiem()}\n=== LUỒNG chot ===\n{CHOT}'
    ok('dán cả gói một lần', a.post('dv/tc/dan', id=i, buoc='het', chu=ca)[0] == 200 and a.get('dv/tc/luot/mot', id=i)[1]['luot']['tt'] == 'cho_duyet')
    ok('lọc trả lại, lọc đang chạy', a.get('dv/tc/luot', tt='tra_lai')[1]['tong'] == 1 and a.get('dv/tc/luot', tt='dang')[1]['tong'] == 0)
    j = gui(ql)[1]['id']
    ok('nhân viên không thấy lượt người khác, người duyệt thấy', a.get('dv/tc/luot/mot', id=j)[0] == 404 and a.get('dv/tc/lenh', id=j, buoc='lam')[0] == 404 and b.get('dv/tc/luot/mot', id=j)[0] == 200 and b.get('dv/tc/luot', cua='toi')[1]['tong'] == 0)
    for p, k in (('dan', dict(buoc='lam', chu='x')), ('luot/huy', {}), ('luot/chay-lai', {}), ('luot/duyet', dict(dat=True)), ('luot/dua', dict(noi='lich'))):
        ko('nhân viên không đụng được lượt người khác: ' + p, a.post('dv/tc/' + p, id=j, **k), (403, 404))
    ql.post('dv/tc/luot/huy', id=j)
    ko('đã hủy thì không nhận kết quả', ql.post('dv/tc/dan', id=j, buoc='lam', chu='x'), (409,))


def _cong(t, ok, ko, g):
    ql = t.ql
    for m in KHOA:
        ko('khóa sai dạng: ' + m, ql.post('dv/tc/cong', ma=m, khoa='mat-khau-tu-dien'))
    ko('khóa đúng dạng mà bên AI không nhận', ql.post('dv/tc/cong', ma='gpt', khoa='sk-' + 'z' * 40))
    ok('lưu ba khóa', all(ql.post('dv/tc/cong', ma=m, khoa=k)[0] == 200 for m, k in KHOA.items()))
    c = ql.get('dv/tc/cong')[1]
    d = {x['ma']: x for x in c['cong']}
    ok('model lấy từ tài khoản, bỏ loại không viết chữ', [m['ma'] for m in d['gpt']['ds_model']] == ['mau-chu-1'] and [m['ma'] for m in d['gemini']['ds_model']] == ['mau-g-1'] and not d['gpt']['san'] and d['gpt']['co_khoa'], d['gpt'])
    ko('model không có trong tài khoản', ql.post('dv/tc/cong', ma='gpt', model='khac'))
    ql.post('dv/tc/cong', ma='gpt', model='mau-chu-1', gia_vao=2, gia_ra=10)
    ql.post('dv/tc/cong', ma='gemini', model='mau-g-1')
    chu = json.dumps([ql.get('dv/tc/cong')[1], ql.get('dv/tc/tong')[1], ql.get('meta')[1], ql.get('nhat_ky')[1], t.sql('SELECT value FROM settings')])
    ok('khóa không trả ra màn, không nằm trong CSDL', not any(k in chu for k in KHOA.values()))
    q = t.s1.get('dv/tc/tong')[1]
    ok('có từ hai khóa thì người kiểm dùng AI khác', q['mac_dinh'] == dict(lam='claude', kiem='gpt') and [x['san'] for x in q['cong']] == [True, True, True, False, True], q['cong'])


def _chay(t, ok, ko, g):
    a = t.s1
    u = a.post('dv/tc/uoc', skill='viet-mau', dau_vao={'chu_de': 'x'}, so_luong=3, cong_lam='claude', cong_kiem='gpt')[1]
    ok('ước chi phí trước khi chạy', 0 < u['usd'] < u['cao'] and u['chu'] > 0, u)
    ok('chưa nhập giá thì không đoán', a.post('dv/tc/uoc', skill='viet-mau', dau_vao={}, so_luong=2, cong_lam='gemini', cong_kiem='gemini')[1]['usd'] is None)
    g.tra = {'soi_so': bai_kiem(95), 'soi_loi': bai_kiem(88)}
    g.giu = {'soi_so': threading.Event(), 'soi_loi': threading.Event()}
    i = gui(a, '', de='Gọi anh Mẫu 0912345678, thu@vi.du', cong_lam='', cong_kiem='')[1]['id']
    het = time.time() + 15
    while time.time() < het and len(g.cua('soi_so') + g.cua('soi_loi')) < 2:
        time.sleep(.03)
    d = a.get('dv/tc/luot/mot', id=i)[1]
    ok('hai người kiểm chạy cùng lúc, trên AI khác người làm', d['luot']['tt'] == 'dang' and [buoc(d, k)['tt'] for k in ('lam', 'soi_so', 'soi_loi', 'chot')] == ['xong', 'dang', 'dang', 'cho'] and buoc(d, 'soi_so')['cong'] == 'gpt' and buoc(d, 'lam')['cong'] == 'claude', d['vong'])
    ok('chờ AI mà người khác vẫn lưu được', t.ql.post('dv/tri', loai='cam', ten='Câu cấm mẫu')[0] == 200)
    ko('đang chạy thì không chạy lại chồng lên', a.post('dv/tc/luot/chay-lai', id=i), (409,))
    for e in g.giu.values():
        e.set()
    d = cho_xong(a, i)
    ok('chạy trọn ba luồng rồi chờ duyệt', d['luot']['tt'] == 'cho_duyet' and d['luot']['diem'] == 88 and d['luot']['lech'] == 0 and all(b['tt'] == 'xong' for b in d['vong'][0]['buoc']), d['luot'])
    ok('chi phí thật theo bảng giá', abs(d['luot']['usd'] - 2 * (1000 * 4 + 500 * 20) / 1e6 - 2 * (1000 * 2 + 500 * 10) / 1e6) < 1e-6 and buoc(d, 'may')['usd'] == 0, d['luot']['usd'])
    ok('hai người kiểm KHÔNG thấy bài nhau; người chốt thấy cả hai', all('NHANXET' not in x[2] for k in ('soi_so', 'soi_loi') for x in g.cua(k)) and all(c in g.cua('chot')[-1][2] for c in ('NHANXET95', 'NHANXET88')))
    ok('lệnh gửi đi đã che số điện thoại, email', not any(c in x[2] for x in g.nhan for c in ('0912345678', 'thu@vi.du')))
    g.giu, g.tra = {}, {}
    j = gui(a, 'gemini', so_luong=2)[1]['id']
    d = cho_xong(a, j)
    ok('hai luồng: một người kiểm cả hai phần; chưa có giá thì ghi chưa có giá', [b['k'] for b in d['vong'][0]['buoc']] == ['lam', 'soi', 'chot', 'may'] and d['luot']['tt'] == 'cho_duyet' and d['luot']['usd'] is None, d['luot'])
    ok('CỔNG CLAUDE, GPT, GEMINI: tệp nội bộ không có trong gói nào', {x[0] for x in g.nhan} == set(KHOA) and not any(MAT in x[2] or 'Ghi chú kín' in x[2] for x in g.nhan) and all('Tải trọng 50 tấn' in x[2] for x in g.nhan))
    ok('gói gửi đi đúng dạng của từng nhà', all(kieu_goi(x[0], x[3]) for x in g.nhan))
    t.ql.post('dv/tc/ctx', ma='mo-kin', cho_ai=0)
    truoc = len(g.nhan)
    cho_xong(a, gui(a, 'claude', so_luong=2)[1]['id'])
    ok('tắt công tắc thì lượt sau hết gửi', len(g.nhan) == truoc + 3 and not any('MOKIN' in x[2] for x in g.nhan[truoc:]))


def _hong(t, ok, ko, g):
    a = t.s1
    g.loi = {'soi_loi': (429, {'error': {'code': 'credit_balance_exhausted', 'message': 'x'}})}
    i = gui(a, 'claude', 'gpt')[1]['id']
    d = cho_xong(a, i)
    ok('một luồng hỏng: nêu lý do, các luồng khác giữ kết quả, không chốt', d['luot']['tt'] == 'hong' and 'hết tiền' in buoc(d, 'soi_loi')['loi'] and buoc(d, 'soi_so')['tt'] == 'xong' and buoc(d, 'chot')['tt'] == 'cho' and buoc(d, 'soi_loi')['usd'] == 0, d['vong'])
    ok('chuông báo người gửi', any(x['loai'] == 'dv_tc' and str(i) in x['ids'] for x in _tin(t)), _tin(t))
    g.loi, n = {}, len(g.cua('lam'))
    a.post('dv/tc/luot/chay-lai', id=i, buoc=buoc(d, 'soi_loi')['id'])
    ok('chạy lại đúng bước hỏng, không làm lại bản nháp', cho_xong(a, i)['luot']['tt'] == 'cho_duyet' and len(g.cua('lam')) == n)
    g.cat = {'lam'}
    d = cho_xong(a, gui(a, 'gpt')[1]['id'])
    ok('AI bị cắt giữa chừng thì hỏng, vẫn tính tiền', buoc(d, 'lam')['tt'] == 'hong' and 'cắt' in buoc(d, 'lam')['loi'] and buoc(d, 'lam')['usd'] > 0, buoc(d, 'lam'))
    g.cat, g.giu = set(), {'lam': threading.Event()}
    j = gui(a, 'claude')[1]['id']
    a.post('dv/tc/luot/huy', id=j)
    g.giu['lam'].set()
    time.sleep(.6)
    d = a.get('dv/tc/luot/mot', id=j)[1]
    ok('hủy giữa chừng: kết quả về trễ không ghi vào bài, tiền vẫn ghi', d['luot']['tt'] == 'huy' and buoc(d, 'lam')['md'] == '' and d['luot']['usd'] > 0 and len(g.cua('soi_so')) > 0, d['luot'])
    g.giu = {'lam': threading.Event()}
    j = gui(a, 'claude')[1]['id']
    t.sql("UPDATE dv_tc_buoc SET bat_dau='2026-01-01T00:00:00' WHERE luot_id=? AND tt='dang'", j)
    d = a.get('dv/tc/luot/mot', id=j)[1]
    ok('luồng treo thì cho hỏng để chạy lại', d['luot']['tt'] == 'hong' and 'giữa chừng' in buoc(d, 'lam')['loi'], d['luot'])
    g.giu.pop('lam').set()
    a.post('dv/tc/luot/chay-lai', id=j)
    ok('chạy lại sau khi treo', cho_xong(a, j)['luot']['tt'] == 'cho_duyet')


def _tin(t):
    import sqlite3
    from contextlib import closing
    from types import SimpleNamespace
    from crm import bao_tin, du_an, dv_tc_luot
    gia = SimpleNamespace(co=lambda *k: [1, t.id2] if 'hm_duyet' in k else [1, t.id1, t.id2])  # tiến trình kiểm của dự án bán lẻ không nạp bộ quyền Dịch vụ
    with closing(sqlite3.connect(t.db_path, timeout=20)) as c:
        c.row_factory = sqlite3.Row
        return dv_tc_luot.tin(c, bao_tin.Nguoi(c) if du_an.DV else gia)


def _tran(t, ok, ko, g):
    a, ql, n = t.s1, t.ql, len(g.nhan)
    h = a.get('dv/tc/tong')[1]['han']
    ok('đếm lượt và USD hôm nay', h['lan'] >= 6 and h['usd'] > 0, h)
    ql.post('dv/tc/cong/tran', tran_lan=100, tran_usd=h['usd'] + .01, nguong=85)
    ko('chạm trần USD thì từ chối trước khi gọi', gui(a, 'claude'), (429,))
    ql.post('dv/tc/cong/tran', tran_lan=h['lan'], tran_usd=100, nguong=85)
    ko('chạm trần số lượt', gui(a, 'claude'), (429,))
    ok('chạm trần không gọi ra ngoài, cổng chép vẫn dùng được', len(g.nhan) == n and gui(a)[0] == 200)
    ql.post('dv/tc/cong/tran', tran_lan=100, tran_usd=100, nguong=85)


def _dua(t, ok, ko):
    a, b, ql = t.s1, t.s2, t.ql
    i = a.get('dv/tc/luot', tt='cho_duyet')[1]['ds'][0]['id']
    ko('chưa duyệt thì chưa đưa đi', a.post('dv/tc/luot/dua', id=i, noi='lich'), (409,))
    ok('người duyệt thấy tin chờ duyệt', any(x['khoa'] == 'dv_tc' and x['ai'] == [t.id2] for x in _tin(t)))
    dat(b, i)
    n = lambda: ql.get('dv/bai')[1]['tong']  # noqa: E731
    truoc = n()
    r = [a.post('dv/tc/luot/dua', id=i, noi='lich') for _ in range(2)]
    ok('đưa vào Lịch nội dung một bản nháp, bấm lại không tạo thêm', r[0][0] == r[1][0] == 200 and '#lich-noi-dung' in r[0][1]['link'] and n() == truoc + 1 and ql.get('dv/bai')[1]['ds'][0]['tt'] < 3, r)
    ko('không có quyền sửa kho thì không lưu tri thức', a.post('dv/tc/luot/dua', id=i, noi='tri_thuc'), (403,))
    ok('lưu Kho tri thức', b.post('dv/tc/luot/dua', id=i, noi='tri_thuc')[0] == 200)
    k = next(d for d in ql.get('dv/tri')[1]['ds'] if d['nguon'].startswith('#tro-ly-cm?luot='))
    ok('sửa ghi chú tài liệu đó vẫn được, link nội bộ khác thì không', ql.post('dv/tri', **{**k, 'nd': 'đổi'})[0] == 200 and ql.post('dv/tri', **{**k, 'nguon': '#khac'})[0] == 400)


def _mau(t, ok):
    import sqlite3
    from contextlib import closing
    from crm import core, mau_dv_tc
    M = {'X-Mau': '1'}
    with closing(sqlite3.connect(t.db_path, timeout=20)) as c:
        c.row_factory = sqlite3.Row
        core._bo_dau_bang(c)
        dem = lambda: [c.execute(f'SELECT COUNT(*) FROM {b}').fetchone()[0] for b in ('dv_tc_skill', 'dv_tc_ctx', 'dv_tc_ban', 'dv_tc_luot', 'dv_tc_vong', 'dv_tc_buoc', 'dv_ap')]  # noqa: E731
        truoc = dem()
        mau_dv_tc.tao(c, 1, [t.id1, t.id2, 1], t.id2)
        co = dem()
        mau_dv_tc.tao(c, 1, [t.id1, t.id2, 1], t.id2)
        ok('tạo mẫu một lần', dem() == co and co[0] == truoc[0] + 6 and co[3] == truoc[3] + 7, (truoc, co))
        mau_dv_tc.xoa(c)
        c.commit()
        ok('xóa mẫu sạch, dòng thật còn nguyên', dem() == truoc, (truoc, dem()))
    ql, so = t.ql, t.sql('SELECT COUNT(*) FROM dv_tc_goi')
    d = ql.goi('GET', '/api/dv/ap', dau=M)[1]
    ok('kho mẫu: xưởng ấn phẩm có đơn, có thợ', d['tong'] == 4 and all(v['co'] for v in ql.goi('GET', '/api/dv/ap/tong', dau=M)[1]['loai']), d)
    d = ql.goi('GET', '/api/dv/tc/tong', dau=M)[1]
    ok('kho mẫu: chỉ cổng chép dùng được', [x['ma'] for x in d['cong'] if x['san']] == ['chep'] and len(d['skill']) == 6 and d['dem']['cho_duyet'] == 2, d['cong'])
    chan = [ql.goi('POST', '/api/dv/tc/' + p, b, dau=M)[0] for p, b in (('cong', dict(ma='gpt', khoa=KHOA['gpt'])), ('cong/phien', dict(viec='tao', mat_khau=t.mk)), ('luot', dict(skill='mau-viet-bai', de='x', dau_vao={'chu_de': 'x'}, cong_lam='claude', cong_kiem='claude')))]
    ok('kho mẫu không đụng khóa, tiền thật', chan == [403, 403, 409] and t.sql('SELECT COUNT(*) FROM dv_tc_goi') == so, chan)


kiem.chep, kiem.sua_khai, kiem.vai, kiem.dich_vu = True, sua_khai, 'nv', True
