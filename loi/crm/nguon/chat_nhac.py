"""Phần đi kèm câu soạn sẵn trong hội thoại: nhắc người tự trả lời (khách bực, khiếu nại, hỏi sức khỏe, xin giảm giá) và tồn kho của món khách hỏi.

Chạy bằng luật chữ và số trong CRM, không gọi AI. Lời khách chỉ để dò chữ, không bao giờ thành lệnh. Thà nhắc thừa còn hơn để câu soạn sẵn đi tới khách đang bực.
"""
import datetime as dt
import json
import re
import unicodedata

from .. import du_an
from ..core import bo_dau, rows
from . import cau_hinh, pancake as pc, pk_chat as ch, pk_kho

NHO = 24         # giờ: khách bực hay khiếu nại thì còn nhắc trong ngần này giờ, kể cả khi đã trả lời một câu
MON, O = 4, 8    # số món, số loại mỗi món hiện cạnh câu soạn

_CO = lambda *tu: re.compile(r'(?<!\w)(?:' + '|'.join(tu) + r')(?!\w)')
_KHONG = r'(?:khong|ko|k|hong|kg)'
# loại: (câu nhắc, luật trên chữ bỏ dấu, luật trên chữ có dấu). Chữ bỏ dấu dễ lẫn (lừa với lụa, hỏng với hồng, giả với giá, chữa với chưa, tố cáo với to cao, có hại với có hai, dạ dày với dạ đây) thì để ở luật sau, chỉ nhận khi khách gõ đủ dấu, hoặc gõ không dấu cả cụm khó lẫn
LUAT = {
    'buc': ('Khách đang bực', _CO('buc minh', 'buc qua', 'buc xuc', 'that vong', 'qua te', 'te qua', 'te hai', 'lua dao', 'vo trach nhiem', 'thieu ton trong', 'coi thuong', 'boc phot', 'bao cong an', 'mat uy tin',
                                  'lam an (?:kieu|nhu|the|gi ma|chan|vo)', f'(?:goi|nhan|hoi|nhan tin) (?:mai|hoai|may lan) {_KHONG}', f'(?:{_KHONG}|chua) (?:ai|thay|thay ai) (?:tra loi|rep|nghe may)', 'sao (?:khong|ko|k) (?:tra loi|rep)', 'cho (?:lau qua|dai co)', 'dcm', 'vcl', 'clm'), _CO('lừa', 'bực', '(?:chờ|đợi) (?:mãi|hoài)', 'đm', 'vô học', 'mất dạy', 'tố cáo', 'chán quá', 'chan qua')),
    'khieu_nai': ('Khách khiếu nại', _CO('khieu nai', 'hang (?:loi|rach|nhai|fake|dom)', 'bi (?:loi|rach|hu|thung|phai mau|ra mau|bung chi|so chi|mat hang)', 'da (?:rach|phai mau|bung chi)', '(?:giao|gui|nhan|dong|len) (?:nham|sai|thieu)', '(?<!kiem )tra (?:lai )?hang', 'hoan (?:lai )?(?:tien|hang)', 'tra lai tien',
                                         '(?:khong|ko|k|kg) (?:giong|dung) (?:anh|hinh|mau|quang cao|mo ta)', 'khac (?:hinh|xa anh|quang cao)', '(?:chua|van chua) (?:nhan duoc hang|thay (?:hang|giao))', '(?:chua|van chua) giao', 'kem chat luong'), _CO('hỏng', '(?:giao|gửi) lộn', 'hàng giả', 'đổi trả vì', 'khác ảnh', '(?:hông|hổng) (?:giống|đúng) (?:ảnh|hình|mẫu|màu)')),
    'suc_khoe': ('Khách hỏi sức khỏe, công dụng', _CO('cong dung', 'tac dung', 'suc khoe', 'kich ung', 'huyet ap', 'tieu duong', 'dieu tri', 'chua benh', 'tri (?:benh|mun|gau|rung toc|nam|hoi|ngua)', 'benh', 'bac si', 'lieu dung', 'lieu luong', 'viem', 'bi ngua', 'gay ngua',
                                                       'rung toc', 'dau (?:bung|khop|da day)', '(?:bau|mang thai|co thai|cho con bu|sau sinh|so sinh|tre em) (?:co )?(?:dung|uong|xai|boi|goi|an)'), _CO('thuốc', 'chữa', 'mụn', 'ngứa', 'đau đầu', 'dị ứng', 'di ung', 'dạ dày', 'độc hại', 'có hại', f'co hai {_KHONG}')),
    'giam_gia': ('Khách xin giảm giá', _CO('giam gia', f'giam (?:cho|them|duoc|bot|chut|ti|it|di|nua|{_KHONG}|\\d+k?)', 'bot (?:cho|di|chut|ti|it|duoc|\\d+k?)', 'fix', f'mac ca (?:duoc|chut|ti|gia|{_KHONG})', 're hon', 'khuyen mai', 'uu dai', 'ma giam', 'voucher', '(?:co|dang) sale', f'sale {_KHONG}'), _CO('đắt', 'dat qua', 'mắc quá', 'bớt')),
}
DAI = ('buc', 'khieu_nai')  # hai loại còn nhắc sau khi đã trả lời một câu


def loai(chu):
    """Các loại cần người tự trả lời có trong một câu của khách."""
    co_dau, khong = unicodedata.normalize('NFC', chu or '').lower(), bo_dau(chu)
    return [k for k, (_, a, b) in LUAT.items() if a.search(khong) or b.search(co_dau)]


def nhac(tin, h):
    """[loại] theo thứ tự ở LUAT. tin: tin của hội thoại {luc, ben, chu}. Khách không chờ trả lời thì không nhắc."""
    if not h['cho_tu']:
        return []
    moc = max(h['dot_tu'], (dt.datetime.fromisoformat(h['khach_luc']) - dt.timedelta(hours=NHO)).isoformat(timespec='seconds'))
    co = {k for m in tin if m['ben'] == 'khach' and m['luc'] >= moc for k in loai(m['chu']) if k in DAI or m['luc'] >= h['cho_tu']}
    return [k for k in LUAT if k in co]


def _mon_hoi(db, h, tin, mon, goi_y):
    """Món cần xem tồn: món trong đơn soạn sẵn, rồi mã khách nhắc trong các tin đang chờ, rồi mã có trong câu soạn."""
    kq, ds_ma = {}, ch.ma_ban(db)
    for m in mon:
        if m.get('ma'):
            kq.setdefault((m['ma'], m.get('mau_sac') or '', m.get('size') or ''))
    co = {k[0] for k in kq}
    for chu in (*(m['chu'] for m in tin if m['ben'] == 'khach' and m['luc'] >= h['cho_tu']), goi_y or ''):
        for ma in ch.tim_ma(chu, ds_ma):
            if ma not in co:
                co.add(ma)
                kq[ma, '', ''] = None
    return list(kq)[:MON]


def ton(db, chon, thay_so):
    """Tồn bán được của các món [(mã, màu, size)], cộng mọi kho, lấy từ bảng tồn đọc về từ POS Cake. AI không tham gia con số nào.
    {luc, mon: [{ma, ten, mau_sac, size, tt: con|het|khong_ro, con?, o: [[loại, còn hay không, số?]], them}]}. thay_so=False thì chỉ nói còn hay hết."""
    if not chon:
        return None
    st, ma = cau_hinh(db, pk_kho.TT_LUU), list(dict.fromkeys(c[0] for c in chon))
    co_so = bool(st.get('luc')) and st.get('shop') == cau_hinh(db, pc.NGUON).get('shop') and not pk_kho.chua_nhap(db)
    hoi = ','.join('?' * len(ma))
    sp, bt = {r['ma']: r for r in rows(db.execute(f'SELECT ma,ten,mau_sac,size FROM san_pham WHERE ma IN({hoi})', ma))}, {}
    for r in rows(db.execute(f"""SELECT n.ma,b.mau,b.size,SUM(t.an=0) biet,SUM(MAX(t.ban,0)) ban FROM sp_ngoai n JOIN pos_bt b ON b.id=n.ma_ngoai JOIN pos_ton t ON t.bt=b.id
            WHERE n.nguon=? AND b.ngung=0 AND n.ma IN({hoi}) GROUP BY b.id""", (pc.NGUON, *ma))) if co_so else ():
        if r['biet']:
            bt.setdefault(r['ma'], []).append(r)
    luat, ra = du_an.luat(), []
    for m, mau, size in chon:
        s = sp.get(m)
        if not s:
            continue
        ds_mau, ds_size, gop = json.loads(s['mau_sac'] or '[]'), json.loads(s['size'] or '[]'), {}
        for r in bt.get(m, ()):
            k = luat.chuan_bien_the('mau_sac', r['mau'], ds_mau) if r['mau'] else '', luat.chuan_bien_the('size', r['size'], ds_size) if r['size'] else ''
            if (not mau or k[0] == mau) and (not size or k[1] == size):
                gop[k] = gop.get(k, 0) + r['ban']
        thu = lambda ds, v: ds.index(v) if v in ds else len(ds)
        o = sorted(gop.items(), key=lambda i: (thu(ds_mau, i[0][0]), thu(ds_size, i[0][1]), i[0]))
        con, ten = sum(gop.values()), lambda k: ' '.join(v for v, da in ((k[0], mau), (k[1], size)) if v and not da)
        ra.append({'ma': m, 'ten': s['ten'], 'mau_sac': mau, 'size': size, 'tt': 'khong_ro' if not gop else 'con' if con else 'het', **({'con': con} if gop and thay_so else {}),
                   'o': [[ten(k), int(n > 0), *([n] if thay_so else [])] for k, n in o[:O]] if len(o) > 1 else [], 'them': max(0, len(o) - O) if len(o) > 1 else 0})
    return {'luc': st['luc'] if co_so else '', 'mon': ra} if ra else None


def kem(db, h, tin, kq, mon, thay_so):
    """Phần hiện cạnh câu soạn khi khách đang chờ: {nhac: [câu], ton}. Có `nhac` thì màn giấu câu soạn."""
    if not h['cho_tu']:
        return {'nhac': [], 'ton': None}
    return {'nhac': [LUAT[k][0] for k in nhac(tin, h)], 'ton': ton(db, _mon_hoi(db, h, tin, mon, (kq or {}).get('goi_y')), thay_so)}
