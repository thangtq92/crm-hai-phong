"""Bộ dữ liệu mẫu chung (crm/mau_bo.py, crm/mau_dich_vu.py): dựng được cho mọi kiểu khai báo, đủ tình huống, xóa không sót, không tạo được khi đã chạy thật."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GOC = os.path.dirname(ROOT)
MA = r"""import sys, json; sys.path.insert(0, sys.argv[1])
import datetime as dt
from crm import core, du_an, mau_kho, noi_bo, rules
if du_an.DV:
    from crm import dich_vu, mau_dich_vu  # máy chủ nạp hết từ đầu, ở đây nạp tay cho đủ bảng
else:
    from crm import marketing
kq, nay = {}, core.hom_nay()
BANG = [r[0] for r in core.db().execute("SELECT name FROM sqlite_master WHERE type='table' AND sql LIKE '%(%' AND name NOT LIKE 'sqlite%'")]
BO = ('nhat_ky', 'nhip_bang', 'so_cho', 'so_dau', 'don_nhom', 'settings')
def anh(db): return {b: db.execute(f'SELECT COUNT(*) FROM {b}').fetchone()[0] for b in BANG if b not in BO}
def goi(db, duong, **b): return noi_bo.DUONG['POST', duong](db, b, {})
with core.LOCK:
    db = core.db(); mot = lambda s, *a: db.execute(s, a).fetchone()[0]
    ql = core.chen(db, 'users', dict(name='Quản lý thử', username='ql@thu.vn', role='quanly')); db.commit()
    truoc = anh(db)
    kq['tao'] = goi(db, '/noi-bo/mau/tao', nguoi=ql)['so']; db.commit()
    try: goi(db, '/noi-bo/mau/tao', nguoi=ql); kq['hai_lan'] = 200
    except core.Loi as e: kq['hai_lan'] = e.code
    kq['dem'] = mau_kho.dem(db)
    kq['tk'] = mot("SELECT COUNT(*) FROM users WHERE mau=1 AND (username IS NOT NULL OR pw IS NOT NULL)")
    if du_an.DV:
        co = anh(db)
        try: kq['goi_thang'] = [mau_dich_vu.tao(db, {'id': ql}), {b: (co[b], n) for b, n in anh(db).items() if n != co[b]}]
        except Exception as e: db.rollback(); kq['goi_thang'] = [f'{type(e).__name__}: {e}', {}]
        kq['tt'] = [r[0] for r in db.execute('SELECT DISTINCT tt FROM dv_hm ORDER BY 1')]
        kq['tuong_lai'] = mot('SELECT MAX(luc) FROM dv_buoc') > core.bay_gio()
        kq['tre'] = mot("SELECT COUNT(*) FROM dv_hm WHERE tt<3 AND han<?", nay)
        kq['sai'] = mot("SELECT COUNT(*) FROM dv_hm WHERE (tt=3)<>(xong_luc<>'') OR duyet_id=lam_id OR (tt=1 AND lan=0)")
        kq['chua_giao'] = mot('SELECT COUNT(*) FROM dv_hm WHERE lam_id IS NULL')
        that = core.chen(db, 'dv_hm', dict(ten='Hạng mục thật', lam_id=mot('SELECT id FROM users WHERE mau=1 LIMIT 1'), created=nay, updated=nay, v=999)); db.commit()
    else:
        kq['tt'] = sorted(set(core.PIPELINE + core.NGOAI_LE) - {r[0] for r in db.execute('SELECT DISTINCT status FROM customers')})
        kq['tuong_lai'] = max(mot('SELECT MAX(created) FROM activities'), mot('SELECT MAX(done_at) FROM tasks'), mot('SELECT MAX(created) FROM orders')) > core.bay_gio()
        kq['sai'] = [tuple(r) for r in db.execute('''SELECT c.id,c.status FROM customers c WHERE (status IN('Hủy đơn','Hoàn hàng') AND EXISTS(SELECT 1 FROM orders WHERE customer_id=c.id AND status='Giao thành công'))
            OR (status IN('Đã chốt đơn','Đang giao hàng'))<>EXISTS(SELECT 1 FROM orders WHERE customer_id=c.id AND status IN('Chờ giao','Đang giao'))''')][:5]
        kq['tien'] = mot('SELECT COUNT(*) FROM orders o WHERE total<>subtotal-discount+ship OR total<0 OR cu=0 AND subtotal<>(SELECT SUM(so_luong*gia) FROM don_dong WHERE order_id=o.id)')
        kq['hang'] = [r[0] for r in db.execute('SELECT ten FROM san_pham ORDER BY ma')]
        kq['mon_la'] = mot('SELECT COUNT(*) FROM don_dong WHERE ma NOT IN(SELECT ma FROM san_pham)')
        kq['man'] = [b for b in ('orders', 'incidents', 'scores', 'xin_giam', 'nhat_ky', 'mkt_bai', 'mkt_dang', 'mkt_kenh', 'mkt_nghien_cuu', 'don_xl') if not mot(f'SELECT COUNT(*) FROM {b}')]
        kq['camp'] = mot('SELECT COUNT(*) FROM mkt_camp'); kq['cham_lai'] = mot("SELECT COUNT(*) FROM activities WHERE nhom<>''")
        kq['o'] = {t['khoa']: mot(f"SELECT COUNT(DISTINCT {t['khoa']}) FROM customers") for t in du_an.TRUONG}
        kq['rieng'] = [w for w in ('gội', 'tóc', 'chai', 'da đầu') if mot("SELECT COUNT(*) FROM activities WHERE instr(content,?)", w)]
        that = core.chen(db, 'customers', dict(name='Khách thật', phone='0911222333', owner_id=mot('SELECT id FROM users WHERE mau=1 LIMIT 1'), created=nay, updated=nay)); db.commit()
        kq['nut'] = mau_kho._tao_duoc(db)
    goi(db, '/noi-bo/mau/xoa'); db.commit()
    bang = 'dv_hm' if du_an.DV else 'customers'
    kq['giu_that'] = [mot(f'SELECT COUNT(*) FROM {bang}'), mot(f"SELECT {'lam_id' if du_an.DV else 'owner_id'} IS NULL FROM {bang} WHERE id=?", that)]
    kq['nut_sau'] = mau_kho._tao_duoc(db)
    try: goi(db, '/noi-bo/mau/tao', nguoi=ql); kq['khi_that'] = 200
    except core.Loi as e: kq['khi_that'] = e.code
    db.rollback(); db.execute(f'DELETE FROM {bang} WHERE id=?', (that,)); db.commit()
    sau = anh(db); kq['sot'] = {b: (truoc[b], sau[b]) for b in truoc if sau[b] > truoc[b]}
print('KQ' + json.dumps(kq, ensure_ascii=False))"""

# Dự án 'nhieu' mời mua lại ngay ngày nhận hàng (mốc 0 gần ngày 45 nhất), nên khách vừa nhận hàng sang thẳng Đến kỳ Resale
THIEU = {'nhieu': ['Giao hàng thành công']}


def _chay(tam, ma, **khai):
    da = os.path.join(tam, ma)
    shutil.copytree(os.path.join(GOC, 'du_an', '_mau'), da)
    with open(os.path.join(da, 'du_an.json'), encoding='utf-8') as f:
        d = {**json.load(f), 'ma': ma, 'ten': 'Thử ' + ma, **khai}
    with open(os.path.join(da, 'du_an.json'), 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False)
    kho = os.path.join(tam, 'kho-' + ma)  # mỗi dự án một thư mục như máy chủ thật: xóa mẫu có sao lưu vào thư mục cạnh kho, chung chỗ thì sáu dự án ghi đè bản sao của nhau
    os.makedirs(kho)
    return subprocess.Popen([sys.executable, '-X', 'utf8', '-B', '-c', MA, ROOT], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8',
                            env={**os.environ, 'CRM_DU_AN': da, 'CRM_DB': os.path.join(kho, ma + '.db')})


def kiem(t):
    ok = t.ok
    tam = tempfile.mkdtemp(prefix='mau-')
    o = lambda khoa, kieu, **k: {'khoa': khoa, 'ten': k.pop('ten', khoa), 'kieu': kieu, **k}  # noqa: E731
    try:
        may = {'trong': _chay(tam, 'trong'),
               'it': _chay(tam, 'it', san_pham=[{'ma': 'x', 'ten': 'Trà X', 'gia': 5000, 'size': ['S', 'M']}], bien_the=['size'], moc_follow={'2': 'Gửi', '9': 'Hỏi lại'}, moc_cskh={'1': 'Mốc A'}, nguon=['Hội chợ'], ly_do=['Bận'],
                           truong=[o('o_a', 'so', ten='Chiều cao'), o('o_b', 'nhieu', lua_chon={'d': 'Đậm', 'n': 'Nhạt'}), o('o_c', 'chon', lua_chon=['Một', 'Hai']), o('o_n', 'ngay'), o('o_g', 'dai'), o('o_co', 'co')]),
               'nhieu': _chay(tam, 'nhieu', moc_follow={'1': 'Một', '2': 'Hai', '3': 'Ba', '4': 'Bốn'}, moc_cskh={'0': 'N0', '100': 'N100', '400': 'N400'}, san_pham=[{'ma': f'm{i}', 'ten': f'Món {i}', 'gia': 0} for i in range(30)]),
               'nganh': _chay(tam, 'nganh', hang_mau=[{'ten': 'Áo thun', 'gia': 200000}, {'ten': 'Quần dài', 'gia': 400000}], bien_the=['size']),
               'dv': _chay(tam, 'dv', loai='dich_vu', dich_vu={'khach': 'Khách A', 'nhom': ['Video'], 'giai_doan': [{'ten': 'Một'}], 'hang_muc': [{'ten': 'Việc đã nhập', 'gd': 0}]}),
               'dv-trong': _chay(tam, 'dv-trong', loai='dich_vu', dich_vu={'khach': 'Khách B'})}
        for ma, p in may.items():
            ra = p.communicate(timeout=300)[0]
            dong = next((d for d in ra.splitlines() if d.startswith('KQ')), None)
            ok(f'mẫu {ma}: chạy trọn', dong is not None, ra[-900:])
            if not dong:
                continue
            k, dv = json.loads(dong[2:]), ma.startswith('dv')
            ok(f'mẫu {ma}: chỉ nhập một lần, người mẫu không đăng nhập được', k['hai_lan'] == 409 and k['tk'] == 0 and k['dem']['nv'] == (6 if dv else 3), k)
            ok(f'mẫu {ma}: đủ tình huống, không ghi gì ở tương lai', k['tt'] == ([0, 1, 2, 3] if dv else THIEU.get(ma, [])) and not k['tuong_lai'], (k['tt'], k['tuong_lai']))
            ok(f'mẫu {ma}: số liệu khớp nhau', not k['sai'], k['sai'])
            if dv:
                ok(f'mẫu {ma}: gọi thẳng hàm tạo lần hai thì không lỗi, không thêm dòng nào', k['goi_thang'] == [k['tao'], {}], k['goi_thang'])
                ok(f'mẫu {ma}: có việc trễ, việc chưa giao', k['tre'] and k['chua_giao'] and k['dem']['hang_muc'] == k['tao'], k)
            else:
                ok(f'mẫu {ma}: trên 500 khách, màn nào cũng có số', k['tao'] > 500 and not k['man'] and k['cham_lai'], k)
                ok(f'mẫu {ma}: tiền và món của đơn đúng', not k['tien'] and not k['mon_la'], (k['tien'], k['mon_la']))
                ok(f'mẫu {ma}: không lẫn lời của dự án khác', not k['rieng'], k['rieng'])
                ok(f'mẫu {ma}: có khách thật thì hết nút tạo mẫu', not k['nut'] and not k['nut_sau'])
            ok(f'mẫu {ma}: bán lẻ có khách thật thì không nhập được; Dịch vụ chưa ai làm gì thì còn nhập được', k['khi_that'] == (200 if dv else 409), k['khi_that'])
            ok(f'mẫu {ma}: xóa giữ dữ liệu thật, gỡ tên người mẫu', k['giu_that'] == [2 if ma == 'dv' else 1, 1], k['giu_that'])
            ok(f'mẫu {ma}: xóa không sót dòng nào', not k['sot'], k['sot'])
            if ma == 'nganh':
                ok('mẫu nganh: dùng đúng hàng mẫu đã khai, ghi rõ là mẫu', k['hang'] == ['Áo thun (mẫu)', 'Quần dài (mẫu)'], k['hang'])
            if ma == 'it':
                ok('mẫu it: ô hồ sơ tự khai có giá trị', all(n > 1 for x, n in k['o'].items() if x != 'o_n'), k['o'])
    finally:
        shutil.rmtree(tam, ignore_errors=True)
