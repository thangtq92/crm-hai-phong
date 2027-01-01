"""Kiểm duyệt xong tự giao đội: mặc định tắt, ai bật được, trần phiên, không giao hai lần, việc nào không tự giao, máy nào không chạy, chờ mạng không giữ khóa ghi.
Máy Claude là máy giả trên máy này, không gọi thật. Chạy: python -X utf8 -B trung_tam/kiem/yc_tu_giao_kiem.py"""
import datetime as dt
import json
import os
import sqlite3
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LUOT, KIEU, GHI = [], {'k': 'tot'}, {}


class Gia(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        LUOT.append(json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)))['text'])
        k = KIEU['k']
        if callable(k):
            k = k()
        if k == 'dut':
            self.close_connection = True
            return
        ma, than = (200, {'type': 'routine_fire', 'claude_code_session_id': f'session_01Tu{len(LUOT)}'}) if k == 'tot' else (k[0], {'error': k[1]})
        than = json.dumps(than).encode()
        self.send_response(ma)
        self.send_header('Content-Length', str(len(than)))
        self.end_headers()
        self.wfile.write(than)


gia = ThreadingHTTPServer(('127.0.0.1', 0), Gia)
threading.Thread(target=gia.serve_forever, daemon=True).start()
os.environ.update(HP_GIAO_DOI_GOC=f'http://127.0.0.1:{gia.server_port}', HP_NS_KIEM='1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)

TG, D, K = '/tt/api/so-yeu-cau/tu-giao', '/tt/api/so-yeu-cau/duyet', '/tt/api/so-yeu-cau/khoa'
luc = lambda phut=0: (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds')  # noqa: E731

with May(0) as m:
    os.environ['HP_DU_LIEU'], os.environ['HP_DU_AN'] = m.tam, os.path.join(m.tam, 'du_an')
    from trung_tam import kd_tu_giao as KD, nen, pl_ban_do_so as B, pl_ban_do_khai as BK, pl_git, yc_giao_doi as G, yc_sua, yc_tu_giao as T
    kt = m.kt
    nen.DB_PATH = p = os.path.join(m.tam, 'trung-tam', 'crm.db')
    c = sqlite3.connect(p, timeout=10, isolation_level=None)
    a, chu = m.nguoi('a'), m.nguoi('chu')
    bat = lambda ai, **k: ai.post(TG, {'viec': 'bat', 'ngay': 3, 'cung': 1, 'mat_khau': m.mk} | k)  # noqa: E731
    kt('nhân viên, Chủ hệ thống khác không xem, không bật, không tắt được', [n.get(TG)[0] for n in (a, chu)] + [bat(n)[0] for n in (a, chu)] + [n.post(TG, {'viec': 'tat'})[0] for n in (a, chu)] == [403] * 6)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    uid = c.execute("SELECT id FROM tai_khoan WHERE ten_dang_nhap='quyetthang'").fetchone()[0]

    # ---------- Bật, tắt ----------
    kt('mặc định tắt', q.get(TG)[1]['bat'] is False and not T.doc()['bat'], q.get(TG))
    kt('chưa nối Claude thì không bật được', bat(q)[0] == 409 and not T.doc()['bat'])
    G.luu(uid, 'https://api.anthropic.com/v1/claude_code/routines/trig_01TuGiao234/fire', 'sk-ant-' + 'KhoaGiaDeKiem7788')
    kt('chưa có khóa đọc yêu cầu thì không bật được', bat(q)[0] == 409)
    q.post(K, {'viec': 'tao', 'mat_khau': m.mk})
    kt('sai hoặc thiếu mật khẩu thì không bật', [bat(q, mat_khau=x)[0] for x in ('sai', '', None)] == [400] * 3 and not T.doc()['bat'])
    kt('số phiên sai kiểu, quá trần thì từ chối', [bat(q, **x)[0] for x in ({'ngay': 0}, {'ngay': 11}, {'ngay': '3'}, {'ngay': True}, {'cung': 4}, {'cung': 1.5}, {'cung': None})] == [400] * 7 and not T.doc()['bat'])
    kt('việc lạ thì từ chối', q.post(TG, {'viec': 'x'})[0] == 400)
    r = bat(q)
    kt('bật được, máy chạy thử thì nói rõ là không chạy', r[0] == 200 and r[1]['bat'] and r[1]['chay'] is False, r)

    # ---------- Việc mẫu. Chỗ sửa do bài kiểm đặt sẵn, không đọc cả kho mã ----------
    def xep(cm, viec):
        nhom, ro = {}, []
        for v in viec:
            cho = v['hoi'].partition(':')[0]
            ro.append(v['id']) if cho == 'mo' else nhom.setdefault(cho, []).append([v['id']])
        return {'luot': [[{'viec': ds, 'chinh': [cho]} for cho, ds in nhom.items()]], 'chua_ro': ro}
    that_xep, T._xep, T.N.san_sang = T._xep, xep, lambda cm=object(): cm
    that_nhanh, git = pl_git.da_biet, {'nhanh': {}, 'loi': '', 'luc': luc()}
    pl_git.da_biet = lambda: git

    def them(i, hoi, tt='hang', uu=3, phut=10, khoa=''):
        c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,doi,uu) VALUES(?,?,'tay',?,?,?,?,?)", (i, khoa or f'tay:{i}', hoi, tt, luc(phut), luc(phut), uu))

    def sach(**k):
        """Về lại đầu: không việc, không phiên, đang bật."""
        c.executescript("DELETE FROM yc_muc; DELETE FROM yc_ls; DELETE FROM pc_phien; DELETE FROM rieng WHERE khoa IN('yc_giao_dau','yc_phien_mo')")
        for x in (G._giu, G._luot, T._nho):
            x.clear()
        LUOT.clear()
        KIEU['k'], T._nghi[0], git['nhanh'] = 'tot', 0.0, {}
        T._luu(T.GOC | {'bat': True, 'boi': uid, 'ngay': 10} | k)
    dong = lambda i: c.execute('SELECT tt,phien FROM yc_muc WHERE id=?', (i,)).fetchone()  # noqa: E731
    tin = lambda: c.execute("SELECT COUNT(*) FROM tb_tin WHERE khoa LIKE 'tu-giao:%'").fetchone()[0]  # noqa: E731

    def xong_phien(*ids):
        """Phiên làm các việc này báo đã xong, việc rời danh sách."""
        for i in ids:
            ma = (dong(i)[1] or '').rsplit('/', 1)[-1]
            if ma:
                c.execute("INSERT OR REPLACE INTO pc_phien(ma,ten,tt,chay,xong,tong,luc,nhan) VALUES(?,'x','xong',0,1,1,?,?)", (ma, luc(), luc()))
            c.execute('DELETE FROM yc_muc WHERE id=?', (i,))

    # ---------- Máy nào chạy ----------
    sach()
    them(90001, 'don: việc một')
    kt('máy chạy thử không mở phiên, không có luồng nền', T.mot_lan() == '' and not LUOT and T.khoi_tao() is None and not any(t.name == 'yc-tu-giao' for t in threading.enumerate()))
    KD.so_loi.BAN, KD.goi_thue.LA_KHACH = 'thu', True
    kt('bản khách thuê không mở phiên, không có luồng nền', T.mot_lan() == '' and not LUOT and T.khoi_tao() is None and not any(t.name == 'yc-tu-giao' for t in threading.enumerate()))
    KD.goi_thue.LA_KHACH = False
    T._luu(T.GOC)
    kt('đang tắt thì không mở phiên', T.mot_lan() == '' and not LUOT and dong(90001)[0] == 'hang')

    # ---------- Giao được ----------
    sach()
    them(90001, 'don: việc một')
    them(90002, 'khach: việc gấp', uu=1)
    them(90003, 'khach: cùng chỗ với việc gấp')
    khoa_ghi = []

    def thu_ghi():
        try:
            d = sqlite3.connect(p, timeout=0.2, isolation_level=None)
            d.execute('BEGIN IMMEDIATE')
            d.execute('ROLLBACK')
            khoa_ghi.append(nen.LOCK.acquire(timeout=0.2) and (nen.LOCK.release() or True))
            d.close()
        except sqlite3.Error as e:
            khoa_ghi.append(str(e))
        return 'tot'
    KIEU['k'] = thu_ghi
    ph = T.mot_lan()
    kt('việc gấp đi trước, việc cùng chỗ sửa đi chung, chỉ gửi mã', LUOT == ['YC-90002, YC-90003'] and ph and dong(90002) == ('gui', ph) and dong(90001)[0] == 'hang', (LUOT, ph))
    kt('đang chờ Claude thì nơi khác vẫn ghi được', khoa_ghi == [True], khoa_ghi)
    kt('nhật ký ghi rõ là tự giao', c.execute("SELECT COUNT(*) FROM nhat_ky WHERE chi_tiet LIKE 'Tự giao đội trên cloud: YC-90002%'").fetchone()[0] == 1)
    KIEU['k'] = 'tot'

    # ---------- Trần ----------
    kt('đủ số phiên cùng lúc thì chờ', T.mot_lan() == '' and len(LUOT) == 1)
    T._doi(cung=2)
    them(90004, 'khach: trùng chỗ phiên đang chạy', uu=1)
    them(90005, 'mo: chưa rõ chỗ sửa', uu=1)
    kt('còn chỗ: bỏ qua việc trùng chỗ sửa và việc chưa rõ chỗ, giao việc khác', T.mot_lan() and LUOT[-1] == 'YC-90001', LUOT)
    xong_phien(90001, 90002, 90003, 90004)
    kt('không còn phiên nào chạy thì việc chưa rõ chỗ sửa đi riêng một phiên', T.mot_lan() and LUOT[-1] == 'YC-90005', LUOT)
    sach(ngay=2)
    for i in range(3):
        them(90010 + i, f'cho{i}: việc')
        T.mot_lan()
        xong_phien(90010 + i)
    kt('đủ số phiên trong ngày thì thôi', len(LUOT) == 2 and T.doc()['dem'] == [nen.hom_nay(), 2], LUOT)
    T.tat(uid)
    T.bat(uid, 2, 1)
    them(90013, 'x: việc')
    kt('tắt rồi bật lại không được thêm lượt', T.mot_lan() == '' and len(LUOT) == 2)
    T._luu(T.doc() | {'dem': ['2026-01-01', 2]})
    kt('sang ngày mới thì đếm lại', T.mot_lan() and T.doc()['dem'] == [nen.hom_nay(), 1])

    # ---------- Việc nào không tự giao ----------
    sach()
    for i, tt in enumerate(('moi', 'tam', 'loai', 'xoa')):
        them(90020 + i, f'x{i}: chưa duyệt', tt)
    them(90030, 'a: vừa duyệt', phut=0)
    them(90031, 'b: đã có nhánh')
    git['nhanh'] = {'viec/lc-yc-90031-viec': {'luc': '2026-12-31T00:00:00Z', 'hon': 1}}
    them(90032, 'c: mới chép lệnh')
    q.post(D, {'viec': 'gui', 'ids': [90032]})
    kt('việc chưa duyệt, vừa duyệt, đã có nhánh, mới chép lệnh đều không tự giao', T.mot_lan() == '' and not LUOT, LUOT)
    chan = []
    for i in (90020, 90032):
        try:
            G.giao(uid, [i], may=True)
        except G.Loi as e:
            chan.append(type(e).__name__)
    kt('máy gọi thẳng cửa giao cũng bị chặn ở việc chưa duyệt, việc mới chép lệnh', chan == ['Loi', 'Loi'] and not LUOT, chan)

    sach()
    them(90040, 'a: sẽ bị sửa chữ')
    T.mot_lan()
    yc_sua.sua(uid, 90040, 'a: câu mới', 3)
    kt('việc đã giao rồi bị sửa chữ: không tự mở phiên thứ hai', dong(90040) == ('hang', '') and T.mot_lan() == '' and len(LUOT) == 1, LUOT)
    c.execute('UPDATE yc_ls SET luc=?', (luc(60),))
    c.execute('UPDATE yc_muc SET doi=? WHERE id=90040', (luc(5),))
    kt('việc từng có phiên, đưa lại vào hàng: vẫn để người bấm, màn nói rõ', T.mot_lan() == '' and len(LUOT) == 1 and T.tinh_trang()['tay'] == ['YC-90040'])
    sach()
    them(90050, 'a: việc CRM tự tạo', uu=1, khoa='tay:kd#1')
    them(90051, 'a: việc chủ dự án duyệt')
    T.mot_lan()
    xong_phien(90051)
    T.mot_lan()
    kt('việc CRM tự tạo không đi chung phiên với việc đã duyệt', LUOT == ['YC-90051', 'YC-90050'], LUOT)
    kt('việc CRM tự tạo giao rồi vẫn bị giữ ở nhánh tới khi chủ dự án cho lên', KD.chua_cho_len() == ['YC-90050'], KD.chua_cho_len())

    # ---------- Không giao hai lần ----------
    sach()
    them(90060, 'a: đứt mạng')
    KIEU['k'], n = 'dut', tin()
    T.mot_lan()
    d = T.doc()
    kt('chưa rõ kết quả: dừng, báo chuông một lần, lượt vẫn tính', len(LUOT) == 1 and not d['bat'] and 'Chưa rõ' in d['dung']['ly'] and d['dem'][1] == 1 and tin() == n + 1, d)
    KIEU['k'] = 'tot'
    T.mot_lan()
    for x in (G._giu, G._luot, T._nho):  # máy chủ mở lại: bộ nhớ trống
        x.clear()
    kt('còn việc chưa rõ kết quả thì chưa bật lại được', bat(q)[0] == 409)
    T._luu(T.doc() | {'bat': True})
    kt('mở lại máy chủ: việc chưa rõ không bị gọi lần hai', T.mot_lan() == '' and len(LUOT) == 1 and set(G.treo()) == {90060} and T.tinh_trang()['treo'] == ['YC-90060'])
    c.execute("UPDATE rieng SET gia_tri=? WHERE khoa='yc_giao_dau'", (json.dumps({'90060': {'doi': c.execute('SELECT doi FROM yc_muc WHERE id=90060').fetchone()[0], 'luc': luc(600)}}),))
    try:
        G.giao(uid, [90060], may=True)
        loi = ''
    except G.Loi as e:
        loi = e.msg
    kt('dấu cũ nhiều giờ, máy gọi thẳng cửa giao cũng bị chặn', 'máy không tự giao' in loi and len(LUOT) == 1, loi)

    sach()
    them(90061, 'a: máy chủ tắt giữa chừng')
    that_goi, G._goi = G._goi, lambda *a: (_ for _ in ()).throw(KeyboardInterrupt())
    try:
        T.mot_lan()
    except KeyboardInterrupt:
        pass
    G._goi = that_goi
    G._giu.clear()
    kt('máy chủ tắt đúng lúc đang gọi: mở lại không gọi lại, lượt đã tính', T.mot_lan() == '' and not LUOT and set(G.treo()) == {90061} and T.doc()['dem'][1] == 1)
    sach()
    them(90062, 'a: hai nhịp cùng lúc')
    KIEU['k'] = lambda: time.sleep(.5) or 'tot'
    ds = [threading.Thread(target=T.mot_lan) for _ in range(4)]
    [t.start() for t in ds]
    [t.join() for t in ds]
    kt('bốn nhịp cùng lúc chỉ mở một phiên', len(LUOT) == 1, LUOT)

    # ---------- Hỏng rõ ràng ----------
    sach()
    them(90070, 'a: Claude bận')
    KIEU['k'] = (503, 'x')
    T.mot_lan()
    d = T.doc()
    kt('tạm hỏng: vẫn bật, nghỉ rồi thử lại, trả lại lượt', d['bat'] and d['hong'] == 1 and d['cho'] > luc() and d['dem'][1] == 0 and T.mot_lan() == '' and len(LUOT) == 1, d)
    for _ in range(2):
        T._doi(cho='')
        T._nghi[0] = 0.0
        T.mot_lan()
    kt('hỏng ba lần liền thì dừng', len(LUOT) == 3 and not T.doc()['bat'] and T.doc()['dung'], T.doc())
    for ten, k in (('hết lượt', (429, 'usage limit')), ('khóa hỏng', (401, 'x'))):
        sach()
        them(90071, 'a: việc')
        KIEU['k'], n = k, tin()
        T.mot_lan()
        T.mot_lan()
        kt(f'{ten}: dừng ngay, báo chuông một lần, việc ở nguyên ngăn', len(LUOT) == 1 and not T.doc()['bat'] and dong(90071) == ('hang', '') and not G.treo(), T.doc())
    sach(boi=999)
    them(90072, 'a: việc')
    kt('người bật không còn quyền thì dừng', T.mot_lan() == '' and not LUOT and 'không còn quyền' in T.doc()['dung']['ly'])
    sach()
    them(90073, 'a: việc')
    q.post(K, {'viec': 'bo', 'mat_khau': m.mk})
    kt('mất khóa đọc yêu cầu thì dừng, không gọi', T.mot_lan() == '' and not LUOT and not T.doc()['bat'])
    q.post(K, {'viec': 'tao', 'mat_khau': m.mk})

    # ---------- Màn và bản đồ ----------
    sach()
    them(90080, 'mo: việc')
    r = T.tinh_trang()
    kt('màn thấy số việc chờ và việc chưa rõ chỗ sửa', (r['bat'], r['chay'], r['cho'], r['chua_ro']) == (True, True, 1, ['YC-90080']), r)
    L = B.phong_lap_trinh.tong()
    duong = lambda: (lambda d, chua: (next(r for r in d if r['id'] == 'tt>ph:cn')['cach'], len(chua)))(*B.cong_nghe(L)[1:])  # noqa: E731
    kt('bản đồ: đang bật thì ghi Tự động, không còn trong danh sách chưa tự chạy', duong() == (BK.TU, 0), duong())
    r = q.post(TG, {'viec': 'tat'})
    chua = B.cong_nghe(L)[2]
    kt('tắt không cần mật khẩu, bản đồ chỉ chỗ bật', r[0] == 200 and not r[1]['bat'] and duong() == (BK.TAY, 1) and 'Duyệt xong tự giao đội' in chua[0]['cach'] and T.mot_lan() == '' and not LUOT, chua)

    # ---------- Chia việc bằng chỉ mục thật ----------
    T._xep, pl_git.da_biet = that_xep, that_nhanh
    T.N.dung()
    cm, cau = T.N._nho['cm'], [{'id': 1, 'hoi': 'Làm cho nó đẹp hơn', 'uu': 3}, {'id': 2, 'hoi': 'Chấm công: bảng công tháng thêm cột đi muộn', 'uu': 3}]
    kt('chỉ mục thật: câu mơ hồ đứng đầu thì đi riêng, đang có phiên chạy thì nhường việc rõ chỗ', cm and T.chia(cm, cau) == ([1], [1]) and T.chia(cm, cau, [{'id': 3, 'hoi': 'Làm cho nó đẹp hơn', 'uu': 3}]) == ([2], [1]), cm and (T.chia(cm, cau)))
    nen.nha()
    c.close()
