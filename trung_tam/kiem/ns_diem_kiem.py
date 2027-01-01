"""Kiểm Điểm và thứ hạng: đo đúng từng tiêu chí, thiếu dữ liệu không thành 0, ai xem và chấm được ai, chốt giữ nguyên số, lên bậc, cài đặt. Dữ liệu bịa.
Chạy: python -X utf8 -B trung_tam/kiem/ns_diem_kiem.py"""
import copy
import datetime as dt
import os
import sqlite3
import sys
import threading

os.environ['HP_TB_NHIP'] = '3600'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import May  # noqa: E402

A, T = '/tt/api/ns/diem', '2026-12'
with May(0) as m:
    kt = m.kt
    TEN = ('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la')
    ID = {t: i for i, t in enumerate(TEN, 1)}
    m.gio('2026-12-31T18:00:00')
    U = {t: m.nguoi(t) for t in TEN}
    chu, hr, gd, tn, a, b, c, la = U.values()

    def sql(lenh, *ts, tep='crm.db'):
        d = sqlite3.connect(os.path.join(m.tam, 'trung-tam', tep), timeout=10, isolation_level=None)
        try:
            return d.execute(lenh, ts).fetchall()
        finally:
            d.close()

    def viec(giao, ai, han, bao='', tt=3, tra=False, duyet_luc=''):
        """Một việc đã giao; bao: lúc người làm báo xong."""
        i = sql('INSERT INTO giao_viec(ten,giao,ai,han,tt,tao,xong_luc) VALUES(?,?,?,?,?,?,?) RETURNING id', 'Việc thử', ID[giao], ID[ai], han, tt, han + 'T08:00:00', (duyet_luc or bao) if tt == 3 else '')[0][0]
        for ma, luc in ((('gui', bao), ('tra', bao)) if tra else ()) + ((('gui', bao),) if bao else ()) + ((('duyet', duyet_luc),) if duyet_luc else ()):
            sql('INSERT INTO giao_viec_buoc(viec_id,ai,viec,luc) VALUES(?,?,?,?)', i, ID[ai], ma, luc)
        return i

    def cham(nv, ngay, vao='08:30', ra='17:30'):
        for loai, g in (('vao', vao), ('ra', ra)):
            sql("INSERT INTO cham(nv_id,ngay,luc,loai,nguon,tao) VALUES(?,?,?,?,'web',?)", m.nv[nv], ngay, f'{ngay}T{g}:00', loai, ngay, tep='nhan-su.db')
    dong = lambda u, nv, t=T: next((r for r in u.get(f'{A}?thang={t}')[1]['ds'] if r['nv']['id'] == m.nv[nv]), None)  # noqa: E731

    # ---------- Chưa có dữ liệu ----------
    s, r = chu.get(A + '?thang=' + T)
    kt('mở được khi CRM chưa có dữ liệu', s == 200 and len(r['tc']) == 8 and sum(k['ts'] for k in r['tc']) == 100, r)
    kt('Chủ hệ thống, người không có hồ sơ không bị chấm', {d['nv']['id'] for d in r['ds']} == {m.nv[i] for i in ('hr', 'gd', 'tn', 'a', 'b', 'c')}, r['ds'])
    kt('chưa có số thì trống, không phải 0', all(d['tc'][k]['diem'] is None for d in r['ds'] for k in ('hieu_qua', 'nhanh', 'chat', 'nhom', 'sang_kien', 'cham_chi')), r['ds'][0]['tc'])

    # ---------- Đo từng tiêu chí ----------
    ngay = [d.isoformat() for d in (dt.date(2026, 12, 1) + dt.timedelta(i) for i in range(31)) if d.isoweekday() < 7]
    for n in ngay:
        cham('a', n)
        cham('b', n, vao='09:30' if n in ngay[:4] else '08:30')
        for x in ('tn', 'c', 'hr', 'gd'):
            cham(x, n)
    for i in range(4):
        viec('tn', 'a', f'2026-12-{10 + i}', bao=f'2026-12-{10 + i}T10:00:00', duyet_luc='2026-12-14T09:00:00')
    viec('tn', 'b', '2026-12-10', bao='2026-12-10T10:00:00', duyet_luc='2026-12-11T09:00:00')
    viec('tn', 'b', '2026-12-10', bao='2026-12-12T10:00:00', duyet_luc='2026-12-12T11:00:00', tra=True)
    viec('tn', 'b', '2026-12-10', tt=1)
    viec('tn', 'b', '2026-12-29', bao='2026-12-29T10:00:00', tt=2)
    viec('b', 'b', '2026-12-10', tt=1)  # tự giao: không tính
    x = dong(chu, 'a')['tc']
    kt('chuyên cần: đủ công cả tháng là 100', x['chuyen_can']['diem'] == 100, x['chuyen_can'])
    kt('hiệu quả: đúng hạn, đạt ngay là 100', x['hieu_qua']['diem'] == 100, x['hieu_qua'])
    x = dong(chu, 'b')['tc']
    kt('chuyên cần: trễ bốn lần thì trừ', x['chuyen_can']['diem'] is not None and x['chuyen_can']['diem'] < 90 and 'lần' in x['chuyen_can']['chu'], x['chuyen_can'])
    kt('hiệu quả: 2/4 đúng hạn, 2/4 đạt ngay; chờ duyệt vẫn là đúng hạn; việc tự giao không tính', x['hieu_qua']['diem'] == 50, x['hieu_qua'])
    kt('người mới một hai việc tới hạn: để trống', dong(chu, 'c')['tc']['hieu_qua']['diem'] is None)
    x = dong(chu, 'tn')['tc']['nhanh']
    kt('xử lý nhanh: bài gửi thứ Năm duyệt thứ Hai là trễ, gửi thứ Bảy được thêm Chủ nhật', x['diem'] is not None and 'duyệt bài kịp' in x['chu'], x)
    kt('bài chờ duyệt quá 48 giờ mà chưa xem thì tính là trễ', x['chu'].endswith('6/8'), x)

    p = chu.post('/tt/api/tc/nhom', {'ten': 'Nhóm thử', 'nguoi': [ID['a'], ID['b'], ID['c']]})[1]['phong']['id']
    sql('DELETE FROM tc_tin')

    def tin(ai, luc, nhac=()):
        i = sql("INSERT INTO tc_tin(phong_id,tk_id,nd,luc,stt) VALUES(?,?,'kín',?,1) RETURNING id", p, ID[ai], luc)[0][0]
        for n in nhac:
            sql('INSERT INTO tc_nhac VALUES(?,?)', i, ID[n])
        return i
    for i in range(1, 6):
        t_ = tin('chu', f'2026-12-{13 + i}T09:00:00', ('a', 'b'))
        if i < 5:
            tin('a', f'2026-12-{13 + i}T10:00:00')
        if i == 5:
            sql("INSERT INTO tc_icon VALUES(?,'tim',?,?)", t_, ID['a'], '2026-12-18T12:00:00')
    tin('b', '2026-12-16T08:00:00')
    kt('chat: trả lời hoặc thả biểu tượng trong 24 giờ đều tính', dong(chu, 'a')['tc']['chat']['diem'] == 100, dong(chu, 'a')['tc']['chat'])
    kt('chat: quên trả lời thì giảm đúng phần', dong(chu, 'b')['tc']['chat']['diem'] == 20, dong(chu, 'b')['tc']['chat'])
    i = viec('tn', 'b', '2026-12-20', bao='2026-12-20T10:00:00', duyet_luc='2026-12-20T11:00:00')
    sql("INSERT INTO giao_viec_nguoi VALUES(?,'phoi',?,1,'x')", i, ID['a'])
    kt('làm việc nhóm: một việc phối hợp trên mốc bốn', dong(chu, 'a')['tc']['nhom']['diem'] == 25 and dong(chu, 'c')['tc']['nhom']['diem'] == 0, dong(chu, 'a')['tc']['nhom'])
    for k, tt, luc in (('nv:1', 'moi', '05'), ('nv:2', 'hang', '06'), ('nv:3', 'loai', '07'), ('nv:chat:9', 'hang', '08')):
        sql("INSERT INTO yc_muc(khoa,nguon,nguoi,tt,hoi,luc) VALUES(?,'nv',?,?,'x',?)", k, ID['a'], tt, f'2026-12-{luc}T09:00:00')
    kt('sáng kiến: hai ý gửi, một ý duyệt; ý không làm và lời hỏi chat không tính', dong(chu, 'a')['tc']['sang_kien']['diem'] == 90, dong(chu, 'a')['tc']['sang_kien'])
    for n in ngay:
        for man in ('don-tu', 'muc-tieu', 'chat-nb'):
            sql("INSERT INTO dung VALUES(?,9,?,'tt',?,1,30,1)", n, ID['a'], man, tep='su-dung.db')
    kt('khai thác phần mềm: đủ ngày, ba màn trên mốc sáu', dong(chu, 'a')['tc']['phan_mem']['diem'] == 85, dong(chu, 'a')['tc']['phan_mem'])
    kt('chăm chỉ: bốn việc trên mốc mười hai', dong(chu, 'a')['tc']['cham_chi']['diem'] == 33, dong(chu, 'a')['tc']['cham_chi'])
    D = chu.get(A + '?thang=' + T)[1]
    ra, tong = dong(chu, 'a'), 0
    co = [(k['ts'], ra['tc'][k['ma']]['diem']) for k in D['tc'] if ra['tc'][k['ma']]['diem'] is not None]
    tong = round(sum(x * y for x, y in co) / sum(x for x, _ in co), 1)
    kt('điểm tổng là bình quân theo trọng số của phần có số', ra['tong'] == tong and ra['hang'] == 1 and ra['du'], (ra['tong'], tong))
    hang = [d for d in D['ds'] if d['du']]
    kt('thứ hạng từ cao xuống, người thiếu dữ liệu không có hạng', [d['tong'] for d in hang] == sorted((d['tong'] for d in hang), reverse=True) and all(d['hang'] is None for d in D['ds'] if not d['du']), D['ds'])

    # ---------- Không oan người vắng, không xếp hạng khi trống ----------
    don = sql("INSERT INTO don(nv_id,loai,tu,den,so_ngay,trang_thai,tao) VALUES(?,'phep','2026-12-09','2026-12-11',3,'duyet','x') RETURNING id", m.nv['b'], tep='nhan-su.db')[0][0]
    x = dong(chu, 'b')['tc']['hieu_qua']
    kt('việc tới hạn đúng ngày nghỉ có đơn thì không tính là trễ', x['chu'].startswith('3/3'), x)
    sql('DELETE FROM don WHERE id=?', don, tep='nhan-su.db')
    sql("UPDATE nhan_vien SET nghi_viec=1,ngay_nghi='2026-12-12' WHERE id=?", m.nv['b'], tep='nhan-su.db')
    i = viec('tn', 'b', '2026-12-15', tt=1)
    x = dong(chu, 'b')['tc']['hieu_qua']
    kt('nghỉ việc rồi thì việc tới hạn sau đó không kéo điểm', x['chu'].startswith('3/5'), x)
    sql('UPDATE giao_viec SET bo=1 WHERE id=?', i)
    sql("UPDATE nhan_vien SET nghi_viec=0,ngay_nghi='' WHERE id=?", m.nv['b'], tep='nhan-su.db')
    r = chu.get(A + '?thang=2025-03')[1]
    kt('tháng chưa dùng CRM: không ai có hạng', r['so_hang'] == 0 and r['top'] == [], r['ds'][0] if r['ds'] else '')
    kt('người không thuộc diện chấm không thấy bảng chung', la.get(A + '?thang=' + T)[1]['top'] == [] and a.get(A + '?thang=' + T)[1]['top'] != [])
    kt('không chấm, không nhận xét tháng chưa tới', chu.post(A + '/nhan-xet', {'thang': '2027-06', 'nv': m.nv['a'], 'nd': 'Làm tốt lắm'})[0] == 400)

    # ---------- Ai xem được gì ----------
    kt('không đăng nhập: từ chối', m.nguoi('a').__class__(m.cong).get(A)[0] == 401)
    r = a.get(A + '?thang=' + T)[1]
    kt('nhân viên thấy điểm mình, không thấy danh sách người khác', r['toi']['nv']['id'] == m.nv['a'] and r['ds'] == [], r['ds'])
    kt('bảng chung chỉ ba người đầu, không kèm điểm từng mặt', 0 < len(r['top']) <= 6 and all(d['hang'] <= 3 and 'tc' not in d for d in r['top']), r['top'])
    r = tn.get(A + '?thang=' + T)[1]
    kt('trưởng phòng thấy đúng người dưới quyền', {d['nv']['id'] for d in r['ds']} == {m.nv['a'], m.nv['b']} and all(d['cham'] for d in r['ds']), r['ds'])
    kt('Nhân sự xem hết nhưng không chấm', len(hr.get(A + '?thang=' + T)[1]['ds']) == 6 and not any(d['cham'] for d in hr.get(A + '?thang=' + T)[1]['ds']))
    kt('mở phiếu người ngoài quyền: như không có', [u.get(f"{A}/phieu?thang={T}&nv={m.nv[n]}")[0] for u, n in ((a, 'b'), (tn, 'c'), (la, 'a'), (b, 'a'))] == [404] * 4)
    kt('mã sai, tháng sai: báo lỗi gọn', [a.get(A + '/phieu?nv=abc')[0], a.get(A + '?thang=2026-13')[0]] == [400, 400])
    s, r = tn.get(f"{A}/phieu?thang={T}&nv={m.nv['b']}")
    kt('quản lý có sẵn nháp nhận xét nói đúng chỗ yếu', s == 200 and 'Cần nâng' in r['nhap'] and r['cham'], r.get('nhap'))
    kt('nhân viên không thấy nháp của quản lý', a.get(A + '/phieu?thang=' + T)[1]['nhap'] == '')
    kt('màn có trên menu của nhân viên, không có với người không hồ sơ', 'thu-hang' in a.get('/tt/api/toi')[1]['user']['quyen'] and 'thu-hang' not in la.get('/tt/api/toi')[1]['user']['quyen'])

    # ---------- Chỉnh, nhận xét ----------
    sua = lambda u, nv, diem, ly='Nghỉ chăm con ốm, đã báo', tc='chuyen_can', t=T: u.post(A + '/chinh', {'thang': t, 'nv': m.nv[nv], 'tc': tc, 'diem': diem, 'ly_do': ly})  # noqa: E731
    kt('không tự chấm mình, không chấm người ngoài quyền', [sua(tn, 'tn', 5)[0], sua(gd, 'gd', 5)[0], sua(a, 'a', 5)[0], sua(hr, 'a', 5)[0], sua(tn, 'c', 5)[0], sua(a, 'b', 5)[0]] == [403, 403, 403, 403, 404, 404])
    kt('chỉnh quá mức, thiếu lý do, sai kiểu, tiêu chí lạ: từ chối', [sua(tn, 'b', 31)[0], sua(tn, 'b', 5, '')[0], sua(tn, 'b', 'x')[0], sua(tn, 'b', True)[0], sua(tn, 'b', 1.5)[0], sua(tn, 'b', 5, tc='la')[0], sua(tn, 'a', 5, tc=['x'])[0]] == [400] * 7)
    truoc = dong(tn, 'b')
    kt('chỉnh có lý do thì cộng vào điểm máy', sua(tn, 'b', -10)[0] == 200 and dong(tn, 'b')['tc']['chuyen_can']['diem'] == truoc['tc']['chuyen_can']['may'] - 10 and dong(tn, 'b')['tong'] < truoc['tong'])
    r = b.get(A + '/phieu?thang=' + T)[1]
    o = next(k for k in r['tc'] if k['ma'] == 'chuyen_can')
    kt('nhân viên đọc được ai chỉnh, lý do', o['sua'] == -10 and o['boi'] == 'Người tn' and 'chăm con' in o['ly_do'], o)
    kt('bỏ chỉnh thì về điểm máy', sua(tn, 'b', None)[0] == 200 and dong(tn, 'b')['tong'] == truoc['tong'])
    kt('nhận xét: quản lý viết, nhân viên đọc, nhân viên khác không viết được', tn.post(A + '/nhan-xet', {'thang': T, 'nv': m.nv['b'], 'nd': 'Tháng tới báo sớm khi vướng'})[0] == 200 and a.post(A + '/nhan-xet', {'thang': T, 'nv': m.nv['b'], 'nd': 'Tháng tới báo sớm'})[0] == 404
       and b.get(A + '/phieu?thang=' + T)[1]['phieu']['nx_ten'] == 'Người tn')

    # ---------- Cài đặt ----------
    C = chu.get(A + '/cai-dat')[1]['cai']
    kt('chỉ Chủ hệ thống xem, sửa cách chấm, chốt, xếp bậc', [u.get(A + '/cai-dat')[0] for u in (a, tn, gd, hr)] + [u.post(A + d, {})[0] for u in (gd, hr, tn) for d in ('/cai-dat', '/chot', '/bac')] == [403] * 13)

    def dat(**o):
        return chu.post(A + '/cai-dat', copy.deepcopy(C) | o)
    kt('trọng số khác 100, mức lộn xộn, bậc ngược, mốc 0, thiếu khóa, bảng lạ, người lạ: từ chối',
       [dat(ts=C['ts'] | {'chat': 11})[0], dat(muc=[90, 90, 65, 50])[0], dat(bac=[*C['bac'][:3], C['bac'][4], C['bac'][3]])[0], dat(moc=C['moc'] | {'nhom': 0})[0], dat(ts={'chat': 100})[0], dat(bang='x')[0], dat(bo=[9999])[0], dat(bo=[True])[0], dat(them='x')[0], dat(bac=None)[0]] == [400] * 10)
    kt('mã tiêu chí sai kiểu thì không sập', dat(ts=C['ts'] | {'chuyen_can': 10}, them=[{'ma': ['r1'], 'ten': 'Thử kiểu', 'ts': 9}])[0] == 400)
    s, r = dat(ts=C['ts'] | {'chuyen_can': 10}, them=[{'ten': 'Thái độ với khách', 'mo_ta': '', 'ts': 10}])
    kt('thêm tiêu chí tự chấm', s == 200 and r['cai']['them'][0]['ma'] == 'r1', r)
    kt('tiêu chí tự thêm: chưa ai chấm thì không kéo điểm', 'r1' in chu.get(A + '?thang=' + T)[1]['trong'])
    kt('tiêu chí tự thêm: quản lý chấm 0 tới 100', sua(tn, 'a', 101, tc='r1')[0] == 400 and sua(tn, 'a', 90, '', tc='r1')[0] == 200 and dong(tn, 'a')['tc']['r1']['diem'] == 90)
    dat(bang='het')
    kt('hiện cả bảng thì nhân viên thấy tên, hạng mọi người', len(a.get(A + '?thang=' + T)[1]['top']) == chu.get(A + '?thang=' + T)[1]['so_hang'])
    dat(bang='khong', bo=[m.nv['c']])
    r = a.get(A + '?thang=' + T)[1]
    kt('tắt bảng chung, bỏ một người khỏi diện chấm', r['top'] == [] and r['toi']['hang'] and dong(chu, 'c') is None)
    dat()

    # ---------- Chốt ----------
    chot = lambda t=T, **k: chu.post(A + '/chot', {'thang': t, **k})  # noqa: E731
    kt('chưa hết tháng thì chưa chốt được', chot()[0] == 400)
    m.gio('2027-01-04T09:30:00')
    kq = []
    ds = [threading.Thread(target=lambda: kq.append(chot()[0])) for _ in range(3)]
    [i.start() for i in ds]
    [i.join() for i in ds]
    kt('bấm chốt cùng lúc: chỉ một lần ăn', sorted(kq) == [200, 409, 409], kq)
    cu = dong(chu, 'a')['tong']
    viec('tn', 'a', '2026-12-28', tt=1)
    dat(ts=C['ts'] | {'chuyen_can': 0, 'hieu_qua': 40})
    kt('chốt rồi thì dữ liệu, trọng số đổi cũng không đổi điểm', dong(chu, 'a')['tong'] == cu)
    dat()
    kt('chốt rồi thì không chỉnh được', sua(tn, 'b', 5)[0] == 409)
    kt('nhân viên nhận chuông, chuông không ghi điểm', any('đã chốt' in t['tieu'] and str(cu) not in str(t) for t in a.get('/tt/api/tb')[1]['ds']), a.get('/tt/api/tb')[1])
    kt('đề nghị xem lại: gửi, quản lý trả lời, nhân viên đọc', a.post(A + '/hoi', {'thang': T, 'nd': 'Việc ngày 28 đã được lùi hạn'})[0] == 200 and dong(tn, 'a')['hoi'] and tn.post(A + '/tra', {'thang': T, 'nv': m.nv['a'], 'nd': 'Đúng, tháng sau sẽ tính lại'})[0] == 200
       and a.get(A + '/phieu?thang=' + T)[1]['phieu']['tra_ten'] == 'Người tn' and not dong(tn, 'a')['hoi'])
    kt('chưa ai hỏi thì không trả lời được', tn.post(A + '/tra', {'thang': T, 'nv': m.nv['b'], 'nd': 'Không có gì'})[0] == 409)
    m.gio('2027-01-12T09:30:00')
    kt('quá bảy ngày thì hết hạn đề nghị', b.post(A + '/hoi', {'thang': T, 'nd': 'Xin xem lại giúp em nhé'})[0] == 409)
    kt('mở chốt phải có lý do, mở xong chỉnh lại được', chot(mo=True)[0] == 400 and chot(mo=True, ly_do='Sót dữ liệu một ngày')[0] == 200 and sua(tn, 'b', 5)[0] == 200 and chot()[0] == 200)
    kt('bản chốt cũ không mất', len(sql('SELECT 1 FROM dg_chot WHERE thang=?', T, tep='nhan-su.db')) == 2)

    # ---------- Bậc ----------
    r = a.get(A + '?thang=' + T)[1]['toi']
    kt('chưa xếp thì tạm ở bậc 2, thấy đường lên bậc 3', r['bac'] == {'bac': 2, 'tu': '', 'tam': True} and r['len']['bac'] == 3 and r['len']['da'] == (r['tong'] >= 70), r['len'])
    import json
    du = json.loads(sql("SELECT du_lieu FROM dg_chot WHERE mo=''", tep='nhan-su.db')[0][0])
    for t in ('2026-11', '2026-10'):
        sql('INSERT INTO dg_chot(thang,luc,boi,du_lieu) VALUES(?,?,1,?)', t, 'x', json.dumps(du), tep='nhan-su.db')
    r = a.get(A + '?thang=' + T)[1]['toi']
    kt('ba tháng liền đạt điểm thì gợi ý lên bậc', r['len']['du'] and r['len']['da'] == 3, r)
    bac = lambda u, nv, n, ly='': u.post(A + '/bac', {'nv': m.nv[nv], 'bac': n, 'ly_do': ly})  # noqa: E731
    kt('bậc sai, xuống bậc không lý do, người không thuộc diện: từ chối', [bac(chu, 'a', 6)[0], bac(chu, 'a', 1)[0], bac(chu, 'chu', 3)[0]] == [400, 400, 409])
    kt('Chủ hệ thống bấm lên bậc, số tháng tính lại từ đầu', bac(chu, 'a', 3)[0] == 200 and (r := a.get(A + '?thang=' + T)[1]['toi'])['bac']['bac'] == 3 and r['len']['da'] == 0, r)
    kt('có ghi nhật ký', all(i in str(chu.get('/tt/api/nhat-ky')[1]) for i in ('Chốt điểm nhân sự', 'Xếp bậc nhân sự', 'Chỉnh điểm nhân sự')))
    kt('tháng sau so được với tháng trước', dong(chu, 'a', '2027-01')['truoc'] == dong(chu, 'a')['tong'])
