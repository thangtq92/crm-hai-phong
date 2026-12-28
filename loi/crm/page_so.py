"""Số thứ tự của Page: Page1, Page2... để màn hình gọi gọn "Page1 - Đồ Lụa".

Page nào có đơn (hoặc được khai ở Kênh, ở Tin nhắn khách) thì được cấp một số lúc ghi dữ liệu, ghi lại một lần và giữ mãi: đổi tên Page, lọc, xóa đơn hay
dựng lại sổ tính sẵn (san_so) đều không đổi số. Dự án đã tự đánh số Page thì khai ở Luat.page_so, máy dùng đúng số đó và không tự cấp."""
import json
import re

from . import core, don_so, du_an, san_so
from .core import bo_dau, rows

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS page_so(ma TEXT PRIMARY KEY, ten TEXT NOT NULL, so INTEGER NOT NULL) WITHOUT ROWID;
"""
KENH = 'kenh:'  # mã của kênh khai ở Marketing, đứng trước số của kênh
KHONG = {'', 'chua ro', 'khac', 'zalo', 'website', 'web', 'shopee', 'tiktok', 'lazada', 'pos', 'crm'}  # nguồn ghi ở ô Page nhưng không phải Page
_SO = re.compile(r'page\s*0*(\d{1,4})\b', re.I)


def _moi(db):
    """[(mã, tên)] của các Page có thể chưa có số: nhóm đơn mới từ lượt trước, kênh Facebook, Page đang nối tin nhắn."""
    r = db.execute("SELECT gt FROM so_dau WHERE khoa='page_so'").fetchone()
    moc, cuoi = int(r[0]) if r else 0, db.execute('SELECT COALESCE(MAX(id),0) FROM don_nhom').fetchone()[0]
    ds = {}
    if cuoi != moc:
        for (chu,) in db.execute('SELECT khoa FROM don_nhom WHERE id>? ORDER BY id', (moc,)):
            n = dict(zip(don_so.NHAN, json.loads(chu)))
            if n['page']:
                ds[str(n['page'])] = str(n['page_ten'] or '')
        db.execute("INSERT INTO so_dau(khoa,gt) VALUES('page_so',?) ON CONFLICT(khoa) DO UPDATE SET gt=excluded.gt", (str(cuoi),))
    bang = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name IN('mkt_kenh','chat_page')")}
    if 'chat_page' in bang:
        ds.update((str(m), t) for m, t in db.execute("SELECT id,ten FROM chat_page WHERE ten<>'' ORDER BY ten"))
    if 'mkt_kenh' in bang:
        ds.update((f'{KENH}{m}', t) for m, t in db.execute("SELECT id,ten FROM mkt_kenh WHERE nen='facebook' ORDER BY thu_tu,id"))
    return ds.items()


def cap(db):
    """Cấp số cho Page chưa có, ghi lại tên mới của Page đã có. Chỉ gọi trên kết nối ghi."""
    if du_an.luat().page_so(db) is not None:
        return
    co = {r['ma']: r for r in rows(db.execute('SELECT ma,ten,so FROM page_so ORDER BY so'))}
    for ma, ten in _moi(db):
        khoa = bo_dau(ten)
        if khoa in KHONG:
            continue
        if ma in co:
            if co[ma]['ten'] != ten:
                db.execute('UPDATE page_so SET ten=? WHERE ma=?', (ten, ma))
                co[ma]['ten'] = ten
            continue
        chi_ten = lambda m, t: m == t or m.startswith(KENH)
        # Cùng tên mà một bên chỉ biết tên, chưa biết mã: là một Page. Hai mã khác nhau trùng tên thì là hai Page
        co_chu = {r['so'] for r in co.values() if not chi_ten(r['ma'], r['ten'])}  # số đã thuộc về một mã
        cu = next((r for r in co.values() if bo_dau(r['ten']) == khoa and (chi_ten(ma, ten) or chi_ten(r['ma'], r['ten']) and r['so'] not in co_chu)), None)
        dung, tu_ten = {r['so'] for r in co.values()}, _SO.match(ten)
        so = cu['so'] if cu else int(tu_ten[1]) if tu_ten and int(tu_ten[1]) not in dung | {0} else max(dung, default=0) + 1
        co[ma] = dict(ma=ma, ten=ten, so=so)
        db.execute('INSERT INTO page_so(ma,ten,so) VALUES(?,?,?)', (ma, ten, so))


def bo_mau(db):
    """Gọi sau khi xóa dữ liệu mẫu, trước khi lưu: trả lại số của Page mẫu để Page thật bắt đầu từ 1. Page còn đơn thật thì giữ số.
    Lúc này sổ đơn chưa tính lại nên đơn vừa xóa vẫn còn dòng, nhờ đó biết Page nào là của mẫu."""
    con, het = set(), set()
    for chu, co in db.execute('SELECT n.khoa, MAX(o.id IS NOT NULL) FROM don_so s JOIN don_nhom n ON n.id=s.nhom LEFT JOIN orders o ON o.id=s.id GROUP BY n.id'):
        (con if co else het).add(str(json.loads(chu)[don_so.NHAN.index('page')] or ''))
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='mkt_kenh'").fetchone():
        co = {f'{KENH}{r[0]}' for r in db.execute('SELECT id FROM mkt_kenh')}
        het |= {r[0] for r in db.execute('SELECT ma FROM page_so') if r[0].startswith(KENH) and r[0] not in co}
    db.executemany('DELETE FROM page_so WHERE ma=?', [(m,) for m in het - con])


def cho_giao_dien(db):
    """[[mã, tên, số]] cho /api/meta, số nhỏ trước. Dự án tự đánh số thì mã để trống, tên dự án muốn hiện đứng trước."""
    rieng = du_an.luat().page_so(db)
    if rieng is not None:
        return sorted((['', t, s] for t, s in rieng.items()), key=lambda r: r[2])
    return [list(r) for r in db.execute('SELECT ma,ten,so FROM page_so ORDER BY so,ma LIMIT 1000')]


san_so.PHAN.append(lambda db, ids: cap(db))  # đứng sau don_so: nhóm đơn mới đã có trong sổ
