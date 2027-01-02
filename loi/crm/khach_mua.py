"""Khách đã mua: một chỗ tính cho Tổng quan Trung tâm, Dashboard, Báo cáo Tổng quan và Báo cáo Khách hàng (YC-216).

Đã mua = có đơn Bán giao thành công, gồm đơn cũ nhập từ tệp. Dự án mang sang danh sách khách cũ chỉ có số gộp (cột so_don_mua, không có từng đơn)
thì khách đó cũng là khách đã mua: có đơn thì đếm theo đơn, không có đơn nào mới lấy số gộp.
Nhiều đơn lên cùng một ngày là một lần mua, như khối Số lần mua và màn Chăm lại khách hàng.
"""
GIAO_BAN = "o.loai='Bán' AND o.status='Giao thành công'"
NGAY_NHAN = "CASE WHEN o.delivered<>'' THEN o.delivered ELSE o.created END"  # đơn cũ không ghi ngày nhận thì lấy ngày lên đơn

# Số lần mua của khách c ở dự án có cột so_don_mua: đếm theo ngày lên đơn, không có đơn nào mới lấy số gộp
LAN_MUA = f"COALESCE(NULLIF((SELECT COUNT(DISTINCT substr(o.created,1,10)) FROM orders o WHERE o.customer_id=c.id AND {GIAO_BAN}),0),c.so_don_mua)"


def co_cot(db, bang, cot):
    return any(r[1] == cot for r in db.execute(f'PRAGMA table_info({bang})'))


def dem(db, dk='', ts=(), don='', ngu=None):
    """{da_mua, mua_lai (từ 2 lần mua, nhiều đơn lên cùng ngày là một lần), và ngu (lần mua cuối trước ngày ngu) khi có truyền ngày}. dk, ts: điều kiện trên customers c, viết sẵn trong mã. don: điều kiện thêm trên orders o."""
    gop = co_cot(db, 'customers', 'so_don_mua')
    m = f"""WITH m AS (SELECT o.customer_id kh, 1+(MIN(substr(o.created,1,10))<>MAX(substr(o.created,1,10))) n, substr(MAX(CASE WHEN o.closed_at<>'' THEN o.closed_at ELSE {NGAY_NHAN} END),1,10) cuoi
        FROM orders o WHERE {GIAO_BAN}{f' AND {don}' if don else ''} GROUP BY 1)"""
    if gop:
        m += f""", g AS MATERIALIZED (SELECT COALESCE(m.n,c.so_don_mua) n, MAX(COALESCE(m.cuoi,''),substr(c.mua_cuoi,1,10)) cuoi
            FROM customers c LEFT JOIN m ON m.kh=c.id WHERE {dk or '1'})"""
    elif dk:
        m += f', g AS (SELECT m.n, m.cuoi FROM m JOIN customers c ON c.id=m.kh WHERE {dk})'
    else:  # không lọc người thì khỏi nối bảng khách: đơn nào cũng có khách
        m += ', g AS (SELECT n, cuoi FROM m)'
    return db.execute(f"""{m} SELECT COALESCE(SUM(n>0),0) da_mua, COALESCE(SUM(n>1),0) mua_lai{'' if ngu is None else ", COALESCE(SUM(n>0 AND cuoi<>'' AND cuoi<?),0) ngu"} FROM g""",
                      (*ts, *(() if ngu is None else (ngu,)))).fetchone()


def chi_so_gop(db, den, dk='1', ts=()):
    """Khách đã mua mà CRM chỉ có số gộp, không có đơn nào: [(id, số đơn, tổng tiền, lần mua cuối hoặc '')]. den: tính tới hết ngày này."""
    if not co_cot(db, 'customers', 'so_don_mua'):
        return []
    return [tuple(r) for r in db.execute(f"""SELECT c.id, c.so_don_mua, c.tien_mua, substr(c.mua_cuoi,1,10) FROM customers c WHERE c.so_don_mua>0 AND substr(c.mua_cuoi,1,10)<=? AND {dk}
        AND NOT EXISTS(SELECT 1 FROM orders o WHERE o.customer_id=c.id AND {GIAO_BAN})""", (den, *ts))]
