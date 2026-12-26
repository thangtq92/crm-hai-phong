"""Đánh dấu từng lần liên hệ thuộc nhóm chăm nào, đợt thứ mấy, và đơn hàng đến từ lần chăm nào.

Nhóm (cột activities.nhom):
  M = data mới: trước hôm đó chưa nói chuyện được lần nào, và chưa bị để nguội
  A = đang theo: đã nói chuyện, chưa mua, lần liên hệ trước chưa tới 30 ngày
  B = data nguội: chưa mua, từ 30 ngày trở lên không ai liên hệ (kể cả khách chưa từng nghe máy), nay chăm lại. Giữ nhóm B tới khi mua.
      Lần theo đầu tiên là đợt 1, mỗi lần nguội rồi chăm lại là một đợt mới
  C = khách cũ: đã nhận hàng. Đợt = số đơn đã nhận (đơn đổi hàng không phải một lần mua nên không đếm)
  '' = không tính: đơn đang đi, đang có sự cố, hướng dẫn dùng ngày nhận hàng, khách tự đặt đơn
Lúc ghi thật và lúc dò lại dữ liệu cũ dùng chung các hàm dưới đây, nên hai cách cho cùng kết quả.
"""
import datetime as dt
import json
import re

from .core import MOC_CSKH, MOC_FOLLOW, chen, cong_ngay, one, rows, sua
from .doanh_so import CON_HIEU_LUC, nhap

NGUOI = 30       # đủ số ngày này không liên hệ thì thành data nguội
TINH_DON = 15    # đơn lên trong số ngày này kể từ lần nói chuyện gần nhất thì tính cho lần chăm đó
DA_NOI = "(result LIKE '%: Đã nói chuyện' OR result LIKE '%: Khách hẹn gọi lại')"
BAN = 'da_danh_dau_cham'  # khóa trong bảng settings: dữ liệu cũ đã được dò lại


def _cach(a, b):
    return (dt.date.fromisoformat(b[:10]) - dt.date.fromisoformat(a[:10])).days


def _da_noi(kq):
    return kq.endswith((': Đã nói chuyện', ': Khách hẹn gọi lại'))


def xep_lan(db, cid, luc, viec=None, aid=0, bo_don=0):
    """(nhóm, đợt, số ngày để nguội) của một lần liên hệ vào thời điểm luc. bo_don: đơn vừa chốt trong chính lần này."""
    if db.execute("SELECT 1 FROM incidents WHERE customer_id=? AND created<=? AND (status='Đang xử lý' OR resolved_at>?)", (cid, luc, luc)).fetchone():
        return '', 0, None
    return _xep(luc, viec, db.execute('SELECT status,created,delivered,closed_at,cu,loai FROM orders WHERE customer_id=? AND id<>?', (cid, bo_don)),
                lambda: db.execute("""SELECT created,nhom,dot,nghi,result FROM activities WHERE customer_id=? AND type='lien_he'
                    AND (created<? OR (created=? AND id<?)) ORDER BY created DESC,id DESC""", (cid, luc, luc, aid)).fetchall())


def xep_nhieu(db, ds):
    """xep_lan() cho nhiều việc một lượt: ds = [(mã khách, luc, viec)], trả danh sách cùng thứ tự. Chỉ ba câu truy vấn."""
    kh = json.dumps(sorted({cid for cid, _, _ in ds}))
    su_co, don, lan = {}, {}, {}
    for kho, sql in ((su_co, 'SELECT customer_id,status,created,resolved_at FROM incidents WHERE customer_id IN(SELECT value FROM json_each(?))'),
                     (don, 'SELECT customer_id,status,created,delivered,closed_at,cu,loai FROM orders WHERE customer_id IN(SELECT value FROM json_each(?))'),
                     (lan, """SELECT customer_id,created,nhom,dot,nghi,result FROM activities WHERE type='lien_he'
                         AND customer_id IN(SELECT value FROM json_each(?)) ORDER BY customer_id,created DESC,id DESC""")):
        for r in db.execute(sql, (kh,)) if ds else ():
            kho.setdefault(r['customer_id'], []).append(r)
    return [('', 0, None) if any(s['created'] <= luc and (s['status'] == 'Đang xử lý' or s['resolved_at'] > luc) for s in su_co.get(cid, ()))
            else _xep(luc, viec, don.get(cid, ()), lambda: [r for r in lan.get(cid, ()) if r['created'] < luc]) for cid, luc, viec in ds]


def _xep(luc, viec, don, lay_cu):
    """Phần xét chung. don: các đơn của khách; lay_cu(): các lần liên hệ trước đó, mới nhất trước."""
    ngay, nhan = luc[:10], 0
    for o in don:
        if not o['cu'] and o['created'] > luc:
            continue
        dong = o['status'] in ('Hủy đơn', 'Hoàn hàng')
        xong = o['cu'] or o['closed_at'] <= luc  # vào lúc đó đơn đã được ghi là giao xong, hủy hoặc hoàn chưa
        if o['delivered'] and o['delivered'] <= ngay and xong != dong:
            nhan += o['loai'] == 'Bán'  # gồm cả đơn đã nhận, sau này mới hoàn
        elif dong and xong:
            continue
        else:
            return '', 0, None  # đơn đang đi
    if nhan:
        if viec and viec['kind'] == 'cskh' and viec['milestone'] == 0:
            return '', 0, None
        return 'C', nhan, None
    cu = lay_cu()
    theo = bool(viec and viec['kind'] == 'follow')
    if not cu:
        return ('A', 1, None) if theo else ('M', 0, None)
    truoc = next((r for r in cu if r['nhom'] in ('M', 'A', 'B')), None)
    nghi = _cach(cu[0]['created'], ngay)
    if nghi >= NGUOI:
        return 'B', max(truoc['dot'] if truoc else 0, 1) + 1, nghi
    if truoc and truoc['nhom'] == 'B':
        return 'B', truoc['dot'], truoc['nghi']
    if theo or (truoc and truoc['nhom'] == 'A') or any(_da_noi(r['result']) and r['created'][:10] < ngay for r in cu):
        return 'A', 1, None
    return 'M', 0, None


def danh_dau(db, aid, viec=None, bo_don=0):
    """Gắn nhóm, đợt, mốc cho một dòng liên hệ vừa ghi và cho việc đã làm xong trong lần đó."""
    a = one(db.execute('SELECT customer_id,created FROM activities WHERE id=?', (aid,)))
    nhom, dot, nghi = xep_lan(db, a['customer_id'], a['created'], viec, aid, bo_don)
    moc = viec['milestone'] if viec and viec['kind'] in ('follow', 'cskh') else None
    sua(db, 'activities', aid, dict(nhom=nhom, dot=dot, nghi=nghi, moc=moc))
    if viec and viec.get('id'):
        sua(db, 'tasks', viec['id'], dict(nhom=nhom))


def gan_don(db, oid):
    """Đơn thuộc về lần chăm gần nhất có nói chuyện được, trong TINH_DON ngày và sau đơn trước đó. Không có thì để trống.
    Đơn đổi đi theo lần chăm của đơn gốc, để tiền thu thêm cộng đúng chỗ."""
    o = one(db.execute('SELECT customer_id,created,cu,loai,goc_id FROM orders WHERE id=?', (oid,)))
    if o['cu']:
        return
    if o['loai'] != 'Bán':
        goc = db.execute('SELECT cham_id FROM orders WHERE id=?', (o['goc_id'],)).fetchone()
        return sua(db, 'orders', oid, dict(cham_id=goc['cham_id'] if goc else None))
    truoc = db.execute(f"""SELECT MAX(created) FROM orders WHERE customer_id=? AND id<>? AND created<=? AND id<? AND cu=0 AND loai='Bán'
        AND {CON_HIEU_LUC} AND NOT {nhap('')}""", (o['customer_id'], oid, o['created'], oid)).fetchone()[0] or ''
    a = db.execute(f"""SELECT id FROM activities WHERE customer_id=? AND type='lien_he' AND nhom<>'' AND {DA_NOI} AND created>=? AND created>?
        AND (created<=? OR content LIKE ?) AND id NOT IN(SELECT cham_id FROM orders WHERE customer_id=? AND id<? AND cham_id IS NOT NULL AND loai='Bán'
          AND {CON_HIEU_LUC} AND NOT {nhap('')}) ORDER BY created DESC,id DESC LIMIT 1""",
                   (o['customer_id'], cong_ngay(o['created'], -TINH_DON), truoc, o['created'], f'%Chốt đơn #{oid}', o['customer_id'], oid)).fetchone()
    sua(db, 'orders', oid, dict(cham_id=a['id'] if a else None))


def gan_lai(db, cid):
    """Một đơn vừa bị hủy, hoàn hoặc sống lại: xét lại các đơn còn hiệu lực của khách, để mỗi lần chăm chỉ giữ một đơn."""
    for o in rows(db.execute("SELECT id FROM orders WHERE customer_id=? AND status NOT IN('Hủy đơn','Hoàn hàng') ORDER BY id", (cid,))):
        gan_don(db, o['id'])


def danh_dau_cu(db, chi_mau=False):
    """Dò lại lịch sử theo thứ tự thời gian để gắn dấu cho dữ liệu có từ trước."""
    ten_moc = {**{v: ('follow', k) for k, v in MOC_FOLLOW.items()}, **{v: ('cskh', k) for k, v in MOC_CSKH.items()}}
    kh = [r[0] for r in db.execute('SELECT id FROM customers' + (' WHERE mau=1' if chi_mau else ''))]
    for cid in kh:
        for a in rows(db.execute("SELECT id,content FROM activities WHERE customer_id=? AND type='lien_he' ORDER BY created,id", (cid,))):
            ten = re.match(r'\[(.+?)\] ', a['content'] or '')
            chot = re.fullmatch(r'(?:\[.+?\] )?Chốt đơn #(\d+)', a['content'] or '')
            if chot and not ten:  # khách tự đặt, không phải lần chăm
                sua(db, 'activities', a['id'], dict(nhom='', dot=0, nghi=None, moc=None))
                continue
            loai = ten_moc.get(ten[1]) if ten else None
            danh_dau(db, a['id'], dict(kind=loai[0], milestone=loai[1]) if loai else None, int(chot[1]) if chot else 0)
        for v in rows(db.execute("SELECT id,kind,milestone,done_at,result FROM tasks WHERE customer_id=? AND status='xong' AND done_at IS NOT NULL", (cid,))):
            # Việc xong nhờ chốt đơn: đơn đó sinh ra ngay trong lần này nên không coi là đơn đang đi
            don = v['result'] == 'Chốt đơn' and db.execute('SELECT MAX(id) FROM orders WHERE customer_id=? AND cu=0 AND loai=\'Bán\' AND created<=?', (cid, v['done_at'])).fetchone()[0]
            sua(db, 'tasks', v['id'], dict(nhom=xep_lan(db, cid, v['done_at'], v, bo_don=don or 0)[0]))
        for o in rows(db.execute('SELECT id FROM orders WHERE customer_id=? ORDER BY created,id', (cid,))):
            gan_don(db, o['id'])
    return len(kh)


def nang_cap(db):
    """Chạy lúc mở phần mềm: dữ liệu bản cũ chưa có dấu thì dò lại một lần."""
    if not db.execute('SELECT 1 FROM settings WHERE key=?', (BAN,)).fetchone():
        danh_dau_cu(db)
        chen(db, 'settings', dict(key=BAN, value='1'))
        db.commit()
