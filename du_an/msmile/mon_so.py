"""Sổ món: mọi món đã giao của từng khách, để màn Gọi hôm nay khỏi đọc lại bảng đơn và bảng dòng hàng. Tự cập nhật theo san_so."""
import json

from crm import core, san_so

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS mon_so(id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL, ngay TEXT NOT NULL, size TEXT NOT NULL, mau_sac TEXT NOT NULL, ma TEXT NOT NULL,
  con INTEGER NOT NULL, tien INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS ms_khach ON mon_so(customer_id);
"""
san_so.BANG.append('mon_so')
san_so.them_cot('don_dong', 'mau_sac size gia')
NGAY_MUA = "CASE WHEN o.cu=1 OR COALESCE(o.delivered,'')='' THEN substr(o.created,1,10) ELSE substr(o.delivered,1,10) END"
# Đang giữ (con) = đã trừ món trả, có món đổi về, nên đúng size khách mặc. Tiền không trừ, để cộng lại bằng "Đã mua" của khách
_MON = f"""SELECT d.id, o.customer_id, {NGAY_MUA} ngay, d.size, d.mau_sac, d.ma, d.so_luong-d.tra con, d.so_luong*d.gia tien
    FROM orders o JOIN don_dong d ON d.order_id=o.id WHERE o.status='Giao thành công' AND o.customer_id IN(SELECT value FROM json_each(?))"""


def tinh(db, ids):
    ma = json.dumps(ids)
    moi = {tuple(r) for r in db.execute(_MON, (ma,))}
    cu = {tuple(r) for r in db.execute('SELECT id,customer_id,ngay,size,mau_sac,ma,con,tien FROM mon_so WHERE customer_id IN(SELECT value FROM json_each(?))', (ma,))}
    db.executemany('DELETE FROM mon_so WHERE id=?', [d[:1] for d in cu - moi])
    db.executemany('INSERT OR REPLACE INTO mon_so(id,customer_id,ngay,size,mau_sac,ma,con,tien) VALUES(?,?,?,?,?,?,?,?)', sorted(moi - cu))


san_so.PHAN.append(tinh)
san_so.MA_THEM.append(__file__)
