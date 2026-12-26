"""Chuyển dữ liệu An Cung bản cũ (cột goi, xa, xit trên đơn, giá trong cài đặt) sang sản phẩm và dòng đơn dùng chung. Chỉ chạy một lần."""
import json

CU = (('goi', 'Dầu gội', 'gội', 320000), ('xa', 'Dầu xả', 'xả', 320000), ('xit', 'Xịt dưỡng', 'xịt', 299000))


def _cot(c, bang):
    return {r[1] for r in c.execute(f'PRAGMA table_info({bang})')}


def can_truoc(c):
    return 'goi' in _cot(c, 'orders')


def truoc(c):
    from crm import core
    truoc_ = c.execute('SELECT COUNT(*),SUM(total),SUM(goi+xa+xit) FROM orders').fetchone()
    c.execute('BEGIN IMMEDIATE')
    try:
        for ten in ('san_pham', 'don_dong'):
            i = core.SCHEMA.index(f'CREATE TABLE IF NOT EXISTS {ten}(')
            c.execute(core.SCHEMA[i:core.SCHEMA.index(';', i)])
        cd = {r[0]: json.loads(r[1]) for r in c.execute('SELECT key,value FROM settings')}
        for i, (ma, ten, ngan, gia) in enumerate(CU):
            c.execute('INSERT OR IGNORE INTO san_pham(ma,ten,ngan,gia,gia_duyet,thu_tu) VALUES(?,?,?,?,?,?)',
                      (ma, ten, ngan, cd.get('gia_' + ma, gia), int(bool(cd.get('gia_da_xac_nhan'))), i))
            c.execute(f'INSERT INTO don_dong(order_id,ma,so_luong,gia) SELECT id,?,{ma},gia_{ma} FROM orders WHERE {ma}>0', (ma,))
        c.execute("ALTER TABLE orders ADD COLUMN so_luong INTEGER NOT NULL DEFAULT 0")
        c.execute("ALTER TABLE orders ADD COLUMN hang TEXT NOT NULL DEFAULT ''")
        c.execute("""UPDATE orders SET so_luong=goi+xa+xit, hang=rtrim(
            CASE WHEN goi THEN 'Dầu gội x'||goi||', ' ELSE '' END || CASE WHEN xa THEN 'Dầu xả x'||xa||', ' ELSE '' END ||
            CASE WHEN xit THEN 'Xịt dưỡng x'||xit ELSE '' END, ', ')""")
        for k in ('goi', 'xa', 'xit', 'gia_goi', 'gia_xa', 'gia_xit'):
            c.execute(f'ALTER TABLE orders DROP COLUMN {k}')
        c.execute("DELETE FROM settings WHERE key IN('gia_goi','gia_xa','gia_xit','gia_da_xac_nhan')")
        sau = c.execute('SELECT COUNT(*),SUM(total),SUM(so_luong) FROM orders').fetchone()
        dong = c.execute('SELECT COALESCE(SUM(so_luong),0) FROM don_dong').fetchone()[0]
        if tuple(truoc_) != tuple(sau) or dong != (sau[2] or 0):
            raise SystemExit('Chuyển dữ liệu đơn hàng không khớp, đã giữ nguyên dữ liệu cũ')
        c.commit()
    except BaseException:
        c.rollback()
        raise
