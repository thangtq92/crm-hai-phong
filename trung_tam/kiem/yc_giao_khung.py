"""Khung chung của các bài kiểm soát phần tự giao đội: máy chủ tạm, việc giả, phiên giả. Không gọi mạng: phần gọi Claude được thay. Không phải bài kiểm, không chạy riêng."""
import datetime as dt
import os
import sqlite3
import sys

os.environ['HP_NS_KIEM'] = '1'
from ns_chung import GOC  # noqa: E402

sys.path.insert(0, GOC)
luc = lambda phut=0: (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds')  # noqa: E731


def dung(m):
    """m: May đang chạy. -> dict các tên bài kiểm dùng."""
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
        c.execute("DELETE FROM rieng WHERE khoa IN('yc_giao_dau','yc_phien_mo')")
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
    return locals() | {'luc': luc}
