"""Lượt hai tự chạy của màn Số liệu: chỗ nào vừa lệch thì đủ CHO_DB phút máy tự hỏi lại, không đợi tới đêm.

Mỗi lần thấy lệch chỉ tự hỏi lại một lần, kể cả khi dự án không trả lời hay phép kiểm hỏng: dấu đã hỏi ghi trước khi hỏi (dòng kiem_so_hai của bảng rieng). Sau đó chờ lượt đêm hoặc người bấm Kiểm lại.
Chỉ hỏi dự án và chạy phép đang chờ; phần còn lại của kết quả lượt trước giữ nguyên."""
import json

from . import kiem_so_nho as N
from .kiem_so_phep import SO
from .nen import bay_gio, ghi

KHOA = 'kiem_so_hai'  # {chỗ lệch: lúc thấy lần đầu} của những chỗ đã tự hỏi lại


def den_han(bat):
    """({mã phép của Trung tâm: {mã dự án}}, {mã dự án có phép riêng}) cần hỏi lại lúc này, và ghi luôn dấu đã hỏi. bat: mã các dự án đang bật."""
    nay, da_hoi = bay_gio(), N.doc(KHOA)
    cho = {f'tt|{ma}|{khoa}': (lan, ma, da, muc == 1 and N.phut(lan, r['luc'] or lan) < N.CHO_DB)
           for ma, r in N.doc_kq().items() if ma in SO for khoa, (da, _, lan, muc) in r['o'].items() if muc < 2}
    cho |= {k: (a, '', k.split(':', 2)[2], N.phut(a, b) < N.CHO_DB) for k, (a, b) in N.doc_viec()['thay'].items()}
    den = {k: v for k, v in cho.items() if v[3] and v[2] in bat and N.phut(v[0], nay) >= N.CHO_DB and da_hoi.get(k) != v[0]}
    if den:
        with ghi() as d:
            d.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (KHOA, json.dumps({k: v[0] for k, v in cho.items() if k in den or da_hoi.get(k) == v[0]}, ensure_ascii=False)))
    phep = {}
    for _, ma, da, _ in den.values():
        if ma:
            phep.setdefault(ma, set()).add(da)
    return phep, {v[2] for v in den.values() if not v[1]}


def gop(cu, moi, chi):
    """Kết quả lượt trước của một phép, riêng các dự án trong chi thì thay bằng kết quả vừa hỏi. Giờ kiểm giữ giờ cũ vì các dự án khác chưa được so lại."""
    bo = lambda o: {k: v for k, v in o.items() if k not in chi}  # noqa: E731
    hong = {} if moi['tt'] == 'xong' else dict.fromkeys(chi, moi['loi'])
    return cu | {'ds': sorted([r for r in cu['ds'] if r['da'] not in chi] + moi['ds'], key=lambda r: 'cho' in r), 'loi_da': bo(cu['loi_da']) | moi['loi_da'] | hong, 'bang': bo(cu['bang']) | moi['bang'],
                 'du': moi['du'], 'du_da': moi['du_da'], 'o': {k: v for k, v in cu['o'].items() if v[0] not in chi} | moi['o']}
