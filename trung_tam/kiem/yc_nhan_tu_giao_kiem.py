"""Kiểm tự giao và giao ảo cùng chạy: đội không đọc được việc thì CRM tự giao lại tối đa một lần, sau đó chờ người, có chuông, không mở phiên liên tục.
Máy Claude là máy giả trên máy này, không gọi thật. Chạy: python -X utf8 -B trung_tam/kiem/yc_nhan_tu_giao_kiem.py"""
import datetime as dt
import json
import os
import sqlite3
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LUOT, DEM = [], [0]  # DEM không về 0: mã phiên không lặp giữa các phần, phiên đã dùng được khóa thì CRM nhớ


class Gia(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        LUOT.append(json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)))['text'])
        DEM[0] += 1
        than = json.dumps({'type': 'routine_fire', 'claude_code_session_id': f'session_01Ao{DEM[0]:06}'}).encode()
        self.send_response(200)
        self.send_header('Content-Length', str(len(than)))
        self.end_headers()
        self.wfile.write(than)


gia = ThreadingHTTPServer(('127.0.0.1', 0), Gia)
threading.Thread(target=gia.serve_forever, daemon=True).start()
os.environ.update(HP_GIAO_DOI_GOC=f'http://127.0.0.1:{gia.server_port}', HP_NS_KIEM='1', HP_TB_NHIP='3600')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
D, K, X = '/tt/api/so-yeu-cau/duyet', '/tt/api/so-yeu-cau/khoa', '/tt/api/so-yeu-cau/tu-xa'
luc = lambda phut=0: (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds')  # noqa: E731

with May(0) as m:
    os.environ['HP_DU_LIEU'], os.environ['HP_DU_AN'] = m.tam, os.path.join(m.tam, 'du_an')
    from trung_tam import kd_tu_giao as KD, nen, pl_git, yc_giao_doi as G, yc_nhan as N, yc_phien_mo as M, yc_phien_song as PS, yc_tu_giao as T
    kt = m.kt
    nen.DB_PATH = p = os.path.join(m.tam, 'trung-tam', 'crm.db')
    c = sqlite3.connect(p, timeout=10, isolation_level=None)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    uid = c.execute("SELECT id FROM tai_khoan WHERE ten_dang_nhap='quyetthang'").fetchone()[0]
    G.luu(uid, 'https://api.anthropic.com/v1/claude_code/routines/trig_01GiaoAo234/fire', 'sk-ant-' + 'KhoaGiaDeKiem7788')
    khoa = [q.post(K, {'viec': 'tao', 'mat_khau': m.mk})[1]['khoa'] for _ in range(2)]  # khoa[0] đã bị thay, máy còn cầm nó thì bị từ chối
    KD.so_loi.BAN = 'thu'  # cho máy kiểm chạy phần tự giao
    git = {'nhanh': {}, 'loi': '', 'luc': luc()}
    pl_git.da_biet = lambda: git
    T.N.san_sang = lambda cm=object(): cm
    T._xep = lambda cm, viec: {'luot': [[{'viec': [[v['id']]], 'chinh': [v['hoi'].partition(':')[0]]} for v in viec]], 'chua_ro': []}

    def sach():
        c.executescript("DELETE FROM yc_muc; DELETE FROM yc_ls; DELETE FROM pc_phien; DELETE FROM tb_tin; DELETE FROM rieng WHERE khoa IN('yc_giao_dau','yc_phien_mo','yc_nhan_phien')")
        for x in (G._giu, G._luot, T._nho, LUOT):
            x.clear()
        T._nghi[0] = 0.0
        T._luu(T.GOC | {'bat': True, 'boi': uid, 'ngay': 10})

    def them(i, hoi):
        c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,doi,uu) VALUES(?,?,'tay',?,'hang',?,?,3)", (i, f'tay:{i}', hoi, luc(60), luc(60)))

    def troi():
        """Trôi 16 phút rồi CRM soi, trôi thêm 4 phút."""
        c.execute("UPDATE yc_muc SET gui=? WHERE tt='gui'", (luc(16),))
        N.soi()
        c.execute("UPDATE yc_muc SET ve=?||substr(ve,20) WHERE ve<>''", (luc(4),))

    def doc(ma, k, ten='May'):
        return q.goi('GET', X, dau={'Authorization': 'Bearer ' + k, 'X-CRM-Noi': f'lc|cloud|{ma}|{ten}'})[0]

    dong = lambda i: c.execute('SELECT tt,phien FROM yc_muc WHERE id=?', (i,)).fetchone()  # noqa: E731
    ma_phien = lambda i: dong(i)[1].rsplit('/', 1)[-1]  # noqa: E731
    giu = lambda: {x['phien'].rsplit('/', 1)[-1] for x in M.doc()}  # noqa: E731
    chuong = lambda: [t for t in q.get('/tt/api/tb?moi=100')[1]['ds'] if t['loai'] == 'yc_giao']  # noqa: E731

    # ---------- Phiên mở được mà không bao giờ đọc ----------
    sach()
    them(90001, 'a: đội không đọc được')
    T.mot_lan()
    kt('tự giao mở phiên đầu, phiên giữ chỗ', dong(90001)[0] == 'gui' and len(M.doc()) == 1 and len(PS.tim()[0]) == 1, M.doc())
    c.execute("UPDATE yc_muc SET gui=? WHERE id=90001", (luc(16),))
    N.soi()
    kt('không ai đọc: về hàng, nhả chỗ phiên', dong(90001) == ('hang', '') and M.doc() == [] and PS.tim()[0] == {}, M.doc())
    t = chuong()
    kt('chuông lần đầu nói CRM sẽ tự giao lại tối đa một lần', len(t) == 1 and 'tự giao lại tối đa một lần' in t[0]['nd'], t)
    kt('vừa đưa về thì chưa giao lại ngay, chờ phiên đọc trễ', T.mot_lan() == '' and len(LUOT) == 1)
    c.execute("UPDATE yc_muc SET ve=?||substr(ve,20) WHERE id=90001", (luc(4),))
    kt('sau đó tự giao lại một lần', T.mot_lan() and LUOT == ['YC-90001'] * 2 and dong(90001)[0] == 'gui', LUOT)
    troi()
    for _ in range(6):
        T.mot_lan()
        troi()
    kt('khóa đọc hỏng: tối đa hai phiên cho một việc, rồi nằm ở Chờ đội nhận', len(LUOT) == 2 and dong(90001) == ('hang', ''), LUOT)
    t = chuong()
    kt('mỗi lần đưa về một chuông, chuông sau nói đang chờ người bấm', len(t) == 2 and 'không tự giao nữa' in t[0]['nd'] and 'tối đa một lần' not in t[0]['nd'], t)
    r = T.tinh_trang()
    kt('màn kể tên việc phải tự bấm Giao, công tắc vẫn bật', r['tay'] == ['YC-90001'] and r['cho'] == 0 and r['bat'], r)
    them(90002, 'b: việc khác')
    kt('việc khác vẫn được tự giao', T.mot_lan() and LUOT[-1] == 'YC-90002')
    troi()
    kt('người bấm Giao thì được, không vướng phiên cũ', G.giao(uid, [90001])['so'] == 1 and dong(90001)[0] == 'gui')
    troi()
    n = len(LUOT)
    T.mot_lan()
    kt('người giao mà vẫn không đọc thì máy không giao thêm', dong(90001)[0] == 'hang' and 'YC-90001' not in LUOT[n:], LUOT)

    # ---------- CRM thấy khóa bị từ chối ----------
    sach()
    them(90010, 'a: khóa bị từ chối')
    T.mot_lan()
    kt('máy cầm khóa cũ bị từ chối', doc(ma_phien(90010), khoa[0]) == 401)
    for _ in range(4):
        troi()
        T.mot_lan()
    t = chuong()
    kt('khóa bị từ chối: không quá hai phiên, công tắc tự tắt, chuông nêu lý do', len(LUOT) == 1 and dong(90010)[0] == 'hang' and not T.doc()['bat'] and 'từ chối khóa đọc' in t[0]['nd'] and 'tối đa một lần' not in t[0]['nd'], (LUOT, T.doc(), t))

    doc('', khoa[1])
    sach()
    time.sleep(1.1)  # lượt bị từ chối phải sau hẳn lần dùng được gần nhất
    them(90015, 'a: môi trường chưa gắn khóa')
    T.mot_lan()
    kt('môi trường chưa gắn khóa bị từ chối', doc(ma_phien(90015), 'giu-cho') == 401)
    for _ in range(4):
        troi()
        T.mot_lan()
    t = [x for x in chuong() if 'chưa đọc' in x['tieu']]
    kt('chưa gắn khóa: mở đúng một phiên, chuông nói chưa gắn khóa và không hứa giao lại', len(LUOT) == 1 and not T.doc()['bat'] and len(t) == 1 and 'chưa gắn khóa' in t[0]['nd'] and 'tối đa một lần' not in t[0]['nd'], (LUOT, t))

    # ---------- Đọc được ở lần giao lại; phiên cũ đọc trễ ----------
    doc('', khoa[1], 'May2')  # tên khác: cùng một nơi dùng được khóa hai lần liền thì CRM chỉ ghi lần đầu
    sach()
    them(90020, 'a: lần hai mới đọc')
    T.mot_lan()
    cu = ma_phien(90020)
    troi()
    T.mot_lan()
    moi = ma_phien(90020)
    kt('đang chạy lại thì chỉ phiên mới giữ chỗ', moi and moi != cu and giu() == {moi}, M.doc())
    doc(cu, khoa[1])
    kt('phiên cũ đọc trễ: giữ chỗ lại, có chuông tránh làm trùng', giu() == {cu, moi} and ma_phien(90020) == moi and 'phiên cũ cũng vừa đọc' in chuong()[0]['tieu'], (M.doc(), chuong()))
    doc(moi, khoa[1])
    troi()
    kt('phiên mới đọc rồi thì không bị đưa về nữa', dong(90020)[0] == 'gui')
    sach()
    them(90021, 'a: đọc trễ trước khi giao lại')
    T.mot_lan()
    cu = ma_phien(90021)
    troi()
    kt('chưa đọc thì đã về hàng', dong(90021)[0] == 'hang')
    doc(cu, khoa[1])
    kt('đọc trễ trước khi giao lại: việc trở về phiên cũ, không mở phiên hai', ma_phien(90021) == cu and dong(90021)[0] == 'gui' and T.mot_lan() == '' and len(LUOT) == 1 and len(PS.tim()[0]) == 1, LUOT)

    # ---------- Người đã quyết thì máy không chen ----------
    sach()
    them(90030, 'a: người rút về')
    T.mot_lan()
    q.post(D, {'viec': 'dat', 'ids': [90030], 'tt': 'hang'})
    c.execute('UPDATE yc_muc SET doi=? WHERE id=90030', (luc(10),))
    kt('người rút về thì phiên vẫn giữ chỗ, máy không giao lại', len(M.doc()) == 1 and T.mot_lan() == '' and T.tinh_trang()['tay'] == ['YC-90030'] and len(LUOT) == 1, LUOT)
    sach()
    them(90031, 'a: mới chép lệnh')
    q.post(D, {'viec': 'gui', 'ids': [90031]})
    G.giao(uid, [90031])
    kt('việc mới chép lệnh được giao thì theo dõi từ đầu, đủ link', c.execute('SELECT tt,nhan,theo=phien,phien<>\'\' FROM yc_muc WHERE id=90031').fetchone() == ('gui', '', 1, 1))
    sach()
    them(90040, 'a: hai việc chung phiên')
    them(90041, 'b: việc còn lại')
    G.giao(uid, [90040, 90041])
    c.execute("UPDATE yc_muc SET nhan=? WHERE id=90041", (luc(),))
    troi()
    kt('một việc về hàng thì việc kia vẫn giữ chỗ phiên', dong(90040)[0] == 'hang' and [v['id'] for x in M.doc() for v in x['viec']] == [90041], M.doc())
    nen.nha()
    c.close()
