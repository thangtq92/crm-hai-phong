"""Kiểm việc giao cho nhân sự AI Marketing, Media, Quảng cáo chạy ở dự án (E1.1 tới E1.5): hỏi đủ ô, duyệt thì đúng một lượt đúng người, không lọt sang đội phần mềm, thiếu quyền thì không mở, đạt thì sang Đã xong.
Dự án giả trả lời theo hợp đồng ở loi/GIAO-KEO.md, mục Nội bộ. Chạy: python3 -X utf8 -B trung_tam/kiem/nv_ai_viec_kiem.py"""
import contextlib
import os
import sqlite3
import sys
import threading
import time
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
from trung_tam import du_an, lo_trinh, nen, nv_ai_ca as CA, nv_ai_nghe as NG, nv_ai_phong as PH, phong_claude, phong_marketing as M, yc_duyet as Y, yc_giao_doi as GD, yc_sua, yc_tl_ghi as TL, yc_tro_ly as V, yc_tu_giao as TG, yc_tu_xa as TX  # noqa: E402

O_MAU = [{'ma': 'chu_de', 'ten': 'Chủ đề bài', 'bat_buoc': True}, {'ma': 'kenh', 'ten': 'Kênh đăng (Facebook, web)', 'bat_buoc': True}, {'ma': 'ghi_chu', 'ten': 'Ghi chú', 'bat_buoc': False}]


class DuAn:
    """Dự án giả: giữ lượt theo ma_gui như dv_tc_noi.py."""
    def __init__(self):
        self.luot, self.goi_ds, self.o, self.quyen, self.che, self.tt, self.cong = {}, [], O_MAU, {501, 502}, '', {}, 'api'

    def goi(self, ma, method, duong, body=None, cho=10):
        kt('gọi dự án không giữ khóa ghi', not nen.db().in_transaction, duong)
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


with May(0) as m:
    kt = m.kt
    nen.DB_PATH = os.path.join(m.tam, 'trung-tam', 'crm.db')
    c = sqlite3.connect(nen.DB_PATH, timeout=10, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc) VALUES(90000,'tay:moc','tay','mốc','xoa','2026-01-01T08:00:00')")  # số nhỏ trùng việc thật đã xong trong sổ
    PH.lap('mkt')
    MK = int(c.execute("SELECT gia_tri FROM rieng WHERE khoa='ai_nhom_mkt'").fetchone()[0])
    AI = {r['ai']: r['id'] for r in c.execute("SELECT id,ai FROM tai_khoan WHERE ai<>''")}
    DA = M.NHA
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

    # ---------- Hỏi ô trước khi ghi ----------
    n = so('SELECT COUNT(*) FROM yc_muc')
    g, r, y = noi(Q, 'Viết bài giới thiệu phần mềm kho')
    kt('thiếu hai ô: hỏi đúng tên ô, chưa ghi gì', 'Chủ đề bài' in r and 'Kênh đăng' in r and 'Ghi chú' not in r and y is None and so('SELECT COUNT(*) FROM yc_muc') == n, r)
    NG.nghe(g)
    kt('đọc lại tin: không hỏi hai lần', len(chu_de(g)) == 1)
    _, r, y = noi(Q, 'kenh dang: Facebook', g)
    kt('bổ sung một ô, viết không dấu: còn hỏi ô còn lại', 'Chủ đề bài' in r and '- Kênh' not in r and y is None, r)
    _, r, y = noi(Q, 'quản lý kho', g)
    kt('còn một ô, trả lời thẳng: ghi thành yêu cầu, nói rõ dự án', y and f'YC-{y}' in r and 'dự án Công ty nhà' in r, r)
    kt('yêu cầu có đủ lời giao và các ô', all(s in so('SELECT hoi FROM yc_muc WHERE id=?', y) for s in ('Viết bài giới thiệu', 'kenh dang: Facebook', 'Chủ đề bài: quản lý kho')))
    g2, r, _ = noi(Q, 'Viết bài khác về sản xuất')
    _, r, _ = noi(Q, 'bỏ', g2)
    kt('bảo bỏ thì bỏ, không ghi', 'bỏ việc này' in r, r)
    _, r, y2 = noi(Q, 'Viết bài thứ ba về nhân sự', g2)
    kt('sau khi bỏ: lời cũ không dính vào việc mới', y2 is None and 'Chủ đề bài' in r, r)

    # ---------- E1.4: chưa duyệt, thiếu quyền ----------
    V.mot_luot()
    kt('E1.4 chưa duyệt: không có lượt', not gia.luot)
    _, r, yb = noi(B, DU)
    kt('E1.4 người giao thiếu quyền ở dự án: nói rõ, không ghi, không mở', yb is None and 'chưa có quyền' in r and not gia.luot, r)

    # ---------- E1.1, E1.2 ----------
    duyet(y)
    gia.che = 'dut'  # dự án đã mở lượt rồi mới đứt mạng
    t = moc()
    V.mot_luot()
    kt('E1.2 đứt mạng sau khi dự án ghi: chưa coi là đã mở, chưa báo ồn', len(gia.luot) == 1 and tt(y) == 'hang' and not chu_de(g, t))
    V.mot_luot()
    kt('hẹn giờ thử lại, không gọi dồn', tt(y) == 'hang')
    c.execute("UPDATE yc_tro_ly SET thu_luc=''")
    V.mot_luot()
    V.mot_luot()
    b = gia.luot[f'yc-{y}']['b']
    kt('E1.1 đúng một lượt, đúng vai, đúng người đứng tên, đủ ô', len(gia.luot) == 1 and (b['skill'], b['nguoi_id'], b['o'], b['chuoi']) == ('mkt-website', 501, {'chu_de': 'quản lý kho', 'kenh': 'Facebook'}, False), b)
    kt('đề bài không kèm dòng CRM tự thêm', b['de'] == 'Viết bài giới thiệu phần mềm kho', b['de'])
    r = chu_de(g, t)
    kt('E1.1 chủ đề có đúng một tin báo kèm link dự án', len(r) == 1 and 'đã mở ở dự án Công ty nhà' in r[0][0] and f'/{DA}/#tro-ly-cm?id=70' in r[0][1], r)
    kt('yêu cầu sang Đã giao, có dấu trong lịch sử', tt(y) == 'gui' and so("SELECT COUNT(*) FROM yc_ls WHERE den='gui' AND khoa=(SELECT khoa FROM yc_muc WHERE id=?)", y) == 1)
    duyet(y, 'tam')
    duyet(y)
    V.mot_luot()
    kt('E1.2 duyệt lại việc đã mở: vẫn một lượt, về Đã giao', len(gia.luot) == 1 and tt(y) == 'gui')
    try:
        yc_sua.sua(Q, y, 'Câu khác hẳn', 3)
        kt('việc đã mở thì không sửa đề ở đây', False)
    except nen.Loi as e:
        kt('việc đã mở thì không sửa đề ở đây', 'dự án' in e.msg and tt(y) == 'gui', e.msg)
    NG.theo_doi()
    kt('không báo chồng tin "đội đã nhận"', not [x for x in chu_de(g, t) if 'đội' in x[0]], chu_de(g, t))

    # ---------- E1.3: không lọt sang đội phần mềm ----------
    cn = yc_sua.them(Q, 'Sửa nút lưu ở màn đơn', 1, 'hang', tieu='Sửa nút lưu', loai='sua')['id']
    _, r, yh = noi(A, DU + '\nGhi chú: gấp')
    duyet(yh)
    c.execute('UPDATE yc_muc SET uu=1 WHERE id=?', (yh,))
    xa = {r['id'] for r in TX._dang_lam()}
    kt('E1.3 đường đọc của đội: có việc đội phần mềm, không có việc của dự án', cn in xa and not {y, yh} & xa, xa)
    for ten, f in (('Giao cho đội', lambda: GD._viec([cn, yh])), ('chép lệnh', lambda: Y.gui({'id': Q, 'ten': 'x'}, [yh]))):
        try:
            f()
            kt(f'E1.3 {ten}: chặn', False)
        except nen.Loi as e:
            kt(f'E1.3 {ten}: chặn, nói rõ', f'YC-{yh}' in e.msg and f'YC-{cn}' not in e.msg, e.msg)
    lo = {v['ma'] for v in lo_trinh._mo()}
    kt('E1.3 hàng chờ tự giao: chỉ có việc đội phần mềm', f'YC-{cn}' in lo and not {f'YC-{y}', f'YC-{yh}'} & lo, lo)
    kt('E1.3 tự giao không chọn', yh not in {r['id'] for r in TG.cho_giao()})
    kt('việc Gấp, việc trực của đội phần mềm không đếm', phong_claude.viec_gap() & {f'YC-{yh}', f'YC-{cn}'} == {f'YC-{cn}'} and next(v for v in CA._cn() if v['khoa'] == 'yc:hang')['so'] == 1)
    d = Y.danh_sach('hang', 1, 20)
    kt('màn Duyệt việc: dòng có chỗ làm, việc khác không', {r['id']: r['tl'] and r['tl']['da'] for r in d['ds']} == {cn: None, yh: 'Công ty nhà'}, d['ds'])
    kt('ngăn Đã giao: không mời chép lệnh lại', y not in Y.danh_sach('gui', 1, 20)['chep'])
    from trung_tam import pl_ban_do_so as BD
    kt('bản đồ 5D có đường Trung tâm sang dự án', {(r['tu'], r['den'], r['muc']) for r in BD.giao_da()[1]} == {('tt', f'da:{DA}', 'tot')}, BD.giao_da())
    V.mot_luot()
    kt('nhân viên giao: lượt đứng tên chính họ', gia.luot[f'yc-{yh}']['b']['nguoi_id'] == 502)

    # ---------- Chọn dự án, người đứng tên, Leader ----------
    g3, r, y3 = noi(A, 'Viết bài cho xưởng gỗ về tủ bếp\nChủ đề bài: tủ bếp\nKênh đăng: web')
    duyet(y3)
    V.mot_luot()
    kt('gọi tên dự án mình có hồ sơ thì chạy ở đó', 'Xưởng Gỗ' in r and [x[0] for x in gia.goi_ds if x[1] == 'POST'][-1] == 'xuong-go')
    _, r, y4 = noi(Q, 'Viết bài cho xưởng gỗ về cửa\nChủ đề bài: cửa\nKênh đăng: web')
    kt('không có hồ sơ ở dự án gọi tên: về dự án nhà, nói rõ', 'Công ty nhà' in r, r)
    _, r, y5 = noi(C, 'Lên kế hoạch tháng này cho phần mềm kho\nChủ đề bài: kho\nKênh đăng: web', agent='mkt-truong')
    duyet(y5)
    V.mot_luot()
    b = gia.luot[f'yc-{y5}']['b']
    kt('người giao chưa có hồ sơ: người duyệt đứng tên; nhắc Leader thì chạy chuỗi', (b['nguoi_id'], b['chuoi'], b['skill']) == (501, True, 'mkt-truong'), b)
    c.execute('UPDATE thanh_vien SET mo=0 WHERE tai_khoan_id=?', (Q,))
    g6, _, y6 = noi(C, DU)
    duyet(y6)
    V.mot_luot()
    V.mot_luot()
    kt('cả hai chưa có hồ sơ: không mở, nói rõ đúng một lần', f'yc-{y6}' not in gia.luot and sum('chưa có hồ sơ' in x[0] for x in chu_de(g6)) == 1, chu_de(g6))
    c.execute('UPDATE thanh_vien SET mo=1 WHERE tai_khoan_id=?', (Q,))
    c.execute("UPDATE yc_tro_ly SET thu_luc=''")
    V.mot_luot()
    kt('thêm hồ sơ xong: tự mở, không phải duyệt lại', f'yc-{y6}' in gia.luot and tt(y6) == 'gui')

    # ---------- Dự án bản cũ, tắt, thiếu vai, mất quyền giữa chừng ----------
    for che, cau in (('cu', 'bản cũ'), ('thieu-vai', 'chưa có vai'), ('tat', 'đang tắt')):
        gia.che = che
        gx, r, yx = noi(Q, DU)
        kt(f'dự án {che}: vẫn ghi yêu cầu, nói trước vướng gì', yx and cau in r, r)
        duyet(yx)
        for _ in range(4):
            V.mot_luot()
            c.execute("UPDATE yc_tro_ly SET thu_luc=''")
        kt(f'dự án {che}: không mở, báo lý do đúng một lần', f'yc-{yx}' not in gia.luot and tt(yx) == 'hang' and sum(cau in x[0] and 'chưa mở được' in x[0] for x in chu_de(gx)) == 1, chu_de(gx))
        gia.che = ''
        c.execute("UPDATE yc_tro_ly SET thu_luc=''")
        V.mot_luot()
        kt(f'dự án {che} sửa xong: tự mở một lượt', f'yc-{yx}' in gia.luot and tt(yx) == 'gui')
    _, _, y7 = noi(A, DU)
    gia.quyen = {501}
    duyet(y7)
    V.mot_luot()
    kt('E1.4 mất quyền trước lúc mở: không mượn quyền người duyệt', f'yc-{y7}' not in gia.luot and tt(y7) == 'hang')
    gia.quyen = {501, 502}
    _, _, y8 = noi(Q, DU)
    yc_sua.sua(Q, y8, 'Viết bài\nKênh đăng: web', 3)
    duyet(y8)
    V.mot_luot()
    kt('người duyệt sửa mất ô bắt buộc: không mở, nêu tên ô', f'yc-{y8}' not in gia.luot and 'Chủ đề bài' in so('SELECT ly FROM yc_tro_ly WHERE khoa=(SELECT khoa FROM yc_muc WHERE id=?)', y8))

    # ---------- E1.5: theo dõi, xong ----------
    k = f'yc-{y}'
    t = moc()
    for s in ({'tt': 'cho_duyet', 'buoc': 'Viết bài'}, {'tt': 'loi', 'ly': 'AI báo bận'}, {'tt': 'lạ'}, {'tt': 'dat', 'duong': 'https://la.vn'}):
        gia.tt[k] = s
        V.mot_luot()
        V.mot_luot()
    r = [x for x in chu_de(g, t)]
    kt('E1.5 mỗi mốc một tin: chờ duyệt, vướng, xong; lý do chỉ xem ở dự án', len(r) == 3 and 'chờ duyệt' in r[0][0] and 'xem lý do' in r[1][0] and 'AI báo bận' not in r[1][0] and 'đã xong' in r[2][0], r)
    kt('đường dẫn lạ dự án trả về không được đưa vào tin', all('la.vn' not in x[1] for x in r))
    kt('E1.5 yêu cầu sang Đã xong', y in Y._da_xong() and y in {x['id'] for x in Y.danh_sach('xong', 1, 20)['ds']})
    NG.theo_doi()
    V.mot_luot()
    kt('E1.5 xong rồi không nhắc thêm', len(chu_de(g, t)) == 3 and so("SELECT tt FROM ai_ca WHERE khoa=?", f'yc:{y}') == 'xong')
    gia.goi_ds.clear()
    V.hoi()
    kt('việc đã xong không hỏi lại; hỏi gộp theo dự án', len(gia.goi_ds) == 2 and all(k not in x[3]['ma_gui'].split(',') for x in gia.goi_ds), gia.goi_ds)

    # ---------- Loại, xóa, việc cũ ----------
    duyet(yh, 'loai')
    t = moc()
    gia.tt[f'yc-{yh}'] = {'tt': 'dat'}
    V.mot_luot()
    NG.theo_doi()
    kt('loại việc đang chạy: thôi theo dõi, nhắc hủy lượt ở dự án', so('SELECT COUNT(*) FROM tc_tin WHERE id>? AND nd LIKE ?', t, f'YC-{yh} không làm nữa%hủy lượt.') == 1 and yh not in Y._da_xong())
    _, _, y9 = noi(Q, DU)
    yc_sua.xoa(Q, [y9])
    _, _, y10 = noi(Q, DU)
    kt('xóa việc của dự án: số YC không dùng lại', y10 != y9)
    # Việc duyệt từ trước khi có phần này: không tự mở, người duyệt bấm từng việc
    CU = (95000, 95001, 95002)
    for i in CU:
        c.execute("INSERT INTO yc_muc(id,khoa,nguon,nguoi,hoi,tt,luc,doi,doi_boi) VALUES(?,?,'nv',?,?,'hang','2026-12-30T08:00:00','2026-12-30T09:00:00',1)", (i, f'nv:chat:cu{i}', A, DU))
        c.execute("INSERT INTO ai_ca(doi,phong,khoa,ma,ten,tu,luc,tin) VALUES('yc',?,?,'mkt-website','Việc cũ','x','x',?)", (MK, f'yc:{i}', g))
    nut = lambda: {r['id']: bool(r['tl'] and r['tl'].get('cu')) for r in Y.danh_sach('hang', 1, 50)['ds'] if r['id'] in CU}  # noqa: E731
    da_mo = lambda: {i for i in CU if f'yc-{i}' in gia.luot}  # noqa: E731
    mk0 = c.execute("SELECT gia_tri FROM rieng WHERE khoa='yc_tro_ly_moc'").fetchone()
    for _ in range(3):  # mở lại máy chủ nhiều lần
        Y.khoi_tao()
        TL.chuyen_cu(CA.VAI)
        V.mot_luot()
    kt('việc giao từ bản trước: thuộc dự án, không vào đội phần mềm', set(CU) <= TL.ids() and not set(CU) & {r['id'] for r in TX._dang_lam()})
    kt('việc duyệt từ trước: mở lại máy chủ nhiều lần vẫn không tự mở', not da_mo(), da_mo())
    kt('mốc ghi một lần, mở lại không đổi', mk0 and c.execute("SELECT gia_tri FROM rieng WHERE khoa='yc_tro_ly_moc'").fetchone()[0] == mk0[0])
    c.execute("UPDATE rieng SET gia_tri='2026-12-31T00:00:00' WHERE khoa='yc_tro_ly_moc'")
    Y.khoi_tao()
    V.mot_luot()
    kt('mốc cũ từ hôm trước vẫn được giữ', mk0 and so("SELECT gia_tri FROM rieng WHERE khoa='yc_tro_ly_moc'") == '2026-12-31T00:00:00' and not da_mo())
    kt('màn Duyệt việc: việc cũ có dấu chờ bấm', nut() == dict.fromkeys(CU, True), nut())
    D = '/tt/api/so-yeu-cau/tro-ly'
    kt('bấm mở: người khác người duyệt bản 403', [m.nguoi(n).post(D, {'id': 95000})[0] for n in ('a', 'gd', 'hr')] == [403] * 3)
    q = m.nguoi('quyetthang')
    kt('bấm mở: mã hỏng, mã của đội phần mềm, mã không có', [q.post(D, {'id': i})[0] for i in ('x', None, cn, 99999999)] == [400, 400, 404, 404])
    kt('bấm mở việc đã mở: 409, không mở thêm', q.post(D, {'id': y4})[0] == 409 and q.post(D, {'id': y6})[0] == 409)
    bam = getattr(V, 'bam_mo', None)
    X = type('X', (), {})()
    X.user, X.body = dict(c.execute('SELECT * FROM tai_khoan WHERE id=1').fetchone()), {'id': 95000}
    r = bam and bam(X)
    kt('bấm một việc: mở đúng việc đó ngay, có link', r and r['duong'].startswith(f'/{DA}/#') and da_mo() == {95000} and tt(95000) == 'gui', r)
    V.mot_luot()
    kt('việc cũ còn lại vẫn chờ', da_mo() == {95000} and nut() == {95001: True, 95002: True}, da_mo())
    duyet(95001)
    V.mot_luot()
    kt('duyệt lại việc cũ là duyệt mới: tự mở đúng việc đó', da_mo() == {95000, 95001}, da_mo())
    X.body, gia.che = {'id': 95002}, 'tat'
    try:
        bam and bam(X)
        kt('bấm lúc dự án tắt: báo lý do', False)
    except nen.Loi as e:
        kt('bấm lúc dự án tắt: báo lý do', 'đang tắt' in e.msg and e.code == 502, e.msg)
    gia.che = ''
    c.execute("UPDATE yc_tro_ly SET thu_luc=''")
    V.mot_luot()
    kt('đã bấm mà dự án tắt: có lại thì tự mở một lượt', da_mo() == set(CU))
    kt('việc cũ: người đứng tên là người đã gửi yêu cầu, không phải người mở chủ đề', gia.luot['yc-95000']['b']['nguoi_id'] == 502, gia.luot['yc-95000']['b'])
    c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,doi,doi_boi) VALUES(95010,'tay:la','tay',?,'hang','2026-12-30T08:00:00','2026-12-30T09:00:00',1)", (DU,))
    g7 = noi(A, 'chủ đề của người khác', agent=None)[0]
    c.execute("INSERT INTO ai_ca(doi,phong,khoa,ma,ten,tu,luc,tin) VALUES('yc',?,'yc:95010','mkt-website','Việc cũ','x','x',?)", (MK, g7))
    TL.chuyen_cu(CA.VAI)
    duyet(95010)
    V.mot_luot()
    dong = lambda i, n='hang': next((r['tl'] for r in Y.danh_sach(n, 1, 50)['ds'] if r['id'] == i), None) or {}  # noqa: E731
    kt('không rõ ai giao: duyệt lại cũng không tự mở, màn nói sẽ chạy dưới tên người duyệt', 'yc-95010' not in gia.luot and dong(95010).get('cu') and dong(95010).get('duoi_ban'), dong(95010))
    X.body = {'id': 95010}
    r, ma = [], threading.Barrier(4)

    def bam_cung():
        ma.wait()
        try:
            r.append(bam(X)['ma'])
        except nen.Loi as e:
            r.append(e.code)
        nen.nha()
    ds = [threading.Thread(target=bam_cung) for _ in range(4)]
    [x.start() for x in ds]
    [x.join() for x in ds]
    kt('bốn người bấm cùng lúc: một lượt, một tin báo, đứng tên người bấm', list(gia.luot).count('yc-95010') == 1 and gia.luot['yc-95010']['b']['nguoi_id'] == 501 and sum('đã mở ở dự án' in x[0] for x in chu_de(g7)) == 1 and set(r) <= {'YC-95010', 409}, (r, chu_de(g7)))
    kt('bấm lại việc đã mở: 409', q.post(D, {'id': 95010})[0] == 409)
    _, _, yv = noi(A, DU)
    kt('việc chưa duyệt: bấm mở bị từ chối', q.post(D, {'id': yv})[0] == 409 and f'yc-{yv}' not in gia.luot)

    # ---------- Không mượn quyền người duyệt ----------
    c.execute('UPDATE thanh_vien SET mo=0 WHERE tai_khoan_id=?', (A,))
    duyet(yv)
    V.mot_luot()
    kt('hồ sơ người giao bị đóng sau khi giao: không mở, nói rõ', f'yc-{yv}' not in gia.luot and 'đóng hồ sơ' in so('SELECT ly FROM yc_tro_ly WHERE khoa=(SELECT khoa FROM yc_muc WHERE id=?)', yv))
    _, r, yd = noi(A, DU)
    kt('hồ sơ bị đóng rồi mới giao: từ chối, không ghi', yd is None and 'đóng hồ sơ' in r, r)
    c.execute('UPDATE thanh_vien SET mo=1 WHERE tai_khoan_id=?', (A,))
    _, r, yc_ = noi(C, DU)
    kt('người giao chưa có hồ sơ: nói trước trong nhóm và ở màn duyệt', 'dưới tên người duyệt' in r and dong(yc_, 'moi').get('duoi_ban') is True and dong(yc_, 'moi').get('cu') is False, (r, dong(yc_, 'moi')))

    # ---------- Chữ dự án trả về ----------
    KHOA = 'sk-ant-' + 'abcdefgh12345678'
    BAN = f'<@all> gọi 0912345678, thư a.b@gmail.com, khóa {KHOA}'
    gl, _, yl = noi(Q, DU)
    duyet(yl)
    V.mot_luot()
    t = moc()
    for s in ({'tt': 'loi', 'ly': BAN}, {'tt': 'cho_duyet', 'buoc': BAN}, {'tt': 'dung', 'ly': {'x': 1}}):
        gia.tt[f'yc-{yl}'] = s
        V.hoi()
    o_cu, gia.o = gia.o, [{'ma': 'la', 'ten': 'Ô lạ ' + BAN, 'bat_buoc': True}]
    gh, _, _ = noi(Q, 'Viết bài mới về nhân sự')
    gia.o, goi_cu = o_cu, du_an.goi

    def goi_loi(*a, **k):
        raise nen.Loi(BAN, 400)
    du_an.goi = goi_loi
    ge, _, ye = noi(Q, DU)
    duyet(ye)
    V.mot_luot()
    du_an.goi = goi_cu
    chu = repr(chu_de(gl, t) + chu_de(gh) + chu_de(ge)) + repr([tuple(r) for r in c.execute('SELECT * FROM yc_tro_ly')])
    kt('lý do, tên bước, tên ô, câu lỗi của dự án: bỏ mã nhắc tên, che số, email, khóa', len(chu_de(gl, t)) == 3 and 'Ô lạ' in chu and not [x for x in ('<@all>', '0912345678', 'a.b@gmail', KHOA) if x in chu], chu[:600])

    # ---------- Đứt mạng, đổi ý giữa lúc mở ----------
    gd, _, y11 = noi(Q, DU)
    duyet(y11)
    gia.che = 'dut'
    V.mot_luot()
    try:
        yc_sua.sua(Q, y11, DU + '\nGhi chú: thêm', 3)
        kt('đã gửi mà chưa rõ kết quả: khóa sửa đề', False)
    except nen.Loi as e:
        kt('đã gửi mà chưa rõ kết quả: khóa sửa đề, nói cách gỡ', 'Chưa rõ dự án đã nhận chưa' in e.msg and 'xóa rồi tạo việc mới' in e.msg, e.msg)
    c.execute("UPDATE yc_tro_ly SET thu_luc=''")
    gia.goi_ds.clear()
    V.mo()
    kt('thử lại: hỏi dự án trước, đã có thì không gửi nữa', [x[1] for x in gia.goi_ds if f'yc-{y11}' in str(x[3])] == ['GET'] and tt(y11) == 'gui', gia.goi_ds)
    gd, _, y12 = noi(Q, DU)
    duyet(y12)
    gia.che = 'dut'
    V.mot_luot()
    duyet(y12, 'tam')
    V.mot_luot()
    V.mot_luot()
    bao = lambda i: so("SELECT COUNT(*) FROM tb_tin WHERE tai_khoan_id=1 AND tieu LIKE ?", f'YC-{i} vẫn đang chạy%')  # noqa: E731
    kt('đứt mạng rồi bỏ duyệt: báo người duyệt vào hủy đúng một lần', sum('đúng lúc bị bỏ duyệt' in x[0] for x in chu_de(gd)) == 1 and bao(y12) == 1 and tt(y12) == 'tam', chu_de(gd))
    ga, _, y14 = noi(Q, DU)
    duyet(y14)
    goi_cu = du_an.goi

    def rut(ma, mt, duong, body=None, cho=10):
        if mt == 'POST':
            duyet(y14, 'loai')
        return goi_cu(ma, mt, duong, body, cho)
    du_an.goi = rut
    V.mot_luot()
    du_an.goi = goi_cu
    kt('bị loại đúng lúc đang mở: vẫn ở Loại trừ, báo người duyệt vào hủy', tt(y14) == 'loai' and bao(y14) == 1 and 'đúng lúc bị bỏ duyệt' in chu_de(ga)[-1][0], chu_de(ga))
    _, _, y13 = noi(Q, DU)
    duyet(y13)
    gia.che = 'tat'
    c.execute("UPDATE yc_tro_ly SET da_gui='x',da=? WHERE khoa=(SELECT khoa FROM yc_muc WHERE id=?)", (DA, y13))
    duyet(y13, 'moi')
    V.mot_luot()
    gia.che = ''
    V.mot_luot()
    yc_sua.sua(Q, y13, DU + '\nGhi chú: thêm', 3)
    kt('dự án xác nhận chưa mở: mở khóa sửa đề, không báo hủy', bao(y13) == 0 and f'yc-{y13}' not in gia.luot)
    gk, _, y15 = noi(Q, DU)
    duyet(y15)
    gia.che = 'dut'
    V.mot_luot()
    gia.che = 'tat'
    for _ in range(5):
        c.execute("UPDATE yc_tro_ly SET thu_luc=''")
        V.mot_luot()
    kt('đứt mạng rồi dự án tắt lâu: báo một lần là chưa rõ, kèm cách gỡ', sum('Chưa rõ dự án đã nhận chưa' in x[0] for x in chu_de(gk)) == 1, chu_de(gk))
    gia.che = ''
    c.execute("UPDATE yc_tro_ly SET thu_luc=''")
    V.mot_luot()

    # ---------- Khôi phục bản sao lưu ----------
    _, _, y16 = noi(Q, DU)
    duyet(y16)
    _, _, y17 = noi(Q, DU)
    duyet(y17)
    c.execute('UPDATE yc_tro_ly SET bam=1 WHERE khoa=(SELECT khoa FROM yc_muc WHERE id=?)', (y17,))
    sao = os.path.join(m.tam, 'sao.db')
    with contextlib.closing(sqlite3.connect(sao)) as b:
        c.backup(b)
    V.mot_luot()
    kt('trước khi khôi phục: hai việc đã mở', {f'yc-{y16}', f'yc-{y17}'} <= set(gia.luot))
    lay_moc = lambda: so("SELECT gia_tri FROM rieng WHERE khoa='yc_tro_ly_moc'")  # noqa: E731
    with contextlib.closing(sqlite3.connect(sao)) as b:
        b.backup(c)
    cu_moc = lay_moc()
    gia.goi_ds.clear()
    Y.khoi_tao()
    V.mot_luot()
    kt('khôi phục bản cũ rồi mở máy: mốc dời về lúc này, việc duyệt từ trước và việc đã bấm đều không tự chạy lại', lay_moc() > cu_moc and not [x for x in gia.goi_ds if x[1] == 'POST'] and {y16, y17} <= TL.cho_bam(), (cu_moc, lay_moc(), TL.cho_bam()))
    moi_moc = lay_moc()
    time.sleep(1.1)
    Y.khoi_tao()
    V.mot_luot()
    Y.khoi_tao()
    kt('mở máy lại sau khi khôi phục: mốc giữ nguyên', lay_moc() == moi_moc)
    duyet(y16)
    V.mot_luot()
    kt('sau khôi phục, duyệt lại thì chạy', tt(y16) == 'gui' and tt(y17) == 'hang')
    os.remove(os.path.join(m.tam, 'trung-tam', 'yc-tro-ly-dau.json')) if os.path.exists(os.path.join(m.tam, 'trung-tam', 'yc-tro-ly-dau.json')) else None
    Y.khoi_tao()
    kt('chép dữ liệu sang máy khác, không có dấu: cũng coi là vừa khôi phục', lay_moc() > moi_moc)
    _, r, yn = noi(Q, 'x' * 1800)
    kt('lời giao quá dài: nói rõ, không cắt lén', yn is None and ('quá' in r or 'ô' in r), r)
    nen.nha()
    c.close()
