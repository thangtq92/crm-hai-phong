"""Câu sale hay nói ở các hội thoại có đơn chốt, so với hội thoại không chốt. Chỉ đếm và so tỷ lệ, không gọi AI.

Mỗi khách tính một lần. Để không lẫn nhân với quả:
  - chỉ lấy câu gửi trước lúc khách tỏ ý chốt (cho số, địa chỉ, nói lấy hàng) và trước lúc có đơn; luật cắt áp cho cả hai nhóm
  - bỏ câu chỉ có sau khi chốt ("đã lên đơn cho chị"), kể cả khi khách chốt qua điện thoại nên không thấy dấu trong tin
  - bỏ khách đã mua từ trước, khách có đơn hủy, và lần hỏi chưa đủ CHO ngày để biết có chốt hay không
Kết quả chỉ nói câu nào hay đi cùng đơn chốt, không nói câu đó làm khách chốt. Quản lý duyệt câu nào thì câu đó mới vào kịch bản."""
import json
import logging
import re
import threading
from collections import Counter
from math import exp, lgamma

from . import cau_che, core
from .core import Loi, bay_gio, bo_dau, bo_dau_cau, chuoi, cong_ngay, hom_nay, kich_ban, nhat_ky, one, rows
from .doanh_so import CHUA_LEN
from .nguon import pk_chat as ch

CHO = 7           # ngày chờ một lần hỏi ngã ngũ
CAN = 30          # số khách tối thiểu của mỗi nhóm, và của mỗi câu, thì mới kết luận
RIENG = 5         # câu phải có ở ít nhất ngần này khách khác nhau mới được hiện
HON, SAI = 5, .05  # hơn ít nhất 5 điểm phần trăm; tỷ lệ kết luận nhầm chấp nhận
TOI_DA = 30       # câu của đội trong kịch bản
LO = 300          # hội thoại mỗi lần đọc
LOAI = ('hay', 'it', 'khong')

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS cau_chot(khoa TEXT PRIMARY KEY, cau TEXT NOT NULL, khi TEXT NOT NULL, tt TEXT NOT NULL DEFAULT 'duyet', co INTEGER NOT NULL DEFAULT 0, chot INTEGER NOT NULL DEFAULT 0,
  boi INTEGER, luc TEXT NOT NULL);  -- tt: duyet = đang ở kịch bản, bo = đã rút ra
"""

# Câu chỉ nói được khi khách đã đặt, so trên chữ bỏ dấu
SAU_CHOT = ch._CO(r'da (?:len|chot|tao|ghi nhan|nhan|gui|dong|xac nhan|dat)(?: \w+){0,2} (?:don|hang|thong tin|dia chi|sdt|so)', r'(?:len|chot|tao) don(?: \w+){0,3} (?:roi|xong|thanh cong)', 'ma van don', 'van don', 'buu ta', 'shipper',
                  r'cam on(?: \w+){0,4} (?:dat|mua|ung ho|tin tuong)', r'don (?:hang )?cua (?:chi|anh|minh|c|a|co|bac|ban)', r'hang (?:dang|se|sap) (?:giao|ve|den|toi|di)', 'de y (?:dien thoai|may|dt)', 'nghe may giup', r'nhan (?:duoc )?hang (?:roi|chua)')

_DON = f"FROM orders o WHERE o.id IN(SELECT id FROM orders WHERE customer_id=c.id UNION SELECT h.don_id) AND o.loai='Bán' AND NOT {CHUA_LEN}"
_HOI = f"""SELECT h.id,h.ten,h.sdt,h.psid,h.dot_tu,COALESCE(c.name,'') khach,(SELECT MIN(o.created) {_DON} AND o.created>=h.dot_tu AND o.status<>'Hủy đơn') don,
    EXISTS(SELECT 1 {_DON} AND o.created<h.dot_tu AND o.status<>'Hủy đơn') cu,EXISTS(SELECT 1 {_DON} AND o.created>=h.dot_tu AND o.status='Hủy đơn') huy,
    (SELECT GROUP_CONCAT(r,'|') FROM (SELECT DISTINCT o.receiver r {_DON} LIMIT 5)) nhan
  FROM {ch.TU} WHERE h.loai='INBOX' AND h.id IN(SELECT value FROM json_each(?))"""

KHO, _khoa = {}, threading.Lock()  # {ngày: kết quả}
core.NHO_KHAC['cau_chot'] = KHO


# ---------- Đọc và đếm ----------
def y_chot(chu):
    """Khách cho số, cho địa chỉ, hoặc nói lấy hàng mà không phải đang hỏi."""
    t = bo_dau(chu)
    return bool(ch.SDT.search(chu) or ch.la_dia_chi(chu) or ch.CHOT.search(t) and not ch.TU_CHOI.search(t) and not ('?' in chu or ch.HOI_GIA.search(t) or ch.HOI_GIAO.search(t)))


def cau_truoc_chot(tin, don, ten):
    """(tập (khóa, câu) sale gửi trước lúc chốt, những người đã gửi từng khóa, số tin không rõ người gửi). tin xếp cũ tới mới."""
    ra, nguoi, la, co_tin = {}, {}, 0, False
    for m in tin:
        if don and m['luc'] >= don or m['ben'] == 'khach' and y_chot(m['chu']):
            break
        if m['ben'] != 'shop' or not m['chu']:
            continue
        if not m['ten']:  # Page gửi mà không có tên nhân viên: có thể là máy, không nhận
            la += 1
            continue
        co_tin = True
        for s in cau_che.tach(m['chu'], ten):
            k = bo_dau_cau(s)
            if not SAU_CHOT.search(k):
                ra.setdefault(k, s)
                nguoi.setdefault(k, set()).add(m['ten'])
    return ra, nguoi, la, co_tin


def _doc_hoi(tu, den):
    """Từng lần hỏi đã ngã ngũ: (dòng hội thoại, các tin). Đọc từng lô rồi nhả chỗ, không giữ lượt đọc của người khác."""
    with core.doc() as db:
        ids = [r[0] for r in db.execute("SELECT id FROM chat_hoi WHERE loai='INBOX' AND dot_tu>=? AND dot_tu<? ORDER BY id", (tu, den))]
    for i in range(0, len(ids), LO):
        lo = json.dumps(ids[i:i + LO])
        with core.doc() as db:
            hoi = rows(db.execute(_HOI, (lo,)))
            tin = {}
            for t in db.execute("""SELECT t.hoi_id,t.luc,t.ben,t.ten,t.chu FROM chat_hoi h JOIN chat_tin t ON t.hoi_id=h.id AND t.luc>=h.dot_tu
                    WHERE h.id IN(SELECT value FROM json_each(?)) ORDER BY t.hoi_id,t.luc,t.id""", (lo,)):
                tin.setdefault(t[0], []).append(dict(luc=t[1], ben=t[2], ten=t[3], chu=t[4]))
        for h in hoi:
            yield h, tin.get(h['id'], [])


def _p(a, n, k, tong):
    """Khả năng tình cờ có từ a khách chốt trở lên trong n khách nghe câu này, khi cả tong khách có k người chốt (phép thử Fisher một phía)."""
    c = lambda x, y: lgamma(x + 1) - lgamma(y + 1) - lgamma(x - y + 1)
    goc = c(tong, n)
    return min(1.0, sum(exp(c(k, i) + c(tong - k, n - i) - goc) for i in range(max(a, n - tong + k), min(n, k) + 1)))


def so_sanh(khach):
    """khach: [(có chốt, {khóa câu})]. Trả {khóa: {co, chot, tl, tl_khac, loai}} của các câu có ở ít nhất RIENG khách."""
    tong, k = len(khach), sum(c for c, _ in khach)
    co, chot = Counter(), Counter()
    for c, ds in khach:
        co.update(ds)
        if c:
            chot.update(ds)
    du, ra, thu = k >= CAN and tong - k >= CAN, {}, []
    for s, n in co.items():
        if n < RIENG:
            continue
        a, khac = chot[s], tong - n
        ra[s] = dict(co=n, chot=a, tl=round(a / n * 100, 1), tl_khac=round((k - a) / khac * 100, 1) if khac else None, loai='it')
        if du and n >= CAN and khac >= CAN:
            ra[s]['loai'] = 'khong'
            thu.append((_p(a, n, k, tong), s))
    # Thử hàng trăm câu thì thế nào cũng có câu trùng hợp: siết theo Benjamini-Hochberg
    thu.sort()
    qua = max((i for i, (p, _) in enumerate(thu, 1) if p <= SAI * i / len(thu)), default=0)
    for _, s in thu[:qua]:
        if ra[s]['tl'] - ra[s]['tl_khac'] >= HON:
            ra[s]['loai'] = 'hay'
    return ra


def tinh():
    tu, den = cong_ngay(hom_nay(), 1 - ch.GIU), cong_ngay(hom_nay(), -CHO)
    khach, cau, nguoi, bo = {}, {}, {}, Counter()
    for h, tin in _doc_hoi(tu, den):
        if h['cu'] or h['huy'] and not h['don']:
            bo['cu' if h['cu'] else 'huy'] += 1
            continue
        ds, ai, la, co_tin = cau_truoc_chot(tin, h['don'], [h['ten'], h['khach'], *(h['nhan'] or '').split('|')])
        bo['la'] += la
        if not co_tin:
            bo['trong'] += 1
            continue
        k = khach.setdefault(h['sdt'] or h['psid'] or h['id'], [False, set()])  # một người nhắn hai Page vẫn là một khách
        k[0] = k[0] or bool(h['don'])
        k[1].update(ds)
        for s, chu in ds.items():
            cau.setdefault(s, Counter())[chu] += 1
            nguoi.setdefault(s, set()).update(ai[s])
    kq, k = so_sanh(list(khach.values())), sum(c for c, _ in khach.values())
    ds = [dict(khoa=s, cau=cau[s].most_common(1)[0][0], sale=len(nguoi[s]), **v) for s, v in kq.items()]
    ds.sort(key=lambda d: (LOAI.index(d['loai']), -(d['tl'] - (d['tl_khac'] or 0)) if d['loai'] == 'hay' else -d['co'], d['khoa']))
    return dict(tu=tu, den=cong_ngay(den, -1), chot=k, khong=len(khach) - k, du=k >= CAN and len(khach) - k >= CAN, bo={m: bo[m] for m in ('cu', 'huy', 'trong', 'la')}, ds=ds)


def lay():
    """Kết quả của hôm nay, None khi đang tính. Tính một lần mỗi ngày, chạy nền vì phải đọc cả tháng tin nhắn."""
    ngay = hom_nay()
    with _khoa:
        if ngay not in KHO:
            KHO.clear()
            KHO[ngay] = None
            threading.Thread(target=_chay, args=(ngay,), daemon=True).start()
        kq = KHO[ngay]
        if kq == 'hong':
            KHO.clear()  # lần mở sau tính lại
    if kq == 'hong':
        raise Loi('Chưa tính được, bấm Thử lại sau ít phút', 500)
    return kq


def _chay(ngay):
    try:
        kq = tinh()
    except Exception as e:  # noqa: BLE001 - chạy nền: phải báo được cho màn đang chờ
        logging.error('Câu chốt: chưa tính được (%s)', type(e).__name__)
        kq = 'hong'
    with _khoa:
        KHO[ngay] = kq


# ---------- Duyệt vào kịch bản ----------
def da_duyet(db):
    return rows(db.execute("SELECT k.khoa,k.cau,k.khi,k.co,k.chot,k.luc,u.name boi FROM cau_chot k LEFT JOIN users u ON u.id=k.boi WHERE k.tt='duyet' ORDER BY k.luc DESC,k.khoa LIMIT ?", (TOI_DA,)))


def _ten(khi):
    return 'Chốt khi ' + khi


def kem_kich_ban(db):
    """Kịch bản của dự án cộng câu đã duyệt, nằm ở phần Chốt đơn. Tệp kich_ban.json và bản đang nhớ giữ nguyên."""
    ds = da_duyet(db)
    kb = kich_ban()
    return {**kb, 'chot': [*(kb.get('chot') or []), *(dict(ten=_ten(d['khi']), khi='Câu của đội, quản lý đã duyệt', loi=d['cau'], dat='') for d in ds)]} if ds else kb


def duyet(db, uid, khoa, cau, khi):
    kq = lay()
    if kq is None:
        raise Loi('Số liệu đang được tính lại. Chờ ít giây rồi bấm lại')
    d = next((x for x in kq['ds'] if x['khoa'] == khoa and x['loai'] == 'hay'), None)
    if not d:
        raise Loi('Câu này chưa đủ số để đưa vào kịch bản. Tải lại danh sách rồi chọn lại')
    cau, khi = ' '.join(chuoi(cau, 1000).split()), re.sub(r'^khi\s+', '', ' '.join(chuoi(khi, 200).split()), flags=re.I)
    if not 10 <= len(cau) <= cau_che.DAI:
        raise Loi(f'Câu cần từ 10 đến {cau_che.DAI} ký tự')
    if not 3 <= len(khi) <= 60:
        raise Loi('Ghi dùng khi nào, từ 3 đến 60 ký tự')
    if cau_che.con_rieng(cau) or cau_che.con_rieng(khi):
        raise Loi('Câu còn tên riêng, số điện thoại, địa chỉ, mã đơn hoặc đường dẫn. Bỏ phần đó rồi duyệt lại')
    khac = [x for x in da_duyet(db) if x['khoa'] != khoa]
    if len(khac) >= TOI_DA:
        raise Loi(f'Kịch bản đã có {TOI_DA} câu của đội. Rút bớt câu cũ rồi duyệt thêm')
    if bo_dau(_ten(khi)) in {bo_dau(t) for t in [*(_ten(x['khi']) for x in khac), *(c.get('ten') or '' for c in kich_ban().get('chot') or [])]}:
        raise Loi('Đã có câu khác dùng cho lúc này. Ghi rõ hơn dùng khi nào')
    db.execute("""INSERT INTO cau_chot(khoa,cau,khi,tt,co,chot,boi,luc) VALUES(?,?,?,'duyet',?,?,?,?) ON CONFLICT(khoa) DO UPDATE SET
        cau=excluded.cau,khi=excluded.khi,tt='duyet',co=excluded.co,chot=excluded.chot,boi=excluded.boi,luc=excluded.luc""", (khoa, cau, khi, d['co'], d['chot'], uid, bay_gio()))
    nhat_ky(db, uid, 'Đưa câu vào kịch bản', f'{_ten(khi)}: {cau}')


def rut(db, uid, khoa):
    d = one(db.execute("SELECT khi,cau FROM cau_chot WHERE khoa=? AND tt='duyet'", (khoa,)))
    if not d:
        raise Loi('Câu này không còn trong kịch bản', 404)
    db.execute("UPDATE cau_chot SET tt='bo',boi=?,luc=? WHERE khoa=?", (uid, bay_gio(), khoa))
    nhat_ky(db, uid, 'Rút câu khỏi kịch bản', f"{_ten(d['khi'])}: {d['cau']}")
