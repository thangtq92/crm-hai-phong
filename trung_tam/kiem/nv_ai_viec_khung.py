"""Khung chung của các bài kiểm việc giao nhân sự AI chạy ở dự án (nv_ai_viec*_kiem.py): Trung tâm tạm, dự án giả trả lời theo hợp đồng ở loi/GIAO-KEO.md, mục Nội bộ. Không phải bài kiểm, không chạy riêng."""
import os
import sqlite3
import sys
import time
from urllib.parse import parse_qs, urlsplit

from ns_chung import GOC

sys.path.insert(0, GOC)
from trung_tam import du_an, nen, nv_ai_nghe as NG, nv_ai_phong as PH, phong_marketing as M, yc_duyet as Y  # noqa: E402

DA = M.NHA
O_MAU = [{'ma': 'chu_de', 'ten': 'Chủ đề bài', 'bat_buoc': True}, {'ma': 'kenh', 'ten': 'Kênh đăng (Facebook, web)', 'bat_buoc': True}, {'ma': 'ghi_chu', 'ten': 'Ghi chú', 'bat_buoc': False}]


class DuAn:
    """Dự án giả: giữ lượt theo ma_gui như dv_tc_noi.py."""
    def __init__(self):
        self.luot, self.goi_ds, self.o, self.quyen, self.che, self.tt, self.cong = {}, [], O_MAU, {501, 502}, '', {}, 'api'
        self.so_goi, self.giu_khoa = 0, []  # đếm riêng: số lượt gọi đổi theo thời gian, không được làm đổi số phép kiểm

    def goi(self, ma, method, duong, body=None, cho=10):
        self.so_goi += 1
        if nen.db().in_transaction:
            self.giu_khoa.append(duong)
        u = urlsplit(duong)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        self.goi_ds.append((ma, method, u.path, body or q))
        if self.che == 'tat':
            raise nen.Loi('Dự án đang tắt', 503)
        if self.che == 'cu' or not u.path.startswith('/noi-bo/dv/tro-ly'):
            raise nen.Loi('Không có', 404)
        if u.path.endswith('/o'):
            if int(q['nguoi_id']) not in self.quyen:
                raise nen.Loi('Bạn chưa có quyền làm việc này', 403)
            return {'co': True, 'o': self.o} if self.che != 'thieu-vai' else {'co': False, 'o': []}
        if method == 'GET':
            return {'ds': [{'ma_gui': m, 'id': self.luot[m]['id'], 'tt': 'lam', 'buoc': 'Viết bài', 'tong_buoc': 1, 'xong_buoc': 0, 'ly': '', 'duong': self.luot[m]['duong']} | self.tt.get(m, {}) for m in q['ma_gui'].split(',') if m in self.luot]}
        if body['nguoi_id'] not in self.quyen:
            raise nen.Loi('Bạn chưa có quyền làm việc này', 403)
        if t := [o['ten'] for o in self.o if o['bat_buoc'] and not body['o'].get(o['ma'])]:
            raise nen.Loi('Còn thiếu: ' + ', '.join(t))
        if body['ma_gui'] not in self.luot:
            i = 70 + len(self.luot)
            self.luot[body['ma_gui']] = {'id': i, 'loai': 'luot', 'duong': f'#tro-ly-cm?id={i}', 'cong': self.cong, 'chuoi': 5 if body['chuoi'] else 0, 'b': body}
        if self.che == 'dut':
            self.che = ''
            raise nen.Loi('Dự án vừa ngắt kết nối', 503)
        return {k: v for k, v in self.luot[body['ma_gui']].items() if k != 'b'}


def dung(m):
    """m: May đang chạy. -> dict các tên bài kiểm dùng."""
    kt = m.kt
    nen.DB_PATH = os.path.join(m.tam, 'trung-tam', 'crm.db')
    c = sqlite3.connect(nen.DB_PATH, timeout=10, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc) VALUES(90000,'tay:moc','tay','mốc','xoa','2026-01-01T08:00:00')")  # số nhỏ trùng việc thật đã xong trong sổ
    PH.lap('mkt')
    MK = int(c.execute("SELECT gia_tri FROM rieng WHERE khoa='ai_nhom_mkt'").fetchone()[0])
    AI = {r['ai']: r['id'] for r in c.execute("SELECT id,ai FROM tai_khoan WHERE ai<>''")}
    for i, (ma, ten) in enumerate(((DA, 'Công ty nhà'), ('xuong-go', 'Xưởng Gỗ'))):
        c.execute('INSERT OR IGNORE INTO du_an(ma,ten) VALUES(?,?)', (ma, ten))
        c.execute('UPDATE du_an SET ten=? WHERE ma=?', (ten, ma))
    did = {r['ma']: r['id'] for r in c.execute('SELECT id,ma FROM du_an')}
    Q, A, B, C = 1, 5, 6, 7  # người duyệt; a có hồ sơ đủ quyền; b có hồ sơ thiếu quyền; c chưa có hồ sơ
    for tk, da, ng in ((Q, DA, 501), (A, DA, 502), (A, 'xuong-go', 502), (B, DA, 509)):
        c.execute('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id) VALUES(?,?,?)', (tk, did[da], ng))
    from trung_tam import trao_doi as T
    time.sleep(1.1)  # duyệt đúng giây ghi mốc thì tính là việc cũ, bài này duyệt sau đó
    gia = DuAn()
    du_an.goi = gia.goi
    M.cac_du_an = lambda: [{'ma': k, 'ten': t, 'loai': 'dich_vu', 'trang_thai': 'chay'} for k, t in ((DA, 'Công ty nhà'), ('xuong-go', 'Xưởng Gỗ'))]
    so = lambda s, *t: c.execute(s, t).fetchone()[0]  # noqa: E731
    tt = lambda i: so('SELECT tt FROM yc_muc WHERE id=?', i)  # noqa: E731

    def noi(tk, nd, goc=None, agent='mkt-website'):
        with nen.ghi() as d:
            i = T.ghi_tin(d, MK, tk, (f'<@{AI[agent]}> ' if agent else '') + nd, goc=goc)[0]
        NG.nghe(i)
        r = c.execute('SELECT * FROM tc_tin WHERE khoa GLOB ?', (f'*:{i}',)).fetchone()
        y = c.execute("SELECT m.id FROM ai_ca a JOIN yc_muc m ON 'yc:'||m.id=a.khoa WHERE a.doi='yc' AND a.tin=? ORDER BY m.id DESC", (goc or i,)).fetchone()
        return i, r['nd'] if r else '', y and y[0]

    def chu_de(goc, tu=0):
        return [(r['nd'], r['chuyen']) for r in c.execute('SELECT nd,chuyen FROM tc_tin WHERE goc_id=? AND id>? ORDER BY id', (goc, tu))]

    def moc():
        return so('SELECT COALESCE(MAX(id),0) FROM tc_tin')

    def duyet(i, tt='hang'):
        Y.dat(Q, [i], tt, {str(i): so('SELECT lan FROM yc_muc WHERE id=?', i)}, 'không cần')
    DU = 'Viết bài giới thiệu phần mềm kho\nChủ đề bài: quản lý kho\nKênh đăng: Facebook'

    def ket():
        """Gọi ở cuối bài: một phép cho mọi lượt gọi dự án của cả bài, rồi đóng kết nối."""
        kt('gọi dự án không giữ khóa ghi, mọi lượt', gia.so_goi and not gia.giu_khoa, (gia.so_goi, gia.giu_khoa))
        nen.nha()
        c.close()
    return locals()
