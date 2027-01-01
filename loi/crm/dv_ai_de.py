"""Đề bài một bước của nhân sự AI, dựng từ hạng mục. Góp ý không nằm trong đề: dv_ai.py lưu riêng ở vòng đầu của lượt (dv_tc_vong.gop_y, khach), dv_tc_lenh.py đặt vào thẻ gop_y ngay trước Mô tả, đủ chữ, đúng một lần.

Đề có trần TRAN_DE chữ. Quá thì chỉ Mô tả bị cắt, và chỗ cắt được ghi rõ để AI không đoán phần thiếu."""
from . import core, dv_ai_doi as D, dv_tc_lenh as L

TRAN_DE = 4000
SUA = 'Sửa theo góp ý bên dưới'
_SUA_CU = 'Sửa theo góp ý của người duyệt: '  # bước còn trong hàng từ bản trước, góp ý đã bị cắt nằm luôn trong phần việc
DA_CAT = f'\n[Mô tả còn nữa, đã cắt ở đây vì đề quá dài. Cần phần thiếu thì viết {L.CAN}, không đoán]'


THEO_KHACH = """CASE WHEN h.ai<>'' AND h.tt=1 THEN COALESCE((SELECT g.khach FROM dv_ai v JOIN dv_tc_vong g ON g.luot_id=v.luot_id AND g.so=1 WHERE v.hm_id=h.id AND v.tt='xong' ORDER BY v.id DESC LIMIT 1),0) ELSE 0 END"""  # 1: bản đang chờ duyệt được AI sửa theo lời khách, người duyệt phải được nhắc


def theo_khach(h, viec):
    """Như THEO_KHACH, cho một hạng mục đã có sẵn các bước (dv_ai.cua_hm)."""
    return next((v['khach'] for v in reversed(viec) if v['tt'] == 'xong'), 0) if h['ai'] and h['tt'] == 1 else 0


def _la_sua(nd):
    return nd == SUA or nd.startswith(_SUA_CU)


def dung(h, v):
    """h: dòng dv_hm, v: dòng dv_ai -> chữ của đề, không quá TRAN_DE."""
    viec = SUA if _la_sua(v['nd']) else v['nd'] or ('Chia hạng mục này cho đúng người' if D.DOI[v['ai']]['truong'] else 'Làm trọn hạng mục này')
    phan = (('Hạng mục', h['ten']), ('Phần việc của bạn', viec), ('Loại', h['nhom']), ('Hạn', h['han'] and core.ngay_vn(h['han'])), ('Xong khi', h['xong_khi']))
    de, mo = '\n'.join(f'{k}: {s}' for k, s in phan if s), h['mo_ta'].strip()
    if not mo:
        return de
    con = TRAN_DE - len(de) - len(L.NHAN_MO_TA)
    return de + L.NHAN_MO_TA + (mo if len(mo) <= con else mo[:con - len(DA_CAT)].rstrip() + DA_CAT)


def ten_viec(nd):
    """Phần việc của một bước đã xong, để ghi trên bài của bước đó."""
    return 'bản đã sửa theo góp ý lần trước' if _la_sua(nd) else nd
