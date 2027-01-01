"""Chấm phần AI đọc hội thoại bằng việc thật xảy ra sau đó: đơn thật khách chốt, giá trong danh mục, số lượt hỏng. Không gọi AI, không tốn tiền.

Chỉ tính lần đọc có TRƯỚC khi đơn lên: đọc sau khi đã có đơn thì không phải là đoán. Mỗi đơn so với một lần đọc gần nhất trước nó.
chat_ai chỉ giữ lần đọc cuối của mỗi hội thoại, nên từ bản này mỗi lần đọc ghi thêm một dòng vào chat_cham: chỉ có mã hàng, màu, size theo danh mục, số lượng và mức,
không có chữ nào của khách, của cửa hàng hay của câu soạn. Phần món dùng được cả lần đọc cũ còn trong chat_ai; phần mức và giá chỉ tính từ khi có bảng này.
Câu soạn so với tin nhân viên thật sự gửi: lấy nguyên kết quả ai_soan.py đã xét, cùng ngưỡng mẫu với phần đó để hai chỗ trên màn không nói khác nhau.
"""
import datetime as dt
import json
import re
import unicodedata

from .. import core, hang
from ..core import rows
from ..doanh_so import CHUA_LEN
from . import ai_soan, pk_chat as ch

DU = 10    # ít mẫu hơn thì ghi chưa đủ số
HAN = 7    # ngày: khách lên đơn trong khoảng này sau lần đọc thì tính là đã mua (đề xuất)

# dot: lần hỏi bắt đầu lúc nào. mon: [[mã, màu, size, số lượng]]. mon_la: số món AI nêu mà không khớp mã nào. gia: số tiền trong câu soạn: 0 không có, 1 khớp hết, 2 có số không khớp, 3 chỉ nhắc số do khách nói
core.SCHEMA += """
CREATE TABLE IF NOT EXISTS chat_cham(hoi_id TEXT NOT NULL, luc TEXT NOT NULL, den_luc TEXT NOT NULL, model TEXT NOT NULL DEFAULT '', dot TEXT NOT NULL DEFAULT '', muc TEXT NOT NULL DEFAULT '', chot INTEGER NOT NULL DEFAULT 0,
  mon TEXT NOT NULL DEFAULT '[]', mon_la INTEGER NOT NULL DEFAULT 0, gia INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(hoi_id, luc)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS i_chat_cham ON chat_cham(luc);
"""

_TIEN = re.compile(r'(?<![\w.,])(?:(\d+)\s*(?:tr|triệu)(\d{1,3})?|(\d{1,3}(?:[., ]\d{3})+|\d+(?:[.,]\d+)?)\s*(nghìn|ngàn|k|đồng|vnđ|vnd|đ)?)(?!\w)')
_TRUOC_GIA = re.compile(r'(?:giá|tổng|chỉ|còn|hết)(?: là| chỉ| còn)?\s*$')
_DON_VI = re.compile(r'\s*(?:bộ|cái|chiếc|kg|kí|ký|cân|cm|mẫu|màu|size|ngày|tuổi|tháng|món|hộp|chai|%|phút|giờ)')


# ---------- Giá nêu trong câu soạn ----------
def tien(chu):
    """Các số tiền đọc được: 289.000đ, 289k, 289 nghìn, 1tr2, giá 289."""
    chu, ra = unicodedata.normalize('NFC', chu or '').lower(), []
    for m in _TIEN.finditer(chu):
        if m[1]:
            ra.append(int(m[1]) * 10**6 + (int(m[2].ljust(3, '0')) * 1000 if m[2] else 0))
            continue
        nhom = re.search(r'[., ]\d{3}(?!\d)', m[3])
        n = int(re.sub(r'\D', '', m[3])) if nhom else float(m[3].replace(',', '.'))
        if m[4] in ('k', 'nghìn', 'ngàn'):
            n *= 1000
        elif not m[4] and n < 10000:  # số trần: chỉ nhận khi đứng sau chữ giá, tổng và không kèm đơn vị khác
            if nhom or n < 10 or not _TRUOC_GIA.search(chu[:m.start()]) or _DON_VI.match(chu, m.end()):
                continue
            n *= 1000 if n < 1000 else 1
        ra.append(round(n))
    return ra


def xet_gia(db, kq, tin):
    """Mã của ô gia. Số được coi là khớp: giá đã duyệt của món đang nói tới nhân 1 tới 5, tổng hai món, tổng các món AI nêu, số cửa hàng đã báo, và các số đó cộng phí cửa hàng đã báo."""
    so = tien(kq['goi_y'])
    if not so:
        return 0
    gia, ma = {s['ma']: s['gia'] for s in hang.danh_muc(db) if s['gia_duyet'] and s['gia']}, ch.ma_ban(db)
    shop, khach = ({n for m in tin if m['ben'] == ben for n in tien(m['chu'])} for ben in ('shop', 'khach'))
    nhac = set(ch.tim_ma(kq['goi_y'], ma)) or {x for m in tin for x in ch.tim_ma(m['chu'], ma)} | {m['ma'] for m in kq['mon'] if m['ma']}
    goc = {gia[m] for m in nhac if m in gia} if nhac else set(gia.values())
    duoc = {n * k for n in goc for k in range(1, 6)} | {a + b for a in goc for b in goc} | {sum(gia.get(m['ma'], 0) * m['so_luong'] for m in kq['mon'])}
    duoc |= shop | {a + b for a in duoc for b in shop}
    la = {n for n in so if n not in duoc}
    return 1 if not la else 3 if la <= khach else 2


# ---------- Ghi một dòng mỗi lần đọc ----------
def ghi(db, hid, kq, tin):
    """Gọi trong cùng lượt ghi, ngay sau khi chat_ai có kết quả và hội thoại đã chấm lại."""
    mon = [[m['ma'], m['mau_sac'], m['size'], m['so_luong']] for m in kq['mon'] if m['ma']]
    db.execute("""INSERT OR REPLACE INTO chat_cham(hoi_id,luc,den_luc,model,dot,muc,chot,mon,mon_la,gia)
        SELECT a.hoi_id,a.luc,a.den_luc,a.model,h.dot_tu,?,?,?,?,? FROM chat_ai a JOIN chat_hoi h ON h.id=a.hoi_id WHERE a.hoi_id=?""",
               (kq['muc'], int(kq['chot']), json.dumps(mon, ensure_ascii=False), len(kq['mon']) - len(mon), xet_gia(db, kq, tin), hid))
    db.execute('DELETE FROM chat_cham WHERE luc<?', (core.cong_ngay(core.hom_nay(), -ch.GIU),))


# ---------- Lấy số thật ----------
def _lan_doc(db):
    """Mọi lần đọc còn giữ, cũ trước. cu: lần đọc trước khi có chat_cham, lấy từ chat_ai."""
    ds = rows(db.execute(f"""SELECT r.*,h.don_id,c.id khach FROM (SELECT hoi_id,luc,den_luc,model,dot,muc,chot,mon,mon_la,0 cu FROM chat_cham
        UNION ALL SELECT a.hoi_id,a.luc,a.den_luc,a.model,'','',0,json_extract(a.kq,'$.mon'),0,1 FROM chat_ai a WHERE a.kq<>'' AND NOT EXISTS(SELECT 1 FROM chat_cham k WHERE k.hoi_id=a.hoi_id AND k.luc=a.luc)) r
        JOIN ({ch.TU}) ON h.id=r.hoi_id ORDER BY r.luc"""))
    for r in ds:
        mon = json.loads(r['mon'] or '[]')
        if r['cu']:
            r['mon_la'] = sum(not m['ma'] for m in mon)
            mon = [[m['ma'], m['mau_sac'], m['size'], m['so_luong']] for m in mon if m['ma']]
        r['mon'] = mon
    return ds


def _don(db, tu):
    """Đơn bán thật của khách có hội thoại AI đã đọc, theo đúng cách nối của màn Tin nhắn: nối thẳng, hoặc cùng số điện thoại."""
    return rows(db.execute(f"""WITH k AS (SELECT hoi_id FROM chat_cham UNION SELECT hoi_id FROM chat_ai WHERE kq<>'')
        SELECT o.id,o.customer_id,o.created,o.so_luong FROM orders o WHERE o.created>=? AND length(o.created)>=16 AND o.loai='Bán' AND o.status<>'Hủy đơn' AND NOT {CHUA_LEN}
        AND (o.customer_id IN(SELECT c.id FROM k JOIN chat_hoi h ON h.id=k.hoi_id JOIN customers c ON c.phone=h.sdt WHERE h.sdt<>'') OR o.id IN(SELECT h.don_id FROM k JOIN chat_hoi h ON h.id=k.hoi_id)) ORDER BY o.created,o.id""", (tu,)))


def _ghep(doc, don):
    """{id đơn: lần đọc gần nhất trước đơn}, và số đơn chỉ có lần đọc sau khi đã lên. Một lần đọc chỉ dùng cho đơn đầu tiên sau nó."""
    theo_khach, theo_don, dung, ra, sau = {}, {}, set(), {}, 0
    for r in doc:
        theo_khach.setdefault(r['khach'], []).append(r)
        theo_don.setdefault(r['don_id'], []).append(r)
    for o in don:
        ds = theo_don.get(o['id']) or theo_khach.get(o['customer_id'], [])
        truoc = [r for r in ds if max(r['luc'], r['den_luc']) < o['created'] <= _het_han(r['luc'])]
        if truoc:
            k = (truoc[-1]['hoi_id'], truoc[-1]['luc'])
            if k not in dung:
                dung.add(k)
                ra[o['id']] = truoc[-1]
        else:
            sau += any(r['luc'] >= o['created'] for r in ds)
    return ra, sau


def _het_han(luc):
    return (dt.datetime.fromisoformat(luc) + dt.timedelta(days=HAN)).isoformat(timespec='seconds')


def _ty(dung, mau, du=DU, **k):
    return {'dung': dung, 'mau': mau, 'du': du, 'ty_le': round(100 * dung / mau, 1) if mau >= du else None, **k}


# ---------- Các số đo ----------
def _so_mon(db, doc, don, tu):
    """Món AI ghi so với món trong đơn thật. Màu, size chỉ so khi cả hai bên đều có ghi."""
    don = [o for o in don if o['created'] >= tu]
    ghep, sau = _ghep(doc, don)
    dong = {}
    for d in db.execute('SELECT order_id,ma,mau_sac,size,so_luong,tang FROM don_dong WHERE order_id IN(SELECT value FROM json_each(?))', (json.dumps(list(ghep)),)):
        dong.setdefault(d['order_id'], []).append(d)
    khoang = [[o['id'], ghep[o['id']]['hoi_id'], ghep[o['id']]['den_luc'], o['created']] for o in don if o['id'] in ghep]
    noi_them = {r[0] for r in db.execute("""SELECT DISTINCT json_extract(j.value,'$[0]') FROM json_each(?) j JOIN chat_tin t ON t.hoi_id=json_extract(j.value,'$[1]')
        AND t.luc>json_extract(j.value,'$[2]') AND t.luc<json_extract(j.value,'$[3]') WHERE t.ben='khach'""", (json.dumps(khoang),))}
    bo, o_, tu_hoi, loai = dict(sau_don=sau, noi_them=0, chua_khop=0, khong_mon=0), {k: [0, 0] for k in ('ma', 'mau_sac', 'size', 'so_luong')}, 0, {}
    for o in don:
        r, ds = ghep.get(o['id']), dong.get(o['id'], [])
        if not r:
            continue
        ly = 'noi_them' if o['id'] in noi_them else 'chua_khop' if not ds or o['so_luong'] > sum(d['so_luong'] for d in ds) else 'khong_mon' if not r['mon'] else ''
        if ly:
            bo[ly] += 1
            continue
        that = [(d['ma'], d['mau_sac'], d['size'], d['so_luong']) for d in ds if not d['tang']]
        dung = not r['mon_la'] and {m[0] for m in r['mon']} == {d[0] for d in that}
        tu_hoi += r['don_id'] == o['id']
        m_ = loai.setdefault(r['model'], [0, 0])
        for x in (o_['ma'], m_):
            x[0] += dung
            x[1] += 1
        for ma in {m[0] for m in r['mon']} & {d[0] for d in that}:
            a, b = ([v for v in ds_ if v[0] == ma] for ds_ in (r['mon'], that))
            for i, k in ((1, 'mau_sac'), (2, 'size')):
                if all(v[i] for v in (*a, *b)):
                    o_[k][0] += {v[i] for v in a} == {v[i] for v in b}
                    o_[k][1] += 1
            o_['so_luong'][0] += sum(v[3] for v in a) == sum(v[3] for v in b)
            o_['so_luong'][1] += 1
    return {**{k: _ty(*v) for k, v in o_.items()}, 'tu_hoi': tu_hoi, 'bo': bo, 'model': [_ty(*v, ma=k) for k, v in sorted(loai.items())]}


def _so_muc(doc, don, tu, den):
    """Mỗi lần hỏi lấy lần đọc cuối khi khách chưa có đơn nào trong lần hỏi đó, đã đủ HAN ngày để biết có mua hay không."""
    cua, cuoi = {}, {}
    for o in don:
        cua.setdefault(o['customer_id'], []).append(o)
    theo_ma = {o['id']: o for o in don}
    for r in doc:
        if r['cu'] or not r['dot']:
            continue
        r['mua'] = sorted({o['created'] for o in (*cua.get(r['khach'], ()), *([theo_ma[r['don_id']]] if r['don_id'] in theo_ma else ())) if o['created'] >= r['dot']})
        if not any(c <= r['luc'] for c in r['mua']):
            cuoi[r['hoi_id'], r['dot']] = r
    dem = {k: [0, 0] for k in (*('nong', 'am', 'nguoi'), 'chot')}
    for r in cuoi.values():
        if tu <= r['luc'] < den:
            for k in (r['muc'], *(('chot',) if r['chot'] else ())):
                dem[k][0] += any(c <= _het_han(r['luc']) for c in r['mua'])
                dem[k][1] += 1
    return {'tu': tu, 'den': core.cong_ngay(den, -1), **{k: _ty(*v) for k, v in dem.items()}}


def so_cham(db, ngay):
    """Số đo trong `ngay` ngày gần nhất. ty_le là None khi ít hơn DU mẫu."""
    nay = core.hom_nay()
    tu = core.cong_ngay(nay, 1 - ngay)
    doc, don = _lan_doc(db), _don(db, core.cong_ngay(nay, -ch.GIU - HAN))
    gia = {r[0]: r[1] for r in db.execute('SELECT gia,COUNT(*) FROM chat_cham WHERE luc>=? GROUP BY gia', (tu,))}
    soan = {r[0]: r[1] for r in db.execute('SELECT kq,COUNT(*) FROM chat_soan WHERE luc>=? GROUP BY kq', (tu,))}
    dung = soan.get('nguyen', 0) + soan.get('sua', 0)
    lan, loi = db.execute('SELECT COALESCE(SUM(lan),0),COALESCE(SUM(loi),0) FROM chat_ai_ngay WHERE ngay>=?', (tu,)).fetchone()
    return {'ngay': ngay, 'tu': tu, 'du': DU, 'han': HAN, 'ghi_tu': (db.execute('SELECT MIN(luc) FROM chat_cham').fetchone()[0] or '')[:10],
            'mon': _so_mon(db, doc, don, tu), 'muc': _so_muc(doc, don, core.cong_ngay(tu, -HAN), core.cong_ngay(nay, 1 - HAN)),
            'soan': _ty(dung, dung + soan.get('bo', 0), ai_soan.DU_CAU),
            'gia': _ty(gia.get(1, 0), gia.get(1, 0) + gia.get(2, 0), khach_noi=gia.get(3, 0)), 'hong': _ty(loi, lan)}
