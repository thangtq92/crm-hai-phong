"""Sổ lần gọi AI dv_tc_goi và trần mỗi ngày, chung cho lượt lẻ, chuỗi, đội nhân sự AI và phần điền phiếu ấn phẩm.

Mã lần gọi là số ngẫu nhiên, không tăng dần. Luồng nền chỉ cầm mã này: lệnh mở nó mà bị hoàn lại thì mã mất hẳn, không bao giờ rơi vào việc của người khác. Vì vậy không sắp theo id, xếp theo luc.
Cổng phien không biết giá nên ghi 0 đồng, nhưng vẫn là một lượt tự chạy và vẫn tính vào trần lượt."""
import secrets

from . import dv_tc as T
from .core import bay_gio, chen, hom_nay

GOC_GOI_Y = 900_000_000  # mã lượt từ số này là lần nhờ AI điền phiếu (dv_ap_goi_y), không phải lượt của Trợ lý


def ghi(db, **d):
    """Thêm một lần gọi vào sổ, trả mã. d: buoc_id, luot_id, vong, cong, model, usd, tt?"""
    return chen(db, 'dv_tc_goi', dict(id=secrets.randbits(52), ngay=hom_nay(), luc=bay_gio()) | d)


def da_mo(db, l):
    """Vòng này của lượt đã tính vào số lượt hôm nay chưa."""
    return bool(db.execute('SELECT 1 FROM dv_tc_goi WHERE ngay=? AND luot_id=? AND vong=? LIMIT 1', (hom_nay(), l['id'], l['vong'])).fetchone())


def da_dung(db):
    """(số lượt, USD) hôm nay. Gợi ý điền phiếu chỉ tính tiền, không ăn vào số lượt. Một vòng của một lượt tính là một lượt; bước đang chạy tính theo mức cao nhất."""
    r = db.execute('SELECT COUNT(DISTINCT CASE WHEN luot_id<? THEN luot_id*100+vong END),COALESCE(SUM(usd),0) FROM dv_tc_goi WHERE ngay=?', (GOC_GOI_Y, hom_nay())).fetchone()
    return r[0], round(r[1], 4)


def han(db):
    c = T.cai(db)
    lan, usd = da_dung(db)
    return dict(tran_lan=c['tran_lan'], tran_usd=c['tran_usd'], lan=lan, usd=usd, nguong=c['nguong'])


def qua_tran(db, cao, da_tinh=False):
    """Câu báo khi thêm mức cao này là vượt trần, '' là còn chạy được. da_tinh: vòng này đã tính vào số lượt hôm nay."""
    h = han(db)
    if (da_tinh or h['lan'] < h['tran_lan']) and h['usd'] + (cao or 0) <= h['tran_usd']:
        return ''
    s = lambda n: f'{n:.2f}'.replace('.', ',')  # noqa: E731
    return f"Hôm nay đã dùng {h['lan']} lượt, {s(h['usd'])} USD, thêm bước này là quá trần {h['tran_lan']} lượt hoặc {s(h['tran_usd'])} USD mỗi ngày. Mai chạy tiếp, nhờ quản lý nâng trần, hoặc dùng cổng Chép sang AI khác"


def het_lan(db, da_tinh=False):
    """Như qua_tran nhưng chỉ xét số lượt: cho cổng phien, vốn không tốn tiền API nên hết trần tiền vẫn chạy."""
    h = han(db)
    return '' if da_tinh or h['lan'] < h['tran_lan'] else f"Hôm nay đã mở {h['lan']} lượt, thêm nữa là quá trần {h['tran_lan']} lượt mỗi ngày. Mai chạy tiếp, nhờ quản lý nâng trần, hoặc dùng cổng Chép sang AI khác"
