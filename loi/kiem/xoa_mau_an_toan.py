"""Nút xóa dữ liệu mẫu: 200 khách thật lẫn 20 khách mẫu thì xóa xong còn đúng 200, dòng thật không đổi một chữ. Sao lưu hỏng, mất điện giữa chừng, suýt mất dòng thật thì kho y nguyên."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GOC = os.path.dirname(ROOT)
MA = r"""import sys, json, os, sqlite3; sys.path.insert(0, sys.argv[1])
from crm import core, du_an, mau_kho, media_bo_mau, noi_bo, page_so, sao_luu
du_an.nap_api()
viec, nay, kq = sys.argv[2], core.hom_nay(), {}
BO = ('nhat_ky', 'nhip_bang', 'so_cho', 'so_dau', 'don_nhom', 'don_so', 'don_tim', 'settings', 'page_so', 'khach_so', 'khach_mon')
def chup(db):
    return {b: [list(r) for r in db.execute(f'SELECT * FROM "{b}"')] for (b,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite%' AND sql NOT LIKE 'CREATE VIRTUAL%'").fetchall() if b not in BO}
def khach(db, i, mau, nv):
    c = core.chen(db, 'customers', dict(name=f'Khách {i}' + ' (mẫu)' * mau, phone=f"{'000000' if mau else '090000'}{i:04d}", owner_id=nv, mau=mau, created=nay, updated=nay))
    o = core.chen(db, 'orders', dict(customer_id=c, user_id=nv, subtotal=i, total=i, receiver='x', phone='0000000001' if mau else '0900000001', address='x', pay='COD', eta=nay, created=nay))
    core.chen(db, 'don_dong', dict(order_id=o, ma='x', so_luong=1, gia=i))
    core.chen(db, 'activities', dict(customer_id=c, user_id=nv, type='lien_he', content='x', created=nay))
    core.chen(db, 'tasks', dict(customer_id=c, owner_id=nv, due=nay, kind='goi', title='x', created=nay))
    return c
with core.LOCK:
    db = core.db()
    if viec == 'dung':
        that, m1, m2 = (core.chen(db, 'users', dict(name=n, role='sale', mau=m)) for n, m in (('Người thật', 0), ('Mẫu một', 1), ('Mẫu hai', 1)))
        for i in range(220):
            khach(db, i, int(i % 11 == 5), m1 if i % 11 == 5 else that)
        db.commit()
    elif viec == 'giu':  # khách thật do nhân viên mẫu giữ, phiếu chấm thật của nhân viên mẫu
        m1, m2 = (r[0] for r in db.execute('SELECT id FROM users WHERE mau=1 ORDER BY id'))
        a = khach(db, 900, 0, m1)
        core.chen(db, 'scores', dict(user_id=m2, call_date=nay, created=nay)); db.commit()
        kq = [a, m2, mau_kho.se_xoa(db)]
    elif viec == 'hoa_that':  # ba khách mẫu đã thành khách thật: đổi số; bỏ chữ (mẫu); để nguyên nhưng có người lên đơn
        a, b, c = (r[0] for r in db.execute('SELECT id FROM customers WHERE mau=1 ORDER BY id LIMIT 3'))
        db.execute("UPDATE customers SET name='Khách đổi số', phone='0911222333' WHERE id=?", (a,)); db.execute("UPDATE customers SET name='Khách đổi tên' WHERE id=?", (b,))
        don = [core.chen(db, 'orders', dict(customer_id=k, subtotal=5, total=5, receiver='x', phone=p, address='x', pay='COD', eta=nay, created=nay, ma_gui=f'gui-{k}')) for k, p in ((a, '0911222333'), (c, '0000000003'))]
        db.commit()
        kq = [[a, b, c], don, mau_kho.se_xoa(db)]
    elif viec == 'chup':
        mau = lambda b, d: [x for x in d if b not in ('users', 'customers') or not x[CO[b]]]
        CO = {b: [r[1] for r in db.execute(f'PRAGMA table_info({b})')].index('mau') for b in ('users', 'customers')}
        kq = chup(db)
        k = {r[0] for r in db.execute('SELECT id FROM customers WHERE mau=1')}; o = {r[0] for r in db.execute('SELECT id FROM orders WHERE customer_id IN(SELECT id FROM customers WHERE mau=1)')}
        cot = lambda b: [r[1] for r in db.execute(f'PRAGMA table_info("{b}")')]
        r = {}
        for b, ds in kq.items():
            c = cot(b); ds = mau(b, ds)
            r[b] = [x for x in ds if not ('customer_id' in c and x[c.index('customer_id')] in k) and not ('order_id' in c and x[c.index('order_id')] in o)]
        kq = {'het': kq, 'that': r}
    else:
        def hong(*a): raise OSError('thử: hết chỗ trống')
        def mat(db): db.execute('DELETE FROM customers WHERE id=(SELECT MIN(id) FROM customers WHERE mau=0)')
        if viec == 'sao_hong': sao_luu.tao = hong
        if viec == 'ban_hong': sao_luu.doc_ban_sao = lambda f: dict(tot=False, tai_khoan=0, khach=0, don=0)
        if viec == 'ban_thieu': cu = sao_luu.doc_ban_sao; sao_luu.doc_ban_sao = lambda f: {**cu(f), 'khach': 219}
        if viec == 'mat_dong': media_bo_mau.xoa = mat
        if viec == 'mat_dien': page_so.bo_mau = lambda db: os._exit(9)
        try: kq = noi_bo.DUONG['POST', '/noi-bo/mau/xoa'](db, {}, {})
        except core.Loi as e: kq = {'loi': e.msg, 'code': e.code}
        db.commit()
        kq['nk'] = [r[0] for r in db.execute("SELECT chi_tiet FROM nhat_ky WHERE viec LIKE 'Xóa dữ liệu mẫu%'")]
        kq['ban'] = {f: sao_luu.doc_ban_sao(os.path.join(sao_luu.thu_muc(), f)) for f in os.listdir(sao_luu.thu_muc()) if f.startswith('truoc-xoa-mau')} if 'loi' not in kq else os.listdir(sao_luu.thu_muc())
        kq['xoa_luc'] = noi_bo.DUONG['GET', '/noi-bo/so-ngay'](db, {}, {'tu': nay, 'den': nay}).get('mau_xoa_luc')
print('KQ' + json.dumps(kq, ensure_ascii=False, default=str))"""


def kiem(t):
    ok, tam = t.ok, tempfile.mkdtemp(prefix='xoa-mau-')
    da, db = os.path.join(tam, 'thu'), os.path.join(tam, 'kho', 'thu.db')

    def chay(viec):
        p = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', MA, ROOT, viec], capture_output=True, text=True, encoding='utf-8', timeout=120, env={**os.environ, 'CRM_DU_AN': da, 'CRM_DB': db})
        dong = next((d for d in p.stdout.splitlines() if d.startswith('KQ')), None)
        if viec != 'mat_dien' and dong is None:
            raise RuntimeError(p.stderr[-1500:])
        return p.returncode if dong is None else json.loads(dong[2:])
    try:
        shutil.copytree(os.path.join(GOC, 'du_an', '_mau'), da)
        os.makedirs(os.path.dirname(db))
        chay('dung')
        dau = chay('chup')
        ok('kho thử có 200 khách thật, 20 khách mẫu', (len(dau['that']['customers']), len(dau['het']['customers'])) == (200, 220))
        for viec, ten, ma in (('sao_hong', 'sao lưu lỗi', 503), ('ban_hong', 'bản sao không mở được', 503), ('ban_thieu', 'bản sao thiếu khách', 503), ('mat_dong', 'suýt xóa nhầm một khách thật', 500)):
            kq = chay(viec)
            ok(f'{ten}: không xóa dòng nào, báo câu dễ hiểu', kq.get('code') == ma and 'chưa xóa gì' in kq['loi'] and chay('chup')['het'] == dau['het'] and not kq['nk'] and not kq['xoa_luc'], kq)
            if ma == 503:
                ok(f'{ten}: không để lại bản sao hỏng', not [f for f in kq['ban'] if f.startswith('truoc-xoa-mau')], kq['ban'])
        ok('mất điện giữa chừng: mở lại thấy kho y nguyên', chay('mat_dien') == 9 and chay('chup')['het'] == dau['het'])

        luu = os.path.join(tam, 'kho2')
        shutil.copytree(os.path.dirname(db), luu)
        kq, sau = chay('xoa'), chay('chup')
        ok('xóa đúng 20 khách, 20 đơn, 2 nhân viên mẫu', (kq['khach'], kq['don'], kq['nv'], kq['giu'], kq['ve_chua_giao']) == (20, 20, 2, [], 0), kq)
        ok('còn đúng 200 khách, mọi bảng thật giống hệt từng chữ', len(sau['het']['customers']) == 200 and sau['het'] == dau['that'], [b for b in sau['het'] if sau['het'][b] != dau['that'][b]])
        ban = kq['ban'].get(kq['ban_sao']) or {}
        ok('bản sao trước khi xóa mở được, đủ 220 khách', ban.get('tot') and (ban['khach'], ban['don']) == (220, 220), kq['ban'])
        nk = kq['nk'][0]
        ok('nhật ký có số từng loại và tên bản sao, không có tên khách', len(kq['nk']) == 1 and '20 khách, 20 đơn, 2 nhân viên' in nk and kq['ban_sao'] in nk and 'Khách ' not in nk and 'Mẫu một' not in nk, nk)
        ok('Trung tâm biết lúc vừa xóa để lấy lại số', bool(kq['xoa_luc']))
        kq2 = chay('xoa')
        ok('bấm lần hai: không xóa gì, không thêm bản sao', kq2['khach'] == 0 and kq2['ban'] == kq['ban'] and chay('chup')['het'] == sau['het'], kq2)

        shutil.rmtree(os.path.dirname(db))
        shutil.move(luu, os.path.dirname(db))
        goc = os.path.join(tam, 'kho3')
        shutil.copytree(os.path.dirname(db), goc)
        ba, don, se = chay('hoa_that')
        kq, sau = chay('xoa'), chay('chup')
        ok('khách mẫu đã thành khách thật: hộp xác nhận nói giữ 3, không đếm là giả', (se['khach'], se['don'], se['giu_khach'], se['that']) == (17, 20, 3, 200), se)
        ok('xóa xong còn đủ 3 khách đó và 2 đơn người lên, đơn mẫu cũ của họ không thành đơn thật', len(sau['that']['customers']) == 203 and set(ba) <= {x[0] for x in sau['that']['customers']} and len(sau['that']['orders']) == 202
           and set(don) <= {x[0] for x in sau['that']['orders']} and (kq['khach'], kq['don'], kq['giu_khach']) == (17, 20, 3) and 'Giữ 3 khách mẫu' in kq['nk'][0], kq)
        shutil.rmtree(os.path.dirname(db))
        shutil.move(goc, os.path.dirname(db))
        k, m2, se = chay('giu')
        ok('hộp xác nhận: đếm đủ khách, đơn, nhân viên sẽ xóa, khách thật về mục chưa giao', (se['khach'], se['don'], se['nv'], se['that'], se['ve_chua_giao'], se['giu']) == (20, 20, 1, 201, 1, 1), se)
        kq, sau = chay('xoa'), chay('chup')
        c = [x for x in sau['het']['customers'] if x[0] == k]
        ok('khách thật do nhân viên mẫu giữ: còn nguyên, chưa ai phụ trách', len(sau['het']['customers']) == 201 and c and kq['ve_chua_giao'] == 1 and '1 khách thật về mục chưa giao' in kq['nk'][0], kq)
        ok('phiếu chấm thật của nhân viên mẫu còn nguyên, người được giữ lại', len(sau['het']['scores']) == 1 and kq['giu'] == [m2] and m2 in [u[0] for u in sau['that']['users']] and str(m2) in kq['nk'][0], kq)
    finally:
        shutil.rmtree(tam, ignore_errors=True)
