"""Chênh lệch giảm giá: sale bán thấp hơn giá theo quy định của Msmile bao nhiêu, so với doanh số chốt.

Quy định chủ dự án giao ngày 02/01/2027: đếm số bộ (mã BD, không kể quà tặng), ra một mức giảm, áp lên tiền hàng cả đơn kể cả món không phải bộ.
Ví dụ 1 bộ 675.000đ: quy định giảm 5% còn 641.000đ. Bán 608.000đ thì chênh 33.000đ. Bán bằng hoặc cao hơn giá quy định thì chênh 0đ.
Giá gốc từng món là giá cao hơn giữa giá ghi trong đơn và giá đã duyệt ở danh mục Sản phẩm, vì người bán hay gõ thẳng giá đã giảm vào đơn.
Danh mục giữ giá cao nhất trong các size và là giá hôm nay, nên đếm riêng số đơn phải lấy giá danh mục để người xem soát lại."""
import json

from crm import don_so
from crm.core import hom_nay, nho

from . import ads

MUC = ((6, 20), (4, 15), (2, 10), (1, 5))  # (từ mấy bộ, giảm bao nhiêu %), nhiều bộ trước. Chủ dự án chốt lại 02/01/2027: 4, 5 bộ 15%, từ 6 bộ 20%
CANH_BAO = 9   # %: đạt mức này thì báo đỏ
TOI_DA = 10    # %: tỷ lệ phải dưới mức này
LAM_TRON = 1000  # đồng: giá sau giảm làm tròn về nghìn

# Tiền hàng trước mọi khoản giảm: subtotal đã trừ ưu đãi, combo của CRM (uu_dai_ct), nên cộng lại. discount gồm cả giảm theo từng món ở POS Cake
_UU = "COALESCE((SELECT SUM(json_extract(value,'$.tien')) FROM json_each(COALESCE(NULLIF(g.uu_dai_ct,''),'[]'))),0)"
_THIEU = """COALESCE((SELECT SUM(d.so_luong*(s.gia-d.gia)) FROM don_dong d JOIN san_pham s ON s.ma=d.ma AND s.gia_duyet=1 WHERE d.order_id=g.id AND d.tang=0 AND d.gia>0 AND s.gia>d.gia),0)"""
_DONG = 'COALESCE((SELECT SUM(d.so_luong*d.gia) FROM don_dong d WHERE d.order_id=g.id AND d.tang=0),0)'
_MON = 'SELECT COALESCE(SUM({}),0) FROM don_dong d WHERE d.order_id=g.id'


def muc(so_bo):
    """Phần trăm được giảm theo quy định; 0 bộ thì quy định không nói tới, trả None."""
    return next((pt for tu, pt in MUC if so_bo >= tu), None)


def tron(tu, mau=1):
    """tu/mau đồng làm tròn về nghìn: 641.250 thành 641.000, 641.550 thành 642.000. Chủ dự án chốt 02/01/2027, chưa nói đúng 500 đồng, ở đây làm tròn lên."""
    return (2 * tu + LAM_TRON * mau) // (2 * LAM_TRON * mau) * LAM_TRON


def chenh(goc, ban, so_bo):
    """Số tiền bán thấp hơn giá quy định. goc: tiền hàng trước giảm, ban: tiền hàng sau giảm, đều chưa gồm phí giao. Làm tròn cả hai giá rồi mới trừ."""
    return max(0, tron(goc * (100 - muc(so_bo)), 100) - tron(ban))


def _cong(db, dk, a, nhom, tre):
    """{tien, don: số đơn giảm quá, xet, chua_ro, khong_bo, thap: số đơn đã so có món ghi giá thấp hơn danh mục} của các đơn bán thuộc nhom."""
    dk, a = [*dk, '+o.nhom IN(SELECT value FROM json_each(?))', *(['o.han<?'] if tre else [])], [*a, json.dumps(nhom), *([hom_nay()] if tre else [])]
    nguon = don_so.bang(dk).replace('don_so o', 'don_so o JOIN orders g ON g.id=o.id', 1)
    kq = dict(tien=0, don=0, xet=0, chua_ro=0, khong_bo=0, thap=0)
    for sau_uu, uu, dong, thieu, giam, so_mon, mon, bo in db.execute(f"""SELECT g.subtotal, {_UU}, {_DONG}, {_THIEU}, g.discount, g.so_luong, ({_MON.format('d.so_luong')}),
          ({_MON.format("CASE WHEN d.tang=0 AND d.gia>0 AND d.ma LIKE 'BD%' THEN d.so_luong END")}) {nguon}""", a):
        if sau_uu + uu <= 0 or mon != so_mon:  # đơn cũ không có tiền hàng, hoặc còn món chưa khớp mã: đếm bộ sẽ sai
            kq['chua_ro'] += 1
        elif not bo:
            kq['khong_bo'] += 1
        else:
            truoc = min(sau_uu + uu, max(sau_uu, dong))  # POS Cake chép lại tiền đơn thì subtotal có khi đã là giá đủ, cộng ưu đãi nữa là hai lần
            t = chenh(truoc + thieu, sau_uu - giam, bo)
            kq['xet'] += 1
            kq['don'] += t > 0
            kq['tien'] += t
            kq['thap'] += thieu > 0
    return kq


def ky_xem(den, nay):
    """Kỳ để cộng dồn khi đang xem tới ngày den (trống là mọi ngày): {ten, tu, den, het}. Cộng từ đầu kỳ tới den, không quá hôm nay; het là ngày cuối của kỳ."""
    den = min(den or nay, nay)
    k = ads.ky(den)
    return dict(ten=k['ten'], tu=k['tu'], den=den, het=k['den'])


def tinh(db, l):
    """l: bộ lọc đã đọc và kiểm phạm vi người xem (api_don.loc_don). Không theo ô trạng thái đang bấm, giống số trên các ô cạnh nó.
    Trả thêm doanh_so (của các đơn trong danh sách đang xem; với người xem cả đội thì bằng Doanh thu của màn Đơn hàng), tl (%, một số lẻ, None khi chưa có doanh số), canh (đã đạt mức báo đỏ)."""
    loc = '' if l.loc == 'de_so' else l.loc
    t, ds_nhom = don_so.dem_tab(l.moi_muc, loc, '', l.tach)[3:]
    nhan = don_so.cac_nhom(db)
    nhom = sorted(n for n in set(ds_nhom) if nhan[n]['tinh'] and nhan[n]['ban'] and nhan[n]['status'] not in don_so.BO)
    kq = nho(db, 'ms_chenh_giam', (hom_nay(), *l.dk, *l.a, tuple(nhom), loc == 'tre'), lambda: _cong(db, l.dk, l.a, nhom, loc == 'tre'), 16)
    tl = round(kq['tien'] / t['doanh_thu'] * 100, 1) if t['doanh_thu'] > 0 and kq['xet'] else None
    return {**kq, 'doanh_so': t['doanh_thu'], 'tl': tl, 'canh': tl is not None and tl >= CANH_BAO, 'muc': [list(m) for m in reversed(MUC)], 'canh_bao': CANH_BAO, 'toi_da': TOI_DA}
