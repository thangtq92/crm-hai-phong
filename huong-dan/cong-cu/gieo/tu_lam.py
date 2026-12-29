"""Dữ liệu bịa cho bài CRM làm thay: gắn một việc ví dụ vào Dự án mẫu và ba khách mới chưa ai gọi. Việc này chỉ có ở máy mẫu, CRM thật chưa gắn việc nào."""
import datetime
import os
import sqlite3

VIEC = '''"""Việc ví dụ của máy mẫu, chép từ loi/TU-LAM.md."""
from crm.core import hom_nay, one
from crm.rules import tao_viec
from crm.tu_lam import viec


def tim(db):
    return [r[0] for r in db.execute("SELECT id FROM customers WHERE source='Tệp mẫu tự làm' ORDER BY id")]


def trang_thai(db, i):
    if db.execute('SELECT 1 FROM tasks WHERE customer_id=?', (i,)).fetchone():
        return None
    return one(db.execute('SELECT name,owner_id FROM customers WHERE id=? AND owner_id IS NOT NULL AND trong_kho=0', (i,)))


def soan(db, i, tt):
    return dict(ten='Gọi ' + tt['name'], can_cu='Khách mới từ hôm qua, chưa có việc nào nhắc gọi', mo_ta='Tạo việc gọi hôm nay cho người phụ trách',
                lam={'loi': 'Gọi làm quen khách mới'}, giao=tt['owner_id'], duong=f'#khach?mo={i}')


def chay(db, d):
    tao_viec(db, one(db.execute('SELECT * FROM customers WHERE id=?', (d['doi_tuong'],))), 'goi', d['lam']['loi'], hom_nay())


viec('goi_khach_moi', 'Gọi khách mới chưa có việc', 'giao_goi', tim=tim, trang_thai=trang_thai, soan=soan, chay=chay, khach=lambda db, i: (i, None), sua='loi', quyen='viec')
'''


def gieo(du_lieu):
    with open(os.path.join(os.path.dirname(os.path.abspath(du_lieu)), 'du_an', 'an-cung', 'tu_lam.py'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(VIEC)
    c = sqlite3.connect(os.path.join(du_lieu, 'an-cung', 'crm.db'))
    nv = c.execute("SELECT id FROM users WHERE name='Nhân viên mẫu A'").fetchone()
    luc = (datetime.datetime.now() - datetime.timedelta(days=1)).isoformat(timespec='seconds')
    if nv and not c.execute("SELECT 1 FROM customers WHERE phone='0900000181'").fetchone():
        for i in (1, 2, 3):
            c.execute("INSERT INTO customers(name,phone,source,status,owner_id,created,updated,mau) VALUES(?,?,'Tệp mẫu tự làm','Data mới',?,?,?,1)", (f'Khách mẫu 8{i}', f'090000018{i}', nv[0], luc, luc))
    c.commit()
    c.close()
