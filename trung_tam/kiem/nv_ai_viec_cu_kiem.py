"""Kiểm việc giao nhân sự AI đã duyệt từ trước khi có phần chạy ở dự án: không tự mở, bấm từng việc mới mở, đúng quyền, bấm cùng lúc chỉ một lượt; không mượn quyền người duyệt.
Chạy: python3 -X utf8 -B trung_tam/kiem/nv_ai_viec_cu_kiem.py"""
import os
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import May  # noqa: E402
from nv_ai_viec_khung import DA, dung  # noqa: E402

from trung_tam import nen, nv_ai_ca as CA, yc_duyet as Y, yc_sua, yc_tl_ghi as TL, yc_tro_ly as V, yc_tu_xa as TX  # noqa: E402

with May(0) as m:
    k_ = dung(m)
    kt, c, gia, so, tt, noi, chu_de, duyet, DU, Q, A, C, MK, ket = (k_[t] for t in 'kt c gia so tt noi chu_de duyet DU Q A C MK ket'.split())

    # Việc có sẵn: một việc đội phần mềm, một việc chưa duyệt, một việc đã mở
    cn = yc_sua.them(Q, 'Sửa nút lưu ở màn đơn', 1, 'hang', tieu='Sửa nút lưu', loai='sua')['id']
    g, _, y4 = noi(Q, DU)
    y6 = noi(C, DU)[2]
    duyet(y6)
    V.mot_luot()
    # Việc duyệt từ trước khi có phần này: không tự mở, người duyệt bấm từng việc
    CU = (95000, 95001, 95002)
    for i in CU:
        c.execute("INSERT INTO yc_muc(id,khoa,nguon,nguoi,hoi,tt,luc,doi,doi_boi) VALUES(?,?,'nv',?,?,'hang','2026-12-30T08:00:00','2026-12-30T09:00:00',1)", (i, f'nv:chat:cu{i}', A, DU))
        c.execute("INSERT INTO ai_ca(doi,phong,khoa,ma,ten,tu,luc,tin) VALUES('yc',?,?,'mkt-website','Việc cũ','x','x',?)", (MK, f'yc:{i}', g))
    nut = lambda: {r['id']: bool(r['tl'] and r['tl'].get('cu')) for r in Y.danh_sach('hang', 1, 50)['ds'] if r['id'] in CU}  # noqa: E731
    da_mo = lambda: {i for i in CU if f'yc-{i}' in gia.luot}  # noqa: E731
    mk0 = c.execute("SELECT gia_tri FROM rieng WHERE khoa='yc_tro_ly_moc'").fetchone()
    for _ in range(3):  # mở lại máy chủ nhiều lần
        Y.khoi_tao()
        TL.chuyen_cu(CA.VAI)
        V.mot_luot()
    kt('việc giao từ bản trước: thuộc dự án, không vào đội phần mềm', set(CU) <= TL.ids() and not set(CU) & {r['id'] for r in TX._dang_lam()})
    kt('việc duyệt từ trước: mở lại máy chủ nhiều lần vẫn không tự mở', not da_mo(), da_mo())
    kt('mốc ghi một lần, mở lại không đổi', mk0 and c.execute("SELECT gia_tri FROM rieng WHERE khoa='yc_tro_ly_moc'").fetchone()[0] == mk0[0])
    c.execute("UPDATE rieng SET gia_tri='2026-12-31T00:00:00' WHERE khoa='yc_tro_ly_moc'")
    Y.khoi_tao()
    V.mot_luot()
    kt('mốc cũ từ hôm trước vẫn được giữ', mk0 and so("SELECT gia_tri FROM rieng WHERE khoa='yc_tro_ly_moc'") == '2026-12-31T00:00:00' and not da_mo())
    kt('màn Duyệt việc: việc cũ có dấu chờ bấm', nut() == dict.fromkeys(CU, True), nut())
    D = '/tt/api/so-yeu-cau/tro-ly'
    kt('bấm mở: người khác người duyệt bản 403', [m.nguoi(n).post(D, {'id': 95000})[0] for n in ('a', 'gd', 'hr')] == [403] * 3)
    q = m.nguoi('quyetthang')
    kt('bấm mở: mã hỏng, mã của đội phần mềm, mã không có', [q.post(D, {'id': i})[0] for i in ('x', None, cn, 99999999)] == [400, 400, 404, 404])
    kt('bấm mở việc đã mở: 409, không mở thêm', q.post(D, {'id': y4})[0] == 409 and q.post(D, {'id': y6})[0] == 409)
    bam = getattr(V, 'bam_mo', None)
    X = type('X', (), {})()
    X.user, X.body = dict(c.execute('SELECT * FROM tai_khoan WHERE id=1').fetchone()), {'id': 95000}
    r = bam and bam(X)
    kt('bấm một việc: mở đúng việc đó ngay, có link', r and r['duong'].startswith(f'/{DA}/#') and da_mo() == {95000} and tt(95000) == 'gui', r)
    V.mot_luot()
    kt('việc cũ còn lại vẫn chờ', da_mo() == {95000} and nut() == {95001: True, 95002: True}, da_mo())
    duyet(95001)
    V.mot_luot()
    kt('duyệt lại việc cũ là duyệt mới: tự mở đúng việc đó', da_mo() == {95000, 95001}, da_mo())
    dong = lambda i, n='hang': next((r['tl'] for r in Y.danh_sach(n, 1, 50)['ds'] if r['id'] == i), None) or {}  # noqa: E731
    X.body, gia.che = {'id': 95002}, 'tat'
    try:
        bam and bam(X)
        kt('bấm lúc dự án tắt: báo lý do', False)
    except nen.Loi as e:
        kt('bấm lúc dự án tắt: báo lý do', 'đang tắt' in e.msg and e.code == 502, e.msg)
    d_ = dong(95002)
    hen = so('SELECT thu_luc FROM yc_tro_ly WHERE khoa=(SELECT khoa FROM yc_muc WHERE id=95002)')
    kt('bấm lúc dự án tắt: dòng việc hết nút bấm và nói CRM thử lại lúc nào', d_ and d_['cu'] is False and len(hen) == 19 and d_.get('thu') == hen, d_)
    kt('việc đã mở, việc còn chờ bấm: không có giờ thử lại', [(dong(i, n) or {}).get('thu') for i, n in ((95000, 'gui'), (95001, 'gui'))] == ['', ''])
    gia.che = ''
    c.execute("UPDATE yc_tro_ly SET thu_luc=''")
    V.mot_luot()
    kt('đã bấm mà dự án tắt: có lại thì tự mở một lượt', da_mo() == set(CU))
    kt('việc cũ: người đứng tên là người đã gửi yêu cầu, không phải người mở chủ đề', gia.luot['yc-95000']['b']['nguoi_id'] == 502, gia.luot['yc-95000']['b'])
    c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,doi,doi_boi) VALUES(95010,'tay:la','tay',?,'hang','2026-12-30T08:00:00','2026-12-30T09:00:00',1)", (DU,))
    g7 = noi(A, 'chủ đề của người khác', agent=None)[0]
    c.execute("INSERT INTO ai_ca(doi,phong,khoa,ma,ten,tu,luc,tin) VALUES('yc',?,'yc:95010','mkt-website','Việc cũ','x','x',?)", (MK, g7))
    TL.chuyen_cu(CA.VAI)
    duyet(95010)
    V.mot_luot()
    kt('không rõ ai giao: duyệt lại cũng không tự mở, màn nói sẽ chạy dưới tên người duyệt', 'yc-95010' not in gia.luot and dong(95010).get('cu') and dong(95010).get('duoi_ban'), dong(95010))
    X.body = {'id': 95010}
    r, ma = [], threading.Barrier(4)

    def bam_cung():
        ma.wait()
        try:
            r.append(bam(X)['ma'])
        except nen.Loi as e:
            r.append(e.code)
        nen.nha()
    ds = [threading.Thread(target=bam_cung) for _ in range(4)]
    [x.start() for x in ds]
    [x.join() for x in ds]
    kt('bốn người bấm cùng lúc: một lượt, một tin báo, đứng tên người bấm', list(gia.luot).count('yc-95010') == 1 and gia.luot['yc-95010']['b']['nguoi_id'] == 501 and sum('đã mở ở dự án' in x[0] for x in chu_de(g7)) == 1 and set(r) <= {'YC-95010', 409}, (r, chu_de(g7)))
    kt('bấm lại việc đã mở: 409', q.post(D, {'id': 95010})[0] == 409)
    _, _, yv = noi(A, DU)
    kt('việc chưa duyệt: bấm mở bị từ chối', q.post(D, {'id': yv})[0] == 409 and f'yc-{yv}' not in gia.luot)

    # ---------- Không mượn quyền người duyệt ----------
    c.execute('UPDATE thanh_vien SET mo=0 WHERE tai_khoan_id=?', (A,))
    duyet(yv)
    V.mot_luot()
    kt('hồ sơ người giao bị đóng sau khi giao: không mở, nói rõ', f'yc-{yv}' not in gia.luot and 'đóng hồ sơ' in so('SELECT ly FROM yc_tro_ly WHERE khoa=(SELECT khoa FROM yc_muc WHERE id=?)', yv))
    _, r, yd = noi(A, DU)
    kt('hồ sơ bị đóng rồi mới giao: từ chối, không ghi', yd is None and 'đóng hồ sơ' in r, r)
    c.execute('UPDATE thanh_vien SET mo=1 WHERE tai_khoan_id=?', (A,))
    _, r, yc_ = noi(C, DU)
    kt('người giao chưa có hồ sơ: nói trước trong nhóm và ở màn duyệt', 'dưới tên người duyệt' in r and dong(yc_, 'moi').get('duoi_ban') is True and dong(yc_, 'moi').get('cu') is False, (r, dong(yc_, 'moi')))
    ket()
