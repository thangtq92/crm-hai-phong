"""Kiểm tám chỗ hở soát bảo mật 02/01/2027 tìm ra ở phần tự giao đội và câu chủ dự án trả lời: câu trả lời không gắn nhầm câu hỏi, phiên còn sống hay chưa rõ vẫn giữ chỗ, một việc chỉ một phiên.
Không gọi mạng: phần gọi Claude được thay. Chạy: python -X utf8 -B trung_tam/kiem/yc_tu_giao_soat_kiem.py"""
import datetime as dt
import os
import sqlite3
import sys

os.environ['HP_NS_KIEM'] = '1'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
luc = lambda phut=0: (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds')  # noqa: E731

with May(0) as m:
    os.environ['HP_DU_LIEU'], os.environ['HP_DU_AN'] = m.tam, os.path.join(m.tam, 'du_an')
    from trung_tam import kd_tu_giao as KD, nen, pl_git, yc_duyet as Y, yc_giao_doi as G, yc_quyet as Q, yc_tu_giao as T, yc_tu_xa as X
    kt, LUOT, so, git = m.kt, [], {}, {'nhanh': {}, 'loi': '', 'luc': luc()}
    nen.DB_PATH = p = os.path.join(m.tam, 'trung-tam', 'crm.db')
    c = sqlite3.connect(p, timeout=10, isolation_level=None)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    uid = c.execute("SELECT id FROM tai_khoan WHERE ten_dang_nhap='quyetthang'").fetchone()[0]
    KD.so_loi.BAN, G._doc, G.doc_duoc, T.vuong, X.DOC.kiem = 'thu', lambda: {'x': 1}, lambda: True, lambda: '', lambda x: None
    T.N.san_sang, pl_git.da_biet, Y.S.doc = lambda cm=object(): cm, lambda: git, lambda: list(so.values())
    T._xep = lambda cm, viec: {'luot': [[{'viec': [[v['id']] for v in viec if v['hoi'][0] == cho], 'chinh': [cho]} for cho in sorted({v['hoi'][0] for v in viec})]], 'chua_ro': []}
    tot = lambda d, chu: LUOT.append(chu) or f'https://claude.ai/code/session_thu{len(LUOT)}'  # noqa: E731

    def sach(**k):
        for b in ('yc_muc', 'yc_ls', 'pc_phien', 'pc_luong'):
            c.execute(f'DELETE FROM {b}')
        c.execute("DELETE FROM rieng WHERE khoa='yc_giao_dau'")
        for x in (G._giu, G._luot, T._nho, LUOT, so):
            x.clear()
        T._nghi[0], G._goi = 0.0, tot
        git.update(nhanh={}, loi='', luc=luc())
        T._luu(T.GOC | {'bat': True, 'boi': uid, 'ngay': 10, 'luc': luc(600)} | k)

    def them(i, hoi, tt='hang', khoa=''):
        c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,doi) VALUES(?,?,?,?,?,?,?)", (i, khoa or f'tay:{i}', 'so' if khoa[:3] == 'so:' else 'tay', hoi, tt, luc(30), luc(30)))

    def lui():
        """Mọi việc đã duyệt từ 10 phút trước, qua thời gian chờ đổi ý."""
        c.execute("UPDATE yc_muc SET doi=? WHERE tt='hang'", (luc(10),))

    def chet(*a):
        LUOT.append(a[1])
        raise KeyboardInterrupt

    def nhip(i, tt='chay', phut=0, buoc='viet'):
        ma = c.execute('SELECT phien FROM yc_muc WHERE id=?', (i,)).fetchone()[0].rsplit('/', 1)[-1]
        for b, k in (('pc_phien', {'ma': ma, 'tt': tt, 'nhan': luc(phut)}), ('pc_luong', {'phien': ma, 'ma': 'l1', 'ten': f'YC-{i}', 'buoc': buoc, 'tu': luc(phut), 'luc': luc(phut)})):
            k = {r[1]: 0 if 'INT' in r[2] else '' for r in c.execute(f'PRAGMA table_info({b})') if r[3] and r[4] is None} | k
            c.execute(f"INSERT OR REPLACE INTO {b}({','.join(k)}) VALUES({','.join('?' * len(k))})", list(k.values()))
    dong = lambda ma, hoi='Chọn màu nào', **k: so.update({ma: {'id': ma, 'luc': nen.bay_gio()[:16], 'tt': 'cho_ban', 'nguon': 'claude', 'kieu': 'yeu_cau', 'hoi': 'b: việc ' + ma, 'van_de': hoi, 'giai_phap': 'Xanh', 'tien_trinh': []} | k})  # noqa: E731
    muc = lambda i: c.execute('SELECT tt,tra FROM yc_muc WHERE id=?', (i,)).fetchone()  # noqa: E731

    # ---------- 1. Câu trả lời chỉ đi với đúng câu đã hỏi ----------
    sach()
    for i, ma in enumerate(('lc-a', 'lc-b', 'lc-c')):
        dong(ma)
        them(90100 + i, 'b: việc', 'moi', 'so:' + ma)
    Q.tra(uid, 90100, Q.dau(so['lc-a']), '')
    Y.dat(uid, [90101], 'hang')
    Y.dat(uid, [90102], 'loai')
    lui()
    r = X.tu_xa(None)
    kt('1 đúng câu thì đội đọc được cả ba quyết định', {x['so']: x['kq'] for x in r['quyet']} == {'lc-a': 'tra_loi', 'lc-b': 'duyet', 'lc-c': 'khong_lam'} and r['tong'] == 2, r['quyet'])
    for ma in list(so):
        dong(ma, 'Xóa dữ liệu cũ không')
    r = X.tu_xa(None)
    kt('1a đội hỏi câu khác: khóa đọc không trả câu cũ, kể cả trước lần gom', r['quyet'] == [] and r['ds'] == [], r)
    kt('1a máy không tự giao theo quyết định cũ', T.cho_giao() == [])

    def google_hong():
        raise Y.Loi('Google hỏng')
    Y.NOI_THU = google_hong
    try:
        Y.gom(None, tu_dong=True)
    except Y.Loi:
        pass
    kt('1b Google hỏng vẫn đưa câu mới về Chờ duyệt, cả việc duyệt loạt và việc loại trừ', [muc(i) for i in (90100, 90101, 90102)] == [('moi', '')] * 3, [muc(i) for i in (90100, 90101, 90102)])
    c.execute("UPDATE yc_muc SET tt='hang',tra_dau='' WHERE id=90101")
    getattr(Q, 'khoi_tao', int)()
    kt('1c mở máy: việc duyệt từ bản cũ, không rõ duyệt câu nào thì hỏi lại', muc(90101)[0] == 'moi')
    Q.tra(uid, 90100, Q.dau(so['lc-a']), '')
    dong('lc-a', 'Câu thứ ba')
    try:
        Y.dat(uid, [90100], 'tam')
        loi = ''
    except Y.Loi as e:
        loi = e.msg
    kt('1d đội vừa đổi câu hỏi thì không giữ được câu trả lời cũ bằng cách đổi ngăn', 'câu khác' in loi, loi)

    # ---------- 2. Việc đang gọi, chưa rõ kết quả vẫn giữ chỗ ----------
    for cung, ten in ((1, 'trần cùng lúc'), (3, 'chỗ sửa')):
        sach(cung=cung)
        them(90111, 'a: một')
        G._goi = chet
        try:
            T.mot_lan()
        except KeyboardInterrupt:
            pass
        G._giu.clear()
        G._goi = tot
        them(90112, 'a: hai')
        T.mot_lan()
        kt(f'2 việc chưa rõ kết quả được tính vào {ten}', LUOT == ['YC-90111'], LUOT)
    n = c.execute("SELECT COUNT(*) FROM tb_tin WHERE khoa LIKE 'tu-giao:%'").fetchone()[0]
    getattr(T, 'mo_may', int)()
    getattr(T, 'mo_may', int)()
    kt('2 mở máy còn việc gọi dở: tự dừng, báo một lần', not T.doc()['bat'] and c.execute("SELECT COUNT(*) FROM tb_tin WHERE khoa LIKE 'tu-giao:%'").fetchone()[0] == n + 1)
    sach(cung=1)
    them(90113, 'a: một')
    them(90114, 'b: người bấm tay đúng lúc đó')
    that, T._tinh_luot = T._tinh_luot, lambda k: (k > 0 and G.giao(uid, [90114]), that(k))[1]
    T.mot_lan()
    T._tinh_luot = that
    kt('2 có người bấm Giao ngay trước lúc gọi: kiểm lại trần, không mở thêm, trả lại lượt', LUOT == ['YC-90114'] and T.doc()['dem'][1] == 0, (LUOT, T.doc()))

    # ---------- 3. Phiên còn báo thì còn giữ chỗ; im thì không đứng hàng cả ngày ----------
    for buoc in ('cho', 'xong'):
        sach(cung=1)
        them(90121, 'a: một')
        T.mot_lan()
        nhip(90121, buoc=buoc)
        them(90122, 'a: cùng chỗ')
        T.mot_lan()
        kt(f'3 phiên còn báo, việc ở bước {buoc}: vẫn giữ chỗ', LUOT == ['YC-90121'], LUOT)
    im = lambda: c.execute("SELECT COUNT(*) FROM tb_tin WHERE khoa LIKE 'tu-giao-im:%'").fetchone()[0]  # noqa: E731
    c.execute('UPDATE yc_muc SET gui=? WHERE id=90121', (luc(119),))
    nhip(90121, 'nghi', 11)
    kt('3 phiên đã nghỉ, không báo nữa thì trả chỗ', T.phien_mo() == {})
    nhip(90121, 'chay', 60)
    kt('3 phiên đang chạy mà mất tin dưới hai giờ thì vẫn chờ, chưa báo', T.mot_lan() == '' and im() == 0)
    c.execute('UPDATE yc_muc SET gui=? WHERE id=90121', (luc(125),))
    nhip(90121, 'chay', 121)
    git['nhanh'] = {'viec/lc-yc-90121-x': {'luc': (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=30)).strftime('%Y-%m-%dT%H:%M:%SZ'), 'hon': 1}}
    kt('3 mất nhịp nhưng vừa đẩy mã thì vẫn là đang làm', T.mot_lan() == '' and len(T.phien_mo()) == 1)
    git['nhanh'] = {}
    kt('3 im quá hai giờ: giao việc tiếp, báo chuông một lần', T.mot_lan() and T.mot_lan() == '' and LUOT == ['YC-90121', 'YC-90122'] and im() == 1, (LUOT, im()))

    # ---------- 4. Một việc chỉ một phiên ----------
    sach(cung=3)
    them(90131, 'a: việc gốc')
    dong('lc-y', duyet=['YC-90131'])
    them(90132, 'b: việc gốc', 'moi', 'so:lc-y')
    kt('4a việc đội đang hỏi thì chưa tự giao', T.cho_giao() == [], T.cho_giao())
    Q.tra(uid, 90132, Q.dau(so['lc-y']), '')
    lui()
    T.mot_lan()
    T.mot_lan()
    kt('4a trả lời xong: hai mục của một việc đi chung một phiên', LUOT == ['YC-90131, YC-90132'] or LUOT == ['YC-90132, YC-90131'], LUOT)
    sach(cung=3)
    them(90133, 'a: việc gốc')
    T.mot_lan()
    dong('lc-z', duyet=['YC-90133'])
    them(90134, 'b: việc gốc', 'moi', 'so:lc-z')
    Q.tra(uid, 90134, Q.dau(so['lc-z']), '')
    lui()
    kt('4a phiên hỏi còn chạy thì nó tự đọc câu trả lời, không mở phiên nữa', T.mot_lan() == '' and LUOT == ['YC-90133'], LUOT)
    sach(cung=3)
    them(90135, 'a: việc')
    T.mot_lan()
    c.execute('UPDATE yc_ls SET luc=?', (luc(60),))
    Y.dat(uid, [90135], 'hang')
    lui()
    kt('4b đưa lại vào hàng việc đang có phiên: không tự mở phiên thứ hai', T.mot_lan() == '' and LUOT == ['YC-90135'], LUOT)

    # ---------- 5. Nhánh ----------
    sach()
    for i in (90141, 90142):
        them(i, 'a: việc')
    git['nhanh'] = {'viec/lc-yc-90141-yc-90142': {'luc': '2026-12-31T00:00:00Z', 'hon': 1}}
    kt('5 nhánh làm hai việc thì cả hai đều đã có người', T.cho_giao() == [], T.cho_giao())
    for ten, k in (('lỗi', {'loi': 'Chưa đọc được'}), ('chưa đọc lần nào', {'luc': ''}), ('số cũ', {'luc': luc(120)})):
        git.update({'nhanh': {}, 'loi': '', 'luc': luc()} | k)
        kt(f'5 GitHub {ten} thì chờ, không đoán', T.mot_lan() == '' and not LUOT, LUOT)

    # ---------- 6. Mật khẩu không có chữ số ----------
    lo = [t for t in ('mật khẩu: HoaSenTrang', 'mật khẩu mới: HoaSenTrang', 'Mật khẩu đăng nhập: HoaSenTrang', 'mk: HoaSenTrang', 'pass: HoaSenTrang', 'mật khẩu của tôi là: HoaSenTrang', 'mk admin: HoaSenTrang') if 'HoaSen' in X.che(t)]
    kt('6 nhãn mật khẩu có dấu hai chấm thì che cả khi không có chữ số', not lo, lo)

    # ---------- 8. Bấm tay cũng không trộn việc CRM tự tạo ----------
    sach()
    them(90151, 'a: x', khoa=KD.DAU + '#9')
    them(90152, 'a: y')
    try:
        G.giao(uid, [90151, 90152])
        loi = ''
    except G.Loi as e:
        loi = e.msg
    kt('8 giao tay lẫn việc CRM tự tạo thì từ chối, nói rõ mã', 'YC-90151' in loi and 'YC-90152' not in loi and not LUOT and not G.treo(), loi)
    kt('8 giao riêng thì được', G.giao(uid, [90151])['so'] == 1)
    nen.nha()
    c.close()
