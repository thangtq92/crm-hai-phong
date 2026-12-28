"""Sổ tính sẵn: các bảng don_so, khach_so giữ sẵn kết quả phân loại đơn và số liệu từng khách, để màn hình khỏi đọc lại mọi đơn.

Bảng gốc đổi thì trigger ghi số khách vào so_cho. Trước khi lưu (core.KetNoi.commit) máy tính lại đúng các khách đó, cùng một giao dịch,
nên số trong sổ luôn khớp dữ liệu gốc. Phép tính vẫn là các hàm đang dùng ở don_xl, muc_don, khach_vang; sổ chỉ giữ kết quả.
Mã tính, cấu hình dự án đổi thì dấu đổi, lần mở sau tự dựng lại cả sổ. Xóa hết các bảng này cũng không mất dữ liệu."""
import hashlib
import json
import logging
import os

from . import core, don_pos, du_an

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS so_cho(id INTEGER PRIMARY KEY);
CREATE TABLE IF NOT EXISTS so_dau(khoa TEXT PRIMARY KEY, gt TEXT NOT NULL);
"""
LO = 5000  # số khách tính một lượt: đủ lớn để nhanh, đủ nhỏ để không ngốn RAM
PHAN = []  # hàm tinh(db, [khách]) của từng sổ, tự khai vào đây
BANG = ['don_so', 'don_nhom', 'don_tim', 'khach_so', 'khach_mon']  # bảng của các sổ, xóa khi dựng lại. Dự án có sổ riêng thì thêm vào
MA_THEM = []  # tệp mã của sổ riêng
MA_TINH = ('san_so', 'don_so', 'khach_so', 'don_xl', 'don_pos', 'doanh_so', 'muc_don', 'khach_vang', 'ban_do')  # tệp nào đổi thì dựng lại sổ
_CUA_DON = 'SELECT customer_id FROM orders WHERE id={r}.order_id'
# bảng: (các cột làm số trong sổ đổi, câu ra khách của dòng {r}). Cột dự án không có thì bỏ qua
THEO = {
    'orders': ('customer_id status loai total nguon hang page cua_hang user_id created eta paid_at cu pay buoc_giao goc_id receiver phone address ma_vd delivered closed_at',
               'SELECT {r}.customer_id UNION SELECT customer_id FROM orders WHERE id={r}.goc_id'),
    'don_pos': ('order_id quang_cao page_id page utm_nguon nguon the tt_goc gui_luc da_tra cod loi_giao giao_lai hang_tt tinh ly_do_hoan', _CUA_DON),
    'don_xl': ('order_id goi_tt no_hang the kenh di_luc', _CUA_DON),
    'don_dong': ('order_id ma so_luong tra tang', _CUA_DON),
    'customers': ('id name phone source so_don_mua tien_mua hang', 'SELECT {r}.id'),
    'pos_sdt': ('sdt nhan hoan canh_bao', 'SELECT id FROM customers WHERE phone={r}.sdt'),
    'pos_nguon': ('id ten', 'SELECT 0'),  # 0: tên Page đổi, xem _ten_page
}


def them_cot(bang, cot):
    """Dự án cần theo dõi thêm cột của một bảng."""
    cu, cau = THEO[bang]
    THEO[bang] = (f'{cu} {cot}', cau)


def nap():
    """Nạp mọi phần mà cách tính dựa vào, để công cụ nào mở dữ liệu cũng ra cùng một sổ: luật riêng của dự án có thể thêm điều kiện, thêm sổ."""
    du_an.luat()
    if don_pos.co():
        from .nguon import pk_ban, pk_hanh_trinh  # noqa: F401  khai bảng pos_nguon, pos_sdt


def _dau(db):
    """Dấu của cách tính: mã nguồn, cấu hình dự án và cột riêng của dự án."""
    h, goc = hashlib.sha256(), os.path.dirname(__file__)
    for t in [*(os.path.join(goc, t + '.py') for t in MA_TINH), *MA_THEM]:
        with open(t, 'rb') as f:
            h.update(f.read())
    from . import muc_don
    cot = [sorted(r[1] for r in db.execute(f'PRAGMA table_info({b})')) for b in ('orders', 'customers')]
    h.update(json.dumps([du_an.D['nguon'], don_pos.co(), du_an.D.get('ket_noi'), muc_don.MOT_PHAN, sorted(THEO.items()), cot], default=str).encode())
    return h.hexdigest()


def _dau_trigger(db):
    return hashlib.sha256(json.dumps([tuple(r) for r in db.execute("SELECT name, sql FROM sqlite_master WHERE type='trigger' AND name LIKE 'so!_%' ESCAPE '!' ORDER BY name")]).encode()).hexdigest()


def con_du(db):
    """Trigger còn nguyên như lần đặt trước. Thiếu cái nào thì có thể đã có thay đổi mà sổ không biết, phải dựng lại."""
    try:
        r = db.execute("SELECT gt FROM so_dau WHERE khoa='trigger'").fetchone()
    except core.sqlite3.OperationalError:  # dữ liệu đời trước, chưa có sổ
        return False
    return bool(r) and r[0] == _dau_trigger(db)


def dat_trigger(db, tin=True):
    """tin: sổ đang có còn đúng. Không thì bỏ dấu, lát nữa mo() dựng lại."""
    for (t,) in db.execute("SELECT name FROM sqlite_master WHERE type='trigger' AND name LIKE 'so!_%' ESCAPE '!'").fetchall():
        db.execute(f'DROP TRIGGER "{t}"')
    for b, (cot, cua) in THEO.items():
        co = {r[1] for r in db.execute(f'PRAGMA table_info({b})')}
        cot = [c for c in cot.split() if c in co]
        if not cot:
            continue
        for duoi, luc, dong in (('i', 'INSERT', ('NEW',)), ('d', 'DELETE', ('OLD',)), ('u', 'UPDATE OF ' + ','.join(cot), ('NEW', 'OLD'))):
            khac = f"WHEN {' OR '.join(f'OLD.{c} IS NOT NEW.{c}' for c in cot)}" if duoi == 'u' else ''
            nguon = ' UNION '.join(cua.format(r=r) for r in dong)
            # Không dùng OR IGNORE: trong trigger, cách xử lý trùng của câu lệnh gọi nó mới có hiệu lực
            db.execute(f"""CREATE TRIGGER so_{b}_{duoi} AFTER {luc} ON {b} {khac} BEGIN
                INSERT INTO so_cho(id) SELECT DISTINCT k FROM (SELECT customer_id k FROM orders WHERE 0 UNION {nguon}) WHERE k IS NOT NULL AND k NOT IN(SELECT id FROM so_cho); END""")
    db.execute("INSERT OR REPLACE INTO so_dau(khoa,gt) VALUES('trigger',?)", (_dau_trigger(db),))
    if not tin:
        db.execute("DELETE FROM so_dau WHERE khoa='dau'")


def _ten_page(db):
    """Tên nguồn, tên Page ở nơi bán đổi: chọn khách có đơn mang Page đó."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='pos_nguon'").fetchone():
        return
    moi = {str(r[0]): r[1] for r in db.execute('SELECT id, ten FROM pos_nguon')}
    r = db.execute("SELECT gt FROM so_dau WHERE khoa='page'").fetchone()
    cu = json.loads(r[0]) if r else {}
    doi = {m for m in moi.keys() | cu.keys() if moi.get(m) != cu.get(m)}
    if not doi:
        return
    ten = json.dumps([*doi, *{t for m in doi for t in (moi.get(m), cu.get(m)) if t}])
    rieng = ' OR o.page IN(SELECT value FROM json_each(?1))' if 'page' in {r[1] for r in db.execute('PRAGMA table_info(orders)')} else ''
    db.execute(f"""INSERT OR IGNORE INTO so_cho(id) SELECT o.customer_id FROM orders o LEFT JOIN don_pos p ON p.order_id=o.id
        WHERE p.page_id IN(SELECT value FROM json_each(?1)) OR p.page IN(SELECT value FROM json_each(?1)){rieng}""", (ten,))
    db.execute("INSERT INTO so_dau(khoa,gt) VALUES('page',?) ON CONFLICT(khoa) DO UPDATE SET gt=excluded.gt", (json.dumps(moi),))


def lam_moi(db):
    """Tính lại các khách đang chờ, trong giao dịch đang mở của db (kết nối ghi). Trả số khách đã tính."""
    if db.execute('SELECT 1 FROM so_cho WHERE id=0').fetchone():
        _ten_page(db)
        db.execute('DELETE FROM so_cho WHERE id=0')
    n = 0
    while ids := [r[0] for r in db.execute('SELECT id FROM so_cho ORDER BY id LIMIT ?', (LO,))]:
        for tinh in PHAN:
            tinh(db, ids)
        db.execute('DELETE FROM so_cho WHERE id<=?', (ids[-1],))
        n += len(ids)
    return n


def truoc_luu(db):
    """Gọi ngay trước mỗi lần lưu. Sổ tính hỏng thì vẫn lưu được việc của người dùng: khách còn nằm trong so_cho, lượt đọc sau tính lại."""
    try:
        if not db.execute('SELECT 1 FROM so_cho LIMIT 1').fetchone():
            return
    except core.sqlite3.OperationalError:  # tệp chưa qua mo_db
        return
    db.execute('SAVEPOINT so_tinh')
    try:
        lam_moi(db)
    except Exception:
        db.execute('ROLLBACK TO so_tinh')
        logging.exception('Sổ tính sẵn chưa cập nhật được')
    finally:
        db.execute('RELEASE so_tinh')


def mo(db):
    """Gọi khi mở dữ liệu: cách tính đổi thì dựng lại cả sổ, không thì chỉ tính các khách còn chờ."""
    dau = _dau(db)
    r = db.execute("SELECT gt FROM so_dau WHERE khoa='dau'").fetchone()
    if not r or r[0] != dau:
        db.execute('DELETE FROM so_dau')
        for b in (*BANG, 'so_cho'):
            db.execute(f'DELETE FROM {b}')
        dat_trigger(db)
        db.execute('INSERT INTO so_cho(id) SELECT 0 UNION SELECT id FROM customers UNION SELECT customer_id FROM orders WHERE customer_id IS NOT NULL')
        db.execute("INSERT INTO so_dau(khoa,gt) VALUES('dau',?)", (dau,))
    lam_moi(db)
    db.execute('DELETE FROM don_nhom WHERE id NOT IN(SELECT nhom FROM don_so)')  # nhóm không còn đơn nào
    page_so.cap(db)


from . import don_so, khach_so, page_so  # noqa: E402,F401  tự khai vào PHAN, page_so phải đứng sau don_so
