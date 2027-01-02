"""Màn 360 độ của một khách: gom đơn, hội thoại, cuộc gọi, hoàn, mốc chăm về một chỗ, rút ra sở thích và điều khách ngại.
Chỉ đọc dữ liệu đã có trong CRM. Không gọi mạng, không gọi AI; hội thoại nào AI đã đọc sẵn (nguon/ai_chat.py) thì dùng lại kết quả đó.
Mỗi nhận định kèm can_cu: [{loai: tin|goi|don|viec|su_co|ho_so, id, hoi, luc, chu}] để người xem bấm về đúng chỗ gốc. Phần chọn việc nên làm ở khach_360_goi_y.py."""
import json
from collections import Counter

from . import don_pos, du_an, khach_vang as kv, rules
from .core import cong_ngay, hom_nay, one, rows
from .doanh_so import CHUA_LEN, CON_HIEU_LUC
from .khach_360_chu import NGAI, QUAN_TAM, bien_the, che_so, ngai, quan_tam, so_do, tim_mau, tim_size
from .khach_360_goi_y import ba_viec
from .nguon import ai_chat, lay_khoa, pk_chat as ch

TOI_DA_DON, TOI_DA_TIN, TOI_DA_GOI, TOI_DA_HOI = 300, 600, 300, 10
DAI_DOC = 500      # chữ đầu mỗi tin được đọc, tin dài hơn thường là khách dán bài
IT_GIO = 3         # từ 3 lần nhắn, đặt, nghe máy mới nói được khách hay rảnh lúc nào
CAN_CU = 4         # số căn cứ tối đa mỗi nhận định
DONG = 60          # số dòng ở phần Diễn biến


def cc(loai, id_, luc, chu, hoi=None):
    return {'loai': loai, 'id': id_, 'luc': luc or '', 'chu': che_so(chu), **({'hoi': hoi} if hoi else {})}


# ---------- Đọc dữ liệu ----------
def _don(db, cid):
    ds = rows(db.execute(f"""SELECT o.id,o.created,o.delivered,o.closed_at,o.status,o.loai,o.total,o.hang,o.reason,{CHUA_LEN} de_so,o.{CON_HIEU_LUC} con
        FROM orders o WHERE o.customer_id=? ORDER BY o.created DESC,o.id DESC LIMIT ?""", (cid, TOI_DA_DON)))
    theo = {d['id']: d for d in ds}
    for d in ds:
        d['dong'] = []
    for r in rows(db.execute("""SELECT d.order_id,d.ma,COALESCE(NULLIF(s.ngan,''),NULLIF(s.ten,''),d.ma) ten,d.mau_sac,d.size,d.so_luong-d.tra so,d.gia,d.tang FROM don_dong d LEFT JOIN san_pham s ON s.ma=d.ma
            WHERE d.order_id IN(SELECT value FROM json_each(?)) ORDER BY d.id""", (json.dumps(list(theo)),))):
        theo[r['order_id']]['dong'].append(r)
    return ds


CUA_KHACH = "(h.id IN(SELECT id FROM chat_hoi WHERE sdt<>'' AND sdt=?) OR h.don_id IN(SELECT id FROM orders WHERE customer_id=?))"  # hội thoại của một khách, tham số: số điện thoại, mã khách


def lien_ket(h):
    """Địa chỉ mở đúng hội thoại h ở Pancake."""
    return f"https://pancake.vn/{h['page_id']}?c_id={h['id']}"


def hoi_moi(x, c):
    """Hội thoại để nhắn khách c: {id, page, lien_ket}, tin nhắn trước bình luận, mới nhất trước. None khi khách chưa nhắn hoặc hội thoại do người khác giữ."""
    if not ch.co() or not x.co('tin-nhan'):
        return None
    thay, a = ch.thay(x)
    h = one(x.db.execute(f"""SELECT h.id,h.page_id,COALESCE(p.ten,'') page FROM {ch.TU} LEFT JOIN chat_page p ON p.id=h.page_id
        WHERE {CUA_KHACH} AND {thay} ORDER BY h.loai='INBOX' DESC,h.cap_nhat DESC LIMIT 1""", (c['phone'], c['id'], *a)))
    return {'id': h['id'], 'page': h['page'], 'lien_ket': lien_ket(h)} if h else None


def _hoi_thoai(x, c):
    """(các hội thoại người này được xem, số hội thoại của khách do người khác giữ). Cùng phạm vi với màn Tin nhắn khách: ch.thay()."""
    if not ch.co() or not x.co('tin-nhan'):
        return [], 0
    thay, a = ch.thay(x)
    ds = rows(x.db.execute(f"""SELECT h.id,h.page_id,COALESCE(p.ten,'') page,h.loai,h.ten,h.psid<>'' anh,h.goc_luc,h.khach_luc,h.cho_tu,h.dot_tu,h.muc,h.dau,h.the,h.ad_id,{ch.DA_DON} co_don,{ch.CHUA_XONG} mo,
        (SELECT COUNT(*) FROM chat_tin m WHERE m.hoi_id=h.id) so_tin,a.luc ai_luc,a.den_luc,a.kq FROM {ch.TU} LEFT JOIN chat_page p ON p.id=h.page_id LEFT JOIN chat_ai a ON a.hoi_id=h.id
        WHERE {CUA_KHACH} AND {thay} ORDER BY h.cap_nhat DESC LIMIT ?""", (c['phone'], c['id'], *a, TOI_DA_HOI)))
    het = x.db.execute(f'SELECT COUNT(*) FROM {ch.TU} WHERE {CUA_KHACH}', (c['phone'], c['id'])).fetchone()[0]
    con = x.db.execute(f'SELECT COUNT(*) FROM {ch.TU} WHERE {CUA_KHACH} AND {thay}', (c['phone'], c['id'], *a)).fetchone()[0]
    for h in ds:
        k = h.pop('kq')
        h['ai'] = {**json.loads(k), 'luc': h['ai_luc'], 'cu': h['den_luc'] < h['khach_luc']} if k and h['den_luc'] >= h['dot_tu'] else None
        h['dau'], h['the'] = json.loads(h['dau']), [t[1] for t in json.loads(h['the'])]
        h['lien_ket'] = lien_ket(h)
    return ds, het - con


def _tin(db, hoi):
    """Tin khách nhắn, mới nhất trước, và số tin hai bên theo từng ngày."""
    if not hoi:
        return [], []
    ma = json.dumps([h['id'] for h in hoi])
    tin = rows(db.execute("SELECT id,hoi_id,luc,substr(chu,1,?) chu FROM chat_tin WHERE hoi_id IN(SELECT value FROM json_each(?)) AND ben='khach' ORDER BY luc DESC,id DESC LIMIT ?", (DAI_DOC, ma, TOI_DA_TIN)))
    ngay = rows(db.execute("""SELECT hoi_id,MAX(luc) luc,SUM(ben='khach') khach,SUM(ben='shop') shop FROM chat_tin WHERE hoi_id IN(SELECT value FROM json_each(?))
        GROUP BY hoi_id,substr(luc,1,10) ORDER BY 2 DESC LIMIT ?""", (ma, DONG)))
    return tin, ngay


def _goi(db, cid):
    """Lần liên hệ và ghi chú, mới nhất trước. chu: lời sale ghi, đã bỏ tên việc ở đầu; ly_do: lý do chưa mua sale đã chọn."""
    ds = rows(db.execute("SELECT a.id,a.type,a.content,a.result,a.created,u.name nguoi FROM activities a LEFT JOIN users u ON u.id=a.user_id WHERE a.customer_id=? AND a.type IN('lien_he','ghi_chu') ORDER BY a.created DESC,a.id DESC LIMIT ?", (cid, TOI_DA_GOI)))
    for a in ds:
        t = a.pop('content') or ''
        t = t.split('] ', 1)[-1] if t.startswith('[') else t
        a['chu'], _, ly = t.partition('(Lý do: ')
        a['ly_do'], a['kenh'], a['kq'] = ly.rstrip(') '), *((a['result'] or '').split(': ', 1) if ': ' in (a['result'] or '') else ('', a['result'] or ''))
    return ds


# ---------- Rút ra ----------
def _xep(dem, can, them=None):
    return [{'ten': k, 'so': n, 'can_cu': can[k][:CAN_CU], **(them(k) if them else {})} for k, n in sorted(dem.items(), key=lambda t: -t[1])[:5]]


def _so_thich(db, c, don, tin):
    """Màu, size, món, mức giá: đếm theo số món khách giữ lại, cộng số lần khách nhắc trong tin nhắn."""
    mau_co, size_co = bien_the(db)
    ma_co = ch.ma_ban(db)
    kq = {k: (Counter(), {}) for k in ('mau', 'size', 'mon', 'hoi_mon')}

    def them(k, ten, n, can):
        dem, cu = kq[k]
        dem[ten] += n
        cu.setdefault(ten, []).append(can)
    gia, ten_mon, da_mua, voc = [], {}, set(), None
    for d in don:
        if not d['con'] or d['de_so']:
            continue
        for g in d['dong']:
            if g['so'] <= 0 or g['tang']:
                continue
            can = cc('don', d['id'], d['created'], f"{g['ten']} {g['mau_sac']} {g['size']}")
            da_mua.add(g['ma'])
            ten_mon[g['ma']] = g['ten']
            them('mon', g['ma'], g['so'], can)
            for k, v in (('mau', g['mau_sac']), ('size', g['size'])):
                if v:
                    them(k, v, g['so'], can)
            if g['gia'] > 0:
                gia += [g['gia']] * min(g['so'], 50)
    for m in tin:
        can = cc('tin', m['id'], m['luc'], m['chu'], m['hoi_id'])
        for v in tim_mau(m['chu'], mau_co):
            them('mau', v, 1, can)
        for v in tim_size(m['chu'], size_co):
            them('size', v, 1, can)
        for v in ch.tim_ma(m['chu'], ma_co):
            if v not in da_mua:
                them('hoi_mon', v, 1, can)
        if not voc and (v := so_do(m['chu'])):
            voc = {'ten': v, 'can_cu': [can]}
    gia.sort()
    bd = {k: _xep(*v, (lambda m: {'ma': m, 'ten': ten_mon.get(m, m)}) if k in ('mon', 'hoi_mon') else None) for k, v in kq.items()}
    return {**bd, 'so_do': voc, 'gia': {'thap': gia[0], 'cao': gia[-1], 'giua': gia[len(gia) // 2]} if gia else None, 'ngan_sach': c['budget'] or ''}, da_mua


def _gio(don, tin, goi):
    """Khách hay nhắn, đặt, nghe máy lúc nào. hop: buổi nên liên hệ, None khi chưa đủ lần để nói chắc."""
    buoi = [{'ten': t, 'tin': 0, 'don': 0, 'nghe': 0, 'nho': 0} for t in kv.BUOI]

    def them(luc, k):
        if luc[11:13].isdecimal() and luc[11:19] != '00:00:00':  # đơn nạp từ tệp cũ chỉ có ngày
            buoi[kv.buoi(int(luc[11:13]))][k] += 1
    for m in tin:
        them(m['luc'], 'tin')
    for d in don:
        them(d['created'], 'don')
    for a in goi:
        if a['kenh'] == 'Gọi điện':
            them(a['created'], 'nho' if a['kq'] == 'Không nghe máy' else 'nghe')
    diem = [b['tin'] + b['don'] + 2 * b['nghe'] - b['nho'] for b in buoi]
    tong, cao = sum(max(d, 0) for d in diem), max(diem)
    hop = diem.index(cao) if tong >= IT_GIO and cao >= tong * .4 else None
    return {'buoi': buoi, 'hop': buoi[hop]['ten'] if hop is not None else None}


def _ngai(c, tin, goi, don, hoi, mua_cuoi):
    """Điều khách ngại, nhiều và mới lên trước. con: khách nói sau lần mua gần nhất, hoặc chưa mua lần nào."""
    kq = {}

    def them(k, can, con):
        n = kq.setdefault(k, {'khoa': k, 'ten': NGAI[k][0], 'so': 0, 'con': False, 'can_cu': []})
        n['so'] += 1
        n['con'] = n['con'] or con
        n['can_cu'].append(can)
    for m in tin:
        for k in ngai(m['chu']):
            them(k, cc('tin', m['id'], m['luc'], m['chu'], m['hoi_id']), m['luc'] > mua_cuoi)
    for a in goi:
        for k in dict.fromkeys(ngai(a['chu']) + ngai(a['ly_do'])):
            them(k, cc('goi', a['id'], a['created'], a['ly_do'] or a['chu']), a['created'] > mua_cuoi)
    for d in don:
        for k in ngai(d['reason'] or '') if not d['con'] else ():
            them(k, cc('don', d['id'], d['closed_at'] or d['created'], d['reason']), d['created'] > mua_cuoi)
    for h in hoi:
        for k in ngai(h['ai']['ban_khoan'] or '') if h['ai'] else ():
            them(k, cc('tin', '', h['ai']['luc'], h['ai']['ban_khoan'], h['id']), h['den_luc'] > mua_cuoi)
    for o in ('lost_reason', 'concern'):
        for k in ngai(c[o] or ''):
            them(k, cc('ho_so', c['id'], '', c[o]), not mua_cuoi)
    for n in kq.values():
        n['can_cu'] = sorted(n['can_cu'], key=lambda t: t['luc'], reverse=True)[:CAN_CU]
    return sorted(kq.values(), key=lambda n: (not n['con'], -n['so'], list(NGAI).index(n['khoa'])))[:5]


def _quan_tam(tin):
    dem, can = Counter(), {}
    for m in tin:
        for k in quan_tam(m['chu']):
            dem[QUAN_TAM[k][0]] += 1
            can.setdefault(QUAN_TAM[k][0], []).append(cc('tin', m['id'], m['luc'], m['chu'], m['hoi_id']))
    return _xep(dem, can)


def _nhip_mua(mua):
    """Số ngày trung bình giữa hai lần mua đã nhận hàng, None khi mới mua một lần. Đơn đang đi chưa tính, như số đơn đứng cạnh."""
    ngay = sorted({d['created'][:10] for d in mua if d['status'] == 'Giao thành công'})
    return round((kv._ngay(ngay[-1]) - kv._ngay(ngay[0])).days / (len(ngay) - 1)) if len(ngay) > 1 else None


def _so(db, c, mua, hoi, tin, goi, viec):
    """Năm nhóm số đầu màn. Đơn, tin, cuộc gọi đếm bằng SQL trên mọi dòng, vì don, tin, goi chỉ là phần mới nhất."""
    da, tien, tra, huy = db.execute(f"""SELECT COALESCE(SUM(o.loai='Bán' AND o.status='Giao thành công'),0),COALESCE(SUM(o.total*(o.status='Giao thành công')),0),COALESCE(SUM(o.status='Hoàn hàng'),0),
        COALESCE(SUM(o.status='Hủy đơn' AND NOT {CHUA_LEN}),0) FROM orders o WHERE o.customer_id=?""", (c['id'],)).fetchone()
    cuoc, nho = db.execute("""SELECT COUNT(*),COALESCE(SUM(result='Gọi điện: Không nghe máy'),0) FROM activities WHERE customer_id=? AND type='lien_he' AND result LIKE 'Gọi điện: %'""", (c['id'],)).fetchone()
    so_tin = db.execute("SELECT COUNT(*) FROM chat_tin WHERE hoi_id IN(SELECT value FROM json_each(?)) AND ben='khach'", (json.dumps([h['id'] for h in hoi]),)).fetchone()[0] if hoi else 0
    hoan = don_pos.ty_le(db, [c['id']]).get(c['id']) or {}
    nhan, tra = hoan.get('nhan', da), hoan.get('hoan', tra)
    return {'mua': {'don': da, 'tien': tien, 'tb': tien // da if da else 0, 'cuoi': mua[0]['created'] if mua else '', 'nhip': _nhip_mua(mua)},
            'chat': {'hoi': len(hoi), 'tin': so_tin, 'cuoi': tin[0]['luc'] if tin else ''},
            'goi': {'so': cuoc, 'nghe': cuoc - nho, 'cuoi': next((a['created'] for a in goi if a['kenh'] == 'Gọi điện'), '')},
            'hoan': {'nhan': nhan, 'hoan': tra, 'huy': huy, 'tl': don_pos.phan_tram(tra, nhan + tra), 'muc': hoan.get('muc', 0), 'theo_crm': not hoan and nhan + tra > 0},
            'cham': {'xong': sum(v['status'] == 'xong' for v in viec), 'cho': sum(v['status'] == 'cho' for v in viec), 'tre': sum(v['status'] == 'cho' and v['due'] < hom_nay() for v in viec)}}


def _dien_bien(don, ngay_chat, goi, viec, su_co, ten_page):
    """Mọi chuyện đã xảy ra với khách trên một trục thời gian, mới nhất trước. Hội thoại gộp theo ngày."""
    kq = []
    for d in don:
        kq.append({'loai': 'don', 'id': d['id'], 'luc': d['created'], 'ten': 'Để lại số' if d['de_so'] else 'Đặt đơn đổi' if d['loai'] == 'Đổi' else 'Đặt đơn', 'phu': d['hang'], 'tien': d['total']})
        if d['status'] in ('Giao thành công', 'Hoàn hàng', 'Hủy đơn') and not d['de_so']:
            luc = (d['delivered'] if d['status'] == 'Giao thành công' else '') or d['closed_at'] or d['created']
            kq.append({'loai': 'don' if d['status'] == 'Giao thành công' else 'hoan', 'id': d['id'], 'luc': luc, 'ten': {'Giao thành công': 'Đã nhận hàng'}.get(d['status'], d['status']), 'phu': d['reason'] or ''})
    kq += [{'loai': 'tin', 'hoi': n['hoi_id'], 'luc': n['luc'], 'ten': 'Nhắn tin trên Page', 'phu': f"{ten_page.get(n['hoi_id'], '')}: khách {n['khach']} tin, cửa hàng {n['shop']} tin".lstrip(': ')} for n in ngay_chat]
    kq += [{'loai': 'goi' if a['kenh'] == 'Gọi điện' else 'nhan' if a['kenh'] else 'ghi', 'id': a['id'], 'luc': a['created'], 'ten': a['kq'] or 'Ghi chú', 'phu': che_so(a['chu'] or a['ly_do']), 'nguoi': a['nguoi'] or ''} for a in goi]
    kq += [{'loai': 'viec', 'id': v['id'], 'luc': v['done_at'], 'ten': 'Xong việc: ' + v['title'], 'phu': v['result'] or ''} for v in viec if v['status'] == 'xong' and v['done_at'] and v['kind'] in ('cskh', 'follow')]
    kq += [{'loai': 'su_co', 'id': s['id'], 'luc': s['created'], 'ten': 'Báo sự cố', 'phu': che_so(s['description'])} for s in su_co]
    kq.sort(key=lambda d: d['luc'], reverse=True)
    return kq[:DONG]


def xem(x, c):
    """c: dòng customers đã qua rules.lay_khach, tức là người gọi được xem khách này."""
    db, cid = x.db, c['id']
    don, goi = _don(db, cid), _goi(db, cid)
    hoi, an = _hoi_thoai(x, c)
    tin, ngay_chat = _tin(db, hoi)
    viec = rows(db.execute("SELECT id,kind,title,due,gio,status,result,done_at FROM tasks WHERE customer_id=? AND status IN('cho','xong') ORDER BY status='xong',due DESC,id LIMIT 200", (cid,)))
    su_co = rows(db.execute('SELECT id,product,severity,description,status,created FROM incidents WHERE customer_id=? ORDER BY id DESC LIMIT 50', (cid,)))
    mua = [d for d in don if d['loai'] == 'Bán' and d['con'] and not d['de_so']]
    thich, da_mua = _so_thich(db, c, don, tin)
    tu_choi = bool(c['dnc'] or c['consent'] == 'Từ chối' or db.execute('SELECT 1 FROM chan_so WHERE phone=?', (c['phone'],)).fetchone())
    k = {'c': c, 'tu_choi': tu_choi, 'don': don, 'mua': mua, 'hoi': hoi, 'tin': tin, 'goi': goi, 'viec': viec, 'su_co': su_co, 'thich': thich, 'da_mua': da_mua, 'gio': _gio(don, tin, goi),
         'ngai': _ngai(c, tin, goi, don, hoi, mua[0]['created'] if mua else ''), 'so': _so(db, c, mua, hoi, tin, goi, viec),
         'chan': rules.ly_do_chan_ban(db, c), 'nhom': kv.cua_khach(db, c) if du_an.D['ket_noi'] else None}
    cho = sorted((v for v in viec if v['status'] == 'cho'), key=lambda v: (v['due'], v['id']))
    co_ai = bool(hoi) and x.co('ghi') and ai_chat.cai(db)['bat'] and bool(lay_khoa(ai_chat.KHOA))
    page = [r[0] for r in db.execute("SELECT DISTINCT p.page FROM don_pos p JOIN orders o ON o.id=p.order_id WHERE o.customer_id=? AND p.page<>'' LIMIT 5", (cid,))] if don_pos.co() else []
    return {'so': k['so'], 'tu_choi': tu_choi, 'goi_y': ba_viec(db, k, cc), 'thich': thich, 'gio': k['gio'], 'ngai': [{a: b for a, b in n.items() if a != 'khoa'} for n in k['ngai']], 'quan_tam': _quan_tam(tin),
            'moc': [{a: v[a] for a in ('id', 'title', 'due', 'gio')} for v in cho[:4]], 'moc_tong': len(cho), 'dien_bien': _dien_bien(don, ngay_chat, goi, viec, su_co, {h['id']: h['page'] for h in hoi}),
            'hoi': [{**{a: h[a] for a in ('id', 'page', 'loai', 'ten', 'anh', 'goc_luc', 'khach_luc', 'so_tin', 'muc', 'the', 'lien_ket')}, 'anh': bool(h['anh']), 'cho': bool(h['cho_tu'] and h['mo'] and h['loai'] == 'INBOX'),
                     'ai': {a: h['ai'][a] for a in ('tom_tat', 'ban_khoan', 'luc', 'cu')} if h['ai'] else None} for h in hoi],
            'hoi_an': an, 'ai_bat': co_ai, 'page': page, 'link_fb': c['link_fb'], 'tu': cong_ngay(hom_nay(), -ch.GIU) if hoi else ''}
