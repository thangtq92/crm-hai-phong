"""Tạo, đếm, xóa sạch dữ liệu mẫu. Nội dung mẫu ở Luat.mau. Màn Cài đặt (api_mau.py) và Trung tâm (noi_bo.py) cùng dùng."""
import contextlib
import datetime as dt
import logging
import os
import shutil
import sqlite3

from . import don_chan, du_an, media_bo_mau, page_so, rules, sao_luu  # noqa: F401  don_chan: để bảng của nó có trước khi xóa mẫu
from .core import LOCK, Loi, bay_gio, nhat_ky
from .luat import Luat
from .nguon import cau_hinh


def _co(db):
    return db.execute('SELECT (SELECT COUNT(*) FROM customers WHERE mau=1) so, (SELECT COUNT(*) FROM users WHERE mau=1) nv, '
                      '(SELECT COUNT(*) FROM scores WHERE mau=1) ph').fetchone()


def co_that(db):
    return bool(db.execute('SELECT 1 FROM customers WHERE mau=0 LIMIT 1').fetchone())


def _tao_duoc(db):
    """Đã có khách thật, đang lấy đơn thật từ nơi bán, hoặc đã chạy thật, thì không tạo mẫu nữa: hai thứ trộn vào nhau là số sai.
    Dự án Dịch vụ chỉ nạp mẫu lúc mới tạo, từ Trung tâm (tao_moi)."""
    if du_an.DV or co_that(db) or any(cau_hinh(db, k).get('bat') for k in du_an.D['ket_noi']):
        return False
    if type(du_an.luat()).mau is not Luat.mau:
        return True
    return not du_an.D['ket_noi']


def tao_moi(db, nguoi):
    """Trung tâm gọi ngay sau khi tạo dự án có chọn dữ liệu mẫu. Trả số khách hoặc số hạng mục mẫu."""
    if any(_co(db)) or not (_tao_duoc(db) if not du_an.DV else not db.execute('SELECT 1 FROM dv_buoc').fetchone()):
        raise Loi('Dự án này đã có dữ liệu nên không nhập mẫu được', 409)
    return du_an.luat().mau(db, nguoi)


def dem(db):
    r = _co(db)
    return {**({'hang_muc': db.execute('SELECT COUNT(*) FROM dv_hm WHERE mau=1 AND bo=0').fetchone()[0]} if du_an.DV else {}), 'khach': r['so'], 'nv': r['nv'], 'phieu': r['ph'], 'don': db.execute('SELECT COUNT(*) FROM orders WHERE customer_id IN(SELECT id FROM customers WHERE mau=1)').fetchone()[0],
            'that': db.execute('SELECT COUNT(*) FROM customers WHERE mau=0').fetchone()[0]}


XOA_LUC = 'mau_xoa_luc'  # settings: lần xóa mẫu gần nhất, Trung tâm thấy mới hơn lượt lấy đủ của mình thì lấy lại mọi số (gom.py)
GUI_LAI = 'CRM chưa xóa gì, dữ liệu còn nguyên.'


# Khách mẫu đã thành khách thật: có người đổi số (mẫu luôn là 000000...), bỏ chữ (mẫu), hoặc lên đơn. Đơn mẫu không có mã gửi, mã nơi bán, và giữ số 000000
DON_NGUOI = "(o.ma_gui IS NOT NULL OR o.ma_ngoai<>'' OR o.phone NOT LIKE '000000%')"
KHACH_NGUOI = f"(c.phone NOT LIKE '000000%' OR c.name NOT LIKE '%(mẫu)%' OR EXISTS(SELECT 1 FROM orders o WHERE o.customer_id=c.id AND {DON_NGUOI}))"
KHACH_MAU = f'(SELECT c.id FROM customers c WHERE c.mau=1 AND NOT {KHACH_NGUOI})'


def _bo_lich_su_mau(db, kh):
    """Khách được giữ không mang theo lượt gọi, việc, sự cố, trạng thái bịa: bỏ mọi dòng có từ trước lúc tạo mẫu xong, phần người ghi sau đó còn nguyên.
    Lúc tạo mẫu xong lấy ở bài, camp mẫu (ghi cuối cùng, mau_bo._marketing). Kho không có mốc đó thì không xóa gì, thà thừa còn hơn mất chữ người ghi."""
    if not kh or not db.execute("SELECT 1 FROM sqlite_master WHERE name='mkt_camp'").fetchone():
        return
    moc = db.execute('SELECT MIN(created) FROM (SELECT created FROM mkt_camp WHERE mau=1 UNION ALL SELECT created FROM mkt_bai WHERE mau=1)').fetchone()[0]
    if not moc:
        return
    for i in kh:
        for bang in ('activities', 'tasks', 'incidents', 'xin_giam', 'nhat_ky'):
            db.execute(f'DELETE FROM {bang} WHERE customer_id=? AND created<=?', (i, moc))
        dau = db.execute('SELECT MIN(created) FROM (SELECT created FROM orders WHERE customer_id=? UNION ALL SELECT created FROM activities WHERE customer_id=? UNION ALL SELECT created FROM nhat_ky WHERE customer_id=?)', (i, i, i)).fetchone()[0]
        db.execute('UPDATE customers SET created=COALESCE(?,updated) WHERE id=?', (dau, i))
        if not db.execute("SELECT 1 FROM orders WHERE customer_id=? UNION ALL SELECT 1 FROM activities WHERE customer_id=? AND type<>'he_thong'", (i, i)).fetchone():
            db.execute("UPDATE customers SET status='Data mới', miss_count=0, tu_van_dau='', lost_reason='' WHERE id=?", (i,))
        c = dict(db.execute('SELECT * FROM customers WHERE id=?', (i,)).fetchone())
        rules.giu_lich(db, c, 'Quyết định bước tiếp với khách')


def _giu_khach(db):
    """Khách mẫu người dùng đã biến thành khách thật thì gỡ dấu mẫu để giữ lại cùng đơn người lên. Đơn, lượt gọi, việc mẫu cũ của khách đó vẫn xóa, để không thành số thật. Trả (số khách giữ, số đơn mẫu đã xóa)."""
    kh = [r[0] for r in db.execute(f'SELECT c.id FROM customers c WHERE c.mau=1 AND {KHACH_NGUOI}')]
    don = [r[0] for i in kh for r in db.execute(f'SELECT o.id FROM orders o WHERE o.customer_id=? AND NOT {DON_NGUOI}', (i,))]
    for bang in ('don_dong', 'don_xl', 'don_goi', 'don_chan', 'tasks'):
        db.executemany(f'DELETE FROM {bang} WHERE order_id=?', [(i,) for i in don])
    db.executemany('DELETE FROM orders WHERE id=?', [(i,) for i in don])
    _bo_lich_su_mau(db, kh)
    db.executemany('UPDATE customers SET mau=0 WHERE id=?', [(i,) for i in kh])
    return len(kh), len(don)


def _dang_dung(db):
    """Nhân viên mẫu đứng tên phiếu chấm thật, phiếu xin giảm hay phiếu bàn giao của khách thật. Các phiếu đó không để trống tên được, xóa người là phải xóa phiếu thật, nên giữ người lại."""
    if du_an.DV:
        return []
    that = f'(customer_id IS NULL OR customer_id NOT IN{KHACH_MAU})'
    return [r[0] for r in db.execute(f"""SELECT id FROM users WHERE mau=1 AND id IN(SELECT user_id FROM scores WHERE mau=0 UNION SELECT user_id FROM xin_giam WHERE {that}
        UNION SELECT giao_id FROM ban_giao WHERE id IN(SELECT phieu_id FROM ban_giao_muc WHERE {that}) UNION SELECT nhan_id FROM ban_giao WHERE id IN(SELECT phieu_id FROM ban_giao_muc WHERE {that}))""")]


def se_xoa(db):
    """Những gì hộp xác nhận phải nói: số sẽ xóa từng loại, số khách thật sẽ về mục chưa giao, số nhân viên mẫu được giữ vì đang đứng tên phiếu thật."""
    giu = len(_dang_dung(db))
    kq = dem(db)
    giu_kh, don = db.execute(f'''SELECT (SELECT COUNT(*) FROM customers c WHERE c.mau=1 AND {KHACH_NGUOI}),
        (SELECT COUNT(*) FROM orders o WHERE o.customer_id IN(SELECT id FROM customers WHERE mau=1) AND NOT {DON_NGUOI})''').fetchone()
    return kq | {'khach': kq['khach'] - giu_kh, 'don': don, 'giu_khach': giu_kh, 'nv': kq['nv'] - giu, 'giu': giu, 've_chua_giao': db.execute(f'SELECT COUNT(*) FROM customers c WHERE (c.mau=0 OR {KHACH_NGUOI}) AND c.owner_id IN(SELECT id FROM users WHERE mau=1)').fetchone()[0]}


def _dem_that(db):
    """{bảng: số dòng thật}: dòng mau=0, và dòng không thuộc khách mẫu, đơn mẫu. don_so, don_tim là sổ tính lại từ đơn nên không đếm."""
    kh, kq = 'SELECT id FROM customers WHERE mau=1', {}
    for (bang,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND sql NOT LIKE 'CREATE VIRTUAL%' AND name NOT IN('don_so','don_tim')").fetchall():
        cot = {r[1]: r[2] for r in db.execute(f'PRAGMA table_info("{bang}")')}
        dk = [*(['mau=0'] if cot.get('mau') == 'INTEGER' else []), *([f'(customer_id IS NULL OR customer_id NOT IN({kh}))'] if 'customer_id' in cot else []),
              *([f'(order_id IS NULL OR order_id NOT IN(SELECT id FROM orders WHERE customer_id IN({kh})))'] if 'order_id' in cot else [])]
        if dk:
            kq[bang] = db.execute(f'SELECT COUNT(*) FROM "{bang}" WHERE {" AND ".join(dk)}').fetchone()[0]
    return kq


def _ban_sao(db):
    """Sao lưu, chép thành tệp riêng (bản trong ngày sẽ bị lượt sau ghi đè), mở ra đếm lại. Không lành hay thiếu khách, thiếu đơn thì báo lỗi. Trả tên tệp.
    Nhả khóa ghi trong lúc chép để người khác vẫn lưu được."""
    def so():
        return [db.execute(f'SELECT COUNT(*) FROM {b}').fetchone()[0] for b in ('customers', 'orders')]
    truoc, tep = so(), ''
    LOCK.release()
    try:
        ban = sao_luu.tao()
        tep = os.path.join(sao_luu.thu_muc(), f"truoc-xoa-mau-{dt.datetime.now():%Y-%m-%d-%H%M%S}{ban[ban.index('.db'):]}")
        shutil.copyfile(ban, tep + '.tam')
        os.replace(tep + '.tam', tep)
        k = sao_luu.doc_ban_sao(tep)
    except (OSError, sqlite3.Error, ValueError):
        logging.exception('Xóa dữ liệu mẫu: sao lưu không thành công')
        k = {'tot': False}
    finally:
        LOCK.acquire()
    if not k['tot'] or any(k[c] < n for c, n in zip(('khach', 'don'), truoc)):
        with contextlib.suppress(OSError):
            os.remove(tep)
        raise Loi(f'Chưa sao lưu được dữ liệu nên {GUI_LAI} Kiểm tra ổ đĩa còn chỗ trống rồi bấm lại.', 503)
    return os.path.basename(tep)


def xoa_an_toan(db, ai, viec, giu=()):
    """Đường duy nhất để người dùng xóa mẫu: có bản sao lành rồi mới xóa, xóa trọn trong một giao dịch, thiếu một dòng thật là trả lại nguyên trạng. ai: người bấm, viec: tên việc trong nhật ký.
    Trả số đã xóa như xoa_het, thêm ban_sao, giu (mã nhân viên mẫu được giữ vì đang đứng tên phiếu thật), ve_chua_giao."""
    if not any(_co(db)) and not dem(db).get('hang_muc'):
        return dem(db)
    ban = _ban_sao(db)
    try:
        giu_kh, don_bo = _giu_khach(db)  # trước khi đếm dòng thật, để khách vừa giữ cũng được canh
        rieng = _dang_dung(db)
        truoc = _dem_that(db)
        db.executemany('UPDATE users SET mau=0 WHERE id=?', [(i,) for i in {*giu, *rieng}])
        ve = se_xoa(db)['ve_chua_giao']
        so = xoa_het(db)
        so['don'] += don_bo
        sau = _dem_that(db)
        if mat := [b for b, n in truoc.items() if sau.get(b, 0) < n]:
            raise RuntimeError('xóa mẫu làm mất dòng thật ở bảng ' + ', '.join(mat))
        db.execute('INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)', (XOA_LUC, bay_gio()))
        nhat_ky(db, ai, viec, f"{so['khach']} khách, {so['don']} đơn, {so['nv']} nhân viên, {so['phieu']} phiếu chấm" + (f", {so['hang_muc']} hạng mục" if 'hang_muc' in so else '') + f'. Bản sao trước khi xóa: {ban}'
                + (f'. Giữ {giu_kh} khách mẫu đã có người sửa thành khách thật hoặc lên đơn' if giu_kh else '') + (f'. {ve} khách thật về mục chưa giao' if ve else '') + (f". Giữ lại nhân viên mẫu đang đứng tên phiếu thật, mã {', '.join(map(str, rieng))}" if rieng else ''))
        db.commit()
    except Exception:
        db.rollback()
        logging.exception('Xóa dữ liệu mẫu không xong, đã trả lại nguyên trạng')
        raise Loi(f'Xóa dữ liệu mẫu chưa xong. {GUI_LAI} Lỗi đã ghi vào Sổ lỗi.', 500) from None
    return so | {'ban_sao': ban, 'giu': rieng, 'giu_khach': giu_kh, 've_chua_giao': ve}


def xoa_het(db, giu=()):
    """Xóa mọi dữ liệu mẫu, trả số đã xóa, không sao lưu: người dùng bấm thì đi qua xoa_an_toan. giu: mã nhân viên mẫu đang có người thật dùng, chỉ gỡ dấu mẫu."""
    db.executemany('UPDATE users SET mau=0 WHERE id=? AND mau=1', [(i,) for i in giu])
    _giu_khach(db)
    so = dem(db)
    if du_an.DV:
        from . import mau_dich_vu
        mau_dich_vu.xoa(db)
    media_bo_mau.xoa(db)
    kh, nv = '(SELECT id FROM customers WHERE mau=1)', '(SELECT id FROM users WHERE mau=1)'
    db.execute(f'DELETE FROM don_dong WHERE order_id IN(SELECT id FROM orders WHERE customer_id IN {kh})')
    for bang in ('don_xl', 'don_goi', 'don_chan'):  # số đơn mẫu sẽ được dùng lại cho đơn thật
        db.execute(f'DELETE FROM {bang} WHERE order_id IN(SELECT id FROM orders WHERE customer_id IN {kh})')
    for bang in ('activities', 'tasks', 'orders', 'incidents', 'xin_giam', 'ban_giao_muc', 'cho_hang', 'chia_khach'):
        db.execute(f'DELETE FROM {bang} WHERE customer_id IN {kh}')
    db.execute(f'DELETE FROM nhat_ky WHERE customer_id IN {kh}')
    db.execute(f'DELETE FROM xin_giam WHERE user_id IN {nv}')
    db.execute("DELETE FROM chan_so WHERE phone LIKE '000000%' OR phone IN (SELECT phone FROM customers WHERE mau=1) AND phone NOT IN (SELECT phone FROM customers WHERE mau=0)")
    db.execute('DELETE FROM customers WHERE mau=1')
    db.execute(f'DELETE FROM scores WHERE mau=1 OR user_id IN {nv}')
    # Dữ liệu thật từng giao cho nhân viên mẫu: gỡ tên ra. Để lại id cũ thì nhân viên thêm sau có thể trùng id và nhận nhầm
    for bang, cot in (('customers', 'owner_id'), ('tasks', 'owner_id'), ('activities', 'user_id'), ('orders', 'user_id'),
                      ('orders', 'created_by'), ('orders', 'duyet_boi'), ('nhat_ky', 'user_id'),
                      ('incidents', 'user_id'), ('incidents', 'assignee_id'), ('scores', 'reviewer_id'), ('xin_giam', 'reviewer_id'), ('cho_hang', 'user_id'),
                      ('don_goi', 'user_id'), ('don_xl', 'goi_boi'), ('chia_dot', 'user_id')):
        db.execute(f'UPDATE {bang} SET {cot}=NULL WHERE {cot} IN {nv}')
    db.execute(f'UPDATE chia_khach SET owner_id=0 WHERE owner_id IN {nv}')
    db.execute(f'DELETE FROM ban_giao_muc WHERE phieu_id IN(SELECT id FROM ban_giao WHERE giao_id IN {nv} OR nhan_id IN {nv})')
    db.execute(f'DELETE FROM ban_giao WHERE giao_id IN {nv} OR nhan_id IN {nv}')
    db.execute(f'DELETE FROM sessions WHERE user_id IN {nv}')
    db.execute('DELETE FROM users WHERE mau=1')
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='mkt_camp'").fetchone():  # thường do trigger mkt_xoa_mau dọn, nhưng nó chỉ chạy khi có nhân viên mẫu bị xóa
        for cau in ('mkt_dang WHERE bai_id IN(SELECT id FROM mkt_bai WHERE mau=1)', 'mkt_bai WHERE mau=1', 'mkt_chi WHERE camp_id IN(SELECT id FROM mkt_camp WHERE mau=1)', 'mkt_camp WHERE mau=1', 'mkt_nghien_cuu WHERE mau=1'):
            db.execute('DELETE FROM ' + cau)
    if not du_an.DV:
        _xoa_hang_mau(db)
    page_so.bo_mau(db)
    return so


def _xoa_hang_mau(db):
    """Sản phẩm, ưu đãi, kênh do bộ mẫu chung thêm (mau_bo.py). Thứ nào đã đổi tên hoặc đơn thật, bài thật đang dùng thì giữ lại."""
    db.execute("DELETE FROM uu_dai WHERE ten LIKE '%(mẫu)' AND created_by IS NULL")
    db.execute("DELETE FROM san_pham WHERE ma GLOB 'mau-[0-9]' AND ten LIKE '%(mẫu)' AND ma NOT IN(SELECT ma FROM don_dong)")
    db.execute("DELETE FROM mkt_kenh WHERE ten LIKE '%(mẫu)' AND id NOT IN(SELECT kenh_id FROM mkt_dang)")
    db.execute('DELETE FROM mkt_theo_doi WHERE kenh_id NOT IN(SELECT id FROM mkt_kenh)')
