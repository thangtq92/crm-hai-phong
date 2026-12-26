"""Chép dữ liệu mới nhất từ hai CRM đang dùng sang CRM chung. Chỉ ĐỌC bản đang dùng. Bản cũ trong du-lieu/ bị thay.
Phải tắt CRM chung trước khi chạy. Chạy: python -X utf8 chep_du_lieu.py"""
import os, sqlite3, sys
H = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(H)
NGUON = {'an-cung': os.path.join(A, 'crm-an-cung', 'du-lieu', 'crm.db'), 'msmile': os.path.join(A, 'crm-msmile', 'du-lieu', 'crm.db')}
DEM = 'SELECT (SELECT COUNT(*) FROM customers),(SELECT COUNT(*) FROM orders),(SELECT COALESCE(SUM(total),0) FROM orders)'
if os.path.exists(os.path.join(H, 'du-lieu', 'trung-tam', 'crm.db')) and '--thay' not in sys.argv:
    sys.exit('CRM chung đã được dùng (đã có Trung tâm). Chép đè sẽ mất những gì đã nhập ở đó; nếu chắc chắn thì thêm --thay')
for ma, tu in NGUON.items():
    if not os.path.isfile(tu): sys.exit(f'Không thấy dữ liệu {ma}: {tu}')
for ma, tu in NGUON.items():
    toi = os.path.join(H, 'du-lieu', ma, 'crm.db'); os.makedirs(os.path.dirname(toi), exist_ok=True)
    tam = toi + '.moi'
    if os.path.exists(tam): os.remove(tam)
    a = sqlite3.connect('file:' + tu.replace('\\', '/') + '?mode=ro', uri=True); b = sqlite3.connect(tam)
    a.backup(b); tot = b.execute('PRAGMA quick_check').fetchone()[0]; so = b.execute(DEM).fetchone(); a.close(); b.close()
    if tot != 'ok': sys.exit(f'{ma}: bản chép lỗi, giữ nguyên bản cũ')
    for duoi in ('-wal', '-shm'):
        if os.path.exists(toi + duoi): os.remove(toi + duoi)
    os.replace(tam, toi); print(f'{ma}: {so[0]:,} khách, {so[1]:,} đơn, tổng {so[2]:,}đ')
