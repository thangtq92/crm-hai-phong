"""Kiểm tôn trọng giờ nghỉ: loại nào im, loại nào vẫn kêu ngoài ca; tin Khẩn; đầu ca báo gộp một lần, không mất tin; bảng Ngoài giờ theo quyền.
Dữ liệu bịa. Chạy: python -X utf8 -B trung_tam/kiem/gio_nghi_kiem.py"""
import http.server
import os
import secrets
import sqlite3
import sys
import threading
import time

os.environ['HP_TB_NHIP'], os.environ['HP_NS_KIEM'] = '1', '1'
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))]
from ns_chung import May, Nguoi  # noqa: E402

T, GOI = '/tt/api/', []
# Khai tay cả hai bên: thêm loại chuông mới mà chưa nghĩ tới giờ nghỉ thì bài này hỏng
IM = {'nhac_ten', 'viec_chat', 'viec_moi', 'viec_han', 'viec_kq', 'viec_duyet', 'hoi_dap', 'tro_ly', 'mt_ra', 'mt_duyet', 'mt_tin', 'don_kq', 'don_cho', 'phieu_luong', 'luong_cho', 'hop_dong', 'tom_tat', 'cuoi_ngay', 'cong_ty', 'khen', 'noi_chuyen', 'nguoi_moi', 'hoi_tham', 'diem', 'cho_ca', 'yc_moi', 'yc_giao', 'yc_kq', 'ban_len', 'dv_tc'}
KEU = {'khach_moi', 'khach_web', 'toi_gio', 'don_vuong', 'cuu_tre', 'khong_sang', 'pos_lech', 'chua_nhan', 'phieu_cham', 'camp', 'khoa_fb', 'nhan_ban', 'viec_cham', 'gui_cham', 'dv_duyet', 'dv_khach', 'dv_doi_tac', 'dv_tre', 'dv_vuong', 'dv_cung', 'dv_bai', 'dv_rr',
       'nhac_ca', 'diem_danh', 'khong_dung', 'pos_dung', 'may_la', 'he_thong', 'dau_ca', 'hang_ve', 'ban_giao', 'cho_tra_loi', 'cho_lau', 'loi_lo', 'tu_lam', 'dv_bh', 'bao_sang'}
TOI, SANG = '2026-12-22T20:00:00', '2026-12-23T08:30:00'  # thứ Ba sau giờ tan; sáng thứ Tư đúng đầu ca


class MayDay(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers.get('Content-Length') or 0))
        GOI.append(self.path)
        self.send_response(201)
        self.send_header('Content-Length', '0')
        self.end_headers()

    def log_message(self, *a):
        pass


def doi(fn, cho=10):
    het = time.time() + cho
    while time.time() < het:
        if kq := fn():
            return kq
        time.sleep(.1)
    return fn()


s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), MayDay)
s.daemon_threads = True
threading.Thread(target=s.serve_forever, daemon=True).start()
with May(8791) as m:
    kt = m.kt
    m.gio('2026-12-22T10:00:00')
    chu, hr, gd, tn, a, b, c, la = (m.nguoi(t) for t in ('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'))
    for ten, u in (('a', a), ('b', b), ('chu', chu), ('la', la)):
        u.post(T + 'tb/may', {'dau': f'http://127.0.0.1:{s.server_address[1]}/{ten}'})
    os.environ['HP_DU_LIEU'] = m.tam
    from trung_tam import gio_nghi, ngoai_gio, thong_bao  # noqa: E402
    from trung_tam import ns_nen as N  # noqa: E402

    def sql(lenh, *ts, tep='crm.db'):
        d = sqlite3.connect(os.path.join(m.tam, 'trung-tam', tep), timeout=10, isolation_level=None)
        try:
            return d.execute(lenh, ts).fetchall()
        finally:
            d.close()
    UID = {r[0].split()[-1]: r[1] for r in sql('SELECT ten,id FROM tai_khoan')}
    ai = lambda *t: [UID[i] for i in t]  # noqa: E731
    im = lambda ten, loai='%': [r[0] for r in sql('SELECT im FROM tb_tin WHERE tai_khoan_id=? AND loai LIKE ? ORDER BY id', UID[ten], loai)]  # noqa: E731
    dem = lambda u: u.get(T + 'tb/dem')[1]  # noqa: E731
    gop = lambda ten: sql("SELECT tieu,nd,muc FROM tb_tin WHERE tai_khoan_id=? AND loai='dau_ca'", UID[ten])  # noqa: E731
    cham = lambda nv, ngay, luc, loai: sql("INSERT INTO cham(nv_id,ngay,luc,loai,tao) VALUES(?,?,?,?,'x')", m.nv[nv], ngay, luc, loai, tep='nhan-su.db')  # noqa: E731

    def don():
        time.sleep(.3)  # lượt đẩy đang chạy nốt
        sql('DELETE FROM tb_tin')
        GOI.clear()

    # ---------- Ai đang ngoài ca ----------
    def ngoai(luc, *ten):
        m.gio(luc)
        n = gio_nghi.ngoai_ca(ai(*(ten or ('a',))))
        return sorted(k for k, v in UID.items() if v in n)
    kt('trong ca, giờ nghỉ trưa thì không im', [ngoai(f'2026-12-22T{g}:00') for g in ('08:30', '12:30', '17:29')] == [[]] * 3)
    kt('trước giờ vào, sau giờ tan, Chủ nhật thì im', [ngoai(g) for g in ('2026-12-22T08:29:00', '2026-12-22T17:30:00', '2026-12-27T10:00:00')] == [['a']] * 3)
    kt('không biết ca thì vẫn kêu: chưa có hồ sơ, không phải chấm công', ngoai(TOI, 'a', 'la', 'chu') == ['a'])
    kt('danh sách rỗng, mã lạ không hỏng', gio_nghi.ngoai_ca([]) == set() and gio_nghi.ngoai_ca([99999]) == set())
    sql("INSERT INTO ngay_le VALUES('2026-12-24','Ngày lễ thử')", tep='nhan-su.db')
    kt('ngày lễ thì im', ngoai('2026-12-24T10:00:00') == ['a'])
    for loai, buoi, vao, ra in (('phep', 'sang', '', ''), ('ngoai', '', '', ''), ('muon', '', '10:00', ''), ('som', '', '', '15:00')):
        sql('DELETE FROM don', tep='nhan-su.db')
        sql("INSERT INTO don(nv_id,loai,tu,den,buoi,gio_vao,gio_ra,trang_thai,tao) VALUES(?,?,'2026-12-22','2026-12-22',?,?,?,'duyet','x')", m.nv['a'], loai, buoi, vao, ra, tep='nhan-su.db')
        kq = [bool(ngoai(f'2026-12-22T{g}:00')) for g in ('09:00', '14:00', '16:00')]
        kt(f'đơn {loai} đã duyệt', kq == {'phep': [True, False, False], 'ngoai': [False] * 3, 'muon': [True, False, False], 'som': [False, False, True]}[loai], kq)
    sql("UPDATE don SET trang_thai='cho'", tep='nhan-su.db')
    kt('đơn chưa duyệt thì chưa im', ngoai('2026-12-22T16:00:00') == [])
    sql('DELETE FROM don', tep='nhan-su.db')
    cham('a', '2026-12-22', '2026-12-22T08:30:00', 'vao')
    kt('hết giờ mà chưa bấm Kết thúc là còn làm, nhưng không tính mãi', ngoai(TOI) == [] and ngoai('2026-12-22T21:31:00') == ['a'] and ngoai('2026-12-23T02:00:00') == ['a'])
    cham('a', '2026-12-22', '2026-12-22T17:35:00', 'ra')
    kt('bấm Kết thúc rồi thì im', ngoai('2026-12-22T17:36:00') == ['a'])
    kt('bấm Kết thúc sớm mà còn trong ca thì vẫn kêu', ngoai('2026-12-22T17:00:00') == [])
    sql('DELETE FROM cham', tep='nhan-su.db')
    sql("INSERT INTO ca(ten,lich) VALUES('Ca đêm','{\"2\":{\"vao\":\"22:00\",\"ra\":\"06:00\",\"cong\":1}}')", tep='nhan-su.db')
    sql("UPDATE nhan_vien SET ca_id=(SELECT id FROM ca WHERE ten='Ca đêm') WHERE id=?", m.nv['b'], tep='nhan-su.db')
    kt('ca qua đêm chưa có luật nên vẫn kêu', ngoai(TOI, 'b') == [])
    sql('UPDATE nhan_vien SET ca_id=NULL', tep='nhan-su.db')
    that, gio_nghi._ngoai_ca = gio_nghi._ngoai_ca, lambda *t: 1 / 0
    import logging
    logging.disable(logging.CRITICAL)
    kt('tính ca bị lỗi thì vẫn kêu', gio_nghi.ngoai_ca(ai('a')) == set())
    logging.disable(logging.NOTSET)
    gio_nghi._ngoai_ca = that
    # ---------- Từng loại ----------
    kt('mọi loại chuông đều đã xếp vào im hoặc kêu', IM | KEU == set(thong_bao.LOAI) and not IM & KEU, (IM | KEU) ^ set(thong_bao.LOAI))
    m.gio(TOI)
    for loai in sorted(thong_bao.LOAI):
        don()
        day = thong_bao.LOAI[loai][5] != 'biet'
        thong_bao.bao(loai, ai('a', 'la'), 'Tin thử', khoa='k:' + loai)
        d, dl = dem(a), dem(la)
        kt(f'{loai}: người không biết ca vẫn kêu như cũ', dl['moi'] and dl['chua'] == 1 and (not day or doi(lambda: '/la' in GOI, 4)), (dl, GOI))
        if loai in IM:
            time.sleep(.2)
            kt(f'{loai}: ngoài ca thì im mà vẫn nằm trong chuông', d['chua'] == 1 and d['moi'] is None and '/a' not in GOI and len(a.get(T + 'tb?loc=chua')[1]['ds']) == 1 and a.get(T + 'tb/day')[1]['ds'] == [], (d, GOI))
            thong_bao.bao(loai, ai('a'), 'Tin khẩn', khoa='g:' + loai, muc='gap')
            kt(f'{loai}: đánh dấu Khẩn thì kêu ngay', dem(a)['moi']['tieu'] == 'Tin khẩn' and doi(lambda: '/a' in GOI, 4) and [i['tieu'] for i in a.get(T + 'tb/day')[1]['ds']] == ['Tin khẩn'])
        else:
            kt(f'{loai}: ngoài ca vẫn kêu ngay', d['moi'] and im('a') == [''] and (not day or doi(lambda: '/a' in GOI, 4)), (d, GOI))
    don()
    sql('DELETE FROM tb_tin')
    a.post(T + 'tb/may/thu')
    kt('chuông thử luôn kêu', doi(lambda: '/a' in GOI, 4) and dem(a)['moi']['tieu'] == 'Chuông thử', GOI)
    k = {i['loai']: i['im'] for i in a.get(T + 'tb/cach')[1]['ds']}
    kt('màn Cách nhận nói rõ loại nào để im', k['nhac_ten'] is True and k['nhac_ca'] is False and k['may_la'] is False and 'dau_ca' not in k, k)
    # ---------- Đầu ca báo gộp một lần ----------
    don()
    for i in range(5):
        thong_bao.bao('viec_moi', ai('a', 'b'), f'Việc {i}', khoa=f'v:{i}')
    thong_bao.bao('khach_moi', ai('a'), 'Khách mới')
    b.post(T + 'tb/doc', {'het': True})
    doc = a.get(T + 'tb?loc=chua')[1]['ds'][-1]['id']
    a.post(T + 'tb/doc', {'id': doc})
    m.gio('2026-12-23T08:29:00')
    time.sleep(2.3)
    kt('chưa tới đầu ca thì chưa báo', not gop('a') and im('a', 'viec_moi') == ['cho'] * 5)
    GOI.clear()
    m.gio(SANG)
    con = 5 - (doc in [r[0] for r in sql("SELECT id FROM tb_tin WHERE loai='viec_moi'")])
    kt('đầu ca báo gộp, chỉ đếm tin chưa đọc', doi(lambda: gop('a')) and gop('a')[0][0] == f'Có {con} tin tới lúc bạn nghỉ' and 'Việc' in gop('a')[0][1], gop('a'))
    kt('báo gộp có đẩy ra màn hình, chỉ hiện một tin gộp chứ không dồn từng tin', doi(lambda: '/a' in GOI) and [i['tieu'] for i in a.get(T + 'tb/day')[1]['ds'] if 'Việc' in i['tieu']] == [] and any('lúc bạn nghỉ' in i['tieu'] for i in a.get(T + 'tb/day')[1]['ds']))
    gio_nghi.bao_gop()
    time.sleep(2.3)
    kt('chỉ báo gộp đúng một lần, không mất tin nào', len(gop('a')) == 1 and len(im('a', 'viec_moi')) == 5 and im('a', 'viec_moi') == ['xong'] * 5, im('a'))
    kt('đã đọc hết lúc nghỉ thì đầu ca không nhắc', not gop('b') and im('b', 'viec_moi') == ['xong'] * 5)
    don()
    m.gio('2026-12-27T10:00:00')  # Chủ nhật
    thong_bao.bao('viec_moi', ai('a'), 'Việc Chủ nhật')
    thong_bao.bao('don_kq', ai('b'), 'Tin để biết', muc='biet')
    kt('ngày nghỉ thì im', im('a') == im('b') == ['cho'])
    cham('a', '2026-12-27', '2026-12-27T10:01:00', 'vao')
    m.gio('2026-12-27T10:02:00')
    kt('ngày nghỉ mà bấm Bắt đầu thì được báo ngay', doi(lambda: gop('a')) and not gop('b'))
    m.gio('2026-12-28T08:30:00')
    kt('toàn tin để biết thì tin gộp cũng để biết', doi(lambda: gop('b')) and gop('b')[0][2] == 'biet')
    sql('DELETE FROM cham', tep='nhan-su.db')
    # Cộng dồn: tin cũ đã kêu trong ca, tin mới tới ngoài ca; rồi có tin khẩn
    don()
    g = {'gop': 'thử', 'nhieu': '{n} tin thử'}
    thong_bao.bao('nhac_ten', ai('a'), 'Một', **g)
    m.gio('2026-12-28T17:31:00')
    thong_bao.bao('nhac_ten', ai('a'), 'Hai', **g)
    thong_bao.bao('nhac_ten', ai('a'), 'Ba', **g)
    kt('tin ngoài ca gộp với nhau, không làm tin trong ca kêu lại', im('a') == ['', 'cho'] and dem(a)['moi']['tieu'] == 'Một', (im('a'), dem(a)))
    thong_bao.bao('nhac_ten', ai('a'), 'Bốn', muc='gap', **g)
    kt('tin khẩn gộp vào tin đang im thì kêu cả cụm', im('a') == ['', ''] and dem(a)['moi']['muc'] == 'gap' and dem(a)['moi']['tieu'] == '3 tin thử', dem(a))
    # Tin chờ lâu không bị dọn
    don()
    thong_bao.bao('viec_moi', ai('a'), 'Nghỉ dài')
    sql("UPDATE tb_tin SET luc='2020-01-01T00:00:00'")
    thong_bao._don()
    kt('tin đang chờ đầu ca không bị dọn vì cũ', len(im('a')) == 1)
    # ---------- Gửi tin của công ty ----------
    don()
    hr.post(T + 'gui-tb', {'pham_vi': 'nguoi', 'chon': ai('a'), 'tieu': 'Lịch họp mai'})
    hr.post(T + 'gui-tb', {'pham_vi': 'nguoi', 'chon': ai('b'), 'tieu': 'Cháy kho', 'muc': 'gap'})
    kt('tin công ty thường thì im, tin Gấp thì kêu', im('a', 'cong_ty') == ['cho'] and im('b', 'cong_ty') == [''], (im('a'), im('b')))
    i = hr.get(T + 'gui-tb')[1]['ds']
    hr.post(T + 'gui-tb/nhac', {'id': next(t['id'] for t in i if t['tieu'] == 'Lịch họp mai')})
    kt('nhắc lại ngoài ca cũng im', im('a', 'cong_ty') == ['cho'] and dem(a)['moi'] is None)
    m.gio('2026-12-29T09:00:00')
    kt('đầu ca có tin gộp của tin công ty', doi(lambda: gop('a')))
    sql("UPDATE tb_ban_tin SET nhac_luc=''")
    hr.post(T + 'gui-tb/nhac', {'id': next(t['id'] for t in i if t['tieu'] == 'Lịch họp mai')})
    kt('trong ca bị nhắc lại thì kêu', im('a', 'cong_ty') == [''])
    m.gio('2026-12-29T19:00:00')
    time.sleep(1.1)  # khóa của tin gộp tính tới giây
    sql("UPDATE tb_ban_tin SET nhac_luc=''")
    hr.post(T + 'gui-tb/nhac', {'id': next(t['id'] for t in i if t['tieu'] == 'Lịch họp mai')})
    kt('tin đã báo gộp một lần, tối sau bị nhắc lại thì lại im', im('a', 'cong_ty') == ['cho'] and len(gop('a')) == 1)
    m.gio('2026-12-30T08:30:00')
    kt('và đầu ca sau nữa vẫn được báo gộp', doi(lambda: len(gop('a')) == 2, 4), gop('a'))
    m.gio('2026-12-30T19:00:00')
    don()
    thong_bao.bao('viec_moi', ai('a'), 'Không được mất')
    # Chỉ tiến trình này coi như đã vào ca, máy chủ thử thì chưa, nên không chen vào giữa
    that, bao_that, gio_nghi.ngoai_ca, thong_bao._bao = gio_nghi.ngoai_ca, thong_bao._bao, lambda *t: set(), lambda *t: 1 / 0
    logging.disable(logging.CRITICAL)
    gio_nghi.bao_gop()
    logging.disable(logging.NOTSET); thong_bao._bao = bao_that  # noqa: E702
    kt('báo gộp bị lỗi thì tin vẫn chờ, không mất chuông', im('a', 'viec_moi') == ['cho'], im('a'))
    gio_nghi.bao_gop()
    gio_nghi.ngoai_ca = that
    kt('lượt sau báo gộp được', len(gop('a')) == 1 and im('a', 'viec_moi') == ['xong'], gop('a'))
    # ---------- Chat ----------
    m.gio('2026-12-29T20:00:00')
    don()
    gui = lambda u, p, nd, **o: u.post(T + 'tc/gui', {'p': p, 'nd': nd, 'khoa': secrets.token_hex(10), **o})  # noqa: E731
    p = tn.post(T + 'tc/rieng', {'nguoi': UID['a']})[1]['phong']
    p = (p[0] if isinstance(p, list) else p)['id']
    gui(tn, p, 'Mai nộp báo cáo nhé')
    kt('tin riêng ngoài ca: vào chuông mà im', doi(lambda: im('a', 'nhac_ten') == ['cho'], 4) and dem(a)['moi'] is None, im('a'))
    stt = a.get(T + 'tc/cho?lau=0')[1]['stt']
    gui(tn, p, 'Thêm một tin')
    kt('đang mở CRM mà ngoài ca: chat được dặn không kêu', (r := a.get(T + f'tc/cho?tu={stt}&lau=0')[1]).get('im') == 1 and r['tin'][-1]['nd'] == 'Thêm một tin', r)
    kt('và vẫn ghi vào chuông để đầu ca báo gộp', doi(lambda: '2 tin' in str(sql("SELECT tieu FROM tb_tin WHERE im='cho'")), 4), sql('SELECT tieu,im FROM tb_tin'))
    ma, r = gui(tn, p, 'Khách tới sớm, gọi anh ngay', khan=True)
    kt('tin Khẩn được đánh dấu', ma == 200 and r['tin']['khan'] == 1, r)
    r = a.get(T + f'tc/cho?tu={stt}&lau=0')[1]
    kt('trình duyệt nhận biết tin khẩn để vẫn kêu', [t.get('khan') for t in r['tin']][-1] == 1, r['tin'])
    don()
    sql('DELETE FROM tb_tin')
    q = tn.post(T + 'tc/rieng', {'nguoi': UID['b']})[1]['phong']
    q = (q[0] if isinstance(q, list) else q)['id']
    gui(tn, q, 'Gọi ngay', khan=True)
    kt('tin Khẩn cho người không mở CRM: kêu và đẩy ra màn hình', doi(lambda: '/b' in GOI, 5) and dem(b)['moi']['muc'] == 'gap' and 'Khẩn' in dem(b)['moi']['tieu'], dem(b))
    nh = tn.post(T + 'tc/nhom', {'ten': 'Nhóm thử', 'nguoi': ai('a', 'b')})[1]['phong']
    nh = (nh[0] if isinstance(nh, list) else nh)['id']
    ma, r = gui(tn, nh, 'Khẩn mà không nhắc ai', khan=True)
    kt('tin Khẩn trong nhóm phải nhắc tên, không thì không ghi tin nào', ma == 400 and not sql("SELECT 1 FROM tc_tin WHERE nd LIKE 'Khẩn mà không%'"), r)
    kt('nhắc tên thì gửi được', gui(tn, nh, f"<@{UID['b']}> xem ngay", khan=True)[0] == 200)
    kt('khan không phải đúng/sai thì coi là tin thường', 'khan' not in gui(tn, p, 'Thường', khan='1')[1]['tin'])
    kt('người ngoài phòng không gửi được tin khẩn', gui(c, p, 'Chen vào', khan=True)[0] == 404)
    ma = [gui(tn, p, f'Khẩn lần {i}', khan=True)[0] for i in range(12)]
    kt('không gửi khẩn dồn dập', 429 in ma, ma)
    # ---------- Bảng Ngoài giờ ----------
    L = {'vao': '08:30', 'ra': '17:30'}
    k = lambda vao, ra, **o: {'vao': vao, 'ra': ra, 'le': '', 'tt': 'du', 'dung': 0, **o}  # noqa: E731
    kt('phút ngoài ca của một ngày', [ngoai_gio.mot_ngay(*t) for t in ((k('08:30', '17:50'), L), (k('08:00', '18:30'), L), (k('08:30', '00:30'), L), (k('09:00', '11:00', dung=15), None), (k('08:30', '17:30', le='Tết'), L), (k('08:30', ''), L), (k('19:00', '21:00'), L))]
       == [(0, False), (90, False), (420, False), (105, True), (540, True), (0, False), (120, False)])
    sql('DELETE FROM cham', tep='nhan-su.db')
    for nv, ngay, vao, ra in (('a', '2026-12-21', '08:30', '20:00'), ('a', '2026-12-20', '09:00', '11:00'), ('b', '2026-12-21', '08:30', '17:40'), ('c', '2026-12-21', '07:00', '17:30'), ('gd', '2026-12-21', '08:30', '19:00')):
        cham(nv, ngay, f'{ngay}T{vao}:00', 'vao')
        cham(nv, ngay, f'{ngay}T{ra}:00', 'ra')
    D = T + 'ns/ngoai-gio?thang=2026-12'
    ten = lambda u: [i['nv']['ten'].split()[-1] for i in u.get(D)[1]['ds']]  # noqa: E731
    kt('nhân viên, người không hồ sơ không xem được', [u.get(D)[0] for u in (a, la, Nguoi(m.cong))] == [403, 403, 401])
    kt('trưởng phòng chỉ thấy người dưới quyền', ten(tn) == ['a'], ten(tn))
    kt('ban lãnh đạo, nhân sự thấy đủ, xếp theo tên chứ không theo giờ', ten(gd) == ten(hr) == ten(chu) == ['a', 'c', 'gd'], ten(hr))
    r = tn.get(D)[1]['ds'][0]
    kt('số của một người đúng', (r['phut'], r['so_ngay'], r['ngay_nghi'], [i['phut'] for i in r['ngay']]) == (270, 2, 1, [120, 150]), r)
    kt('không kèm lương, điểm, thứ hạng', not {'luong', 'hang', 'diem'} & set(r))
    kt('phân trang, tháng bậy', hr.get(D + '&moi=10&trang=2')[1]['ds'] == [] and hr.get(D + '&moi=7')[0] == 400 and hr.get(T + 'ns/ngoai-gio?thang=2026-13')[0] == 400)
    kt('tháng chưa tới thì trống', hr.get(T + 'ns/ngoai-gio?thang=2027-05')[1]['ds'] == [])
    # ---------- Công tắc ở Cài đặt hệ thống ----------
    CD = T + 'cai-dat-ht'

    def dat(v, ai=chu):
        ma = ai.post(CD, {'khoa': 'gio_nghi', 'gia_tri': v})[0]
        thong_bao.cai_dat_ht._kho = None  # bài kiểm là tiến trình khác, phải tự đọc lại
        return ma
    muc_im = lambda: {i['loai'] for i in a.get(T + 'tb/cach')[1]['ds'] if i['im']}  # noqa: E731
    m.gio('2026-12-29T20:00:00')
    don()
    kt('công tắc mặc định bật', chu.get(CD)[1]['gio_nghi'] == 1 and chu.get(CD)[1]['chon']['gio_nghi'] == [0, 1] and muc_im())
    for i in range(3):
        thong_bao.bao('viec_moi', ai('a'), f'Đang im {i}', khoa=f'ct:{i}')
    thong_bao.bao('viec_moi', ai('b'), 'Đã đọc lúc nghỉ', khoa='ct:b')
    b.post(T + 'tb/doc', {'het': True})
    kt('người không có quyền gọi thẳng API thì bị chặn, không đổi gì', [dat(0, u) for u in (hr, gd, tn, a, la, Nguoi(m.cong))] == [403] * 5 + [401] and chu.get(CD)[1]['gio_nghi'] == 1 and im('a') == ['cho'] * 3)
    kt('giá trị lạ bị từ chối', [dat(v) for v in (2, -1, '0', False, None)] == [400] * 5 and im('a') == ['cho'] * 3)
    GOI.clear()
    kt('tắt khi đang có tin im: báo gộp ngay trong lượt bấm', dat(0) == 200 and [g[0] for g in gop('a')] == ['Có 3 tin tới lúc bạn nghỉ'], gop('a'))
    kt('tin gộp kêu và đẩy ra màn hình dù đang ngoài ca', dem(a)['moi']['tieu'] == 'Có 3 tin tới lúc bạn nghỉ' and doi(lambda: '/a' in GOI, 4), GOI)
    kt('không mất tin nào, tin đã đọc thì không nhắc', im('a', 'viec_moi') == ['xong'] * 3 and dem(a)['chua'] == 4 and not gop('b'), im('a'))
    GOI.clear()
    thong_bao.bao('viec_moi', ai('a'), 'Kêu ngay', khoa='ct:tat')
    kt('đã tắt: tin nội bộ ngoài ca kêu ngay như trước', im('a', 'viec_moi')[-1] == '' and dem(a)['moi']['tieu'] == 'Kêu ngay' and doi(lambda: '/a' in GOI, 4), dem(a))
    stt = a.get(T + 'tc/cho?lau=0')[1]['stt']
    gui(tn, p, 'Tin lúc đã tắt')
    kt('đã tắt: chat không dặn trình duyệt im', (r := a.get(T + f'tc/cho?tu={stt}&lau=0')[1])['tin'] and 'im' not in r, r)
    kt('đã tắt: màn Cách nhận không ghi để im nữa', muc_im() == set())
    kt('đã tắt: thẻ Ngoài giờ vẫn xem được', ten(hr) == ['a', 'c', 'gd'] and a.get(D)[0] == 403)
    dat(0)
    m.gio('2026-12-30T08:30:00')
    time.sleep(2.5)
    kt('đầu ca sau không báo gộp lần nữa', len(gop('a')) == 1 and not gop('b'), gop('a'))
    m.gio('2026-12-30T20:00:00')
    don()
    kt('bật lại: tin ngoài ca lại im', dat(1) == 200 and muc_im() == IM & set(k['loai'] for k in a.get(T + 'tb/cach')[1]['ds']) and thong_bao.bao('viec_moi', ai('a'), 'Im trở lại', khoa='ct:bat') == 1 and im('a') == ['cho'] and dem(a)['moi'] is None, im('a'))
    m.gio('2026-12-31T08:30:00')
    kt('bật lại: đầu ca sau báo gộp như thường', doi(lambda: gop('a')) and len(gop('a')) == 1)
    nk = str(chu.get(T + 'nhat-ky?moi=100')[1])
    kt('nhật ký ghi ai tắt, ai bật', nk.count('Để yên chuông ngoài ca: Bật thành Tắt') == 1 and nk.count('Để yên chuông ngoài ca: Tắt thành Bật') == 1)
