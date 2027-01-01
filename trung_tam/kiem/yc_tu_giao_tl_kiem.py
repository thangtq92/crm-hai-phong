"""Kiểm chỗ nối giữa tự giao đội (yc_tu_giao.py) và việc nhân sự AI làm ở dự án (yc_tl_ghi.py): việc của dự án không lọt sang đội phần mềm bằng đường nào, và không làm tự giao đứng.
Không gọi mạng: phần gọi Claude được thay. Chạy: python3 -X utf8 -B trung_tam/kiem/yc_tu_giao_tl_kiem.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import May  # noqa: E402
from yc_giao_khung import dung  # noqa: E402

with May(0) as m:
    k_ = dung(m)
    kt, LUOT, c, uid, Y, G, Q, T, X, sach, them, lui, dong, muc = (k_[t] for t in 'kt LUOT c uid Y G Q T X sach them lui dong muc'.split())

    DA, HOI, SAU = 90200, 90201, 90202  # việc của dự án, câu đội hỏi gắn với nó, việc của đội phần mềm đứng sau
    sach()
    c.execute('DELETE FROM yc_tro_ly')
    them(DA, 'a: việc của dự án', khoa='tay:tl#1')
    c.execute("INSERT INTO yc_tro_ly(khoa,ma,luc) VALUES('tay:tl#1','mkt-website',?)", (k_['luc'](30),))
    dong('lc-p', duyet=[f'YC-{DA}'])
    them(HOI, 'b: câu đội hỏi', 'moi', 'so:lc-p')
    Q.tra(uid, HOI, Q.dau(k_['so']['lc-p']), '')
    them(SAU, 'c: việc sau')
    lui()

    r = Y.danh_sach('hang', 1, 50)
    kt('Duyệt việc: nút Giao và số việc chờ đội không tính việc của dự án', (r['lo'], r['doi'], r['tong']) == ([HOI, SAU], 2, 3), (r['lo'], r['doi'], r['tong']))
    kt('Duyệt việc: dòng của dự án vẫn hiện, có tl, dòng khác không', {v['id']: bool(v['tl']) for v in r['ds']} == {DA: True, HOI: False, SAU: False}, r['ds'])
    try:
        G.giao(uid, [DA])
        loi = None
    except Y.Loi as e:
        loi = e.code
    kt('bấm Giao riêng việc của dự án thì từ chối, không gọi Claude', loi == 409 and not LUOT and not G.treo(), (loi, LUOT))
    kt('đội tự đọc việc theo lịch không thấy việc của dự án', [v['id'] for v in X._dang_lam()] == [HOI, SAU], [v['id'] for v in X._dang_lam()])

    T.mot_lan()
    kt('câu đội hỏi gắn với việc của dự án không kéo việc đó vào phiên, việc sau vẫn tự giao', LUOT == [f'YC-{SAU}'] and muc(DA)[0] == 'hang' and muc(HOI)[0] == 'hang' and T.doc()['bat'], (LUOT, muc(DA), muc(HOI), T.doc()))
    kt('màn tự giao để câu hỏi đó cho người bấm, không đếm việc của dự án', T.tinh_trang()['tay'] == [f'YC-{HOI}'], T.tinh_trang())

    c.execute("UPDATE yc_muc SET tt='gui',phien='' WHERE id IN(?,?)", (DA, HOI))
    r = Y.danh_sach('gui', 1, 50)
    kt('ngăn Đã giao: việc đã mở ở dự án không tính là mới chép lệnh', (r['chep'], r['lo'], r['doi']) == ([HOI], [HOI], 2), (r['chep'], r['lo'], r['doi']))
